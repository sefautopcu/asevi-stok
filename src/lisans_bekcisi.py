# src/lisans_bekcisi.py
import datetime
import html
import os
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple
import requests
import streamlit as st

from src.lisans_db import (
    _supabase_bilgileri_al,
    demo_kodu_lisans_senkronize_et,
    kurum_aktif_lisans_getir,
    paket_tanimlarini_getir,
)
from src.lisans_yonetimi import (
    PAKET_TANIMLARI,
    bitis_tarihi_hesapla,
    demo_kodu_mu,
    kurum_kodu_temizle,
    lisans_anahtari_dogrula,
    lisans_durumu_degerlendir,
    modul_erisimi_var_mi,
)

# Menü adları ile lisans modül kodları arasındaki eşleştirme
MENU_MODUL_ESLESMESI: Dict[str, str] = {
    "Kurumsal Dashboard & Özet": "sayfa_dashboard",
    "Genel Bakış": "sayfa_dashboard",
    "Güncel Stok Durumu": "sayfa_guncel_stok",
    "Yeni Mal Alımı / Fatura Ekle": "sayfa_mal_alimi",
    "QR Kod ile Hızlı Sarfiyat": "sayfa_qr_sarfiyat",
    "Ürün Sil / Düzenle": "sayfa_urun_sil_duzenle",
    "Fire / Zayiat Girişi": "sayfa_fire_zayiat",
    "Toplu Stok Düşümü & Sarfiyat": "sayfa_toplu_sarfiyat",
    "Ürün Birim Fiyatları & Ay Analizi": "sayfa_birim_fiyat",
    "Depo Yönetimi": "sayfa_depo_yonetimi",
    "Demirbaş Yönetimi": "sayfa_demirbas_yonetimi",
    "Tedarikçi ve Firma Rehberi": "sayfa_tedarikci_rehberi",
    "Günlük Yemek Üretimi & Maliyet Raporu": "sayfa_gunluk_uretim",
    "Hazır Yemek Reçeteleri": "sayfa_yemek_receteleri",
    "Haftalık Menü Planlama": "sayfa_haftalik_menu",
    "Gıda Güvenliği & Şahit Numune": "sayfa_gida_guvenligi",
    "Kalori Hesaplama Aracı": "sayfa_kalori_hesaplama",
    "İhtiyaç Sahibi & Yemek Dağıtım Takibi": "sayfa_ihtiyac_dagitim",
    "Barkod & Etiket Merkezi": "sayfa_barkod_etiket",
    "Sıcak Yemek Dağıtım Araç ve Sefer Takibi": "sayfa_arac_sefer",
    "Rota & Teslimat Takibi": "sayfa_rota_teslimat",
    "Personel & Çalışma Süresi Takibi": "sayfa_personel_takip",
    "QR Kodlu PDKS Takibi": "sayfa_pdks_qr",
    "QR ile Giriş/Çıkış Yap": "sayfa_pdks_qr",
    "Gün Sonu Yönetici Özeti": "sayfa_gun_sonu_ozeti",
    "Operasyonel Analiz ve Uç Değer Raporları": "sayfa_operasyonel_analiz",
    "Kullanım Takibi": "sayfa_kullanim_takibi",
    "Denetim İzi (Audit Log)": "sayfa_denetim_izi",
    "Kritik Uyarı Merkezi & Sabah Brifingi": "sayfa_sabah_brifingi",
    "Kapsamlı Envanter ve Hareket Raporu": "sayfa_kapsamli_envanter",
    "Kullanıcı Ayarları": "sayfa_kullanici_ayarlari",
}


def _lisans_cache_temizle(kurum_id: Optional[str] = None) -> None:
    """Kurum lisans önbelleğini temizler."""
    if kurum_id:
        st.session_state.pop(f"_kurum_lisans_durumu_{kurum_kodu_temizle(kurum_id)}", None)
    else:
        for key in [k for k in list(st.session_state.keys()) if str(k).startswith("_kurum_lisans_durumu_")]:
            st.session_state.pop(key, None)


def _onceki_aktif_lisanslari_pasife_cek(url: str, basliklar: Dict[str, str], temiz_kurum: str) -> None:
    """Aynı kurum için önceki Aktif lisans kayıtlarını Pasif duruma çeker."""
    kodlu_kurum = urllib.parse.quote(temiz_kurum, safe="")
    try:
        requests.patch(
            f"{url}/rest/v1/lisanslar?kurum_id=eq.{kodlu_kurum}&durum=eq.Aktif",
            headers=basliklar,
            json={
                "durum": "Pasif",
                "guncelleme_tarihi": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            },
            timeout=10,
        )
    except Exception:
        pass


def aktif_kurum_id_al() -> str:
    """Giriş yapan kullanıcının oturum bilgisinden kurum kodunu alır."""
    # 0. Öncelik: Doğrudan seçilmiş/aktif oturum kurum_id
    try:
        aktif_k = str(st.session_state.get("aktif_kurum_id") or "").strip()
        if aktif_k:
            return kurum_kodu_temizle(aktif_k)
    except Exception:
        pass

    # 1. Öncelik: Streamlit session_state üzerinden giriş yapan kullanıcının kurum_id'si
    try:
        kullanici_meta = st.session_state.get("kullanici_meta", {})
        if isinstance(kullanici_meta, dict):
            oturum_kurum = str(kullanici_meta.get("kurum_id", "")).strip()
            if oturum_kurum:
                return kurum_kodu_temizle(oturum_kurum)
    except Exception:
        pass

    # 2. Öncelik: Streamlit secrets
    try:
        if "KURUM_ID" in st.secrets and str(st.secrets["KURUM_ID"]).strip():
            return kurum_kodu_temizle(str(st.secrets["KURUM_ID"]))
    except Exception:
        pass

    # 3. Öncelik: Çevre değişkenleri (env)
    env_kurum = os.getenv("KURUM_ID", "").strip()
    if env_kurum:
        return kurum_kodu_temizle(env_kurum)

    # 4. Yapılandırma yoksa asla süper admin kurumuna düşme
    return "genel-kurum"


def aktif_kurum_lisans_durumu_getir(zorla_yenile: bool = False) -> Dict[str, Any]:
    """Oturum boyunca aktif kurumun lisans durumunu önbellekli olarak döndürür."""
    kurum_id = aktif_kurum_id_al()
    cache_key = f"_kurum_lisans_durumu_{kurum_id}"
    if not zorla_yenile and cache_key in st.session_state:
        return st.session_state[cache_key]

    paket_tanimlari = paket_tanimlarini_getir()
    kayit = kurum_aktif_lisans_getir(kurum_id)
    durum = lisans_durumu_degerlendir(kayit, paket_tanimlari=paket_tanimlari)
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
    """
    Müşterinin girdiği Ed25519 imzalı SEFA2-... offline anahtarını, standart lisans anahtarını
    veya DEMO-XXXXXX kodunu doğrular ve yerel/bulut veritabanına kaydeder.
    """
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    ham_anahtar = str(yeni_anahtar or "").strip()
    temiz_anahtar = ham_anahtar.upper()

    # 1. Müşteri yeni SEFA2-... Ed25519 offline lisans kodu girdiyse doğrudan yerel dosyaya ve DB'ye işle
    if ham_anahtar.startswith("SEFA2-"):
        from pathlib import Path
        from src.offline_lisans import (
            KAYITLI_ANAHTAR_DEPO_ANAHTARI,
            offline_lisans_anahtari_dogrula,
        )
        from src.supabase_db import _yerel_veya_supa_upsert

        dogrulama = offline_lisans_anahtari_dogrula(ham_anahtar, beklenen_kurum_id=temiz_kurum)
        if not dogrulama.get("gecerli"):
            return False, str(dogrulama.get("mesaj") or "Offline lisans anahtarı doğrulanamadı.")
        try:
            lic_yol = Path("data") / "offline_lisans.lic"
            lic_yol.parent.mkdir(parents=True, exist_ok=True)
            lic_yol.write_text(ham_anahtar, encoding="utf-8")
            _yerel_veya_supa_upsert(
                f"{KAYITLI_ANAHTAR_DEPO_ANAHTARI}_{temiz_kurum}",
                {
                    "kurum_id": temiz_kurum,
                    "lisans_anahtari": ham_anahtar,
                    "bitis_tarihi": dogrulama["bitis_tarihi"],
                    "kaynak": "kilit_ekrani_aktivasyon",
                    "guncelleme": datetime.datetime.now().isoformat(timespec="seconds"),
                },
            )
        except Exception as exc:
            return False, f"Lisans dosyası kaydedilemedi: {exc}"
        _lisans_cache_temizle(temiz_kurum)
        return True, f"Yeni lisans aktive edildi! Bitiş tarihi: {dogrulama['bitis_tarihi']}"

    from src.lisans_yonetimi import _yerel_secrets_lisans_dogrula
    _y_ok, _y_msg = _yerel_secrets_lisans_dogrula(kurum_id)
    if _y_ok is not None:
        return _y_ok, _y_msg  

    if demo_kodu_mu(temiz_anahtar):
        senkron_kurum = demo_kodu_lisans_senkronize_et(temiz_anahtar)
        if not senkron_kurum:
            return False, "Demo kodu bulunamadı, pasif veya süresi dolmuş."
        st.session_state["aktif_kurum_id"] = senkron_kurum
        meta = dict(st.session_state.get("kullanici_meta") or {})
        meta["kurum_id"] = senkron_kurum
        st.session_state["kullanici_meta"] = meta
        _lisans_cache_temizle(temiz_kurum)
        _lisans_cache_temizle(senkron_kurum)
        return True, f"Demo kodu doğrulandı ve '{senkron_kurum}' kurumu aktif edildi!"

    gecerli, mesaj = lisans_anahtari_dogrula(temiz_anahtar, temiz_kurum)
    if not gecerli:
        return False, mesaj

    parcalar = temiz_anahtar.split("-")
    paket_harita = {"BAS": "Baslangic", "PRO": "Profesyonel", "KUR": "Kurumsal"}
    paket_tipi = paket_harita.get(parcalar[1], "Profesyonel")
    periyot = "Aylik" if parcalar[2] == "AYL" else "Yillik"
    guncel_paketler = paket_tanimlarini_getir()
    paket_bilgi = guncel_paketler.get(paket_tipi, PAKET_TANIMLARI[paket_tipi])

    bugun = datetime.date.today()
    bitis = bitis_tarihi_hesapla(bugun, periyot=periyot)

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Veritabanı bağlantısı kurulamadı."

    _onceki_aktif_lisanslari_pasife_cek(url, basliklar, temiz_kurum)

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
            _lisans_cache_temizle(temiz_kurum)
            return True, f"Lisans aktive edildi! Yeni bitiş tarihi: {bitis.strftime('%Y-%m-%d')}"
        return False, f"Lisans kaydedilemedi (HTTP {resp.status_code})."
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"


def lisans_kilidi_ekrani_goster(lisans_durumu: Dict[str, Any]) -> None:
    """Lisans süresi dolduğunda veya askıya alındığında tam ekran yenileme arayüzü gösterir."""
    kurum_id = lisans_durumu.get("kurum_id", "bilinmiyor")
    mesaj = lisans_durumu.get("mesaj", "Aktif lisans bulunamadı.")
    kurum_id_html = html.escape(str(kurum_id).upper())
    mesaj_html = html.escape(str(mesaj))

    st.markdown(
        f"""
        <div style="max-width:640px;margin:48px auto;padding:32px;border-radius:18px;
                    background:linear-gradient(145deg,rgba(15,23,42,0.96),rgba(30,41,59,0.92));
                    border:1px solid rgba(239,68,68,0.45);box-shadow:0 20px 50px rgba(0,0,0,0.55);">
            <div style="font-size:0.76rem;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;color:#f87171;">
                LİSANS DOĞRULAMA GEREKLİ · {kurum_id_html}
            </div>
            <h2 style="margin:8px 0 10px 0;color:#f8fafc;">🔒 Abonelik Süreniz Sona Erdi</h2>
            <p style="color:#cbd5e1;font-size:0.92rem;line-height:1.5;">
                {mesaj_html}<br/>
                Verileriniz güvende ve korunmaktadır. Sisteme erişmeye devam etmek için
                lisans anahtarınızı veya onaylanmış demo kodunuzu aşağıya girerek aboneliğinizi anında yenileyebilirsiniz.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, orta_kol, _ = st.columns([1, 2, 1])
    with orta_kol:
        with st.form("musteri_lisans_aktivasyon_formu"):
            girilen_key = st.text_input(
                "Yeni Lisans Anahtarı veya Demo Kodu",
                placeholder="SEFA-PRO-YIL-XXXXXX-XXXXXXXX veya DEMO-XXXXXX",
            )
            aktif_et_btn = st.form_submit_button("🔓 Lisansı Aktifleştir", use_container_width=True)
        if aktif_et_btn:
            ok, sonuc = lisans_anahtari_ile_aktive_et(kurum_id, girilen_key)
            if ok:
                st.success(f"✅ {sonuc}")
                st.rerun()
            else:
                st.error(f"❌ {sonuc}")
