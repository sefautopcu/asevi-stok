import datetime
import sqlite3
from pathlib import Path

import pytest

from src import pdks_yonetimi as pdks


@pytest.fixture(autouse=True)
def izole_pdks_ortami(monkeypatch, tmp_path):
    """Testlerin canlı Supabase veya gerçek data klasörüne dokunmasını önler."""
    monkeypatch.setattr(pdks, "_supabase_istemcisi", lambda: None)
    monkeypatch.setattr(pdks, "_yerel_db_yolu", lambda: tmp_path / "test_pdks.db")
    yield


def test_qr_token_uret_ve_dogrula_zaman_penceresi():
    t0 = 1_797_431_200.0
    token = pdks.qr_token_uret("test-kurum", nokta="Ana Giriş", yenileme_saniye=10, zaman_damgasi=t0)

    # Aynı 10 saniyelik pencerede geçerli
    ok1, _ = pdks.qr_token_dogrula(token, "test-kurum", nokta="Ana Giriş", zaman_damgasi=t0 + 4)
    assert ok1 is True

    # 1 pencere gecikme toleransında (10-19. sn) geçerli
    ok2, _ = pdks.qr_token_dogrula(token, "test-kurum", nokta="Ana Giriş", zaman_damgasi=t0 + 15)
    assert ok2 is True

    # 20 saniye sonra süresi dolmuş olmalı
    ok3, mesaj = pdks.qr_token_dogrula(token, "test-kurum", nokta="Ana Giriş", zaman_damgasi=t0 + 25)
    assert ok3 is False
    assert "süresi dolmuş" in mesaj.lower()


def test_online_gps_modu_yaricap_kontrolu():
    ayarlar = {
        "calisma_modu": "online_gps",
        "merkez_enlem": 39.9042,
        "merkez_boylam": 41.2679,
        "izinli_yaricap_metre": 100,
    }
    # Kurum içinde (~15m)
    ok_ic, tip_ic, _ = pdks.lokasyon_dogrula(ayarlar, enlem=39.9043, boylam=41.2680)
    assert ok_ic is True
    assert tip_ic == "GPS"

    # Kurum dışında (~2 km uzakta)
    ok_dis, _, mesaj_dis = pdks.lokasyon_dogrula(ayarlar, enlem=39.9200, boylam=41.2900)
    assert ok_dis is False
    assert "dışındasınız" in mesaj_dis.lower()


def test_yerel_wifi_ve_kapali_devre_modlari():
    for mod in ("yerel_wifi", "kapali_devre"):
        ayarlar = {"calisma_modu": mod, "yerel_ag_oneki": "192.168."}
        ok_lan, _, _ = pdks.lokasyon_dogrula(ayarlar, istemci_ip="192.168.1.55")
        assert ok_lan is True

        ok_dis, _, _ = pdks.lokasyon_dogrula(ayarlar, istemci_ip="8.8.8.8")
        assert ok_dis is False


def test_pdks_giris_ve_cikis_tam_akis():
    pdks.pdks_ayarlarini_kaydet(
        "test-kurum",
        {
            "calisma_modu": "yerel_wifi",
            "yerel_ag_oneki": "192.168.",
            "qr_yenileme_saniye": 10,
        },
    )
    token = pdks.qr_token_uret("test-kurum", nokta="Mutfak Kapısı", yenileme_saniye=10)

    # 1. Okutma -> GİRİŞ
    ok_giris, msg_giris = pdks.pdks_okutma_isle(
        kurum_kodu="test-kurum",
        personel_id="PER-001",
        personel_adi="Ahmet Yılmaz",
        token=token,
        nokta="Mutfak Kapısı",
        istemci_ip="192.168.1.40",
        cihaz_imzasi="cihaz-abc",
    )
    assert ok_giris is True
    assert "GİRİŞ" in msg_giris

    # 2. Okutma -> ÇIKIŞ
    ok_cikis, msg_cikis = pdks.pdks_okutma_isle(
        kurum_kodu="test-kurum",
        personel_id="PER-001",
        personel_adi="Ahmet Yılmaz",
        token=token,
        nokta="Mutfak Kapısı",
        istemci_ip="192.168.1.40",
        cihaz_imzasi="cihaz-abc",
    )
    assert ok_cikis is True
    assert "ÇIKIŞ" in msg_cikis

    kayitlar = pdks.pdks_gunluk_kayitlari_getir("test-kurum")
    assert len(kayitlar) == 1
    assert kayitlar[0]["giris_saati"] is not None
    assert kayitlar[0]["cikis_saati"] is not None

def test_personel_4_haneli_pin_kaydet_ve_dogrula():
    ok_kayit, _ = pdks.pdks_pin_kaydet("test-kurum", {"PER-001": "4829"})
    assert ok_kayit is True

    # Doğru PIN
    ok_dogru, _ = pdks.pdks_personel_pin_dogrula("test-kurum", "PER-001", "4829", otomatik_ata=False)
    assert ok_dogru is True

    # Hatalı PIN (başkasının yerine okutma engeli)
    ok_yanlis, msg_yanlis = pdks.pdks_personel_pin_dogrula("test-kurum", "PER-001", "1111", otomatik_ata=False)
    assert ok_yanlis is False
    assert "hatalı" in msg_yanlis.lower()


def test_temel_url_yerel_ip_doner_ve_eski_cloud_linkini_kullanmaz(monkeypatch):
    monkeypatch.setattr(pdks.st, "secrets", {"APP_URL": "https://share.streamlit.io/eski-link"})
    url = pdks.temel_url_getir("online_gps")
    assert "share.streamlit.io" not in url
    assert url.startswith("http://")

