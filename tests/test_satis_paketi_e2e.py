# tests/test_satis_paketi_e2e.py
import io
import zipfile
import src.offline_lisans as ol
from src.lisans_ui import (
    _musteri_secrets_toml_olustur,
    _satis_paketi_zip_uret,
)


def test_satis_paketi_zip_tam_icerik_ve_offline_lisans_dogrulamasi():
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
        assert "Satis_Dosyasi/Kurulum.bat" in dosyalar
        vbs_dosyalari = [f for f in dosyalar if f.startswith("Satis_Dosyasi/") and f.lower().endswith(".vbs")]
        assert len(vbs_dosyalari) >= 1
        assert "Satis_Dosyasi/.streamlit/secrets.toml" in dosyalar
        assert "Satis_Dosyasi/data/offline_lisans.lic" in dosyalar

        # Kaynak kod koruması: src altında ham .py yerine .pyc olmalı (__init__.py hariç)
        ham_py = [
            f for f in dosyalar
            if f.startswith("Satis_Dosyasi/src/") and f.endswith(".py") and not f.endswith("__init__.py")
        ]
        assert ham_py == []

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

        # Kurulum.bat masaüstü kısayolu komutu içeriyor mu?
        bat_metni = zf.read("Satis_Dosyasi/Kurulum.bat").decode("utf-8")
        assert "CreateShortcut" in bat_metni
        assert ".vbs" in bat_metni
