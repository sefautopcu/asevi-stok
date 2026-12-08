import datetime
from src.offline_lisans import (
    cevrimdisi_esneklik_durumu_hesapla,
    offline_lisans_anahtari_dogrula,
    offline_lisans_anahtari_uret,
)


def test_offline_lisans_uret_ve_dogrula():
    bugun = datetime.date(2026, 12, 8)
    anahtar = offline_lisans_anahtari_uret(
        kurum_id="aziziye-asevi",
        bitis_tarihi="2027-12-08",
        max_kullanici=20,
        paket_adi="Kurumsal Pro",
        gizli_anahtar="test-gizli-anahtar",
    )

    sonuc = offline_lisans_anahtari_dogrula(
        lisans_anahtari=anahtar,
        beklenen_kurum_id="aziziye-asevi",
        bugun=bugun,
        gizli_anahtar="test-gizli-anahtar",
    )
    assert sonuc["gecerli"] is True
    assert sonuc["kalan_gun"] == 365
    assert sonuc["max_kullanici"] == 20


def test_offline_lisans_sahte_veya_farkli_kurum_reddedilir():
    bugun = datetime.date(2026, 12, 8)
    anahtar = offline_lisans_anahtari_uret(
        kurum_id="aziziye-asevi",
        bitis_tarihi="2027-12-08",
        gizli_anahtar="test-gizli-anahtar",
    )

    # Farklı kurum kodu ile doğrulama reddedilmeli
    farkli_kurum = offline_lisans_anahtari_dogrula(
        lisans_anahtari=anahtar,
        beklenen_kurum_id="baska-kurum",
        bugun=bugun,
        gizli_anahtar="test-gizli-anahtar",
    )
    assert farkli_kurum["gecerli"] is False
    assert "eşleşmiyor" in farkli_kurum["mesaj"]

    # İmzası bozulmuş anahtar reddedilmeli
    bozuk_anahtar = anahtar[:-4] + "FFFF"
    imza_hatasi = offline_lisans_anahtari_dogrula(
        lisans_anahtari=bozuk_anahtar,
        beklenen_kurum_id="aziziye-asevi",
        bugun=bugun,
        gizli_anahtar="test-gizli-anahtar",
    )
    assert imza_hatasi["gecerli"] is False
    assert "imzası" in imza_hatasi["mesaj"]


def test_offline_lisans_suresi_dolmus_ve_grace_period():
    bugun = datetime.date(2026, 12, 8)
    eski_anahtar = offline_lisans_anahtari_uret(
        kurum_id="aziziye-asevi",
        bitis_tarihi="2026-12-01",
        gizli_anahtar="test-gizli-anahtar",
    )
    suresi_dolmus = offline_lisans_anahtari_dogrula(
        lisans_anahtari=eski_anahtar,
        beklenen_kurum_id="aziziye-asevi",
        bugun=bugun,
        gizli_anahtar="test-gizli-anahtar",
    )
    assert suresi_dolmus["gecerli"] is False
    assert suresi_dolmus["kalan_gun"] == -7

    # 7 günlük çevrimdışı esneklik (3 gün geçmiş -> izinli)
    simdi = datetime.datetime(2026, 12, 8, 12, 0, 0)
    uc_gun_once = (simdi - datetime.timedelta(days=3)).isoformat()
    esnek_ok = cevrimdisi_esneklik_durumu_hesapla(uc_gun_once, simdi=simdi, grace_gun=7)
    assert esnek_ok["izinli"] is True
    assert esnek_ok["kalan_saat"] == 96

    # 8 gün geçmiş -> izin biter
    sekiz_gun_once = (simdi - datetime.timedelta(days=8)).isoformat()
    esnek_bitmis = cevrimdisi_esneklik_durumu_hesapla(sekiz_gun_once, simdi=simdi, grace_gun=7)
    assert esnek_bitmis["izinli"] is False
