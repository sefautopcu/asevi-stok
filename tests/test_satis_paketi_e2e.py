# tests/test_satis_paketi_e2e.py
import datetime
import io
import os
import subprocess
import sys
import zipfile
import pytest
import src.offline_lisans as ol
from src.lisans_ui import (
    _mevcut_musteri_lisans_secimleri,
    _mevcut_musteri_paket_guncelleme_zipi_uret,
    _musteri_secrets_toml_olustur,
    _satis_paketi_zip_uret,
)


def test_satis_paketi_zip_tam_icerik_ve_offline_lisans_dogrulamasi(tmp_path, test_ed25519_keys):
    secrets_metni = _musteri_secrets_toml_olustur(
        kurum_id="erzurum-yakutiye-asevi",
        kurum_adi="Yakutiye Belediyesi Aşevi",
        kurum_il="ERZURUM / YAKUTİYE",
        bitis_tarihi_str="2027-12-31",
    )
    zip_bytes = _satis_paketi_zip_uret(
        secrets_toml_metni=secrets_metni,
        kurum_id="erzurum-yakutiye-asevi",
        bitis_tarihi="2027-12-31",
        max_kullanici=25,
        paket_adi="Kurumsal",
    )

    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        dosyalar = set(zf.namelist())
        assert "Satis_Dosyasi/app.py" in dosyalar
        assert "Satis_Dosyasi/sefaasevi.lnk" in dosyalar and "Satis_Dosyasi/baslat.py" in dosyalar
        assert "Satis_Dosyasi/baslatici_ayar.json" in dosyalar
        assert "Satis_Dosyasi/.streamlit/secrets.toml" in dosyalar
        assert "Satis_Dosyasi/data/offline_lisans.lic" in dosyalar        

        # S?r?m uyumlulu?u: src alt?nda .pyc yerine .py dosyalar? yer almal?
        pyc_dosyalari = [f for f in dosyalar if f.startswith("Satis_Dosyasi/src/") and f.endswith(".pyc")]
        assert pyc_dosyalari == []
        assert "Satis_Dosyasi/src/cekirdek_paket.bin" in dosyalar
        acik_py = [f for f in dosyalar if f.startswith("Satis_Dosyasi/src/") and f.endswith(".py") and not f.endswith("__init__.py")]
        assert acik_py == []

        # Gömülü offline_lisans.lic içeriğini modüldeki doğrulama fonksiyonu ile kontrol et
        lic_kodu = zf.read("Satis_Dosyasi/data/offline_lisans.lic").decode("utf-8").strip()
        assert lic_kodu != ""

        dogrula_fn = next(
            (
                getattr(ol, ad)
                for ad in dir(ol)
                if callable(getattr(ol, ad)) and "dogrula" in ad.lower()
            ),
            None,
        )
        assert dogrula_fn is not None, "offline_lisans modülünde doğrulama fonksiyonu bulunamadı"
        sonuc = dogrula_fn(lic_kodu)
        if isinstance(sonuc, tuple):
            assert sonuc[0] is True, sonuc
        elif isinstance(sonuc, dict):
            assert sonuc.get("gecerli") is True, sonuc

    paket_dizini = tmp_path / "paket"
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        zf.extractall(paket_dizini)
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    calistir = subprocess.run(
        [
            sys.executable,
            "-c",
            "from src.lisans_yonetimi import PAKET_TANIMLARI; assert 'Kurumsal' in PAKET_TANIMLARI",
        ],
        cwd=str(paket_dizini / "Satis_Dosyasi"),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert calistir.returncode == 0, calistir.stderr


def test_satis_zip_signs_selected_package_and_modules(test_ed25519_keys):
    modules = ["stok", "fatura", "uretim", "recete"]
    secrets = _musteri_secrets_toml_olustur(
        kurum_id="baslangic-paketli-kurum",
        kurum_adi="Başlangıç Kurumu",
        kurum_il="ERZURUM",
        bitis_tarihi_str="2027-12-31",
        paket_kodu="Baslangic",
        paket_adi="Baslangic",
        paket_modulleri=modules,
    )
    paket = _satis_paketi_zip_uret(
        secrets_toml_metni=secrets,
        kurum_id="baslangic-paketli-kurum",
        bitis_tarihi="2027-12-31",
        max_kullanici=3,
        paket_adi="Baslangic",
        paket_modulleri=modules,
        max_arac=8,
    )

    with zipfile.ZipFile(io.BytesIO(paket)) as zf:
        lisans = zf.read("Satis_Dosyasi/data/offline_lisans.lic").decode("utf-8")
        sonuc = ol.offline_lisans_anahtari_dogrula(
            lisans,
            beklenen_kurum_id="baslangic-paketli-kurum",
        )

    assert sonuc["gecerli"] is True
    assert sonuc["paket_adi"] == "Baslangic"
    assert sonuc["moduller"] == sorted(modules)
    assert sonuc["max_kullanici"] == 3
    assert sonuc["max_arac"] == 8


def test_new_customer_secrets_require_publisher_private_key(monkeypatch):
    monkeypatch.delenv("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR", raising=False)

    with pytest.raises(RuntimeError, match="SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR"):
        _musteri_secrets_toml_olustur(
            kurum_id="tenant-no-key",
            kurum_adi="Test Kurum",
            kurum_il="ERZURUM",
            bitis_tarihi_str="2027-12-31",
        )


def test_existing_customer_package_update_zip_contains_only_signed_license(test_ed25519_keys):
    paketler = {
        "Baslangic": {
            "gorunen_ad": "Başlangıç Paket",
            "maks_kullanici": 3,
            "maks_arac": 1,
            "moduller": ["stok", "fatura"],
        },
        "Kurumsal": {
            "gorunen_ad": "Kurumsal Paket",
            "maks_kullanici": 999,
            "maks_arac": 77,
            "moduller": ["stok", "fatura", "uretim", "denetim_izi"],
        },
    }
    bitis = (datetime.date.today() + datetime.timedelta(days=90)).isoformat()

    paket_zip = _mevcut_musteri_paket_guncelleme_zipi_uret(
        kurum_id="bursa-osmangazi",
        bitis_tarihi=bitis,
        paket_kodu="Kurumsal",
        paket_tanimlari=paketler,
    )

    with zipfile.ZipFile(io.BytesIO(paket_zip)) as archive:
        assert set(archive.namelist()) == {
            "data/offline_lisans.lic",
            "PAKET_GUNCELLEME_KILAVUZU.txt",
        }
        license_file = archive.read("data/offline_lisans.lic").decode("utf-8")
        instructions = archive.read("PAKET_GUNCELLEME_KILAVUZU.txt").decode("utf-8")

    result = ol.offline_lisans_anahtari_dogrula(
        license_file,
        beklenen_kurum_id="bursa-osmangazi",
    )
    assert result["gecerli"] is True
    assert result["paket_adi"] == "Kurumsal"
    assert result["moduller"] == ["denetim_izi", "fatura", "stok", "uretim"]
    assert result["max_kullanici"] == 999
    assert result["max_arac"] == 77
    assert "secrets.toml" in instructions
    assert "veritabanını" in instructions


def test_existing_customer_update_zip_changes_local_license_without_replacing_secrets(
    tmp_path, monkeypatch, test_ed25519_keys
):
    paketler = {
        "Baslangic": {
            "gorunen_ad": "Başlangıç Paket",
            "maks_kullanici": 3,
            "maks_arac": 1,
            "moduller": ["stok"],
        },
        "Kurumsal": {
            "gorunen_ad": "Kurumsal Paket",
            "maks_kullanici": 999,
            "maks_arac": 77,
            "moduller": ["stok", "fatura", "uretim"],
        },
    }
    paket_zip = _mevcut_musteri_paket_guncelleme_zipi_uret(
        kurum_id="bursa-osmangazi",
        bitis_tarihi=(datetime.date.today() + datetime.timedelta(days=90)).isoformat(),
        paket_kodu="Kurumsal",
        paket_tanimlari=paketler,
    )
    secrets_path = tmp_path / ".streamlit" / "secrets.toml"
    secrets_path.parent.mkdir()
    secrets_content = (
        'KURUM_ID = "bursa-osmangazi"\n'
        'PAKET_KODU = "Baslangic"\n'
        'FERNET_KEY = "keep-this-key"\n'
        'MASTER_KEY = "keep-this-master-key"\n'
    )
    secrets_path.write_text(
        secrets_content,
        encoding="utf-8",
    )
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    database_path = data_dir / "customer.sqlite"
    database_path.write_bytes(b"existing-customer-data")
    with zipfile.ZipFile(io.BytesIO(paket_zip)) as archive:
        archive.extractall(tmp_path)
    monkeypatch.chdir(tmp_path)

    from src.lisans_yonetimi import lisans_durumu_degerlendir

    status = lisans_durumu_degerlendir(
        {
            "kurum_id": "bursa-osmangazi",
            "paket_tipi": "Baslangic",
            "maks_kullanici": 3,
            "maks_arac": 1,
            "durum": "Aktif",
            "bitis_tarihi": (datetime.date.today() + datetime.timedelta(days=10)).isoformat(),
        },
        paket_tanimlari=paketler,
    )

    assert status["aktif"] is True
    assert status["paket_tipi"] == "Kurumsal"
    assert status["maks_kullanici"] == 999
    assert status["maks_arac"] == 77
    assert status["moduller"] == ["fatura", "stok", "uretim"]
    assert secrets_path.read_text(encoding="utf-8") == secrets_content
    assert database_path.read_bytes() == b"existing-customer-data"


def test_existing_customer_package_selector_loads_latest_active_customer_license():
    bugun = datetime.date.today()
    kurumlar = [
        {"kurum_id": "bursa-osmangazi", "kurum_adi": "Bursa Osmangazi Aşevi"},
        {"kurum_id": "aziziye-asevi", "kurum_adi": "Aziziye Aşevi"},
    ]
    lisanslar = [
        {
            "id": "old-active",
            "kurum_id": "bursa-osmangazi",
            "paket_tipi": "Baslangic",
            "durum": "Aktif",
            "bitis_tarihi": (bugun + datetime.timedelta(days=20)).isoformat(),
        },
        {
            "id": "current-active",
            "kurum_id": "bursa-osmangazi",
            "paket_tipi": "Profesyonel",
            "durum": "Aktif",
            "bitis_tarihi": (bugun + datetime.timedelta(days=100)).isoformat(),
        },
        {
            "id": "expired",
            "kurum_id": "expired-customer",
            "paket_tipi": "Kurumsal",
            "durum": "Aktif",
            "bitis_tarihi": (bugun - datetime.timedelta(days=1)).isoformat(),
        },
        {
            "id": "demo",
            "kurum_id": "demo-customer",
            "lisans_anahtari": "DEMO-ABC123",
            "paket_tipi": "Kurumsal",
            "durum": "Aktif",
            "bitis_tarihi": (bugun + datetime.timedelta(days=2)).isoformat(),
        },
        {
            "id": "admin",
            "kurum_id": "aziziye-asevi",
            "paket_tipi": "Kurumsal",
            "durum": "Aktif",
            "bitis_tarihi": (bugun + datetime.timedelta(days=365)).isoformat(),
        },
    ]

    selections = _mevcut_musteri_lisans_secimleri(
        kurumlar=kurumlar,
        lisanslar=lisanslar,
        paket_tanimlari={"Profesyonel": {"gorunen_ad": "Profesyonel Paket"}},
        bugun=bugun,
    )

    assert len(selections) == 1
    assert selections[0]["lisans"]["id"] == "current-active"
    assert selections[0]["kurum_adi"] == "Bursa Osmangazi Aşevi"
    assert selections[0]["paket_kodu"] == "Profesyonel"


def test_existing_customer_package_update_rejects_expired_license(test_ed25519_keys):
    with pytest.raises(ValueError, match="Süresi dolmuş"):
        _mevcut_musteri_paket_guncelleme_zipi_uret(
            kurum_id="bursa-osmangazi",
            bitis_tarihi="2020-01-01",
            paket_kodu="Kurumsal",
            paket_tanimlari={
                "Kurumsal": {
                    "gorunen_ad": "Kurumsal Paket",
                    "maks_kullanici": 999,
                    "moduller": ["stok"],
                }
            },
        )
