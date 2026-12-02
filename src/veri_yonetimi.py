import datetime
import itertools
import json
import time
import streamlit as st

from src.arac_seferleri_sql import arac_seferleri_sql_oku, arac_seferleri_sql_kaydet
from src.dagitim_loglari_sql import dagitim_loglari_sql_oku, dagitim_loglari_sql_kaydet
from src.dashboard_widgets_sql import dashboard_widgets_sql_oku, dashboard_widgets_sql_kaydet
from src.demirbaslar_listesi_sql import demirbaslar_listesi_sql_oku, demirbaslar_listesi_sql_kaydet
from src.denetim_izi_sql import denetim_izi_sql_oku, denetim_izi_sql_kaydet
from src.depolar_listesi_sql import depolar_listesi_sql_oku, depolar_listesi_sql_kaydet
from src.haftalik_menu_sql import haftalik_menu_sql_oku, haftalik_menu_sql_kaydet
from src.kritik_seviyeler_sql import kritik_seviyeler_sql_oku, kritik_seviyeler_sql_kaydet
from src.kullanim_loglari_sql import kullanim_loglari_sql_oku, kullanim_loglari_sql_kaydet
from src.personel_izinleri_sql import personel_izinleri_sql_oku, personel_izinleri_sql_kaydet
from src.rota_teslimat_sql import rota_teslimat_sql_oku, rota_teslimat_sql_kaydet
from src.sabah_brifingi_sql import sabah_brifingi_sql_oku, sabah_brifingi_sql_kaydet
from src.silinen_urun_loglari_sql import silinen_urun_loglari_sql_oku, silinen_urun_loglari_sql_kaydet
from src.tedarikciler_sql import tedarikciler_sql_oku, tedarikciler_sql_kaydet
from src.yemek_receteleri_sql import (
    yemek_receteleri_sql_oku,
    yemek_receteleri_sql_kaydet,
    hesapla_kalori_ve_maliyet,
)
from src.yemek_uretim_arsivi_sql import yemek_uretim_arsivi_sql_oku, yemek_uretim_arsivi_sql_kaydet

_ID_SAYACI = itertools.count(1)


def _benzersiz_id(onek: str) -> str:
    return f"{onek}-{int(time.time() * 1000)}-{next(_ID_SAYACI)}"


def veri_recete_kalori_maliyet_hesapla(*args, **kwargs):
    return hesapla_kalori_ve_maliyet(*args, **kwargs)


def _kalemleri_fiyatla(kalemler, son_fiyat_saglayici=None):
    if not callable(son_fiyat_saglayici) or not isinstance(kalemler, list):
        return kalemler or []
    zengin = []
    for k in kalemler:
        if not isinstance(k, dict):
            zengin.append(k)
            continue
        yeni = dict(k)
        urun_adi = str(yeni.get("urun_adi") or yeni.get("urun") or "").strip()
        if urun_adi and yeni.get("birim_fiyat") in (None, ""):
            try:
                yeni["birim_fiyat"] = float(son_fiyat_saglayici(urun_adi) or 0.0)
            except Exception:
                yeni["birim_fiyat"] = 0.0
        zengin.append(yeni)
    return zengin


def veri_yemek_recetesi_kaydet(recete=None, bellek_depo=None, son_fiyat_saglayici=None, **kwargs):
    if recete is None and "recete" in kwargs:
        recete = kwargs.pop("recete")
    if not isinstance(recete, dict):
        raise ValueError("Geçerli bir reçete sözlüğü gerekli.")

    kopya = dict(recete)
    if "kalemler" in kopya:
        kopya["kalemler"] = _kalemleri_fiyatla(kopya.get("kalemler"), son_fiyat_saglayici=son_fiyat_saglayici)

    if bellek_depo is not None:
        return yemek_receteleri_sql_kaydet(recete=kopya, bellek_depo=bellek_depo, **kwargs)

    mevcut = yemek_receteleri_listesini_yukle()
    kayit = yemek_receteleri_sql_kaydet(recete=kopya, bellek_depo=mevcut, **kwargs)
    yemek_receteleri_listesini_kaydet(mevcut)
    return kayit


def veri_yemek_receteleri_getir(bellek_depo=None, filtre_aktif=False, **kwargs):
    if bellek_depo is not None:
        kayitlar = yemek_receteleri_sql_oku(bellek_depo=bellek_depo, **kwargs)
    else:
        kayitlar = yemek_receteleri_listesini_yukle()

    if not isinstance(kayitlar, list):
        return []
    if not filtre_aktif:
        return kayitlar

    aktifler = []
    for r in kayitlar:
        if not isinstance(r, dict):
            continue
        durum = str(r.get("durum") or "Aktif").strip().casefold()
        if durum not in {"pasif", "iptal", "silindi", "arsiv"}:
            aktifler.append(r)
    return aktifler


def _supabase_baglamini_al():
    from src.supabase_db import SUPABASE_URL, SUPABASE_KEY, _supa_basliklar, get_http_session, _supabase_ham_oku
    try:
        from src.app_runtime import supabase_veri_kaydet as _runtime_kaydet
    except Exception:
        _runtime_kaydet = None

    def _guvenli_kaydet(kayit_id, veri_objesi, zorla=False):
        if st.session_state.get("demo_modu", False):
            return
        if callable(_runtime_kaydet):
            _runtime_kaydet(kayit_id, veri_objesi, zorla=zorla)
            return
        if not SUPABASE_URL or not SUPABASE_KEY:
            return
        try:
            get_http_session().post(
                f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
                headers=_supa_basliklar({
                    "Content-Type": "application/json",
                    "Prefer": "resolution=merge-duplicates,return=representation",
                }),
                json={"id": _izole_kayit_anahtari_veri(kayit_id), "veri": veri_objesi},
                timeout=10,
            )
        except Exception:
            pass

    def _guvenli_oku(kayit_id, varsayilan_deger, kritik=False):
        if not SUPABASE_URL or not SUPABASE_KEY:
            return varsayilan_deger
        durum, veri = _supabase_ham_oku(_izole_kayit_anahtari_veri(kayit_id))
        return veri if durum == "ok" else varsayilan_deger

    return SUPABASE_URL, SUPABASE_KEY, _supa_basliklar, get_http_session, _guvenli_oku, _guvenli_kaydet


def _aktif_kurum_kodu_veri() -> str:
    try:
        meta = st.session_state.get("kullanici_meta")
        if isinstance(meta, dict) and meta.get("kurum_id"):
            return str(meta["kurum_id"]).strip().lower()
        return str(st.session_state.get("aktif_kurum_id") or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    except Exception:
        return "aziziye-asevi"


def _izole_kayit_anahtari_veri(kayit_id: str) -> str:
    kid = str(kayit_id or "").strip()
    kurum = _aktif_kurum_kodu_veri()
    if not kid or kurum == "aziziye-asevi":
        return kid
    onek = f"{kurum}__"
    return kid if kid.startswith(onek) else f"{onek}{kid}"


def _kurum_izole_kaydet(kayit_id: str, veri, zorla: bool = False) -> None:
    if st.session_state.get("demo_modu", False):
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if not url or not anahtar:
        return
    kurum = _aktif_kurum_kodu_veri()
    if kurum == "aziziye-asevi":
        supabase_veri_kaydet(kayit_id, veri, zorla=zorla)
        return

    hedef_id = _izole_kayit_anahtari_veri(kayit_id)
    try:
        resp = session_fn().post(
            f"{url}/rest/v1/asevi_veritabani",
            headers=basliklar_fn({
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=representation",
            }),
            json={"id": hedef_id, "veri": veri},
            timeout=10,
        )
        if resp.status_code in (200, 201) and "_db_hash" in st.session_state:
            try:
                from src.cekirdek import _veri_hash
                kaydedilen = resp.json()[0]["veri"] if resp.json() else veri
                st.session_state["_db_hash"][hedef_id] = _veri_hash(kaydedilen)
            except Exception:
                pass
    except Exception:
        pass    


def _sql_kurum_uyumlu_mu() -> bool:
    return _aktif_kurum_kodu_veri() == "aziziye-asevi"


def varsayilan_resmi_tatiller():
    return [
        {"tarih": "2026-01-01", "ad": "Yılbaşı"},
        {"tarih": "2026-03-20", "ad": "Ramazan Bayramı Arifesi"},
        {"tarih": "2026-03-21", "ad": "Ramazan Bayramı 1. Gün"},
        {"tarih": "2026-03-22", "ad": "Ramazan Bayramı 2. Gün"},
        {"tarih": "2026-03-23", "ad": "Ramazan Bayramı 3. Gün"},
        {"tarih": "2026-04-23", "ad": "Ulusal Egemenlik ve Çocuk Bayramı"},
        {"tarih": "2026-05-01", "ad": "Emek ve Dayanışma Günü"},
        {"tarih": "2026-05-19", "ad": "Atatürk'ü Anma, Gençlik ve Spor Bayramı"},
        {"tarih": "2026-05-26", "ad": "Kurban Bayramı Arifesi"},
        {"tarih": "2026-05-27", "ad": "Kurban Bayramı 1. Gün"},
        {"tarih": "2026-05-28", "ad": "Kurban Bayramı 2. Gün"},
        {"tarih": "2026-05-29", "ad": "Kurban Bayramı 3. Gün"},
        {"tarih": "2026-05-30", "ad": "Kurban Bayramı 4. Gün"},
        {"tarih": "2026-07-15", "ad": "Demokrasi ve Millî Birlik Günü"},
        {"tarih": "2026-08-30", "ad": "Zafer Bayramı"},
        {"tarih": "2026-10-29", "ad": "Cumhuriyet Bayramı"},
    ]


def varsayilan_depolar():
    return ["Ana Depo", "Soğuk Hava Deposu", "Kuru Gıda Deposu", "Temizlik & Sarf Deposu"]


def varsayilan_demirbaslar():
    return []


def varsayilan_widgets():
    return {
        "kpi_stok_degeri": True,
        "kpi_kritik_stok": True,
        "kpi_ihtiyac_sahibi": True,
        "kpi_bugun_dagitilan": True,
        "kpi_aktif_personel": True,
        "kpi_aylik_fatura": True,
        "kpi_aylik_fire": True,
        "kpi_aylik_uretim": True,
        "grafik_kategori": True,
        "grafik_aylik_hareket": True,
        "grafik_depo_dagilimi": True,
        "grafik_personel_izin": True,
        "tablo_kritik_stoklar": True,
        "tablo_son_islemler": True,
    }


def widgetlari_yukle():
    varsayilan = varsayilan_widgets()
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        w = supabase_veri_oku("dashboard_widgets", {})
        if isinstance(w, dict):
            varsayilan.update(w)
        return varsayilan

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayit = dashboard_widgets_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayit, dict) and len(sql_kayit) > 0:
                varsayilan.update(sql_kayit)
                return varsayilan
        except Exception:
            pass
    w = supabase_veri_oku("dashboard_widgets", {})
    if isinstance(w, dict):
        varsayilan.update(w)
    return varsayilan


def widgetlari_kaydet(w_dict):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("dashboard_widgets", w_dict, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = dashboard_widgets_sql_kaydet(w_dict, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("dashboard_widgets", w_dict, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("dashboard_widgets", w_dict)


def depoları_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        d = supabase_veri_oku("depolar_listesi", None)
        return d if isinstance(d, list) and len(d) > 0 else varsayilan_depolar()

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = depolar_listesi_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    d = supabase_veri_oku("depolar_listesi", None)
    return d if isinstance(d, list) and len(d) > 0 else varsayilan_depolar()


def depoları_kaydet(dep_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("depolar_listesi", dep_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = depolar_listesi_sql_kaydet(dep_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("depolar_listesi", dep_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("depolar_listesi", dep_listesi)


def demirbasları_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        d = supabase_veri_oku("demirbaslar_listesi", None)
        return d if isinstance(d, list) else varsayilan_demirbaslar()

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = demirbaslar_listesi_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    d = supabase_veri_oku("demirbaslar_listesi", None)
    return d if isinstance(d, list) else varsayilan_demirbaslar()


def demirbasları_kaydet(dem_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("demirbaslar_listesi", dem_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = demirbaslar_listesi_sql_kaydet(dem_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("demirbaslar_listesi", dem_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("demirbaslar_listesi", dem_listesi)


def kritik_seviyeleri_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        k = supabase_veri_oku("kritik_seviyeler", {})
        return k if isinstance(k, dict) else {}

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayit = kritik_seviyeler_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayit, dict) and len(sql_kayit) > 0:
                return sql_kayit
        except Exception:
            pass
    k = supabase_veri_oku("kritik_seviyeler", {})
    return k if isinstance(k, dict) else {}


def kritik_seviyeleri_kaydet(k_dict):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("kritik_seviyeler", k_dict, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = kritik_seviyeler_sql_kaydet(k_dict, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("kritik_seviyeler", k_dict, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("kritik_seviyeler", k_dict)


def verileri_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    veri = supabase_veri_oku("girisler", [])
    return veri if isinstance(veri, list) else []


def verileri_kaydet(veri):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("girisler", veri, zorla=True)
        return
    _, _, _, _, _, supabase_veri_kaydet = _supabase_baglamini_al()
    supabase_veri_kaydet("girisler", veri)


def loglari_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("kullanim_loglari", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = kullanim_loglari_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("kullanim_loglari", [])
    return veri if isinstance(veri, list) else []


def loglari_kaydet(log_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("kullanim_loglari", log_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = kullanim_loglari_sql_kaydet(log_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("kullanim_loglari", log_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("kullanim_loglari", log_listesi)


def loglari_sil_indekslerle(silinecek_indeks_seti):
    mevcut = st.session_state.get("kullanim_loglari", [])
    yeni_liste = [item for idx, item in enumerate(mevcut) if idx not in silinecek_indeks_seti]
    st.session_state.kullanim_loglari = yeni_liste
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("kullanim_loglari", yeni_liste, zorla=True)
        return
    loglari_kaydet(yeni_liste)


def silinen_urun_loglarini_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("silinen_urun_loglari", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = silinen_urun_loglari_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("silinen_urun_loglari", [])
    return veri if isinstance(veri, list) else []


def silinen_urun_loglarini_kaydet(log_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("silinen_urun_loglari", log_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = silinen_urun_loglari_sql_kaydet(log_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("silinen_urun_loglari", log_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("silinen_urun_loglari", log_listesi)


def silinen_urun_loglarini_sil_indekslerle(silinecek_indeks_seti):
    mevcut = st.session_state.get("silinen_urun_loglari", [])
    yeni_liste = [item for idx, item in enumerate(mevcut) if idx not in silinecek_indeks_seti]
    st.session_state.silinen_urun_loglari = yeni_liste
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("silinen_urun_loglari", yeni_liste, zorla=True)
        return
    silinen_urun_loglarini_kaydet(yeni_liste)


def dagitim_loglarini_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("dagitim_loglari", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = dagitim_loglari_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("dagitim_loglari", [])
    return veri if isinstance(veri, list) else []


def dagitim_loglarini_kaydet(log_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("dagitim_loglari", log_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = dagitim_loglari_sql_kaydet(log_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("dagitim_loglari", log_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("dagitim_loglari", log_listesi)


def dagitim_loglarini_sil_indekslerle(silinecek_indeks_seti):
    mevcut = st.session_state.get("dagitim_loglari", [])
    yeni_liste = [item for idx, item in enumerate(mevcut) if idx not in silinecek_indeks_seti]
    st.session_state.dagitim_loglari = yeni_liste
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("dagitim_loglari", yeni_liste, zorla=True)
        return
    dagitim_loglarini_kaydet(yeni_liste)


def personel_izinlerini_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("personel_izinleri", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = personel_izinleri_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("personel_izinleri", [])
    return veri if isinstance(veri, list) else []


def personel_izinlerini_kaydet(izin_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("personel_izinleri", izin_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = personel_izinleri_sql_kaydet(izin_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("personel_izinleri", izin_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("personel_izinleri", izin_listesi)


def resmi_tatilleri_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    t = supabase_veri_oku("resmi_tatiller", None)
    return t if isinstance(t, list) and len(t) > 0 else varsayilan_resmi_tatiller()


def resmi_tatilleri_kaydet(tatil_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("resmi_tatiller", tatil_listesi, zorla=True)
        return
    _, _, _, _, _, supabase_veri_kaydet = _supabase_baglamini_al()
    supabase_veri_kaydet("resmi_tatiller", tatil_listesi)


def yemek_uretim_arsivini_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("yemek_uretim_arsivi", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = yemek_uretim_arsivi_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("yemek_uretim_arsivi", [])
    return veri if isinstance(veri, list) else []


def yemek_uretim_arsivini_kaydet(arsiv_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("yemek_uretim_arsivi", arsiv_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = yemek_uretim_arsivi_sql_kaydet(arsiv_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("yemek_uretim_arsivi", arsiv_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("yemek_uretim_arsivi", arsiv_listesi)


def yemek_uretim_arsivini_sil_indekslerle(silinecek_indeks_seti):
    mevcut = st.session_state.get("yemek_uretim_arsivi", [])
    yeni_liste = [item for idx, item in enumerate(mevcut) if idx not in silinecek_indeks_seti]
    st.session_state.yemek_uretim_arsivi = yeni_liste
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("yemek_uretim_arsivi", yeni_liste, zorla=True)
        return
    yemek_uretim_arsivini_kaydet(yeni_liste)


def test_silme_stoku_iade_et(girisler, silinen_kayitlar):
    if not isinstance(girisler, list) or not silinen_kayitlar:
        return girisler, 0.0

    yeni_girisler = [dict(g) if isinstance(g, dict) else g for g in girisler]
    toplam_iade = 0.0

    for kayit in silinen_kayitlar:
        if not isinstance(kayit, dict):
            continue
        kalemler = []
        if isinstance(kayit.get("malzemeler"), list) and kayit["malzemeler"]:
            for m in kayit["malzemeler"]:
                if isinstance(m, dict) and m.get("urun"):
                    kalemler.append((
                        str(m.get("urun", "")).strip(),
                        m.get("miktar", m.get("kullanilan", 0)),
                        m.get("fatura_no", ""),
                    ))
        elif kayit.get("urun"):
            kalemler.append((
                str(kayit.get("urun", "")).strip(),
                kayit.get("miktar", kayit.get("kalan", 0)),
                kayit.get("fatura_no", ""),
            ))

        for urun_adi, miktar_val, fatura_no in kalemler:
            try:
                miktar = float(miktar_val or 0)
            except (TypeError, ValueError):
                miktar = 0.0
            if not urun_adi or miktar <= 0:
                continue

            eslesen = [
                g for g in yeni_girisler
                if isinstance(g, dict)
                and str(g.get("urun", "")).strip().casefold() == urun_adi.casefold()
                and (not fatura_no or str(g.get("fatura_no", "")).strip() == str(fatura_no).strip())
            ]
            if not eslesen:
                eslesen = [
                    g for g in yeni_girisler
                    if isinstance(g, dict)
                    and str(g.get("urun", "")).strip().casefold() == urun_adi.casefold()
                ]
            if eslesen:
                hedef = eslesen[0]
                mevcut_kalan = float(hedef.get("kalan", 0) or 0)
                hedef["kalan"] = round(mevcut_kalan + miktar, 4)
                toplam_iade += miktar

    return yeni_girisler, toplam_iade


def tedarikcileri_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("tedarikciler", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = tedarikciler_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("tedarikciler", [])
    return veri if isinstance(veri, list) else []


def tedarikcileri_kaydet(tedarikci_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("tedarikciler", tedarikci_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = tedarikciler_sql_kaydet(tedarikci_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("tedarikciler", tedarikci_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("tedarikciler", tedarikci_listesi)


def arac_seferlerini_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("arac_seferleri", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = arac_seferleri_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("arac_seferleri", [])
    return veri if isinstance(veri, list) else []


def arac_seferlerini_kaydet(sefer_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("arac_seferleri", sefer_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = arac_seferleri_sql_kaydet(sefer_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("arac_seferleri", sefer_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("arac_seferleri", sefer_listesi)


def yemek_receteleri_listesini_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("yemek_receteleri", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = yemek_receteleri_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("yemek_receteleri", [])
    return veri if isinstance(veri, list) else []


def yemek_receteleri_listesini_kaydet(recete_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("yemek_receteleri", recete_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = yemek_receteleri_sql_kaydet(recete_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("yemek_receteleri", recete_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("yemek_receteleri", recete_listesi)


def haftalik_menu_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("haftalik_menu", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = haftalik_menu_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("haftalik_menu", [])
    return veri if isinstance(veri, list) else []


def haftalik_menu_kaydet(menu_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("haftalik_menu", menu_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = haftalik_menu_sql_kaydet(menu_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("haftalik_menu", menu_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("haftalik_menu", menu_listesi)


def rota_teslimat_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("rota_teslimat", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = rota_teslimat_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("rota_teslimat", [])
    return veri if isinstance(veri, list) else []


def rota_teslimat_kaydet(rota_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("rota_teslimat", rota_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = rota_teslimat_sql_kaydet(rota_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("rota_teslimat", rota_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("rota_teslimat", rota_listesi)


def denetim_izi_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("denetim_izi", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = denetim_izi_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("denetim_izi", [])
    return veri if isinstance(veri, list) else []


def denetim_izi_kaydet(denetim_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("denetim_izi", denetim_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = denetim_izi_sql_kaydet(denetim_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("denetim_izi", denetim_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("denetim_izi", denetim_listesi)


def denetim_kaydi_ekle(
    liste_veya_kullanici=None,
    kullanici=None,
    rol="",
    modul="",
    islem_turu="",
    islem="",
    kayit_id="",
    ozet="",
    onceki_veri=None,
    sonraki_veri=None,
    liste=None,
    yeni_id_fn=None,
    zaman_fn=None,
    **kwargs,
):
    liste_olarak_verildi = isinstance(liste_veya_kullanici, list) and liste is None
    if liste_olarak_verildi:
        hedef = liste_veya_kullanici
        aktif_kullanici = kullanici if kullanici is not None else kwargs.get("kullanici_adi", "sistem")
    else:
        hedef = liste if isinstance(liste, list) else None
        aktif_kullanici = liste_veya_kullanici if kullanici is None else kullanici

    if hedef is None:
        hedef = st.session_state.get("denetim_izi")
        if not isinstance(hedef, list):
            hedef = []
            if "denetim_izi" in st.session_state:
                st.session_state["denetim_izi"] = hedef

    efektif_islem = islem_turu or islem or kwargs.get("eylem") or ""

    try:
        zaman_str = zaman_fn() if callable(zaman_fn) else datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        zaman_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if callable(yeni_id_fn):
        try:
            denetim_id = yeni_id_fn("DNT")
        except Exception:
            denetim_id = _benzersiz_id("DNT")
    else:
        denetim_id = _benzersiz_id("DNT")

    def _guvenli_json(val):
        if val is None:
            return None
        try:
            return json.loads(json.dumps(val, ensure_ascii=False, default=str))
        except Exception:
            return str(val)

    kayit = {
        "id": denetim_id,
        "tarih_saat": str(zaman_str),
        "kullanici": str(aktif_kullanici or "sistem"),
        "rol": str(rol or ""),
        "kurum_id": _aktif_kurum_kodu_veri(),
        "modul": str(modul or ""),
        "islem_turu": str(efektif_islem),
        "islem": str(efektif_islem),
        "kayit_id": str(kayit_id or ""),
        "ozet": str(ozet or ""),
        "onceki_veri": _guvenli_json(onceki_veri),
        "sonraki_veri": _guvenli_json(sonraki_veri),
    }
    hedef.insert(0, kayit)
    return hedef if liste_olarak_verildi else kayit


def sabah_brifingi_yukle():
    _, _, _, _, supabase_veri_oku, _ = _supabase_baglamini_al()
    if not _sql_kurum_uyumlu_mu():
        veri = supabase_veri_oku("sabah_brifingi_uyarilari", [])
        return veri if isinstance(veri, list) else []

    url, anahtar, basliklar_fn, session_fn, _, _ = _supabase_baglamini_al()
    if url and anahtar:
        try:
            durum, sql_kayitlar = sabah_brifingi_sql_oku(url, basliklar_fn, session_fn)
            if durum == "ok" and isinstance(sql_kayitlar, list) and len(sql_kayitlar) > 0:
                return sql_kayitlar
        except Exception:
            pass
    veri = supabase_veri_oku("sabah_brifingi_uyarilari", [])
    return veri if isinstance(veri, list) else []


def sabah_brifingi_kaydet(uyari_listesi):
    if not _sql_kurum_uyumlu_mu():
        _kurum_izole_kaydet("sabah_brifingi_uyarilari", uyari_listesi, zorla=True)
        return
    url, anahtar, basliklar_fn, session_fn, _, supabase_veri_kaydet = _supabase_baglamini_al()
    if url and anahtar:
        try:
            sql_ok, _ = sabah_brifingi_sql_kaydet(uyari_listesi, url, basliklar_fn, session_fn)
            if sql_ok:
                supabase_veri_kaydet("sabah_brifingi_uyarilari", uyari_listesi, zorla=True)
                return
        except Exception:
            pass
    supabase_veri_kaydet("sabah_brifingi_uyarilari", uyari_listesi)


def sabah_brifingi_uyarisi_olustur(
    girisler=None,
    kritik_seviyeler=None,
    rota_teslimat=None,
    arac_seferleri=None,
    mevcut_uyarilar=None,
    yeni_id_fn=None,
    zaman_fn=None,
    skt_esik_gun=3,
    baslik=None,
    kategori=None,
    oncelik=None,
    onem_seviyesi=None,
    kaynak_ref=None,
    kaynak_id=None,
    detay=None,
    tarih=None,
    **kwargs,
):
    manuel_uyari_modu = isinstance(girisler, list) and any(
        v is not None for v in (baslik, onem_seviyesi, kaynak_id, tarih, detay)
    )

    try:
        simdi_str = zaman_fn() if callable(zaman_fn) else datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        simdi_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bugun = datetime.date.today()

    def _yeni_id():
        if callable(yeni_id_fn):
            try:
                return yeni_id_fn("BRF")
            except Exception:
                pass
        return _benzersiz_id("BRF")

    if manuel_uyari_modu:
        hedef_liste = girisler
        efektif_oncelik = onem_seviyesi or oncelik or "Orta"
        efektif_ref = str(kaynak_id or kaynak_ref or "").strip()
        efektif_kat = str(kategori or "Genel").strip()
        efektif_tarih = str(tarih or simdi_str)

        if efektif_ref:
            for u in hedef_liste:
                if not isinstance(u, dict):
                    continue
                if str(u.get("durum") or "Aktif") == "Okundu" or bool(u.get("okundu")):
                    continue
                mevcut_ref = str(u.get("kaynak_id") or u.get("kaynak_ref") or "").strip()
                mevcut_kat = str(u.get("kategori") or "").strip()
                if mevcut_ref == efektif_ref and (not efektif_kat or mevcut_kat == efektif_kat):
                    return hedef_liste

        yeni_uyari = {
            "id": _yeni_id(),
            "tarih": efektif_tarih,
            "tarih_saat": efektif_tarih,
            "oncelik": str(efektif_oncelik),
            "onem_seviyesi": str(efektif_oncelik),
            "kategori": efektif_kat,
            "kaynak_ref": efektif_ref,
            "kaynak_id": efektif_ref,
            "baslik": str(baslik or ""),
            "detay": str(detay or baslik or ""),
            "durum": "Aktif",
            "okundu": False,
            "okuyan": "",
            "okunma_zamani": "",
        }
        hedef_liste.insert(0, yeni_uyari)
        return hedef_liste

    giris_listesi = girisler if isinstance(girisler, list) else st.session_state.get("girisler", [])
    kritik_sozluk = kritik_seviyeler if isinstance(kritik_seviyeler, dict) else st.session_state.get("kritik_seviyeler", {})
    rota_listesi = rota_teslimat if isinstance(rota_teslimat, list) else st.session_state.get("rota_teslimat", [])
    sefer_listesi = arac_seferleri if isinstance(arac_seferleri, list) else st.session_state.get("arac_seferleri", [])
    mevcut_list = mevcut_uyarilar if isinstance(mevcut_uyarilar, list) else []

    mevcut_anahtarlar = set()
    for u in mevcut_list:
        if isinstance(u, dict) and str(u.get("durum") or "Aktif") != "Okundu":
            mevcut_anahtarlar.add(
                (str(u.get("kategori") or ""), str(u.get("kaynak_ref") or ""))
            )

    urun_kalan = {}
    for g in giris_listesi:
        if not isinstance(g, dict):
            continue
        ad = str(g.get("urun") or "").strip()
        if not ad:
            continue
        try:
            kalan = float(g.get("kalan", 0) or 0)
        except (TypeError, ValueError):
            kalan = 0.0
        urun_kalan[ad] = round(urun_kalan.get(ad, 0.0) + max(0.0, kalan), 4)

        skt_raw = str(g.get("skt") or g.get("son_tuketim") or "").strip()[:10]
        if skt_raw and kalan > 0:
            try:
                skt_dt = datetime.datetime.strptime(skt_raw, "%Y-%m-%d").date()
                kalan_gun = (skt_dt - bugun).days
                if kalan_gun <= int(skt_esik_gun):
                    ref = f"SKT:{ad}:{g.get('fatura_no') or g.get('id') or skt_raw}"
                    if ("SKT", ref) not in mevcut_anahtarlar:
                        durum_metni = "SKT GEÇTİ" if kalan_gun < 0 else f"{kalan_gun} gün kaldı"
                        mevcut_list.insert(0, {
                            "id": _yeni_id(),
                            "tarih_saat": simdi_str,
                            "oncelik": "Yüksek" if kalan_gun <= 1 else "Orta",
                            "kategori": "SKT",
                            "kaynak_ref": ref,
                            "baslik": f"SKT Uyarısı: {ad} ({durum_metni})",
                            "detay": f"Parti SKT: {skt_raw} | Kalan miktar: {kalan}",
                            "durum": "Aktif",
                            "okuyan": "",
                            "okunma_zamani": "",
                        })
                        mevcut_anahtarlar.add(("SKT", ref))
            except ValueError:
                pass

    for ad, esik_val in (kritik_sozluk or {}).items():
        ad_str = str(ad or "").strip()
        if not ad_str:
            continue
        try:
            esik = float(esik_val or 0)
        except (TypeError, ValueError):
            esik = 0.0
        if esik > 0:
            kalan_toplam = urun_kalan.get(ad_str, 0.0)
            if kalan_toplam <= esik:
                ref = f"KRITIK:{ad_str}"
                if ("Kritik Stok", ref) not in mevcut_anahtarlar:
                    mevcut_list.insert(0, {
                        "id": _yeni_id(),
                        "tarih_saat": simdi_str,
                        "oncelik": "Yüksek" if kalan_toplam <= 0 else "Orta",
                        "kategori": "Kritik Stok",
                        "kaynak_ref": ref,
                        "baslik": f"Kritik Stok: {ad_str} ({kalan_toplam} / Eşik: {esik})",
                        "detay": f"Mevcut toplam stok ({kalan_toplam}) kritik eşik ({esik}) altında.",
                        "durum": "Aktif",
                        "okuyan": "",
                        "okunma_zamani": "",
                    })
                    mevcut_anahtarlar.add(("Kritik Stok", ref))

    bekleyen_hane = 0
    for r in rota_listesi:
        if isinstance(r, dict) and str(r.get("teslim_durumu") or "") == "Bekliyor":
            bekleyen_hane += 1
    if bekleyen_hane > 0:
        ref = f"ROTA:{bugun.strftime('%Y-%m-%d')}"
        if ("Dağıtım", ref) not in mevcut_anahtarlar:
            mevcut_list.insert(0, {
                "id": _yeni_id(),
                "tarih_saat": simdi_str,
                "oncelik": "Orta",
                "kategori": "Dağıtım",
                "kaynak_ref": ref,
                "baslik": f"Bekleyen Rota Teslimatı: {bekleyen_hane} hane",
                "detay": f"Teslimat teyidi bekleyen {bekleyen_hane} hane kaydı bulunuyor.",
                "durum": "Aktif",
                "okuyan": "",
                "okunma_zamani": "",
            })
            mevcut_anahtarlar.add(("Dağıtım", ref))

    aktif_sefer = 0
    for s in sefer_listesi:
        if isinstance(s, dict) and str(s.get("durum") or "") == "Devam Ediyor":
            aktif_sefer += 1
    if aktif_sefer > 0:
        ref = f"SEFER:{bugun.strftime('%Y-%m-%d')}"
        if ("Sefer", ref) not in mevcut_anahtarlar:
            mevcut_list.insert(0, {
                "id": _yeni_id(),
                "tarih_saat": simdi_str,
                "oncelik": "Düşük",
                "kategori": "Sefer",
                "kaynak_ref": ref,
                "baslik": f"Devam Eden Araç Seferi: {aktif_sefer} sefer",
                "detay": f"Şu anda sahada tamamlanmamış {aktif_sefer} sıcak yemek dağıtım seferi var.",
                "durum": "Aktif",
                "okuyan": "",
                "okunma_zamani": "",
            })
            mevcut_anahtarlar.add(("Sefer", ref))

    return mevcut_list

def stok_mutabakat_paneli_goster(st_mod=None, tablo_goster_fn=None):
    ui = st_mod or st
    girisler = ui.session_state.get("girisler", [])
    loglar = ui.session_state.get("kullanim_loglari", [])

    if not isinstance(girisler, list):
        girisler = []
    if not isinstance(loglar, list):
        loglar = []

    urun_giris_kalan = {}
    for g in girisler:
        if not isinstance(g, dict):
            continue
        ad = str(g.get("urun") or "").strip()
        if not ad:
            continue
        try:
            kalan = float(g.get("kalan", 0) or 0)
        except (TypeError, ValueError):
            kalan = 0.0
        urun_giris_kalan[ad] = round(urun_giris_kalan.get(ad, 0.0) + max(0.0, kalan), 4)

    urun_log_cikis = {}
    for l in loglar:
        if not isinstance(l, dict):
            continue
        ad = str(l.get("urun") or "").strip()
        if not ad:
            continue
        try:
            miktar = float(l.get("miktar", 0) or 0)
        except (TypeError, ValueError):
            miktar = 0.0
        urun_log_cikis[ad] = round(urun_log_cikis.get(ad, 0.0) + max(0.0, miktar), 4)

    tum_urunler = sorted(set(urun_giris_kalan.keys()) | set(urun_log_cikis.keys()))
    satirlar = []
    for ad in tum_urunler:
        kalan_val = urun_giris_kalan.get(ad, 0.0)
        cikis_val = urun_log_cikis.get(ad, 0.0)
        satirlar.append({
            "Ürün": ad,
            "Parti Kalan Toplam": f"{kalan_val:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            "Log Çıkış Toplam": f"{cikis_val:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        })

    ui.subheader("🔍 Stok ve Kullanım Logu Mutabakat Özeti")
    if not satirlar:
        ui.info("Mutabakat için henüz stok veya kullanım logu kaydı bulunmuyor.")
        return

    if callable(tablo_goster_fn):
        tablo_goster_fn(satirlar)
    else:
        ui.dataframe(satirlar, use_container_width=True, hide_index=True)
