# tests/test_multi_tenant_lisans.py
from src.cekirdek import sifre_dogrula, sifre_politika_hatasi
from src.lisans_db import (
    guclu_gecici_sifre_uret,
    kurum_ilk_yonetici_olustur,
    kurum_kullanici_kayit_anahtari,
    lisans_ve_urun_bilgilendirme_maili_gonder,
)


def test_gecici_sifre_politikaya_uyumlu():
    sifre = guclu_gecici_sifre_uret(12)
    assert len(sifre) >= 12
    assert sifre_politika_hatasi(sifre) is None


def test_kurum_ilk_yonetici_olustur_ve_sifre_dogrula(monkeypatch):
    from src import lisans_db

    depo = {}
    monkeypatch.setattr(lisans_db, "kurum_kullanicilarini_yukle", lambda kid: dict(depo.get(kid, {})))
    monkeypatch.setattr(
        lisans_db,
        "kurum_kullanicilarini_kaydet",
        lambda kid, sozluk: (depo.__setitem__(kid, dict(sozluk)) or True, "ok"),
    )

    ok, _msg, bilgi = kurum_ilk_yonetici_olustur(
        kurum_id="test",
        kurum_adi="Test Kurumu",
        yetkili_ad_soyad="Ahmet Yılmaz",
        yetkili_eposta="ahmet@testkurum.org.tr",
    )
    assert ok is True
    assert bilgi["kullanici_adi"] == "admin"
    assert bilgi["gecici_sifre"]
    assert sifre_dogrula(bilgi["gecici_sifre"], depo["test"]["admin"]["sifre"]) is True
    assert depo["test"]["admin"]["sifre_degistirilmeli"] is True
    assert kurum_kullanici_kayit_anahtari("test") == "kurum_kullanicilari_test"
    assert kurum_kullanici_kayit_anahtari("aziziye-asevi") == "kullanici_yetkileri"


def test_lisans_ve_urun_bilgilendirme_maili_gonder(monkeypatch):
    from src import lisans_db

    gonderilen = {}

    def _sahte_smtp_gonder(konu, html_icerik, ayarlar, smtp_factory):
        gonderilen["konu"] = konu
        gonderilen["html"] = html_icerik
        gonderilen["ayarlar"] = ayarlar
        return True, ""

    secrets_map = {
        "MAIL_SENDER": "satis@sefaasevi.com",
        "MAIL_PASSWORD": "app-password-123",
        "MAIL_SERVER": "smtp.example.com",
        "MAIL_PORT": "587",
        "APP_URL": "https://ornek-uygulama.streamlit.app",
    }
    monkeypatch.setattr(lisans_db, "_secret_deger_oku", lambda k, d="": secrets_map.get(k, d))
    monkeypatch.setattr(lisans_db, "smtp_gonder", _sahte_smtp_gonder)

    ok, msg = lisans_ve_urun_bilgilendirme_maili_gonder(
        kurum_id="test",
        kurum_adi="Test Kurumu",
        yetkili_ad_soyad="Ahmet Yılmaz",
        yetkili_eposta="ahmet@testkurum.org.tr",
        lisans_kaydi={
            "lisans_anahtari": "SEFA-PRO-YIL-123456-ABCDEF12",
            "paket_tipi": "Profesyonel",
            "periyot": "Yillik",
            "baslangic_tarihi": "2026-12-01",
            "bitis_tarihi": "2027-12-01",
            "maks_kullanici": 10,
            "maks_arac": 3,
        },
        yonetici_bilgisi={
            "kullanici_adi": "admin",
            "gecici_sifre": "GeciciSifre123!",
        },
    )
    assert ok is True, msg
    assert gonderilen["ayarlar"]["MAIL_RECIPIENT"] == "ahmet@testkurum.org.tr"
    assert "SEFA-PRO-YIL-123456-ABCDEF12" in gonderilen["html"]
    assert "GeciciSifre123!" in gonderilen["html"]
    assert "https://ornek-uygulama.streamlit.app" in gonderilen["html"]
