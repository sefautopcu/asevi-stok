# src/auth_session.py
import time
import secrets
import hashlib
import datetime
import json
import streamlit as st
import requests

from src.supabase_db import _atomik_dict_guncelle, _supa_basliklar, SUPABASE_URL
from src.cekirdek import sifre_hashle_yeni

OTURUM_SURESI_SN = 8 * 60 * 60
MAKS_HATALI_GIRIS = 3
KILIT_SURESI_SN = 30
IP_MAKS_HATALI_GIRIS = 3
IP_KILIT_SURESI_SN = 30
COOKIE_ADI = "aziziye_oturum"
OTURUM_DOGRULAMA_ARALIGI_SN = 60


def _secret_oku(anahtar, varsayilan=""):
    try:
        return st.secrets.get(anahtar, varsayilan)
    except Exception:
        return varsayilan


def bosta_kalma_suresi_sn():
    try:
        dk = int(str(_secret_oku("BOSTA_KALMA_DAKIKA", 30)))
    except Exception:
        dk = 30
    return max(5, min(dk, 480)) * 60

try:
    import extra_streamlit_components as stx
    _COOKIE_MANAGER_FACTORY = stx.CookieManager
except Exception:
    _COOKIE_MANAGER_FACTORY = None


class _SessionCookieManager:
    def _manager(self):
        manager = st.session_state.get("_aziziye_cookie_manager")
        if manager is None:
            manager = _COOKIE_MANAGER_FACTORY(key="aziziye_cerez")
            st.session_state["_aziziye_cookie_manager"] = manager
        return manager

    def get(self, cookie):
        manager = self._manager()
        reader = getattr(manager, "cookie_manager", None)
        if callable(reader):
            remove_extra_spacing = getattr(manager, "_remove_extra_spacing", None)
            if callable(remove_extra_spacing):
                remove_extra_spacing()
            cookies = reader(
                method="getAll",
                key=f"aziziye_cookie_read_{cookie}",
                default=None,
            )
        else:
            cookies = manager.get_all(key=f"aziziye_cookie_read_{cookie}")
        st.session_state[f"_aziziye_cookie_read_ready_{cookie}"] = isinstance(cookies, dict)
        return cookies.get(cookie) if isinstance(cookies, dict) else None

    def set(self, *args, **kwargs):
        return self._manager().set(*args, **kwargs)

    def delete(self, cookie):
        return self._manager().delete(cookie)


cerez_kontrol = _SessionCookieManager() if _COOKIE_MANAGER_FACTORY else None


def cerez_okuma_hazir(anahtar=COOKIE_ADI):
    if cerez_kontrol is None:
        return True
    return bool(st.session_state.get(f"_aziziye_cookie_read_ready_{anahtar}", False))

def cerez_oku(anahtar="aziziye_oturum"):
    try:
        cerezler = getattr(st.context, "cookies", None)
        if cerezler and anahtar in cerezler and cerezler[anahtar]:
            return cerezler[anahtar]
    except Exception:
        pass
    try:
        cerez_kontrol = _SessionCookieManager()
        deger = cerez_kontrol.get(anahtar)
        return deger or ""
    except Exception:
        return ""

def oturum_suresi_sn():
    try:
        import os
        deger = int(os.environ.get("OTURUM_SURESI_SN", "86400"))
        return deger if deger > 0 else 86400
    except Exception:
        return 86400


def cerez_yaz(deger, max_age=None, anahtar="aziziye_oturum"):
    if not deger:
        return
    if max_age is None:
        max_age = oturum_suresi_sn()
    bitis = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=int(max_age))
    try:
        cerez_kontrol = _SessionCookieManager()
        cerez_kontrol.set(anahtar, deger, expires_at=bitis, path="/")
    except Exception:
        pass


def cerez_sil(anahtar=COOKIE_ADI):
    if cerez_kontrol is None:
        return
    try:
        cerez_kontrol.remove(anahtar)
    except Exception:
        try:
            cerez_kontrol.delete(anahtar)
        except Exception:
            pass

def istemci_ip_bilgisi():
    try:
        basliklar = st.context.headers
        xff = str(basliklar.get("X-Forwarded-For", "") or "")
        if xff:
            ip = xff.split(",")[-1].strip()
        else:
            ip = str(basliklar.get("X-Real-Ip", "") or "").strip()
        return (ip or "bilinmiyor"), xff[:200]
    except Exception:
        return "bilinmiyor", ""


def giris_logla(kullanici, durum):
    if not SUPABASE_URL:
        return
    ip, xff = istemci_ip_bilgisi()
    try:
        requests.post(
            f"{SUPABASE_URL}/rest/v1/giris_kayitlari",
            headers=_supa_basliklar({"Content-Type": "application/json", "Prefer": "return=minimal"}),
            json={
                "kullanici": str(kullanici)[:50],
                "durum": str(durum)[:80],
                "ip": ip,
                "xff": xff
            },
            timeout=5
        )
    except Exception:
        pass


def _token_hashle(token):
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def oturum_olustur(kullanici_adi, kurum_id=None):
    token = secrets.token_urlsafe(32)
    simdi = time.time()
    bitis = simdi + OTURUM_SURESI_SN
    kurum_temiz = str(kurum_id or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    ip, _xff = istemci_ip_bilgisi()

    def _ekle(oturumlar):
        yeni_oturumlar = {}
        for h, o in oturumlar.items():
            if not isinstance(o, dict) or o.get("bitis", 0) <= simdi:
                continue
            o_kurum = str(o.get("kurum_id") or "aziziye-asevi").strip().lower() or "aziziye-asevi"
            if o.get("kullanici") == kullanici_adi and o_kurum == kurum_temiz:
                continue
            yeni_oturumlar[h] = o
        yeni_oturumlar[_token_hashle(token)] = {
            "kullanici": kullanici_adi,
            "kurum_id": kurum_temiz,
            "giris_zamani": simdi,
            "son_etkinlik": simdi,
            "bitis": bitis,
            "ip": ip,
        }
        return yeni_oturumlar

    durum, sonuc = _atomik_dict_guncelle("aktif_oturumlar", _ekle)
    if durum != "ok":
        raise Exception(f"oturum oluşturulamadı ({sonuc})")
    return token, bitis


def oturum_dogrula(token):
    if not token:
        return None
    from src.supabase_db import _supabase_ham_oku
    durum, oturumlar = _supabase_ham_oku("aktif_oturumlar")
    if durum != "ok" or not isinstance(oturumlar, dict):
        return None
    kayit = oturumlar.get(_token_hashle(token))
    if kayit and kayit.get("bitis", 0) > time.time():
        son_etkinlik = kayit.get("son_etkinlik", kayit.get("giris_zamani", 0))
        if son_etkinlik and (time.time() - float(son_etkinlik)) > bosta_kalma_suresi_sn():
            return None
        return kayit


def oturum_sil(token):
    if not token:
        return
    h = _token_hashle(token)

    def _sil(oturumlar):
        oturumlar.pop(h, None)
        return oturumlar

    _atomik_dict_guncelle("aktif_oturumlar", _sil)


def kullanici_oturumlarini_kapat(kullanici, haric_token=None, kurum_id=None):
    haric = _token_hashle(haric_token) if haric_token else None
    kurum_temiz = str(kurum_id).strip().lower() if kurum_id else None

    def _filtrele(oturumlar):
        yeni = {}
        for h, o in oturumlar.items():
            if h == haric:
                yeni[h] = o
                continue
            if not isinstance(o, dict):
                continue
            if o.get("kullanici") == kullanici:
                if kurum_temiz is None:
                    continue
                o_kurum = str(o.get("kurum_id") or "aziziye-asevi").strip().lower() or "aziziye-asevi"
                if o_kurum == kurum_temiz:
                    continue
            yeni[h] = o
        return yeni

    _atomik_dict_guncelle("aktif_oturumlar", _filtrele)


def giris_kilit_kalan(anahtar):
    from src.supabase_db import _supabase_ham_oku
    durum, kayitlar = _supabase_ham_oku("giris_denemeleri")
    if durum != "ok" or not isinstance(kayitlar, dict):
        return 0
    return max(0, int(kayitlar.get(anahtar, {}).get("kilit_bitis", 0) - time.time()))


def hatali_giris_kaydet(anahtar, maks=MAKS_HATALI_GIRIS, taban_sn=KILIT_SURESI_SN):
    simdi = time.time()
    sonuc = {"kalan": maks, "kilit": False}

    def _guncelle(kayitlar):
        kayitlar = {k: v for k, v in kayitlar.items() if v.get("kilit_bitis", 0) > simdi or simdi - v.get("son", 0) < 3600}
        kayit = kayitlar.get(anahtar, {"sayi": 0, "kilit_sayisi": 0, "kilit_bitis": 0, "son": 0})
        if simdi - kayit.get("son", 0) > 3600:
            kayit["sayi"] = 0
            kayit["kilit_sayisi"] = 0
        kayit["sayi"] = kayit.get("sayi", 0) + 1
        kayit["son"] = simdi
        if kayit["sayi"] >= maks:
            kayit["kilit_sayisi"] = kayit.get("kilit_sayisi", 0) + 1
            sure = min(taban_sn * (2 ** (kayit["kilit_sayisi"] - 1)), 900)
            kayit["kilit_bitis"] = simdi + sure
            kayit["sayi"] = 0
            sonuc["kilit"] = True
        sonuc["kalan"] = max(maks - kayit["sayi"], 0)
        kayitlar[anahtar] = kayit
        return kayitlar

    durum, _ = _atomik_dict_guncelle("giris_denemeleri", _guncelle)
    if durum != "ok":
        try:
            import logging
            logging.getLogger("aziziye").warning("giris_denemeleri güncellenemedi: %s", durum)
        except Exception:
            pass
        return 0, True
    return sonuc["kalan"], sonuc["kilit"]

def giris_denemesini_sifirla(anahtar=None, *ek_anahtarlar):
    if anahtar is None:
        _atomik_dict_guncelle("giris_denemeleri", lambda _: {})
        return
    anahtarlar = (anahtar,) + ek_anahtarlar
    from src.cekirdek import giris_sayaclarini_sifirla
    _atomik_dict_guncelle("giris_denemeleri", lambda kayitlar: giris_sayaclarini_sifirla(kayitlar, anahtarlar))
