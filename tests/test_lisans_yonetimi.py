# tests/test_lisans_yonetimi.py
import datetime
from src.lisans_db import MODUL_ETIKETLERI
from src.lisans_ui import super_admin_lisans_paneli_goster
from src.lisans_yonetimi import (
    bitis_tarihi_hesapla,
    lisans_anahtari_dogrula,
    lisans_anahtari_uret,
    lisans_durumu_degerlendir,
    modul_erisimi_var_mi,
)


def test_lisans_anahtari_uret_ve_dogrula():
    anahtar = lisans_anahtari_uret("ornek-kurum", paket_tipi="Profesyonel", periyot="Yillik")
    assert anahtar.startswith("SEFA-PRO-YIL-")

    gecerli, mesaj = lisans_anahtari_dogrula(anahtar, "ornek-kurum")
    assert gecerli is True
    assert "geçerli" in mesaj.lower()

    # Başka bir kurum koduyla doğrulanmaya çalışılırsa reddedilmeli
    baska_kurum, _ = lisans_anahtari_dogrula(anahtar, "farkli-kurum")
    assert baska_kurum is False


def test_bitis_tarihi_hesaplama():
    baslangic = datetime.date(2026, 12, 1)
    assert bitis_tarihi_hesapla(baslangic, "Aylik") == datetime.date(2026, 12, 31)
    assert bitis_tarihi_hesapla(baslangic, "Yillik") == datetime.date(2027, 12, 1)


def test_lisans_durumu_degerlendirme_ve_modul_yetkisi():
    bugun = datetime.date(2026, 12, 1)
    aktif_kayit = {
        "paket_tipi": "Baslangic",
        "bitis_tarihi": "2026-12-20",
        "durum": "Aktif",
        "maks_kullanici": 3,
        "maks_arac": 0,
    }
    sonuc = lisans_durumu_degerlendir(aktif_kayit, bugun=bugun)
    assert sonuc["aktif"] is True
    assert sonuc["kalan_gun"] == 19
    assert sonuc["uyari_seviyesi"] == "normal"
    assert modul_erisimi_var_mi(sonuc, "stok") is True
    assert modul_erisimi_var_mi(sonuc, "arac_rota") is False

    # Süresi dolmuş lisans testi
    dolmus_kayit = {
        "paket_tipi": "Kurumsal",
        "bitis_tarihi": "2026-11-25",
        "durum": "Aktif",
    }
    dolmus_sonuc = lisans_durumu_degerlendir(dolmus_kayit, bugun=bugun)
    assert dolmus_sonuc["aktif"] is False
    assert dolmus_sonuc["kalan_gun"] == -6
    assert modul_erisimi_var_mi(dolmus_sonuc, "stok") is False


def test_kurum_aktif_lisans_getir_varsayilan(monkeypatch):
    from src import lisans_db

    monkeypatch.setattr(lisans_db, "_supabase_bilgileri_al", lambda: ("", {}))
    kurumlar = lisans_db.kurumlar_getir()
    assert len(kurumlar) >= 1
    assert "kurum_id" in kurumlar[0]

    lisans = lisans_db.kurum_aktif_lisans_getir(kurumlar[0]["kurum_id"])
    assert lisans is not None
    assert "lisans_anahtari" in lisans
    assert lisans["paket_tipi"] == "Kurumsal"

def test_lisans_ui_modul_yukleme():
    from src import lisans_ui

    assert callable(lisans_ui.super_admin_lisans_paneli_goster)
    assert lisans_ui._tl_bicimlendir(24900) == "24.900,00 ₺"

def test_lisans_bekcisi_modul_izni():
    from src.lisans_bekcisi import menu_lisans_izni_var_mi

    baslangic_durum = {
        "aktif": True,
        "moduller": ["stok", "fatura", "uretim", "recete"],
    }
    assert menu_lisans_izni_var_mi("Güncel Stok Durumu", baslangic_durum) is True
    assert menu_lisans_izni_var_mi("Sıcak Yemek Dağıtım Araç ve Sefer Takibi", baslangic_durum) is False
    assert menu_lisans_izni_var_mi("Kurumsal Dashboard & Özet", baslangic_durum) is True

def test_dinamik_paket_tanimlari_varsayilan(monkeypatch):
    from src import lisans_db

    monkeypatch.setattr(lisans_db, "_supabase_bilgileri_al", lambda: ("", {}))
    paketler = lisans_db.paket_tanimlarini_getir()
    assert "Baslangic" in paketler
    assert "Profesyonel" in paketler
    assert "Kurumsal" in paketler
    assert paketler["Baslangic"]["aylik_fiyat_tl"] > 0
