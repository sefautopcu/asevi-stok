# tests/test_operasyonel_analiz.py
import datetime

from src.operasyonel_analiz_ui import (
    analiz_dagitim_personel_uc_degerleri,
    analiz_depo_stok_uc_degerleri,
    analiz_recete_uc_degerleri,
    analiz_uretim_uc_degerleri,
    kayitlari_tarihe_gore_filtrele,
    tr_para_formatla,
)


def test_tr_para_formatla():
    assert tr_para_formatla(1250.5) == "1.250,50 ₺"
    assert tr_para_formatla(0) == "0,00 ₺"
    assert tr_para_formatla("3.450,75") == "3.450,75 ₺"


def test_bos_veri_durumlari_cokmeden_doner():
    assert analiz_recete_uc_degerleri([])["tablo"] == []
    assert analiz_uretim_uc_degerleri([])["tablo"] == []
    assert analiz_depo_stok_uc_degerleri([], [])["tablo"] == []
    assert analiz_dagitim_personel_uc_degerleri()["tablo"] == []


def test_recete_en_cok_en_az_malzeme_ve_maliyet():
    receteler = [
        {
            "yemek_adi": "Mercimek Çorbası",
            "porsiyon_sayisi": 100,
            "kalemler": [
                {"urun": "Mercimek", "miktar": 10, "birim_fiyat": 40.0, "kalori": 34000},
                {"urun": "Tuz", "miktar": 0.2, "birim_fiyat": 10.0, "kalori": 0},
            ],
            "revizyon_no": 1,
        },
        {
            "yemek_adi": "Etli Kuru Fasulye",
            "porsiyon_sayisi": 100,
            "kalemler": [
                {"urun": "Kuru Fasulye", "miktar": 12, "birim_fiyat": 60.0, "kalori": 40000},
                {"urun": "Kuşbaşı Et", "miktar": 8, "birim_fiyat": 450.0, "kalori": 20000},
                {"urun": "Salça", "miktar": 2, "birim_fiyat": 80.0, "kalori": 2000},
                {"urun": "Sıvı Yağ", "miktar": 2, "birim_fiyat": 70.0, "kalori": 18000},
            ],
            "revizyon_no": 4,
        },
    ]

    sonuc = analiz_recete_uc_degerleri(receteler)

    cesit_max, cesit_min = sonuc["malzeme_cesidi"]
    assert cesit_max["ad"] == "Etli Kuru Fasulye"
    assert cesit_max["deger"] == 4
    assert cesit_min["ad"] == "Mercimek Çorbası"
    assert cesit_min["deger"] == 2

    maliyet_max, maliyet_min = sonuc["porsiyon_maliyeti"]
    assert maliyet_max["ad"] == "Etli Kuru Fasulye"
    assert maliyet_min["ad"] == "Mercimek Çorbası"

    rev_max, rev_min = sonuc["revizyon"]
    assert rev_max["ad"] == "Etli Kuru Fasulye"
    assert rev_min["ad"] == "Mercimek Çorbası"


def test_uretim_en_cok_en_az_uretilen_ve_tarih_filtresi():
    arsiv = [
        {"yemek_adi": "Pilav", "kisi_sayisi": 500, "toplam_maliyet": 5000, "tarih": "2026-11-10"},
        {"yemek_adi": "Pilav", "kisi_sayisi": 400, "toplam_maliyet": 4000, "tarih": "2026-11-15"},
        {"yemek_adi": "İrmik Helvası", "kisi_sayisi": 150, "toplam_maliyet": 2250, "tarih": "2026-11-15"},
        {"yemek_adi": "Eski Kayıt", "kisi_sayisi": 9999, "toplam_maliyet": 99999, "tarih": "2026-01-01"},
    ]

    sonuc = analiz_uretim_uc_degerleri(
        arsiv,
        baslangic=datetime.date(2026, 11, 1),
        bitis=datetime.date(2026, 11, 30),
    )

    hacim_max, hacim_min = sonuc["uretim_hacmi"]
    assert hacim_max["ad"] == "Pilav"
    assert hacim_max["deger"] == 900.0
    assert hacim_min["ad"] == "İrmik Helvası"
    assert hacim_min["deger"] == 150.0


def test_depo_en_maliyetli_ve_en_maliyetsiz_urun():
    girisler = [
        {"urun": "Dana Kuşbaşı", "birim": "kg", "kalan": 50, "birim_fiyat": 480.0, "skt": "2026-12-05"},
        {"urun": "Tuz", "birim": "kg", "kalan": 200, "birim_fiyat": 12.5, "skt": "2028-01-01"},
        {"urun": "Pirinç", "birim": "kg", "kalan": 300, "birim_fiyat": 55.0, "skt": "2027-06-01"},
    ]
    loglar = [
        {"urun": "Pirinç", "tur": "Günlük Kullanım (Pilav)", "miktar": 120, "tarih": "2026-11-20"},
        {"urun": "Tuz", "tur": "Fire/Zayiat", "miktar": 5, "tarih": "2026-11-21"},
    ]

    sonuc = analiz_depo_stok_uc_degerleri(
        girisler,
        loglar,
        bugun=datetime.date(2026, 11, 29),
    )

    fiyat_max, fiyat_min = sonuc["birim_fiyat"]
    assert fiyat_max["ad"] == "Dana Kuşbaşı"
    assert fiyat_min["ad"] == "Tuz"

    tuketim_max, tuketim_min = sonuc["tuketim_hizi"]
    assert tuketim_max["ad"] == "Pirinç"
    assert tuketim_min["deger"] == 0.0

    skt_yakin, skt_uzun = sonuc["skt_durumu"]
    assert "Dana Kuşbaşı" in skt_yakin["ad"]
    assert "Tuz" in skt_uzun["ad"]


def test_tarih_filtresi_sinir_degerleri():
    kayitlar = [
        {"tarih": "2026-11-01"},
        {"tarih": "2026-11-15"},
        {"tarih": "2026-11-30"},
    ]
    sonuc = kayitlari_tarihe_gore_filtrele(
        kayitlar,
        datetime.date(2026, 11, 1),
        datetime.date(2026, 11, 30),
    )
    assert len(sonuc) == 3
