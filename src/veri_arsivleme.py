# src/veri_arsivleme.py
"""
Çok yıllık kullanımda JSONB hareket listelerinin büyümesini kontrol altında tutan
ve eski dönem kayıtlarını güvenli biçimde dönem arşivine ayıran modül.
Aktif stok bakiyelerine ve açık FIFO partilerine dokunmaz.
"""
import datetime
import json
from pathlib import Path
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
YEREL_ARSIV_KLASORU = Path("yerel_arsivler")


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


def _yerel_arsive_kaydet(arsiv_anahtari: str, veri: List[Any]) -> str:
    """Arşiv verisini yerel diske JSON olarak kaydeder ve dosya yolunu döndürür."""
    YEREL_ARSIV_KLASORU.mkdir(parents=True, exist_ok=True)
    dosya_yolu = YEREL_ARSIV_KLASORU / f"{arsiv_anahtari}.json"
    dosya_yolu.write_text(
        json.dumps(veri, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return str(dosya_yolu)


def _yerel_arsiv_oku(arsiv_anahtari: str) -> List[Any]:
    """Yerel diskteki arşiv JSON dosyasını okur."""
    dosya_yolu = YEREL_ARSIV_KLASORU / f"{arsiv_anahtari}.json"
    if not dosya_yolu.exists():
        return []
    try:
        veri = json.loads(dosya_yolu.read_text(encoding="utf-8"))
        return veri if isinstance(veri, list) else []
    except Exception:
        return []


def arsiv_anahtarlarini_listele() -> List[str]:
    """Hem veri katmanındaki hem yerel klasördeki arşiv anahtarlarını döndürür."""
    anahtarlar = set()

    if YEREL_ARSIV_KLASORU.exists():
        for p in YEREL_ARSIV_KLASORU.glob("arsiv_*.json"):
            anahtarlar.add(p.stem)

    for tablo_id in ARSIVLENEBILIR_TABLOLAR.keys():
        for yil in range(2020, datetime.date.today().year + 2):
            aday = f"arsiv_{tablo_id}_{yil}"
            if aday in anahtarlar:
                continue
            kayit = supabase_veri_oku(aday, None)
            if isinstance(kayit, list) and len(kayit) > 0:
                anahtarlar.add(aday)

    return sorted(anahtarlar, reverse=True)


def arsiv_kayitlarini_getir(arsiv_anahtari: str) -> List[Any]:
    """Önce veri katmanından, boşsa yerel arşiv dosyasından kayıtları okur."""
    veri = supabase_veri_oku(arsiv_anahtari, [])
    if isinstance(veri, list) and len(veri) > 0:
        return veri
    yerel = _yerel_arsiv_oku(arsiv_anahtari)
    if yerel:
        return yerel
    return veri if isinstance(veri, list) else []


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
    anahtarına taşır, yerel yedek alır ve aktif listeyi hafifletir.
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
    eski_arsiv = arsiv_kayitlarini_getir(arsiv_anahtari)
    if not isinstance(eski_arsiv, list):
        eski_arsiv = []

    birlesik_arsiv = eski_arsiv + arsive_gidecek
    supabase_veri_kaydet(arsiv_anahtari, birlesik_arsiv)
    yerel_yol = _yerel_arsive_kaydet(arsiv_anahtari, birlesik_arsiv)
    supabase_veri_kaydet(tablo_id, aktif_kalacak)

    return (
        True,
        f"{len(arsive_gidecek)} kayıt '{arsiv_anahtari}' arşivine taşındı ve yerele kaydedildi ({yerel_yol}). "
        f"Aktif tabloda {len(aktif_kalacak)} kayıt kaldı.",
        len(arsive_gidecek),
    )


def arsivi_geri_yukle(arsiv_anahtari: str) -> Tuple[bool, str, int]:
    """Seçilen arşivdeki kayıtları ilgili aktif tabloya geri yükler."""
    parcalar = (arsiv_anahtari or "").split("_")
    # Beklenen format: arsiv_<tablo_id>_<yil> (tablo_id içinde alt çizgi olabilir)
    if len(parcalar) < 3 or parcalar[0] != "arsiv":
        return False, "Geçersiz arşiv anahtarı.", 0

    hedef_tablo = "_".join(parcalar[1:-1])
    if hedef_tablo not in ARSIVLENEBILIR_TABLOLAR:
        return False, f"Hedef tablo tanınamadı: {hedef_tablo}", 0

    arsiv_kayitlari = arsiv_kayitlarini_getir(arsiv_anahtari)
    if not arsiv_kayitlari:
        return False, "Geri yüklenecek arşiv kaydı bulunamadı.", 0

    aktif_liste = supabase_veri_oku(hedef_tablo, [])
    if not isinstance(aktif_liste, list):
        aktif_liste = []

    mevcut_imzalar = {
        json.dumps(k, sort_keys=True, ensure_ascii=False)
        for k in aktif_liste
        if isinstance(k, dict)
    }

    eklenecek = []
    for kayit in arsiv_kayitlari:
        imza = json.dumps(kayit, sort_keys=True, ensure_ascii=False) if isinstance(kayit, dict) else str(kayit)
        if imza not in mevcut_imzalar:
            eklenecek.append(kayit)
            mevcut_imzalar.add(imza)

    if not eklenecek:
        return False, "Bu arşivdeki kayıtlar zaten aktif tabloda mevcut.", 0

    try:
        otomatik_yedek_al(sebep=f"arsiv_geri_yukleme_oncesi_{arsiv_anahtari}")
    except Exception:
        pass

    guncel_aktif = aktif_liste + eklenecek
    supabase_veri_kaydet(hedef_tablo, guncel_aktif)

    return (
        True,
        f"{len(eklenecek)} kayıt '{arsiv_anahtari}' arşivinden '{ARSIVLENEBILIR_TABLOLAR[hedef_tablo]}' tablosuna geri yüklendi.",
        len(eklenecek),
    )


def veri_arsiv_yonetim_paneli_goster() -> None:
    """Sistem Ayarları / Yedekleme altında çalışan, varsayılan olarak kapalı dönem arşivleme arayüzü."""
    durum_mesaji = st.session_state.pop("_arsiv_son_mesaj", None)
    otomatik_ac = bool(durum_mesaji)

    with st.expander("🗄️ Veri Hacmi İzleme ve Dönem Arşivleme (Tıklayarak Aç)", expanded=otomatik_ac):
        st.caption(
            "Aktif stok bakiyelerine dokunmadan, geçmiş yıllara ait hareket ve denetim kayıtlarını "
            "dönem arşivine ayırarak sistem hızını korur. Arşivler yerel diske de JSON olarak yazılır."
        )

        if isinstance(durum_mesaji, tuple) and len(durum_mesaji) == 2:
            tur, metin = durum_mesaji
            if tur == "success":
                st.success(f"✅ {metin}")
            elif tur == "warning":
                st.warning(metin)
            else:
                st.info(metin)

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
            st.session_state["_arsiv_son_mesaj"] = ("success" if ok else "warning", mesaj)
            st.rerun()

        st.markdown("---")
        with st.expander("🔍 Arşiv Görüntüleyici ve Geri Yükleme (Tıklayarak Aç)", expanded=False):
            arsiv_anahtarlari = arsiv_anahtarlarini_listele()
            if not arsiv_anahtarlari:
                st.info("Henüz oluşturulmuş bir dönem arşivi bulunmuyor.")
            else:
                secili_arsiv = st.selectbox(
                    "İncelenecek Dönem Arşivi",
                    options=arsiv_anahtarlari,
                    key="arsiv_goruntule_sec",
                )
                arsiv_verisi = arsiv_kayitlarini_getir(secili_arsiv)
                yerel_dosya = YEREL_ARSIV_KLASORU / f"{secili_arsiv}.json"

                st.caption(
                    f"Kayıt sayısı: **{len(arsiv_verisi)}** | "
                    f"Yerel dosya: `{'Var (' + str(yerel_dosya) + ')' if yerel_dosya.exists() else 'Yok'}`"
                )

                if arsiv_verisi:
                    if isinstance(arsiv_verisi[0], dict):
                        st.dataframe(arsiv_verisi, use_container_width=True, hide_index=True)
                    else:
                        st.json(arsiv_verisi[:50])

                    if st.button("♻️ Bu Arşivi Aktif Tabloya Geri Yükle", use_container_width=True, key="arsiv_geri_yukle_btn"):
                        ok, mesaj, _ = arsivi_geri_yukle(secili_arsiv)
                        st.session_state["_arsiv_son_mesaj"] = ("success" if ok else "warning", mesaj)
                        st.rerun()
