# src/test_temizlik_ui.py
import streamlit as st

EK_TEST_VERISI_SAYFA_KOLEKSIYONLARI = {
    "Sıcak Yemek Dağıtım Araç ve Sefer Takibi": [
        ("arac_seferleri", "arac_seferleri", "arac_seferlerini_kaydet", "tum")
    ],
    "İade Edilen Ürünler": [("iade", "kullanim_loglari", "loglari_kaydet", "iade")],
    "Hazır Yemek Reçeteleri": [
        ("yemek_receteleri", "yemek_receteleri", "yemek_receteleri_listesini_kaydet", "tum")
    ],
    "Haftalık Menü Planlama": [
        ("haftalik_menu", "haftalik_menu", "haftalik_menu_kaydet", "tum")
    ],
    "Rota & Teslimat Takibi": [
        ("rota_teslimat", "rota_teslimat", "rota_teslimat_kaydet", "tum")
    ],
    "Denetim İzi (Audit Log)": [
        ("denetim_izi", "denetim_izi", "denetim_izi_kaydet", "tum")
    ],
    "Kritik Uyarı Merkezi & Sabah Brifingi": [
        (
            "sabah_brifingi_uyarilari",
            "sabah_brifingi_uyarilari",
            "sabah_brifingi_kaydet",
            "tum",
        )
    ],
    "Gıda Güvenliği & Şahit Numune": [
        (
            "sahit_numuneler",
            "sahit_numune_kayitlari",
            "_sahit_numune_kaydet_wrapper",
            "tum",
        )
    ],
    "Barkod & Etiket Merkezi": [
        (
            "etiket_gecmisi",
            "etiket_uretim_gecmisi",
            "_etiket_gecmisi_kaydet_wrapper",
            "tum",
        )
    ],
    "Gün Sonu Yönetici Özeti": [
        (
            "aksam_ozetleri",
            "aksam_kapanis_ozetleri",
            "_aksam_ozet_kaydet_wrapper",
            "tum",
        )
    ],
}

_HARIC_SESSION_LISTELERI = {
    "kalori_sepeti",
    "resmi_tatiller",
    "dashboard_widgets",
}


def test_verisi_kayit_uygun_mu(kayit, kapsam, girisler):
    if kapsam == "fire":
        return str(kayit.get("tur", "")).strip().casefold() == "fire/zayiat"
    if kapsam == "iade":
        tur = str(kayit.get("tur", "")).strip().lower()
        return tur in {
            "iade", "i̇ade", "iade edilen",
            "ürün iadesi", "urun iadesi",
            "tedarikçi iadesi", "tedarikci iadesi",
        }
    if kapsam == "yemek_kullanim":
        return str(kayit.get("tur", "")).strip().casefold().startswith(
            "günlük kullanım"
        )
    if kapsam == "kullanilmayan_depo":
        return not any(g.get("depo") == kayit for g in girisler)
    if kapsam == "kullanilmayan_kategori":
        return not any(
            str(g.get("kategori", "")).strip().upper()
            == str(kayit).strip().upper()
            for g in girisler
        )
    return True


def test_verisi_kayit_etiketi_olustur(koleksiyon, kayit, indeks):
    if not isinstance(kayit, dict):
        return f"{indeks + 1}. {kayit}"

    alanlar = {
        "stok": ("id", "urun", "fatura_no", "tarih", "kalan"),
        "faturalar": ("id", "urun", "fatura_no", "tarih", "kalan"),
        "silinen_urunler": ("kayit_id", "urun", "tarih", "neden"),
        "fire": ("urun", "tarih", "miktar", "aciklama"),
        "iade": ("urun", "tarih", "miktar", "aciklama"),
        "yemek_arsivi": ("yemek_adi", "tarih", "kisi_sayisi", "islem_yapan"),
        "yemek_kullanim": ("urun", "tur", "tarih", "miktar"),
        "demirbaslar": ("id", "ad", "kategori", "durum"),
        "ihtiyac_sahipleri": ("id", "ad_soyad", "hane", "eklenme_tarihi"),
        "dagitimlar": ("id", "tarih", "kisi", "menu", "porsiyon"),
        "personeller": ("id", "ad_soyad", "gorev", "baslama_tarihi"),
        "personel_izinleri": ("id", "personel_ad", "izin_turu", "baslangic", "bitis"),
    }.get(koleksiyon, ())
    detay = " | ".join(
        f"{alan}: {kayit[alan]}"
        for alan in alanlar
        if kayit.get(alan) not in (None, "")
    )
    return f"{indeks + 1}. {detay or 'Detay yok'}"


def test_verisi_sayfa_koleksiyonlari():
    return {
        "Güncel Stok Durumu": [("stok", "girisler", "verileri_kaydet", "tum")],
        "Yeni Mal Alımı / Fatura Ekle": [("faturalar", "girisler", "verileri_kaydet", "tum")],
        "Ürün Sil / Düzenle": [
            ("stok", "girisler", "verileri_kaydet", "tum"),
            ("silinen_urunler", "silinen_urun_loglari", "silinen_urun_loglarini_kaydet", "tum"),
        ],
        "Fire / Zayiat Girişi": [("fire", "kullanim_loglari", "loglari_kaydet", "fire")],
        "Depo Yönetimi": [
            ("depolar", "depolar", "depoları_kaydet", "kullanilmayan_depo"),
            ("kategoriler", "kategoriler", "supabase_veri_kaydet", "kullanilmayan_kategori"),
        ],
        "Demirbaş Yönetimi": [("demirbaslar", "demirbaslar", "demirbasları_kaydet", "tum")],
        "Tedarikçi ve Firma Rehberi": [("tedarikciler", "tedarikciler", "tedarikcileri_kaydet", "tum")],
        "Günlük Yemek Üretimi & Maliyet Raporu": [
            ("yemek_arsivi", "yemek_uretim_arsivi", "yemek_uretim_arsivini_kaydet", "tum"),
            ("yemek_kullanim", "kullanim_loglari", "loglari_kaydet", "yemek_kullanim"),
        ],
        "İhtiyaç Sahibi & Yemek Dağıtım Takibi": [
            ("ihtiyac_sahipleri", "ihtiyac_sahipleri", "ihtiyac_sahiplerini_kaydet", "tum"),
            ("dagitimlar", "dagitim_loglari", "dagitim_loglarini_kaydet", "tum"),
        ],
        "Personel & Çalışma Süresi Takibi": [
            ("personeller", "personeller", "personelleri_kaydet", "tum"),
            ("personel_izinleri", "personel_izinleri", "personel_izinlerini_kaydet", "tum"),
        ],
    }


def _uretim_kayitlari_ayni_islem_mi(arsiv_kayit, log_kayit):
    if not isinstance(arsiv_kayit, dict) or not isinstance(log_kayit, dict):
        return False
    a_uid = arsiv_kayit.get("uretim_id")
    l_uid = log_kayit.get("uretim_id")
    if a_uid and l_uid:
        return str(a_uid) == str(l_uid)
    yemek_adi = str(arsiv_kayit.get("yemek_adi", "")).strip()
    tarih = str(arsiv_kayit.get("tarih", "")).strip()
    beklenen_tur = f"Günlük Kullanım ({yemek_adi})"
    return (
        bool(yemek_adi)
        and str(log_kayit.get("tur", "")).strip() == beklenen_tur
        and str(log_kayit.get("tarih", "")).startswith(tarih)
    )


def dinamik_test_verisi_koleksiyonlarini_al(kaydediciler=None):
    birlesik = dict(test_verisi_sayfa_koleksiyonlari())
    birlesik.update(EK_TEST_VERISI_SAYFA_KOLEKSIYONLARI)

    arayuz_ayarlari = st.session_state.get("arayuz_sayfa_ayarlari", {})
    for ozel in arayuz_ayarlari.get("ozel_sayfalar", []):
        baslik = str(ozel.get("baslik") or "").strip()
        sayfa_id = str(ozel.get("id") or "").strip()
        if baslik and sayfa_id and baslik not in birlesik:
            birlesik[baslik] = [
                ("bloklar", f"ozel_bloklar_{sayfa_id}", "supabase_veri_kaydet", "tum")
            ]

    tanimli_state_anahtarlari = {
        state_key
        for koleksiyonlar in birlesik.values()
        for _, state_key, _, _ in koleksiyonlar
    }
    sozluk = kaydediciler or {}
    for anahtar, deger in st.session_state.items():
        if (
            anahtar.startswith("_")
            or anahtar in _HARIC_SESSION_LISTELERI
            or anahtar in tanimli_state_anahtarlari
            or not isinstance(deger, list)
        ):
            continue
        kaydet_fn_adi = f"{anahtar}_kaydet"
        if kaydet_fn_adi in sozluk and callable(sozluk[kaydet_fn_adi]):
            okunabilir_ad = anahtar.replace("_", " ").title()
            birlesik[okunabilir_ad] = [(anahtar, anahtar, kaydet_fn_adi, "tum")]

    return birlesik
