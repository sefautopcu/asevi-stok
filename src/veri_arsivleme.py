# src/veri_arsivleme.py
"""
Çok yıllık kullanımda JSONB hareket listelerinin büyümesini kontrol altında tutan
ve eski dönem kayıtlarını güvenli biçimde dönem arşivine ayıran modül.
Aktif stok bakiyelerine ve açık FIFO partilerine dokunmaz.
"""
import datetime
import json
from typing import Any, Dict, List, Tuple
import streamlit as st

from src.veri_erisim import (
    otomatik_yedek_al,
    supabase_veri_kaydet,
    supabase_veri_oku,
)

ARSIVLENEBILIR_TABLOLAR: Dict[str, str] = {
    "girisler": "Stok Giriş Hareketleri",
    "kullanim_loglari": "Stok Sarfiyat / Çıkış Kayıtları",
    "dagitim_loglari": "Hane & Porsiyon Dağıtım Kayıtları",
    "uretim_kayitlari": "Günlük Yemek Üretim Kayıtları",
    "denetim_izi": "Sistem Denetim İzi (Audit Log)",
}

VARSAYILAN_KAYIT_ESIGI = 5000


def _kayit_tarihi_ayikla(kayit: Any) -> str:
    """Kayıt sözlüğündeki tarih alanını YYYY-MM-DD biçiminde döndürür."""
    if not isinstance(kayit, dict):
        return ""
    for alan in ("tarih", "islem_tarihi", "uretim_tarihi", "dagitim_tarihi", "zaman", "created_at"):
        deger = str(kayit.get(alan) or "").strip()
        if len(deger) >= 10 and deger[4] == "-" and deger[7] == "-":
            return deger[:10]
        if len(deger) >= 10 and deger[2] == "." and deger[5] == ".":
            gun, ay, yil = deger[:10].split(".")
            return f"{yil}-{ay}-{gun}"
    return ""


def arsiv_durumu_analiz_et(
    veri_haritasi: Dict[str, List[Any]],
    esik_kayit: int = VARSAYILAN_KAYIT_ESIGI,
) -> List[Dict[str, Any]]:
    """Tabloların kayıt adedini, tahmini JSON boyutunu (KB) ve arşiv ihtiyacını hesaplar."""
    rapor: List[Dict[str, Any]] = []
    for tablo_id, etiket in ARSIVLENEBILIR_TABLOLAR.items():
        liste = veri_haritasi.get(tablo_id) or []
        if not isinstance(liste, list):
            liste = []
        adet = len(liste)
        try:
            boyut_kb = round(len(json.dumps(liste, ensure_ascii=False).encode("utf-8")) / 1024, 1)
        except Exception:
            boyut_kb = 0.0
        rapor.append(
            {
                "tablo_id": tablo_id,
                "etiket": etiket,
                "kayit_sayisi": adet,
                "boyut_kb": boyut_kb,
                "arsiv_onerilir": adet >= esik_kayit,
            }
        )
    return rapor


def donem_arsivi_olustur(
    tablo_id: str,
    kesim_tarihi: str,
) -> Tuple[bool, str, int]:
    """
    Belirtilen kesim tarihinden (YYYY-MM-DD) eski kayıtları 'arsiv_<tablo_id>_<yil>'
    anahtarına taşır ve aktif listeyi hafifletir.
    """
    if tablo_id not in ARSIVLENEBILIR_TABLOLAR:
        return False, "Seçilen tablo arşivleme kapsamında değil.", 0

    kesim = str(kesim_tarihi or "").strip()[:10]
    if len(kesim) != 10:
        return False, "Geçersiz kesim tarihi.", 0

    mevcut_liste = supabase_veri_oku(tablo_id, [])
    if not isinstance(mevcut_liste, list) or not mevcut_liste:
        return False, "Bu tabloda arşivlenecek kayıt bulunamadı.", 0

    arsive_gidecek: List[Any] = []
    aktif_kalacak: List[Any] = []

    for item in mevcut_liste:
        t_str = _kayit_tarihi_ayikla(item)
        if t_str and t_str < kesim:
            arsive_gidecek.append(item)
        else:
            aktif_kalacak.append(item)

    if not arsive_gidecek:
        return False, f"{kesim} tarihinden önceye ait kayıt bulunamadı.", 0

    try:
        otomatik_yedek_al(sebep=f"arsiv_oncesi_{tablo_id}_{kesim}")
    except Exception:
        pass

    arsiv_anahtari = f"arsiv_{tablo_id}_{kesim[:4]}"
    eski_arsiv = supabase_veri_oku(arsiv_anahtari, [])
    if not isinstance(eski_arsiv, list):
        eski_arsiv = []

    birlesik_arsiv = eski_arsiv + arsive_gidecek
    supabase_veri_kaydet(arsiv_anahtari, birlesik_arsiv)
    supabase_veri_kaydet(tablo_id, aktif_kalacak)

    return (
        True,
        f"{len(arsive_gidecek)} kayıt '{arsiv_anahtari}' arşivine taşındı; "
        f"aktif tabloda {len(aktif_kalacak)} kayıt kaldı.",
        len(arsive_gidecek),
    )


def veri_arsiv_yonetim_paneli_goster() -> None:
    """Sistem Ayarları / Yedekleme altında çalışan dönem arşivleme arayüzü."""
    st.markdown("### 🗄️ Veri Hacmi İzleme ve Dönem Arşivleme")
    st.caption(
        "Aktif stok bakiyelerine dokunmadan, geçmiş yıllara ait hareket ve denetim kayıtlarını "
        "dönem arşivine ayırarak sistem hızını korur."
    )

    veri_haritasi = {
        t_id: supabase_veri_oku(t_id, [])
        for t_id in ARSIVLENEBILIR_TABLOLAR.keys()
    }
    analiz = arsiv_durumu_analiz_et(veri_haritasi)

    st.dataframe(
        [
            {
                "Veri Grubu": r["etiket"],
                "Aktif Kayıt Adedi": r["kayit_sayisi"],
                "Tahmini Boyut (KB)": r["boyut_kb"],
                "Durum": "⚠️ Arşiv Önerilir" if r["arsiv_onerilir"] else "✅ Normal",
            }
            for r in analiz
        ],
        use_container_width=True,
        hide_index=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        secilen_tablo = st.selectbox(
            "Arşivlenecek Veri Grubu",
            options=list(ARSIVLENEBILIR_TABLOLAR.keys()),
            format_func=lambda k: ARSIVLENEBILIR_TABLOLAR[k],
            key="arsiv_tablo_sec",
        )
    with col2:
        varsayilan_kesim = datetime.date.today().replace(month=1, day=1)
        kesim_t = st.date_input(
            "Bu Tarihten Önceki Kayıtları Arşivle",
            value=varsayilan_kesim,
            key="arsiv_kesim_tarih",
        )

    if st.button("📦 Seçili Dönemi Arşive Ayır (Otomatik Yedekli)", use_container_width=True, key="arsiv_calistir_btn"):
        ok, mesaj, _ = donem_arsivi_olustur(
            tablo_id=secilen_tablo,
            kesim_tarihi=kesim_t.strftime("%Y-%m-%d"),
        )
        if ok:
            st.success(f"✅ {mesaj}")
            st.rerun()
        else:
            st.warning(mesaj)
