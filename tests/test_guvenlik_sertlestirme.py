# tests/test_guvenlik_sertlestirme.py
import base64
import datetime
import hashlib
import hmac
import io
import json
import sqlite3
import zipfile

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src import cekirdek, lisans_db, offline_lisans, yedek_yonetimi
from src.guncelleme_yoneticisi import src_sifreli_pakete_donustur
from src.kvkk_imha import ihtiyac_sahibi_anonimlestir, personel_anonimlestir


def _ed25519_pem_cifti_uret() -> tuple[str, str]:
    ozel = Ed25519PrivateKey.generate()
    ozel_pem = ozel.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    acik_pem = ozel.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return ozel_pem, acik_pem


def test_yetkisiz_yerel_aziziye_kopyasi_pasif_kalir(monkeypatch):
    """Supabase veya imzalama anahtarı olmayan yerel kurulumda aziziye-asevi aktif lisans alamaz."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(lisans_db, "_secret_deger_oku", lambda *args, **kwargs: "")

    kayit = lisans_db._varsayilan_ana_lisans()
    assert kayit["durum"] == "Pasif"
    assert kayit["paket_tipi"] == "Yok"


def test_eski_sabit_hmac_offline_anahtar_reddedilir(monkeypatch):
    """Koddan kaldırılan eski sabit HMAC anahtarıyla üretilen SEFA- lisansları kabul edilmez."""
    monkeypatch.delenv("SEFAASEVI_LISANS_SECRET", raising=False)
    yuk = {
        "k": "ornek-vakif",
        "b": (datetime.date.today() + datetime.timedelta(days=30)).isoformat(),
        "u": 10,
        "p": "Kurumsal",
    }
    b64_yuk = base64.urlsafe_b64encode(json.dumps(yuk).encode("utf-8")).decode("ascii").rstrip("=")
    eski_sabit_anahtar = b"sefaasevi-lisans-imza-anahtari-2026-v1"
    sahte_imza = hmac.new(eski_sabit_anahtar, b64_yuk.encode("ascii"), hashlib.sha256).hexdigest()[:20].upper()
    sahte_kod = f"SEFA-{b64_yuk}.{sahte_imza}"

    sonuc = offline_lisans.offline_lisans_anahtari_dogrula(sahte_kod, beklenen_kurum_id="ornek-vakif")
    assert sonuc["gecerli"] is False


def test_donanim_kilidi_baska_bilgisayara_kopyalamayi_engeller(monkeypatch):
    """İlk bilgisayara bağlanan Ed25519 lisans, farklı donanım kimliğine kopyalandığında reddedilir."""
    ozel_pem, acik_pem = _ed25519_pem_cifti_uret()
    monkeypatch.setenv("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR", ozel_pem)
    monkeypatch.setenv("SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR", acik_pem)
    monkeypatch.setattr(offline_lisans.st, "secrets", {"MASTER_KEY": "test-master-key-donanim-kilidi"})
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    
    sahte_depo: dict[str, dict] = {}
    monkeypatch.setattr(
        "src.supabase_db._supabase_ham_oku",
        lambda anahtar: ("ok", sahte_depo[anahtar]) if anahtar in sahte_depo else ("yok", None),
    )
    monkeypatch.setattr(
        "src.supabase_db._yerel_veya_supa_upsert",
        lambda anahtar, veri: sahte_depo.__setitem__(anahtar, dict(veri)),
    )

    bitis = (datetime.date.today() + datetime.timedelta(days=60)).isoformat()
    kod = offline_lisans.offline_lisans_anahtari_uret(
        kurum_id="erzurum-asevi",
        bitis_tarihi=bitis,
        max_kullanici=15,
        paket_adi="Kurumsal",
    )

    # 1. İlk bilgisayarda aktivasyon başarılı olur ve donanım kimliği bağlanır
    monkeypatch.setattr(offline_lisans, "cihaz_donanim_kimligi_al", lambda: "CIHAZ-PARMAK-IZI-001")
    ilk_sonuc = offline_lisans.offline_lisans_anahtari_dogrula(kod, beklenen_kurum_id="erzurum-asevi")
    assert ilk_sonuc["gecerli"] is True

    # 2. Klasör başka bilgisayara kopyalandığında (farklı donanım kimliği) reddedilir
    monkeypatch.setattr(offline_lisans, "cihaz_donanim_kimligi_al", lambda: "CIHAZ-PARMAK-IZI-999")
    ikinci_sonuc = offline_lisans.offline_lisans_anahtari_dogrula(kod, beklenen_kurum_id="erzurum-asevi")
    assert ikinci_sonuc["gecerli"] is False
    assert "başka bir bilgisayara" in ikinci_sonuc["mesaj"].lower()


def test_sifreli_yedek_paketi_ve_dinamik_fernet_yenileme(tmp_path, monkeypatch):
    """Yedek ZIP içinde düz fernet_key.txt yerine şifreli fernet_key.enc bulunur ve yanlış parolayla açılmaz."""
    kaynak_db = tmp_path / "kaynak.sqlite"
    conn = sqlite3.connect(str(kaynak_db))
    conn.execute("CREATE TABLE test_tablo (id INTEGER PRIMARY KEY, ad TEXT);")
    conn.execute("INSERT INTO test_tablo (ad) VALUES ('Aziziye');")
    conn.commit()
    conn.close()

    orijinal_fernet = Fernet.generate_key().decode("utf-8")
    zip_bayt, _, manifest = yedek_yonetimi.tam_yedek_paketi_olustur(
        kurum_adi="test-kurum",
        sqlite_yolu=kaynak_db,
        fernet_anahtari=orijinal_fernet,
        yedek_parolasi="CokGucluYedekParolasi2026!",
    )

    assert manifest["anahtar_sifreli"] is True
    with zipfile.ZipFile(io.BytesIO(zip_bayt), "r") as zf:
        isimler = zf.namelist()
        assert "fernet_key.enc" in isimler
        assert "fernet_key.txt" not in isimler

    hedef_db = tmp_path / "hedef.sqlite"
    hedef_key = tmp_path / ".fernet_key"

    # Yanlış parola ile geri yükleme reddedilmeli
    hatali_ok, hatali_msg, _ = yedek_yonetimi.tam_yedek_geri_yukle(
        zip_bayt,
        hedef_sqlite_yolu=hedef_db,
        hedef_anahtar_yolu=hedef_key,
        yedek_parolasi="YanlisParola",
    )
    assert hatali_ok is False
    assert "çözülemedi" in hatali_msg.lower()

    # Doğru parola ile geri yükleme başarılı olmalı ve cekirdek motoru yeni anahtarı otomatik kullanmalı
    monkeypatch.delenv("FERNET_KEY", raising=False)
    dogru_ok, _, _ = yedek_yonetimi.tam_yedek_geri_yukle(
        zip_bayt,
        hedef_sqlite_yolu=hedef_db,
        hedef_anahtar_yolu=hedef_key,
        yedek_parolasi="CokGucluYedekParolasi2026!",
    )
    assert dogru_ok is True
    assert hedef_key.read_text(encoding="utf-8").strip() == orijinal_fernet

    sifreli = cekirdek.metni_sifrele("Gizli KVKK Verisi")
    assert sifreli.startswith("gAAAAA")
    assert cekirdek.metni_coz(sifreli) == "Gizli KVKK Verisi"


def test_src_paketi_master_key_bagimliligi(tmp_path):
    """Şifrelenen src paketi yalnızca doğru kurum_id ve MASTER_KEY eşleşmesiyle çözülebilir."""
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "__init__.py").write_text("", encoding="utf-8")
    (src_dir / "ornek_modul.py").write_text("GIZLI_DEGER = 42\n", encoding="utf-8")

    src_sifreli_pakete_donustur(str(src_dir), kurum_id="ornek-kurum", master_key="MASTER-XYZ-987")

    assert not (src_dir / "ornek_modul.py").exists()
    assert (src_dir / "cekirdek_paket.bin").exists()
    init_kodu = (src_dir / "__init__.py").read_text(encoding="utf-8")
    assert "pbkdf2_hmac" in init_kodu
    assert "_aktif_kurum_ve_master_bul" in init_kodu


def test_kvkk_ikincil_kisisel_alanlari_da_temizler():
    """KVKK anonimleştirme ikincil telefon, e-posta, doğum tarihi ve IBAN alanlarını temizler."""
    ihtiyac = ihtiyac_sahibi_anonimlestir(
        {
            "id": "IHT001",
            "ad_soyad": "Ahmet Yılmaz",
            "tc_hane": "12345678901",
            "telefon": "05551112233",
            "telefon2": "05554445566",
            "eposta": "ahmet@ornek.com",
            "dogum_tarihi": "1980-05-12",
            "adres": "Örnek Mah. No:5",
            "mahalle": "Örnek Mah.",
        }
    )
    assert ihtiyac["tc_hane"] == "***********"
    assert ihtiyac["telefon2"] == "*** *** ** **"
    assert ihtiyac["eposta"] == "***@***.***"
    assert ihtiyac["dogum_tarihi"] == ""
    assert ihtiyac["mahalle"] == "Örnek Mah."

    personel = personel_anonimlestir(
        {
            "id": "PER001",
            "ad_soyad": "Mehmet Demir",
            "tc": "98765432109",
            "telefon": "05321112233",
            "email": "mehmet@ornek.com",
            "iban": "TR120001000200030004000506",
        }
    )
    assert personel["iban"] == "TR**************************"
    assert personel["email"] == "***@***.***"
