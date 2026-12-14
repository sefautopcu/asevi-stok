# tests/test_satis_paketi_e2e.py
import io
import os
import subprocess
import sys
import zipfile
import pytest
import src.offline_lisans as ol
from src.lisans_ui import (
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


def test_new_customer_secrets_require_publisher_private_key(monkeypatch):
    monkeypatch.delenv("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR", raising=False)

    with pytest.raises(RuntimeError, match="SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR"):
        _musteri_secrets_toml_olustur(
            kurum_id="tenant-no-key",
            kurum_adi="Test Kurum",
            kurum_il="ERZURUM",
            bitis_tarihi_str="2027-12-31",
        )
