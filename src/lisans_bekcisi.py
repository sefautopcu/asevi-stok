# src/lisans_bekcisi.py
import datetime
from typing import Any, Dict, List, Optional, Tuple
import requests
import streamlit as st

from src.lisans_db import _supabase_bilgileri_al, kurum_aktif_lisans_getir
from src.lisans_yonetimi import (
    PAKET_TANIMLARI,
    bitis_tarihi_hesapla,
    kurum_kodu_temizle,
    lisans_anahtari_dogrula,
    lisans_durumu_degerlendir,
    modul_erisimi_var_mi,
)

# Menü adları ile lisans modül kodları arasındaki eşleştirme
MENU_MODUL_ESLESMESI: Dict[str, str] = {
    "Güncel Stok Durumu": "stok",
    "Yeni Mal Alımı / Fatura Ekle": "fatura",
    "QR Kod ile Hızlı Sarfiyat": "stok",
    "Ürün Sil / Düzenle": "stok",
    "Fire / Zayiat Girişi": "stok",
    "Toplu Stok Düşümü & Sarfiyat": "stok",
    "Günlük Yemek Üretimi & Maliyet Raporu": "uretim",
    "Hazır Yemek Reçeteleri": "recete",
    "Haftalık Menü Planlama": "recete",
    "Kalori Hesaplama Aracı": "recete",
    "Sıcak Yemek Dağıtım Araç ve Sefer Takibi": "arac_rota",
    "Rota & Teslimat Takibi": "arac_rota",
    "Denetim İzi (Audit Log)": "denetim_izi",
}


def aktif_kurum_id_al() -> str:
    """Giriş yapan kullanıcının oturum bilgisinden kurum kodunu alır."""
    # 1. Öncelik: Streamlit session_state üzerinden giriş yapan kullanıcının kurum_id'si
    try:
        kullanici_meta = st.session_state.get("kullanici_meta", {})
        oturum_kurum = kullanici_meta.get("kurum_id", "")
        if oturum_kurum:
            return kurum_kodu_temizle(str(oturum_kurum))
    except Exception:
        pass

    # 2. Öncelik: Streamlit secrets
    try:
        if "KURUM_ID" in st.secrets and str(st.secrets["KURUM_ID"]).strip():
            return kurum_kodu_temizle(str(st.secrets["KURUM_ID"]))
    except Exception:
        pass
        
    # 3. Öncelik: Çevre değişkenleri (env)
    import os
    env_kurum = os.getenv("KURUM_ID", "").strip()
    if env_kurum:
        return kurum_kodu_temizle(env_kurum)
        
    # 4. Varsayılan (Geriye dönük uyumluluk için)
    return "aziziye-asevi"


def aktif_kurum_lisans_durumu_getir(zorla_yenile: bool = False) -> Dict[str, Any]:
    """Oturum boyunca aktif kurumun lisans durumunu önbellekli olarak döndürür."""
    kurum_id = aktif_kurum_id_al()
    cache_key = f"_kurum_lisans_durumu_{kurum_id}"
    if not zorla_yenile and cache_key in st.session_state:
        return st.session_state[cache_key]

    kayit = kurum_aktif_lisans_getir(kurum_id)
    durum = lisans_durumu_degerlendir(kayit)
    durum["kurum_id"] = kurum_id
    durum["kayit"] = kayit
    st.session_state[cache_key] = durum
    return durum


def menu_lisans_izni_var_mi(menu_adi: str, lisans_durumu: Dict[str, Any]) -> bool:
    """Menü öğesinin aktif lisans paketinde açık olup olmadığını kontrol eder."""
    if not lisans_durumu or not lisans_durumu.get("aktif"):
        return False
    gerekli_modul = MENU_MODUL_ESLESMESI.get(str(menu_adi).strip())
    if not gerekli_modul:
        return True
    return modul_erisimi_var_mi(lisans_durumu, gerekli_modul)


def lisans_anahtari_ile_aktive_et(kurum_id: str, yeni_anahtar: str) -> Tuple[bool, str]:
    """Müşterinin girdiği imzalı lisans anahtarını doğrular ve Supabase'e kaydeder."""
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    temiz_anahtar = str(yeni_anahtar or "").strip().upper()
    gecerli, mesaj = lisans_anahtari_dogrula(temiz_anahtar, temiz_kurum)
    if not gecerli:
        return False, mesaj

    parcalar = temiz_anahtar.split("-")
    paket_harita = {"BAS": "Baslangic", "PRO": "Profesyonel", "KUR": "Kurumsal"}
    paket_tipi = paket_harita.get(parcalar[1], "Profesyonel")
    periyot = "Aylik" if parcalar[2] == "AYL" else "Yillik"
    paket_bilgi = PAKET_TANIMLARI[paket_tipi]

    bugun = datetime.date.today()
    bitis = bitis_tarihi_hesapla(bugun, periyot=periyot)

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Veritabanı bağlantısı kurulamadı."

    kayit = {
        "kurum_id": temiz_kurum,
        "lisans_anahtari": temiz_anahtar,
        "paket_tipi": paket_tipi,
        "periyot": periyot,
        "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
        "bitis_tarihi": bitis.strftime("%Y-%m-%d"),
        "maks_kullanici": int(paket_bilgi["maks_kullanici"]),
        "maks_arac": int(paket_bilgi["maks_arac"]),
        "durum": "Aktif",
        "notlar": "Müşteri panelinden kendi kendine aktive edildi",
    }
    istek_basliklari = dict(basliklar)
    istek_basliklari["Prefer"] = "return=representation"

    try:
        resp = requests.post(
            f"{url}/rest/v1/lisanslar",
            headers=istek_basliklari,
            json=kayit,
            timeout=10,
        )
        if resp.status_code in (200, 201):
            st.session_state.pop(f"_kurum_lisans_durumu_{temiz_kurum}", None)
            return True, f"Lisans aktive edildi! Yeni bitiş tarihi: {bitis.strftime('%Y-%m-%d')}"
        return False, f"Lisans kaydedilemedi (HTTP {resp.status_code})."
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"


def lisans_kilidi_ekrani_goster(lisans_durumu: Dict[str, Any]) -> None:
    """Lisans süresi dolduğunda veya askıya alındığında tam ekran yenileme arayüzü gösterir."""
    kurum_id = lisans_durumu.get("kurum_id", "bilinmiyor")
    mesaj = lisans_durumu.get("mesaj", "Aktif lisans bulunamadı.")

    st.markdown(
        f"""
        <div style="max-width:640px;margin:48px auto;padding:32px;border-radius:18px;
                    background:linear-gradient(145deg,rgba(15,23,42,0.96),rgba(30,41,59,0.92));
                    border:1px solid rgba(239,68,68,0.45);box-shadow:0 20px 50px rgba(0,0,0,0.55);">
            <div style="font-size:0.76rem;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;color:#f87171;">
                LİSANS DOĞRULAMA GEREKLİ · {kurum_id.upper()}
            </div>
            <h2 style="margin:8px 0 10px 0;color:#f8fafc;">🔒 Abonelik Süreniz Sona Erdi</h2>
            <p style="color:#cbd5e1;font-size:0.92rem;line-height:1.5;">
                {mesaj}<br/>
                Verileriniz güvende ve korunmaktadır. Sisteme erişmeye devam etmek için
                yeni lisans anahtarınızı aşağıya girerek aboneliğinizi anında yenileyebilirsiniz.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, orta_kol, _ = st.columns([1, 2, 1])
    with orta_kol:
        with st.form("musteri_lisans_aktivasyon_formu"):
            girilen_key = st.text_input(
                "Yeni Lisans Anahtarı",
                placeholder="SEFA-PRO-YIL-XXXXXX-XXXXXXXX",
            )
            aktif_et_btn = st.form_submit_button("🔓 Lisansı Aktifleştir", use_container_width=True)
        if aktif_et_btn:
            ok, sonuc = lisans_anahtari_ile_aktive_et(kurum_id, girilen_key)
            if ok:
                st.success(f"✅ {sonuc}")
                st.rerun()
            else:
                st.error(f"❌ {sonuc}")
