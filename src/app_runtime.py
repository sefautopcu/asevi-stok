import sys as _sys
import types as _types

if __name__ == "__main__":
    _rt_globals = globals()

    class _AppRuntimeProxy(_types.ModuleType):
        def __getattr__(self, name):
            if name in _rt_globals:
                return _rt_globals[name]
            raise AttributeError(f"module 'src.app_runtime' has no attribute {name!r}")

    _proxy = _AppRuntimeProxy("src.app_runtime")
    _proxy.__spec__ = _rt_globals.get("__spec__")
    _sys.modules["src.app_runtime"] = _proxy  
import base64
import html
import datetime
import hashlib
import hmac
import io
import json
import math
import os
import re
import secrets
import time
from src.ui_styles import login_sayfasi_stillerini_uygula
from html import escape as html_escape
import difflib
import statistics
import zoneinfo
from decimal import Decimal, InvalidOperation
import requests
from cryptography.fernet import Fernet
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
import logging
from src.rapor_mail import zamanlanmis_rapor_maili_gonder
from src.tema_ui import _tema_tercihini_yukle, tema_baglamini_hazirla, tema_stillerini_uygula
from src.aktif_oturumlar_ui import aktif_oturumlar_sekmesini_goster
from src.demo_ortami import (
    _yerel_demo_ayar_oku_ve_dogrula,
    demo_erisim_kodu_dogrula,
    demo_oturumunu_yukle,
    demo_talebi_olustur,
)
from src.ui_kartlar import (
    hosgeldiniz_tarih_bari_goster,
    kurumsal_logo_baslik_goster,
    ust_guvenlik_rozetleri_html,
)
from src.hukuk_metinleri import ana_ekran_hukuk_footer_goster, hukuk_buton_bari_goster
from concurrent.futures import ThreadPoolExecutor
from src.supabase_db import (
    SUPABASE_URL, SUPABASE_KEY, _supa_basliklar, supabase_anahtar_rolu,
    get_http_session, _supabase_ham_oku, _supabase_ham_oku_cached,
    _supabase_ham_oku_versiyonlu, _supabase_cas_yaz, _atomik_dict_guncelle
)
from src.sistem_yardimcilari import (
    secret_deger, simdi_tr_str, bugunun_turkce_tarihi, bellek_kullanimi_al,
    _dashboard_arka_plan_data_uri, _dashboard_arka_plan_yukleme_callback,
    _smtp_gonder_senkron
)
from src.kullanici_yonetimi import (
    varsayilan_personeller,
    ihtiyac_sahiplerini_yukle, ihtiyac_sahiplerini_kaydet,
    personelleri_yukle, personelleri_kaydet,
    eski_izinleri_tasi,
    varsayilan_kullanicilar_olustur,
    kullanıcıları_yukle, kullanıcıları_kaydet,
    kurum_kullanicilarini_getir, kurum_kullanicilari_kaydet
)
from src.lisans_db import kurum_kaydi_getir
from src.veri_yonetimi import (
    varsayilan_resmi_tatiller, varsayilan_depolar, varsayilan_demirbaslar, varsayilan_widgets,
    widgetlari_yukle, widgetlari_kaydet, depoları_yukle, depoları_kaydet,
    demirbasları_yukle, demirbasları_kaydet, kritik_seviyeleri_yukle, kritik_seviyeleri_kaydet,
    verileri_yukle, verileri_kaydet, loglari_yukle, loglari_kaydet,
    silinen_urun_loglarini_yukle, silinen_urun_loglarini_kaydet,
    dagitim_loglarini_yukle, dagitim_loglarini_kaydet,
    personel_izinlerini_yukle, personel_izinlerini_kaydet,
    resmi_tatilleri_yukle, yemek_uretim_arsivini_yukle, yemek_uretim_arsivini_kaydet,
    test_silme_stoku_iade_et,
    tedarikcileri_yukle, tedarikcileri_kaydet,
    arac_seferlerini_yukle, arac_seferlerini_kaydet,
    yemek_receteleri_listesini_yukle, yemek_receteleri_listesini_kaydet,
    haftalik_menu_yukle, haftalik_menu_kaydet,
    rota_teslimat_yukle, rota_teslimat_kaydet,
    denetim_izi_yukle, denetim_izi_kaydet, denetim_kaydi_ekle,
    sabah_brifingi_yukle, sabah_brifingi_kaydet, sabah_brifingi_uyarisi_olustur,
)
from src.tedarikciler_ui import tedarikci_rehberi_sayfasi
from src.arac_sefer_ui import arac_sefer_takip_sayfasi
from src.haftalik_menu_ui import haftalik_menu_planlama_sayfasi
from src.rota_teslimat_ui import rota_teslimat_sayfasi
from src.denetim_izi_ui import denetim_izi_sayfasi
from src.sabah_brifingi_ui import sabah_brifingi_sayfasi
from src.lisans_ui import super_admin_lisans_paneli_goster
from src.lisans_bekcisi import (
    aktif_kurum_lisans_durumu_getir,
    lisans_kilidi_ekrani_goster,
    menu_lisans_izni_var_mi,
)
from src.auth_session import (
    OTURUM_SURESI_SN, MAKS_HATALI_GIRIS, KILIT_SURESI_SN, IP_MAKS_HATALI_GIRIS,
    IP_KILIT_SURESI_SN, COOKIE_ADI, OTURUM_DOGRULAMA_ARALIGI_SN,
    bosta_kalma_suresi_sn, cerez_kontrol, cerez_oku, cerez_okuma_hazir,
    cerez_yaz, cerez_sil,
    istemci_ip_bilgisi, giris_logla, _token_hashle, oturum_olustur, oturum_dogrula,
    oturum_sil, kullanici_oturumlarini_kapat,
    giris_kilit_kalan, hatali_giris_kaydet, giris_denemesini_sifirla
)
from src.yemek_receteleri_ui import SAYFA_BASLIGI_YEMEK_RECETELERI, yemek_receteleri_sayfasi
SAYFA_ANAHTARI_YEMEK_RECETELERI = "yemek_receteleri"
from src.yemek_utils import (
    en_son_urun_birim_fiyati,
    fire_partisi_etiketi, fire_partisi_detayi, dashboard_skt_sayilarini_hesapla,
    qr_paket_kalanini_hesapla, qr_acik_paketleri_bul, qr_paket_secim_engeli,
    qr_kod_degerleri, yemek_sepeti_stok_hatalari, yemek_menu_alanlari,
    _malzeme_kullanim_anahtari, _menu_adlari_eslesiyor, yemek_menu_ogelerini_temizle,
    yemek_menu_ogelerini_kayittan_al, yemek_arsiv_menu_kolonlari,
    yemek_kaydi_menu_ogelerini_guncelle, yemek_malzeme_kullanim_istatistikleri,
    yemek_malzeme_kullanim_uyarilari
)

log = logging.getLogger("aziziye")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

from src.cekirdek import (
    SifrelemeHatasi,
    ESKI_VARSAYILAN_HASHLER,
    _veri_hash,
    fernet_motoru,
    giris_sayaclarini_sifirla,
    idleri_benzersiz_yap,
    metni_coz,
    metni_sifrele,
    rapor_mail_durumunu_guncelle,
    rapor_verilerini_oku,
    sifre_dogrula,
    sifre_hashle,
    sifre_hashle_yeni,
    sifre_politika_hatasi,
    sifre_yukseltilmeli_mi,
    yeni_id_uret,
)
from src.besin_hesaplama import urun_kalori_hesapla

import sys as _sys_mod
if __name__ == "__main__" and "src.app_runtime" not in _sys_mod.modules:
    import src.app_runtime as _loaded_rt
    globals().update(_loaded_rt.__dict__)
    raise SystemExit(0)

st.set_page_config(
    page_title="sefaasevi - Aşevi Takip Sistemi",
    page_icon="🍲",
    layout="wide",
)

APP_VERSION = "v2.1.0"
LAST_UPDATE = "Aralık 2026"


# =========================================================================
# KURUM İZOLASYONU, ROL VE OTURUM YARDIMCILARI
# =========================================================================
def _kurum_kodu_normalize(kurum_id: str | None) -> str:
    deger = str(kurum_id or "").strip().lower()
    return deger or "aziziye-asevi"


def _normal_rol(rol_degeri: str | None) -> str:
    r = str(rol_degeri or "").strip().lower()
    if r in {"admin", "yonetici", "yönetim", "kurum_yonetici", "super_admin", "süper admin"}:
        return "admin"
    return r or "personel"


def _aktif_kurum_kodu() -> str:
    meta = st.session_state.get("kullanici_meta")
    if isinstance(meta, dict) and meta.get("kurum_id"):
        return _kurum_kodu_normalize(meta["kurum_id"])
    for anahtar in ("aktif_kurum_id", "aktif_kurum_kodu", "secili_kurum_kodu"):
        if st.session_state.get(anahtar):
            return _kurum_kodu_normalize(st.session_state[anahtar])
    qp_kurum = str(st.query_params.get("kurum", "")).strip().lower()
    if qp_kurum:
        return _kurum_kodu_normalize(qp_kurum)
    configured_kurum = str(secret_deger("KURUM_ID", "") or "").strip().lower()
    if configured_kurum:
        return _kurum_kodu_normalize(configured_kurum)
    return "aziziye-asevi"


def _izole_kayit_id(kayit_id: str) -> str:
    kid = str(kayit_id or "").strip()
    kurum = _aktif_kurum_kodu()
    if not kid or kurum == "aziziye-asevi":
        return kid
    onek = f"{kurum}__"
    return kid if kid.startswith(onek) else f"{onek}{kid}"


def _kurum_veri_state_anahtarlarini_temizle() -> None:
    temizlenecekler = {
        "girisler", "kullanim_loglari", "silinen_urun_loglari",
        "ihtiyac_sahipleri", "dagitim_loglari", "personeller",
        "personel_izinleri", "resmi_tatiller", "yemek_uretim_arsivi",
        "depolar", "demirbaslar", "kritik_seviyeler", "tedarikciler",
        "arac_seferleri", "haftalik_menu", "rota_teslimat",
        "denetim_izi", "sabah_brifingi_uyarilari", "dashboard_widgets",
        "arayuz_sayfa_ayarlari", "_db_hash", "_otomatik_rapor_kontrol_edildi",
    }
    for anahtar in temizlenecekler:
        st.session_state.pop(anahtar, None)


def _kurum_icin_kullanicilari_getir(kurum_id: str | None) -> dict:
    kid = _kurum_kodu_normalize(kurum_id)
    try:
        k_list = kurum_kullanicilarini_getir(kid)
        if isinstance(k_list, dict) and k_list:
            return k_list
    except Exception:
        pass
    if kid == "aziziye-asevi":
        try:
            k_varsayilan = kullanıcıları_yukle()
            if isinstance(k_varsayilan, dict) and k_varsayilan:
                return k_varsayilan
        except Exception:
            pass
    mevcut = st.session_state.get("kullanicilar")
    return mevcut if isinstance(mevcut, dict) else {}


def _yetki_bayraklarini_hesapla() -> dict:
    oturum_acik = bool(st.session_state.get("oturum_aktif", False))
    aktif_k = str(st.session_state.get("aktif_kullanici") or "").strip().lower()
    aktif_kb = st.session_state.get("aktif_kullanici_bilgi")
    if not isinstance(aktif_kb, dict) or not aktif_kb:
        aktif_kb = (st.session_state.get("kullanicilar") or {}).get(
            st.session_state.get("aktif_kullanici", ""), {}
        )
    if not isinstance(aktif_kb, dict):
        aktif_kb = {}

    rol_norm = _normal_rol(aktif_kb.get("rol") or aktif_kb.get("tip"))
    kurum_norm = _aktif_kurum_kodu()
    is_admin_rol = oturum_acik and aktif_k != "misafir" and (
        rol_norm == "admin" or aktif_k == "admin"
    )
    _secrets_kurum = _kurum_kodu_normalize(secret_deger("KURUM_ID", "aziziye-asevi"))
    saas_super_admin = (
        oturum_acik
        and aktif_k == "admin"
        and kurum_norm == "aziziye-asevi"
        and _secrets_kurum == "aziziye-asevi"
        and rol_norm == "admin"
        and not bool(st.session_state.get("demo_modu", False))
    )
    kurum_admin_modu = is_admin_rol
    yonetici_modu = is_admin_rol or saas_super_admin
    return {
        "rol_norm": rol_norm,
        "kurum_norm": kurum_norm,
        "is_admin_rol": is_admin_rol,
        "saas_super_admin": saas_super_admin,
        "kurum_admin_modu": kurum_admin_modu,
        "yonetici_modu": yonetici_modu,
    }


from src.rapor_icerik import (
    _rapor_dagitim_kisi_sayisi,
    _rapor_gonderim_tamamlandi as _rapor_gonderim_tamamlandi_fn,
    _rapor_geri_al as _rapor_geri_al_fn,
    _rapor_html_metni,
    _rapor_icerigi_olustur as _rapor_icerigi_olustur_fn,
    _rapor_menu_detay_metni as _rapor_menu_detay_metni_fn,
    _rapor_sahiplen as _rapor_sahiplen_fn,
    manuel_rapor_maili_gonder as _manuel_rapor_maili_gonder_fn,
)


def _rapor_menu_detay_metni(yemek_kaydi):
    return _rapor_menu_detay_metni_fn(
        yemek_kaydi, yemek_menu_ogelerini_kayittan_al, yemek_menu_alanlari
    )


def _rapor_icerigi_olustur(rapor_baslik, rapor_tarih_str, baslangic_str, bitis_str):
    return _rapor_icerigi_olustur_fn(
        rapor_baslik,
        rapor_tarih_str,
        baslangic_str,
        bitis_str,
        supabase_ham_oku=lambda k: _supabase_ham_oku(_izole_kayit_id(k)),
        yemek_menu_ogelerini_kayittan_al=yemek_menu_ogelerini_kayittan_al,
        yemek_menu_alanlari=yemek_menu_alanlari,
    )


def manuel_rapor_maili_gonder(rapor_tipi="gunluk"):
    return _manuel_rapor_maili_gonder_fn(
        rapor_tipi=rapor_tipi,
        st=st,
        log=log,
        supabase_ham_oku=lambda k: _supabase_ham_oku(_izole_kayit_id(k)),
        smtp_gonder=_smtp_gonder_senkron,
        yemek_menu_ogelerini_kayittan_al=yemek_menu_ogelerini_kayittan_al,
        yemek_menu_alanlari=yemek_menu_alanlari,
    )


def _rapor_sahiplen(rapor_tipi, deger):
    return _rapor_sahiplen_fn(rapor_tipi, deger, _atomik_dict_guncelle)


def _rapor_geri_al(rapor_tipi, deger, claim_id):
    return _rapor_geri_al_fn(rapor_tipi, deger, claim_id, _atomik_dict_guncelle, log=log)


def _rapor_gonderim_tamamlandi(rapor_tipi, deger, claim_id):
    return _rapor_gonderim_tamamlandi_fn(
        rapor_tipi, deger, claim_id, _atomik_dict_guncelle, log=log
    )


if fernet_motoru is None:
    st.error(
        "🔐 **FERNET_KEY tanımlı değil veya geçersiz.** Güvenlik ve veri kaybını önlemek için "
        "uygulama durduruldu. Aşağıdaki komutla bir anahtar üretip `secrets` ayarlarınıza "
        "`FERNET_KEY = \"...\"` olarak ekleyin ve anahtarı güvenli bir yerde YEDEKLEYİN:"
    )
    st.code(
        'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"',
        language="bash",
    )
    st.stop()


KAYIT_ESLEME = {
    "girisler": "girisler",
    "kullanim_loglari": "kullanim_loglari",
    "silinen_urun_loglari": "silinen_urun_loglari",
    "ihtiyac_sahipleri": "ihtiyac_sahipleri",
    "dagitim_loglari": "dagitim_loglari",
    "personeller": "personeller",
    "personel_izinleri": "personel_izinleri",
    "resmi_tatiller": "resmi_tatiller",
    "yemek_uretim_arsivi": "yemek_uretim_arsivi",
    "tedarikciler": "tedarikciler",
    "yemek_receteleri": "yemek_receteleri",
    "arac_seferleri": "arac_seferleri",
    "rota_teslimat": "rota_teslimat",
    "haftalik_menu": "haftalik_menu",
    "denetim_izi": "denetim_izi",
    "sabah_brifingi_uyarilari": "sabah_brifingi_uyarilari",
    "depolar_listesi": "depolar",
    "demirbaslar_listesi": "demirbaslar",
    "kritik_seviyeler": "kritik_seviyeler",
    "kullanici_yetkileri": "kullanicilar",
    "dashboard_widgets": "dashboard_widgets",
    "arayuz_sayfa_ayarlari": "arayuz_sayfa_ayarlari",
}
YEDEK_ANAHTARLARI = [k for k in KAYIT_ESLEME if k != "kullanici_yetkileri"]

ONBELLEKSIZ_ANAHTARLAR = {
    "giris_denemeleri",
    "aktif_oturumlar",
    "kullanici_yetkileri",
    "arayuz_sayfa_ayarlari",
}


def _guvenli_dict_guncelle(kayit_id, guncelleme_fn):
    hedef_id = _izole_kayit_id(kayit_id)
    durum, mevcut = _supabase_ham_oku(hedef_id)
    if durum == "hata":
        return durum, mevcut
    mevcut_dict = mevcut if isinstance(mevcut, dict) else {}
    yeni = guncelleme_fn(dict(mevcut_dict))
    supabase_veri_kaydet(kayit_id, yeni, zorla=True)
    return "ok", yeni


_mail_havuzu = ThreadPoolExecutor(max_workers=2, thread_name_prefix="mail")


def _taban_hashler():
    if "_db_hash" not in st.session_state:
        st.session_state["_db_hash"] = {}
    return st.session_state["_db_hash"]


def _veritabani_hatasi_dur(mesaj):
    if not st.session_state.get("oturum_aktif", False):
        st.warning(
            f"⚠️ **Veritabanı uyarısı:** {mesaj}. "
            "Deneme verileriyle giriş ekranı kullanılabilir; yapılandırma düzeltildiğinde sayfayı yenileyin."
        )
        return
    st.error(
        f"⚠️ **Veritabanı hatası:** {mesaj}. Verilerinizin bozulmaması için işlem durduruldu. "
        "Bağlantıyı/ayarları kontrol edip sayfayı yenileyin."
    )
    st.stop()

def supabase_veri_oku(kayit_id, varsayilan_deger, kritik=True, kurum_id=None):
    from src.yerel_db import yerel_db_aktif_mi, yerel_ham_oku
    from src.supabase_db import bulut_erisilebilir_mi

    if st.session_state.get("demo_modu", False):
        demo_kurum = _aktif_kurum_kodu()
        demo_hedef_id = f"demo__{demo_kurum}__{kayit_id}"
        durum, veri = yerel_ham_oku(demo_hedef_id)
        if durum == "ok" and veri is not None:
            return veri
        return varsayilan_deger

    if kurum_id:
        kid = _kurum_kodu_normalize(kurum_id)
        hedef_id = kayit_id if kid == "aziziye-asevi" else f"{kid}__{kayit_id}"
    else:
        hedef_id = _izole_kayit_id(kayit_id)

    yerel_zorunlu = yerel_db_aktif_mi()
    bulut_kesik = bool(SUPABASE_URL and SUPABASE_KEY and not yerel_zorunlu and not bulut_erisilebilir_mi())
    st.session_state["_otomatik_cevrimdisi_mod"] = bulut_kesik

    # Yerel SQLite aktifse VEYA internet/Supabase kesikse otomatik yerel veritabanından oku
    if yerel_zorunlu or bulut_kesik or not SUPABASE_URL or not SUPABASE_KEY:
        durum, veri = yerel_ham_oku(hedef_id)
        if durum == "hata":
            if kritik:
                _veritabani_hatasi_dur(f"'{hedef_id}' yerel DB'den okunamadı ({veri})")
            return varsayilan_deger
        if kayit_id in KAYIT_ESLEME:
            _taban_hashler()[hedef_id] = _veri_hash(veri) if durum == "ok" else "__yok__"
        return veri if durum == "ok" else varsayilan_deger

    if kayit_id in ONBELLEKSIZ_ANAHTARLAR or hedef_id != kayit_id:
        durum, veri = _supabase_ham_oku(hedef_id)
    else:
        durum, veri = _supabase_ham_oku_cached(hedef_id)
    if durum == "hata":
        # Okuma anında bağlantı koptuysa yerel SQLite yedeğine düş
        st.session_state["_otomatik_cevrimdisi_mod"] = True
        y_durum, y_veri = yerel_ham_oku(hedef_id)
        if y_durum == "ok":
            if kayit_id in KAYIT_ESLEME:
                _taban_hashler()[hedef_id] = _veri_hash(y_veri)
            return y_veri
        if kritik:
            _veritabani_hatasi_dur(f"'{hedef_id}' okunamadı ({veri})")
        return varsayilan_deger
    if kayit_id in KAYIT_ESLEME:
        _taban_hashler()[hedef_id] = _veri_hash(veri) if durum == "ok" else "__yok__"
    return veri if durum == "ok" else varsayilan_deger


def _cakisma_ve_dur():
    for sk in set(KAYIT_ESLEME.values()):
        st.session_state.pop(sk, None)
    st.session_state.pop("_db_hash", None)
    st.error(
        "⚠️ **Kayıt YAPILMADI – veri çakışması.** Siz çalışırken başka bir kullanıcı/oturum "
        "bu veriyi değiştirdi. Onun değişikliğinin silinmemesi için işleminiz iptal edildi. "
        "Aşağıdaki düğmeyle güncel verileri yükleyip işlemi tekrar yapın."
    )
    if st.button("🔄 Verileri Yenile", key="cakisma_yenile_btn"):
        st.rerun()
    st.stop()


def supabase_veri_kaydet(kayit_id, veri_objesi, zorla=False):
    from src.yerel_db import yerel_db_aktif_mi, yerel_upsert_kayit
    from src.supabase_db import bulut_erisilebilir_mi, _yerel_aynaya_yaz

    if st.session_state.get("demo_modu", False):
        demo_kurum = _aktif_kurum_kodu()
        demo_hedef_id = f"demo__{demo_kurum}__{kayit_id}"
        ok, sonuc = yerel_upsert_kayit(demo_hedef_id, veri_objesi)
        if not ok:
            _veritabani_hatasi_dur(f"'{demo_hedef_id}' demo yerel DB'ye kaydedilemedi ({sonuc})")
        return

    hedef_id = _izole_kayit_id(kayit_id)
    yerel_zorunlu = yerel_db_aktif_mi()
    bulut_kesik = bool(SUPABASE_URL and SUPABASE_KEY and not yerel_zorunlu and not bulut_erisilebilir_mi())
    st.session_state["_otomatik_cevrimdisi_mod"] = bulut_kesik

    # Yerel SQLite aktifse VEYA internet/Supabase kesikse otomatik yerel veritabanına yaz
    if yerel_zorunlu or bulut_kesik or not SUPABASE_URL or not SUPABASE_KEY:
        ok, sonuc = yerel_upsert_kayit(hedef_id, veri_objesi)
        if not ok:
            _veritabani_hatasi_dur(f"'{hedef_id}' yerel DB'ye kaydedilemedi ({sonuc})")
        if kayit_id in KAYIT_ESLEME:
            _taban_hashler()[hedef_id] = _veri_hash(veri_objesi)
        return

    if kayit_id in KAYIT_ESLEME and not zorla:
        durum, mevcut = _supabase_ham_oku(hedef_id)
        if durum == "hata":
            _veritabani_hatasi_dur(f"'{hedef_id}' doğrulanamadı ({mevcut})")
        guncel = _veri_hash(mevcut) if durum == "ok" else "__yok__"
        taban = _taban_hashler().get(hedef_id)
        if taban is not None and taban != guncel:
            _cakisma_ve_dur()
    try:
        r = requests.post(
            f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
            headers=_supa_basliklar({
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=representation",
            }),
            json={"id": hedef_id, "veri": veri_objesi},
            timeout=10,
        )
    except Exception:
        # Yazma anında internet koptuysa veriyi kaybetme, yerel SQLite'a kaydet
        st.session_state["_otomatik_cevrimdisi_mod"] = True
        ok, sonuc = yerel_upsert_kayit(hedef_id, veri_objesi)
        if not ok:
            _veritabani_hatasi_dur(f"'{hedef_id}' çevrimdışı yerel DB'ye kaydedilemedi ({sonuc})")
        if kayit_id in KAYIT_ESLEME:
            _taban_hashler()[hedef_id] = _veri_hash(veri_objesi)
        return

    if r.status_code not in (200, 201):
        _veritabani_hatasi_dur(f"'{hedef_id}' kaydedilemedi (HTTP {r.status_code})")
    _yerel_aynaya_yaz(hedef_id, veri_objesi)
    if kayit_id in KAYIT_ESLEME:
        try:
            _taban_hashler()[hedef_id] = _veri_hash(r.json()[0]["veri"])
        except Exception:
            _taban_hashler().pop(hedef_id, None)            

def yedek_paketi_olustur():
    from src.yerel_db import yerel_db_aktif_mi, yerel_ham_oku
    yerel_zorunlu = bool(st.session_state.get("demo_modu", False)) or yerel_db_aktif_mi()
    if not yerel_zorunlu and (not SUPABASE_URL or not SUPABASE_KEY):
        return None
    veri = {}
    for anahtar in YEDEK_ANAHTARLARI:
        if st.session_state.get("demo_modu", False):
            kurum = _aktif_kurum_kodu()
            hedef_anahtar = (
                f"demo_receteler_{kurum}"
                if anahtar == "yemek_receteleri"
                else f"demo__{kurum}__{anahtar}"
            )
        else:
            hedef_anahtar = _izole_kayit_id(anahtar)
        durum, icerik = yerel_ham_oku(hedef_anahtar) if yerel_zorunlu else _supabase_ham_oku(hedef_anahtar)
        if durum == "hata":
            return None
        if durum == "ok":
            veri[anahtar] = icerik
    return {
        "_meta": {
            "zaman": simdi_tr_str("%Y-%m-%d %H:%M:%S"),
            "surum": 1,
            "kurum_id": _aktif_kurum_kodu(),
            "olusturan": st.session_state.get("aktif_kullanici", ""),
        },
        "veri": veri,
    }


def otomatik_yedek_al(neden):
    paket = yedek_paketi_olustur()
    if paket is None:
        return False
    paket["_meta"]["neden"] = str(neden)[:200]
    from src.yerel_db import yerel_db_aktif_mi, yerel_kaydet, yerel_yedek_klasoru_al
    if yerel_db_aktif_mi():
        kayit_id = (
            f"demo__{_aktif_kurum_kodu()}__otomatik_yedek"
            if st.session_state.get("demo_modu", False)
            else _izole_kayit_id("otomatik_yedek")
        )
        yerel_kaydet(kayit_id, paket)
        try:
            import os, json
            klasor = yerel_yedek_klasoru_al()
            os.makedirs(klasor, exist_ok=True)
            dosya = os.path.join(klasor, f"oto_yedek_{simdi_tr_str('%Y%m%d_%H%M%S')}.json")
            with open(dosya, "w", encoding="utf-8") as f:
                json.dump(paket, f, ensure_ascii=False, indent=1)
        except Exception:
            pass
        return True
    supabase_veri_kaydet("otomatik_yedek", paket)
    return True


def yedek_geri_yukle(paket):
    from src.yerel_db import yerel_db_aktif_mi, yerel_kaydet
    yerel_aktif = yerel_db_aktif_mi()
    if not yerel_aktif and (not SUPABASE_URL or not SUPABASE_KEY):
        return False, "Veritabanı yapılandırılmamış; geri yükleme yapılamadı."
    if not isinstance(paket, dict) or not isinstance(paket.get("veri"), dict):
        return False, "Geçersiz yedek dosyası."
    yazilacak = {k: v for k, v in paket["veri"].items() if k in YEDEK_ANAHTARLARI}
    if not yazilacak:
        return False, "Yedek dosyasında geri yüklenecek bölüm bulunamadı."
    for k, v in yazilacak.items():
        beklenen = dict if k == "kritik_seviyeler" else list
        if not isinstance(v, beklenen):
            return False, f"'{k}' bölümü hatalı biçimde, geri yükleme iptal edildi."

    if not otomatik_yedek_al("Geri yükleme öncesi otomatik yedek"):
        return False, "Geri yükleme öncesi otomatik yedek alınamadı; güvenlik için iptal edildi."

    for k, v in yazilacak.items():
        if yerel_aktif:
            if st.session_state.get("demo_modu", False):
                kurum = _aktif_kurum_kodu()
                kayit_id = (
                    f"demo_receteler_{kurum}"
                    if k == "yemek_receteleri"
                    else f"demo__{kurum}__{k}"
                )
            else:
                kayit_id = _izole_kayit_id(k)
            yerel_kaydet(kayit_id, v)
        else:
            supabase_veri_kaydet(k, v, zorla=True)

    for sk in set(KAYIT_ESLEME.values()):
        st.session_state.pop(sk, None)
    st.session_state.pop("_db_hash", None)

    return True, f"{len(yazilacak)} bölüm geri yüklendi."

def _yerel_demo_oturum_dosyasi() -> str:
    return os.path.join("data", ".demo_aktif_oturum.json")


def _yerel_demo_oturum_kodu_yaz(kod: str) -> None:
    temiz = str(kod or "").strip().upper()
    if not temiz:
        return
    try:
        os.makedirs("data", exist_ok=True)
        with open(_yerel_demo_oturum_dosyasi(), "w", encoding="utf-8") as f:
            json.dump({"demo_kodu": temiz, "zaman": time.time()}, f)
    except Exception:
        pass


def _yerel_demo_oturum_kodu_oku() -> str:
    try:
        yol = _yerel_demo_oturum_dosyasi()
        if os.path.isfile(yol):
            with open(yol, "r", encoding="utf-8") as f:
                veri = json.load(f)
            return str(veri.get("demo_kodu", "")).strip().upper()
    except Exception:
        pass
    return ""


def _yerel_demo_oturum_kodu_sil() -> None:
    try:
        yol = _yerel_demo_oturum_dosyasi()
        if os.path.isfile(yol):
            os.remove(yol)
    except Exception:
        pass

def oturumu_baslat(kullanici_adi, kurum_id=None):
    k_adi = str(kullanici_adi or "").strip()
    _etkin_kurum = _kurum_kodu_normalize(
        kurum_id
        or st.session_state.get("aktif_kurum_id")
        or st.session_state.get("aktif_kurum_kodu")
        or "aziziye-asevi"
    )

    k_sozlugu = _kurum_icin_kullanicilari_getir(_etkin_kurum)
    if k_adi not in k_sozlugu and isinstance(k_sozlugu, dict):
        eslesen = next((k for k in k_sozlugu.keys() if str(k).strip().lower() == k_adi.lower()), None)
        if eslesen:
            k_adi = eslesen

    _k_bilgi = k_sozlugu.get(k_adi, {}) if isinstance(k_sozlugu, dict) else {}
    if not isinstance(_k_bilgi, dict):
        _k_bilgi = {}

    rol_norm = _normal_rol(
        _k_bilgi.get("rol")
        or _k_bilgi.get("tip")
        or ("admin" if k_adi.lower() == "admin" else "kullanici")
    )
    _k_bilgi = {**_k_bilgi, "rol": rol_norm, "kurum_id": _etkin_kurum}
    if isinstance(k_sozlugu, dict):
        k_sozlugu[k_adi] = _k_bilgi

    try:
        token, bitis = oturum_olustur(k_adi, kurum_id=_etkin_kurum)
    except Exception as e:
        _veritabani_hatasi_dur(str(e))
        return

    _onceki_kurum = st.session_state.get("_oturum_kurum_id")
    if _onceki_kurum and _onceki_kurum != _etkin_kurum:
        _kurum_veri_state_anahtarlarini_temizle()

    st.session_state["kullanicilar"] = k_sozlugu
    st.session_state.oturum_aktif = True
    st.session_state.aktif_kullanici = k_adi
    st.session_state.aktif_kullanici_bilgi = _k_bilgi
    st.session_state.oturum_token = token
    st.session_state.oturum_bitis = bitis
    st.session_state["son_etkinlik"] = time.time()
    st.session_state["_oturum_son_dogrulama"] = time.time()
    st.session_state["aktif_kurum_id"] = _etkin_kurum
    st.session_state["aktif_kurum_kodu"] = _etkin_kurum
    st.session_state["secili_kurum_kodu"] = _etkin_kurum
    st.session_state["_oturum_kurum_id"] = _etkin_kurum
    st.session_state["_cerez_beklemesi_yapildi"] = True
    st.session_state["kullanici_meta"] = {
        "kurum_id": _etkin_kurum,
        "rol": rol_norm,
    }
    if _etkin_kurum != "aziziye-asevi":
        st.query_params["kurum"] = _etkin_kurum
    elif "kurum" in st.query_params:
        del st.query_params["kurum"]

    if k_adi != "misafir":
        st.session_state.pop("ilk_kurulum_sifreleri", None)

    cerez_yazildi = False
    if "cerez_yaz" in globals() and callable(globals()["cerez_yaz"]):
        try:
            globals()["cerez_yaz"](token)
            cerez_yazildi = True
        except Exception:
            cerez_yazildi = False

    if not cerez_yazildi and cerez_kontrol is not None:
        st.session_state["_bekleyen_cerez_token"] = token

    try:
        st.query_params["oturum"] = token
    except Exception:
        pass

    st.rerun()


def sifre_degistir(kullanici, yeni_sifre, haric_token=None, zorunlu=False):
    kullanicilar = st.session_state.setdefault("kullanicilar", {})
    k = kullanicilar.setdefault(kullanici, {"rol": "kullanici"})
    yeni_hash = sifre_hashle_yeni(yeni_sifre)
    k["sifre"] = yeni_hash
    if zorunlu:
        k["sifre_degistirilmeli"] = True
        st.session_state.pop("_sifre_degisimi_tamamlandi_kullanici", None)
    else:
        k.pop("sifre_degistirilmeli", None)
        st.session_state["_sifre_degisimi_tamamlandi_kullanici"] = kullanici

    if st.session_state.get("aktif_kullanici") == kullanici:
        st.session_state["aktif_kullanici_bilgi"] = dict(k)

    if st.session_state.get("demo_modu", False):
        return

    kurum_kodu = _kurum_kodu_normalize(
        k.get("kurum_id")
        or st.session_state.get("aktif_kurum_id")
        or _aktif_kurum_kodu()
    )

    try:
        mevcut_kurum_k = kurum_kullanicilarini_getir(kurum_kodu) or {}
        if kullanici not in mevcut_kurum_k:
            mevcut_kurum_k[kullanici] = dict(k)
        mevcut_kurum_k[kullanici]["sifre"] = yeni_hash
        if zorunlu:
            mevcut_kurum_k[kullanici]["sifre_degistirilmeli"] = True
        else:
            mevcut_kurum_k[kullanici].pop("sifre_degistirilmeli", None)
        kurum_kullanicilari_kaydet(mevcut_kurum_k, kurum_kodu)
    except Exception:
        pass    

    if kurum_kodu == "aziziye-asevi":
        kullanıcıları_kaydet(st.session_state.kullanicilar)
    kullanici_oturumlarini_kapat(kullanici, haric_token)
    giris_logla(kullanici, "şifre değiştirildi")

def oturumu_kapat():
    kullanici = st.session_state.get("aktif_kullanici", "misafir")
    token = st.session_state.get("oturum_token", "")
    giris_logla(kullanici, "çıkış")
    if token:
        oturum_sil(token)
    if cerez_kontrol is not None:
        cerez_sil()
    _kurum_veri_state_anahtarlarini_temizle()
    st.session_state.oturum_aktif = False
    st.session_state.aktif_kullanici = "misafir"
    st.session_state.aktif_kullanici_bilgi = {}
    st.session_state.oturum_token = ""
    st.session_state.oturum_bitis = 0
    st.session_state["_cerez_beklemesi_yapildi"] = True
    st.session_state.pop("_oturum_kurum_id", None)
    st.session_state.pop("aktif_kurum_id", None)
    st.session_state.pop("aktif_kurum_kodu", None)
    st.session_state.pop("secili_kurum_kodu", None)
    st.session_state.pop("kullanici_meta", None)
    st.session_state.pop("demo_modu", None)
    st.session_state.pop("demo_kurum_adi", None)
    _yerel_demo_oturum_kodu_sil()
    try:
        if "oturum" in st.query_params:
            del st.query_params["oturum"]
    except Exception:
        pass
    st.query_params.clear()

def oturumu_zorla_kapat(mesaj, log_durumu):
    kullanici = st.session_state.get("aktif_kullanici", "misafir")
    token = st.session_state.get("oturum_token", "")
    giris_logla(kullanici, log_durumu)
    if token:
        oturum_sil(token)
    if cerez_kontrol is not None:
        cerez_sil()
    _kurum_veri_state_anahtarlarini_temizle()
    st.session_state.oturum_aktif = False
    st.session_state.aktif_kullanici = "misafir"
    st.session_state.aktif_kullanici_bilgi = {}
    st.session_state.oturum_token = ""
    st.session_state.oturum_bitis = 0
    st.session_state["_cerez_beklemesi_yapildi"] = True
    st.session_state.pop("_oturum_kurum_id", None)
    st.session_state.pop("aktif_kurum_id", None)
    st.session_state.pop("aktif_kurum_kodu", None)
    st.session_state.pop("secili_kurum_kodu", None)
    st.session_state.pop("kullanici_meta", None)
    st.session_state.pop("demo_modu", None)
    st.session_state.pop("demo_kurum_adi", None)
    st.session_state["oturum_mesaji"] = mesaj
    st.query_params.clear()
    st.rerun()


_tema_paleti = tema_baglamini_hazirla(st, cerez_oku)
tema_stillerini_uygula(st, _tema_paleti)
border_color = _tema_paleti["border_color"]
bg_color = _tema_paleti["bg_color"]
card_bg = _tema_paleti["card_bg"]
sidebar_bg = _tema_paleti["sidebar_bg"]
text_color = _tema_paleti["text_color"]
subtext_color = _tema_paleti["subtext_color"]
accent_color = _tema_paleti["accent_color"]


def silme_onay_kutusu(anahtar):
    return st.checkbox(
        "⚠️ Bu işlemin geri alınamayacağını anlıyorum, silmeyi onaylıyorum.", key=anahtar
    )


ARAYUZ_SAYFA_AYARLARI_ID = "arayuz_sayfa_ayarlari"
SAYFA_GRUPLARI = (
    "🏠 Genel Bakış",
    "📦 Depo & Stok Yönetimi",
    "🛠️ Demirbaş Yönetimi",
    "🏢 Tedarikçi ve Firma Yönetimi",
    "🍲 Üretim & Mutfak",
    "🔥 Kalori Hesaplama Aracı",
    "👥 Sosyal & İnsan Kaynakları",
    "🏷️ Barkod & Etiket Merkezi",
    "🪪 Personel ve PDKS Yönetimi",
    "🚐 Araç ve Rota Takibi Yönetimi",
    "📈 Raporlama & Analiz",
    "🌅 Kritik Uyarı Merkezi & Sabah Brifingi",
    "⚙️ Sistem Ayarları",
)
VARSAYILAN_BASLIK_RENKLERI = ("#F4F4F5", "#10B981", "#94A3B8", "#38BDF8")
SAYFA_VARSAYILAN_BASLIKLARI = {
    "Kurumsal Dashboard & Özet": "Genel Bakış & Operasyonel Özet",
    "Genel Bakış": "Genel Bakış & Operasyonel Özet",
    "Güncel Stok Durumu": "📦 Güncel Depo Envanteri ve Kritik Stoklar",
    "Yeni Mal Alımı / Fatura Ekle": "📝 Yeni Fatura ve Mal Alımı Girişi",
    "Depo Yönetimi": "🏢 Depo ve Kategori Yönetimi",
    "Demirbaş Yönetimi": "🛠️ Aşevi Demirbaş ve Ekipman Yönetimi",
    "QR Kod ile Hızlı Sarfiyat": "📷 QR Kod ile Hızlı Stok Düşümü",
    "Ürün Sil / Düzenle": "🗑️ Sistemden Ürün veya Kayıt Silme",
    "Fire / Zayiat Girişi": "🗑️ Fire / Zayiat Bildirimi",
    "Toplu Stok Düşümü & Sarfiyat": "🔄 Toplu Stok Düşümü ve Kullanılan Ürünler",
    "Günlük Yemek Üretimi & Maliyet Raporu": (
        "🍲 Günlük Yemek Üretimi, Kullanımı ve Tarih Aralığı Takibi"
    ),
    "Hazır Yemek Reçeteleri": "🍲 Hazır Yemek Reçeteleri ve Porsiyon Hesabı",
    "Haftalık Menü Planlama": "📅 Haftalık Menü Planlama ve Malzeme İhtiyaç Listesi",
    "Gıda Güvenliği & Şahit Numune": "🧪 Gıda Güvenliği, Soğuk Zincir & 72 Saat Şahit Numune Defteri",
    "Barkod & Etiket Merkezi": "🏷️ Barkod & QR Kodlu Sefer Tası ve Depo Raf Etiketi Merkezi",
    "Kalori Hesaplama Aracı": "🔥 Reçete ve Kalori Analiz Merkezi",
    "İhtiyaç Sahibi & Yemek Dağıtım Takibi": (
        "👥 İhtiyaç Sahibi ve Yemek Dağıtım Takibi"
    ),
    "Sıcak Yemek Dağıtım Araç ve Sefer Takibi": (
        "🚐 Sıcak Yemek Dağıtım Araç ve Sefer Takibi"
    ),
    "Rota & Teslimat Takibi": (
        "🗺 İhtiyaç Sahibi Haneleri: Rota, Teslimat Teyidi ve Hanehalkı Güncelleme",
    ),
    "Personel & Çalışma Süresi Takibi": "👥 Personel ve Çalışma Süresi Takibi",
    "QR Kodlu PDKS Takibi": "🪪 QR Kodlu PDKS (Giriş / Çıkış & Lokasyon Takibi)",
    "QR ile Giriş/Çıkış Yap": "📲 QR ile Personel Giriş / Çıkış Yap",
    "Kullanım Takibi": "📈 Tüm Sistem Kullanım Logları ve Hareket Arşivi",
    "Denetim İzi (Audit Log)": "🕵️ Gelişmiş Denetim İzi (Audit Log) ve İşlem Geçmişi",
    "Kritik Uyarı Merkezi & Sabah Brifingi": "🌅 Kritik Uyarı Merkezi ve Günlük Sabah Brifingi",
    "Operasyonel Analiz ve Uç Değer Raporları": (
        "📊 Operasyonel Analiz ve Uç Değer Raporları"
    ),
    "Kapsamlı Envanter ve Hareket Raporu": (
        "📋 Kapsamlı Envanter ve Hareket Raporu"
    ),
    "Ürün Birim Fiyatları & Ay Analizi": (
        "💰 Ürün Birim Fiyatları ve Ay Bazlı Maliyet Analizi"
    ),
    "Tedarikçi ve Firma Rehberi": "🏢 Tedarikçi ve Firma Rehberi",
    "Kullanıcı Ayarları": "⚙️ Kullanıcı Yönetimi, Güvenlik ve Yedekleme",
    "Gün Sonu Yönetici Özeti": "🌙 Gün Sonu Yönetici Kapanış Özeti & WhatsApp / E-Posta Bildirimi",
}


def _arayuz_renk_kodu_gecerli_mi(deger):
    return (
        isinstance(deger, str)
        and len(deger) == 7
        and deger[0] == "#"
        and all(karakter in "0123456789abcdefABCDEF" for karakter in deger[1:])
    )


def _arayuz_sayisini_sinirla(deger, varsayilan, en_az, en_cok):
    try:
        sayi = int(deger)
    except (TypeError, ValueError):
        sayi = varsayilan
    return max(en_az, min(sayi, en_cok))


def arayuz_sayfa_ayarlarini_duzenle(veri):
    if not isinstance(veri, dict):
        veri = {}

    sayfalar = {}
    ham_sayfalar = veri.get("sayfalar", {})
    if isinstance(ham_sayfalar, dict):
        for sayfa_id, ham_ayar in ham_sayfalar.items():
            if not isinstance(sayfa_id, str) or not isinstance(ham_ayar, dict):
                continue
            grup = ham_ayar.get("grup")
            renkler = ham_ayar.get("baslik_renkleri")
            if not isinstance(renkler, (list, tuple)) or len(renkler) != 4:
                renkler = VARSAYILAN_BASLIK_RENKLERI
            renkler = tuple(
                renk if _arayuz_renk_kodu_gecerli_mi(renk) else varsayilan
                for renk, varsayilan in zip(renkler, VARSAYILAN_BASLIK_RENKLERI)
            )
            sayfalar[sayfa_id] = {
                "etiket": str(ham_ayar.get("etiket", ""))[:100],
                "baslik_metni": str(ham_ayar.get("baslik_metni", ""))[:160],
                "grup": grup if grup in SAYFA_GRUPLARI else "",
                "sira": _arayuz_sayisini_sinirla(
                    ham_ayar.get("sira", 0), 0, 0, 999
                ),
                "gorunur": bool(ham_ayar.get("gorunur", True)),
                "baslik_renkleri": list(renkler),
                "baslik_puntosu": _arayuz_sayisini_sinirla(
                    ham_ayar.get("baslik_puntosu", 30), 30, 16, 56
                ),
            }

    ozel_sayfalar = []
    ham_ozel_sayfalar = veri.get("ozel_sayfalar", [])
    if isinstance(ham_ozel_sayfalar, list):
        kullanilan_idler = set()
        for ham_sayfa in ham_ozel_sayfalar[:50]:
            if not isinstance(ham_sayfa, dict):
                continue
            sayfa_id = ham_sayfa.get("id")
            if (
                not isinstance(sayfa_id, str)
                or not sayfa_id.startswith("ozel-")
                or not sayfa_id[5:].isalnum()
                or sayfa_id in kullanilan_idler
            ):
                continue
            baslik = str(ham_sayfa.get("baslik", "")).strip()[:100]
            if not baslik:
                continue
            bloklar = []
            ham_bloklar = ham_sayfa.get("bloklar", [])
            if isinstance(ham_bloklar, list):
                for blok in ham_bloklar[:100]:
                    if not isinstance(blok, dict):
                        continue
                    tur = blok.get("tur")
                    metin = blok.get("metin")
                    if tur not in ("baslik", "metin") or not isinstance(metin, str):
                        continue
                    bloklar.append({"tur": tur, "metin": metin[:4000]})
            grup = ham_sayfa.get("grup")
            ozel_sayfalar.append(
                {
                    "id": sayfa_id,
                    "baslik": baslik,
                    "grup": grup if grup in SAYFA_GRUPLARI[:-1] else SAYFA_GRUPLARI[0],
                    "sira": _arayuz_sayisini_sinirla(
                        ham_sayfa.get("sira", 0), 0, 0, 999
                    ),
                    "gorunur": bool(ham_sayfa.get("gorunur", True)),
                    "bloklar": bloklar,
                }
            )
            kullanilan_idler.add(sayfa_id)

    return {"sayfalar": sayfalar, "ozel_sayfalar": ozel_sayfalar}


def arayuz_sayfa_ayarlarini_yukle(okuyucu_fn=None):
    okuyucu = okuyucu_fn or supabase_veri_oku
    ham_veri = okuyucu(ARAYUZ_SAYFA_AYARLARI_ID, {}, kritik=False)
    return arayuz_sayfa_ayarlarini_duzenle(ham_veri)


def arayuz_sayfa_ayarlarini_kaydet(veri, kaydedici_fn=None):
    kaydedici = kaydedici_fn or supabase_veri_kaydet
    temiz_veri = arayuz_sayfa_ayarlarini_duzenle(veri)
    kaydedici(ARAYUZ_SAYFA_AYARLARI_ID, temiz_veri)
    return temiz_veri


def arayuz_sayfa_ayari_al(ayarlar, sayfa_id):
    sayfalar = ayarlar.get("sayfalar", {}) if isinstance(ayarlar, dict) else {}
    ayar = sayfalar.get(sayfa_id, {}) if isinstance(sayfalar, dict) else {}
    renkler = ayar.get("baslik_renkleri", VARSAYILAN_BASLIK_RENKLERI)
    if not isinstance(renkler, (list, tuple)) or len(renkler) != 4:
        renkler = VARSAYILAN_BASLIK_RENKLERI
    temiz_renkler = [
        renk if _arayuz_renk_kodu_gecerli_mi(renk) else varsayilan
        for renk, varsayilan in zip(renkler, VARSAYILAN_BASLIK_RENKLERI)
    ]
    return {
        "etiket": str(ayar.get("etiket", "")),
        "baslik_metni": str(ayar.get("baslik_metni", "")),
        "grup": ayar.get("grup", ""),
        "sira": _arayuz_sayisini_sinirla(ayar.get("sira", 0), 0, 0, 999),
        "gorunur": bool(ayar.get("gorunur", True)),
        "baslik_renkleri": temiz_renkler,
        "baslik_puntosu": _arayuz_sayisini_sinirla(
            ayar.get("baslik_puntosu", 30), 30, 16, 56
        ),
    }


def sayfa_baslik_metnini_al(ayarlar, sayfa_id):
    sayfalar = ayarlar.get("sayfalar", {}) if isinstance(ayarlar, dict) else {}
    sayfa = sayfalar.get(sayfa_id, {}) if isinstance(sayfalar, dict) else {}
    duzenlenmis = str(sayfa.get("baslik_metni", "")).strip()
    return duzenlenmis or SAYFA_VARSAYILAN_BASLIKLARI.get(sayfa_id, sayfa_id)


def admin_sayfa_duzenleyici(
    st,
    gecerli_menuler,
    menu_gorunen_etiketler,
    menu_varsayilan_gruplari,
    menu_varsayilan_siralari,
    supabase_url,
    supabase_key,
    supabase_veri_kaydet,
):
    st.markdown("### 🧩 Kod Yazmadan Sayfa Düzenleyici")
    st.caption(
        "Mevcut iş akışlarının kodunu değiştirmeden sayfa menülerini ve başlık görünümünü "
        "yönetin; özel metin sayfaları oluşturun. Yerleşik sayfalar silinmez, menüden gizlenir. "
        "Python kodu veya HTML çalıştırılamaz."
    )
    arayuz = json.loads(
        json.dumps(st.session_state.arayuz_sayfa_ayarlari, ensure_ascii=False)
    )
    ozel_sayfalar = arayuz["ozel_sayfalar"]
    yerlesik_sayfalar = [
        sayfa_id for sayfa_id in gecerli_menuler
        if not sayfa_id.startswith("ozel-")
    ]
    sayfa_secenekleri = yerlesik_sayfalar + [
        sayfa["id"] for sayfa in ozel_sayfalar
    ]
    gorunen_etiketler = dict(menu_gorunen_etiketler)
    gorunen_etiketler.update(
        {sayfa["id"]: sayfa["baslik"] for sayfa in ozel_sayfalar}
    )
    secici_surumu = hashlib.sha256(
        "|".join(sayfa_secenekleri).encode("utf-8")
    ).hexdigest()[:10]
    secilen_sayfa_id = st.selectbox(
        "Düzenlenecek sayfa",
        sayfa_secenekleri,
        format_func=lambda sayfa_id: gorunen_etiketler.get(sayfa_id, sayfa_id),
        key=f"arayuz_sayfa_sec_{secici_surumu}",
    )
    sayfa_ayari = arayuz_sayfa_ayari_al(arayuz, secilen_sayfa_id)
    ozel_sayfa = next(
        (sayfa for sayfa in ozel_sayfalar if sayfa["id"] == secilen_sayfa_id),
        None,
    )
    varsayilan_grup = (
        sayfa_ayari["grup"]
        or (
            ozel_sayfa["grup"]
            if ozel_sayfa
            else menu_varsayilan_gruplari.get(secilen_sayfa_id, SAYFA_GRUPLARI[0])
        )
    )
    if varsayilan_grup not in SAYFA_GRUPLARI:
        varsayilan_grup = SAYFA_GRUPLARI[0]
    grup_secenekleri = SAYFA_GRUPLARI[:-1] if ozel_sayfa else SAYFA_GRUPLARI
    sayfa_basligi = (
        ozel_sayfa["baslik"] if ozel_sayfa
        else sayfa_baslik_metnini_al(arayuz, secilen_sayfa_id)
    )
    varsayilan_sira = sayfa_ayari["sira"]
    if secilen_sayfa_id not in arayuz["sayfalar"]:
        varsayilan_sira = menu_varsayilan_siralari.get(secilen_sayfa_id, 0)

    with st.form(f"arayuz_sayfa_duzenle_{secilen_sayfa_id}"):
        yeni_menu_etiketi = st.text_input(
            "Menüde görünen sayfa adı",
            value=sayfa_ayari["etiket"] or gorunen_etiketler.get(
                secilen_sayfa_id, secilen_sayfa_id
            ),
            max_chars=100,
        )
        yeni_baslik = st.text_input(
            "Özel sayfanın ana başlığı" if ozel_sayfa else "Sayfa içerik başlığı",
            value=sayfa_basligi,
            max_chars=100 if ozel_sayfa else 160,
        )
        grup_secimi = st.selectbox(
            "Menü grubu",
            grup_secenekleri,
            index=(
                grup_secenekleri.index(varsayilan_grup)
                if varsayilan_grup in grup_secenekleri else 0
            ),
        )
        yeni_sira = st.number_input(
            "Menü sırası (küçük sayı üstte)",
            min_value=0,
            max_value=999,
            value=varsayilan_sira,
            step=1,
        )
        gorunur = st.checkbox(
            "Menüde göster",
            value=sayfa_ayari["gorunur"],
            disabled=secilen_sayfa_id == "Kullanıcı Ayarları",
        )
        yeni_punto = st.slider(
            "Başlık punto boyutu",
            min_value=16,
            max_value=56,
            value=sayfa_ayari["baslik_puntosu"],
            step=1,
        )
        renk_sutunlari = st.columns(4)
        yeni_renkler = []
        renk_adlari = ("Başlangıç rengi", "Yeşil", "Gri", "Mavi")
        for indeks, sutun in enumerate(renk_sutunlari):
            with sutun:
                yeni_renkler.append(
                    st.color_picker(
                        renk_adlari[indeks],
                        value=sayfa_ayari["baslik_renkleri"][indeks],
                    )
                )

        duzenlenmis_bloklar = None
        if ozel_sayfa:
            st.markdown("**Sayfa satırları**")
            st.caption("Satır eklemek için tablo altındaki + düğmesini, silmek için satır seçimini kullanın.")
            blok_tablosu = pd.DataFrame(
                ozel_sayfa["bloklar"], columns=["tur", "metin"]
            )
            duzenlenmis_bloklar = st.data_editor(
                blok_tablosu,
                num_rows="dynamic",
                use_container_width=True,
                hide_index=True,
                column_config={
                    "tur": st.column_config.SelectboxColumn(
                        "Satır türü", options=["baslik", "metin"], required=True
                    ),
                    "metin": st.column_config.TextColumn(
                        "İçerik", width="large", max_chars=4000
                    ),
                },
                key=f"ozel_sayfa_satirlari_{secilen_sayfa_id}",
            )
        kaydet = st.form_submit_button("Sayfa ayarlarını kaydet", type="primary")

    if kaydet:
        if not supabase_url or not supabase_key:
            st.error("Sayfa ayarlarını kalıcı kaydetmek için Supabase bağlantısı gereklidir.")
        else:
            arayuz["sayfalar"][secilen_sayfa_id] = {
                "etiket": yeni_menu_etiketi.strip(),
                "baslik_metni": yeni_baslik.strip(),
                "grup": grup_secimi,
                "sira": int(yeni_sira),
                "gorunur": gorunur,
                "baslik_renkleri": yeni_renkler,
                "baslik_puntosu": yeni_punto,
            }
            if ozel_sayfa:
                ozel_sayfa["baslik"] = yeni_baslik.strip() or "Yeni Sayfa"
                ozel_sayfa["grup"] = grup_secimi
                ozel_sayfa["sira"] = int(yeni_sira)
                ozel_sayfa["gorunur"] = gorunur
                ozel_sayfa["bloklar"] = duzenlenmis_bloklar.to_dict("records")
            st.session_state.arayuz_sayfa_ayarlari = arayuz_sayfa_ayarlarini_kaydet(
                arayuz, supabase_veri_kaydet
            )
            st.success("Sayfa ayarları kaydedildi.")
            st.rerun()

    st.markdown("---")
    with st.form("ozel_sayfa_olustur"):
        st.markdown("**Yeni metin sayfası oluştur**")
        yeni_sayfa_adi = st.text_input(
            "Sayfa adı", max_chars=100, key="yeni_ozel_sayfa_adi"
        )
        yeni_sayfa_grubu = st.selectbox(
            "Sayfa grubu",
            SAYFA_GRUPLARI[:-1],
            key="yeni_ozel_sayfa_grubu",
        )
        olustur = st.form_submit_button("Özel sayfa ekle")
    if olustur:
        if not supabase_url or not supabase_key:
            st.error("Özel sayfa oluşturmak için kalıcı Supabase bağlantısı gereklidir.")
        elif not yeni_sayfa_adi.strip():
            st.error("Özel sayfa için bir ad girin.")
        else:
            yeni_id = f"ozel-{secrets.token_hex(8)}"
            arayuz["ozel_sayfalar"].append(
                {
                    "id": yeni_id,
                    "baslik": yeni_sayfa_adi.strip(),
                    "grup": yeni_sayfa_grubu,
                    "sira": 999,
                    "gorunur": True,
                    "bloklar": [],
                }
            )
            arayuz["sayfalar"][yeni_id] = {
                "etiket": yeni_sayfa_adi.strip(),
                "grup": yeni_sayfa_grubu,
                "sira": 999,
                "gorunur": True,
                "baslik_renkleri": list(VARSAYILAN_BASLIK_RENKLERI),
                "baslik_puntosu": 30,
            }
            st.session_state.arayuz_sayfa_ayarlari = arayuz_sayfa_ayarlarini_kaydet(
                arayuz, supabase_veri_kaydet
            )
            st.success("Özel sayfa oluşturuldu.")
            st.rerun()

    if arayuz["ozel_sayfalar"]:
        with st.form("ozel_sayfa_sil"):
            st.markdown("**Özel sayfa sil**")
            silinecek_id = st.selectbox(
                "Silinecek özel sayfa",
                [sayfa["id"] for sayfa in arayuz["ozel_sayfalar"]],
                format_func=lambda sayfa_id: next(
                    sayfa["baslik"]
                    for sayfa in arayuz["ozel_sayfalar"]
                    if sayfa["id"] == sayfa_id
                ),
            )
            silme_onayi = st.checkbox(
                "Bu özel sayfanın kalıcı olarak silinmesini onaylıyorum."
            )
            sil = st.form_submit_button("Özel sayfayı sil")
        if sil:
            if not silme_onayi:
                st.error("Silmek için önce onay kutusunu işaretleyin.")
            elif not supabase_url or not supabase_key:
                st.error("Sayfa silmek için kalıcı Supabase bağlantısı gereklidir.")
            else:
                arayuz["ozel_sayfalar"] = [
                    sayfa for sayfa in arayuz["ozel_sayfalar"]
                    if sayfa["id"] != silinecek_id
                ]
                arayuz["sayfalar"].pop(silinecek_id, None)
                st.session_state.arayuz_sayfa_ayarlari = arayuz_sayfa_ayarlarini_kaydet(
                    arayuz, supabase_veri_kaydet
                )
                st.success("Özel sayfa silindi.")
                st.rerun()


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

def _sahit_numune_kaydet_wrapper(liste):
    supabase_veri_kaydet("sahit_numune_kayitlari", liste)

def _etiket_gecmisi_kaydet_wrapper(liste):
    supabase_veri_kaydet("etiket_uretim_gecmisi", liste)

def _aksam_ozet_kaydet_wrapper(liste):
    supabase_veri_kaydet("aksam_kapanis_ozetleri", liste)

EK_TEST_VERISI_SAYFA_KOLEKSIYONLARI = {
    "Sıcak Yemek Dağıtım Araç ve Sefer Takibi": [("arac_seferleri", "arac_seferleri", "arac_seferlerini_kaydet", "tum")],
    "İade Edilen Ürünler": [("iade", "kullanim_loglari", "loglari_kaydet", "iade")],
    "Hazır Yemek Reçeteleri": [("yemek_receteleri", "yemek_receteleri", "yemek_receteleri_listesini_kaydet", "tum")],
    "Haftalık Menü Planlama": [("haftalik_menu", "haftalik_menu", "haftalik_menu_kaydet", "tum")],
    "Rota & Teslimat Takibi": [("rota_teslimat", "rota_teslimat", "rota_teslimat_kaydet", "tum")],
    "Denetim İzi (Audit Log)": [("denetim_izi", "denetim_izi", "denetim_izi_kaydet", "tum")],
    "Kritik Uyarı Merkezi & Sabah Brifingi": [("sabah_brifingi_uyarilari", "sabah_brifingi_uyarilari", "sabah_brifingi_kaydet", "tum")],
    "Gıda Güvenliği & Şahit Numune": [("sahit_numuneler", "sahit_numune_kayitlari", "_sahit_numune_kaydet_wrapper", "tum")],
    "Barkod & Etiket Merkezi": [("etiket_gecmisi", "etiket_uretim_gecmisi", "_etiket_gecmisi_kaydet_wrapper", "tum")],
    "Gün Sonu Yönetici Özeti": [("aksam_ozetleri", "aksam_kapanis_ozetleri", "_aksam_ozet_kaydet_wrapper", "tum")],
}

_HARIC_SESSION_LISTELERI = {
    "kalori_sepeti",
    "resmi_tatiller",
    "dashboard_widgets",
}


def dinamik_test_verisi_koleksiyonlarini_al():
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
    for anahtar, deger in st.session_state.items():
        if (
            anahtar.startswith("_")
            or anahtar in _HARIC_SESSION_LISTELERI
            or anahtar in tanimli_state_anahtarlari
            or not isinstance(deger, list)
        ):
            continue
        kaydet_fn_adi = f"{anahtar}_kaydet"
        if kaydet_fn_adi in globals() and callable(globals()[kaydet_fn_adi]):
            okunabilir_ad = anahtar.replace("_", " ").title()
            birlesik[okunabilir_ad] = [(anahtar, anahtar, kaydet_fn_adi, "tum")]

    return birlesik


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


def test_verilerini_temizle(sayfa, secimler):
    _dinamik_fn = globals().get("dinamik_test_verisi_koleksiyonlarini_al")
    sayfa_koleksiyonlari = (
        _dinamik_fn() if callable(_dinamik_fn) else test_verisi_sayfa_koleksiyonlari()
    )
    if sayfa not in sayfa_koleksiyonlari:
        raise ValueError("Test verisi temizliği için geçersiz sayfa seçildi.")

    silinen_sayisi = 0
    silinen_kayitlar_toplami = []
    silinen_arsiv_kayitlari = []
    girisler = st.session_state.get("girisler", [])

    for koleksiyon, state_key, kaydet_fonksiyonu, kapsam in sayfa_koleksiyonlari[sayfa]:
        secilen_indeksler = {str(indeks) for indeks in secimler.get(koleksiyon, [])}
        kayitlar = st.session_state.get(state_key, [])
        yeni_kayitlar = []
        degisti = False
        for indeks, kayit in enumerate(kayitlar):
            silinebilir = test_verisi_kayit_uygun_mu(kayit, kapsam, girisler)
            if str(indeks) in secilen_indeksler and silinebilir:
                silinen_sayisi += 1
                degisti = True
                if koleksiyon == "yemek_arsivi":
                    silinen_arsiv_kayitlari.append(kayit)
                    silinen_kayitlar_toplami.append(kayit)
                elif koleksiyon == "yemek_kullanim":
                    if not any(
                        _uretim_kayitlari_ayni_islem_mi(a, kayit)
                        for a in silinen_arsiv_kayitlari
                    ):
                        silinen_kayitlar_toplami.append(kayit)
                elif state_key != "girisler":
                    silinen_kayitlar_toplami.append(kayit)
            else:
                yeni_kayitlar.append(kayit)
        if degisti:
            if state_key == "depolar":
                st.session_state["depolar"] = yeni_kayitlar
                depoları_kaydet(yeni_kayitlar)
            elif state_key == "kategoriler":
                st.session_state["kategoriler"] = yeni_kayitlar
                supabase_veri_kaydet("kategoriler_listesi", yeni_kayitlar)
            else:
                st.session_state[state_key] = yeni_kayitlar
                kaydet_fn = globals().get(kaydet_fonksiyonu)
                if callable(kaydet_fn):
                    kaydet_fn(yeni_kayitlar)
                    
    if silinen_kayitlar_toplami and st.session_state.get("girisler"):
        from src.veri_yonetimi import test_silme_stoku_iade_et as _test_silme_stoku_iade_et

        guncel_girisler, _ = _test_silme_stoku_iade_et(
            st.session_state["girisler"], silinen_kayitlar_toplami
        )
        st.session_state["girisler"] = guncel_girisler
        verileri_kaydet(guncel_girisler)

    return silinen_sayisi


if "kalori_sepeti" not in st.session_state:
    st.session_state.kalori_sepeti = []
if "kullanicilar" not in st.session_state:
    st.session_state.kullanicilar = _kurum_icin_kullanicilari_getir(_aktif_kurum_kodu())

if "hatali_giris_sayisi" not in st.session_state:
    st.session_state.hatali_giris_sayisi = 0
if "kilitlenme_bitis_zamani" not in st.session_state:
    st.session_state.kilitlenme_bitis_zamani = 0

kilit_cerez = cerez_oku("kilit_zamani")
if kilit_cerez:
    try:
        kilit_zamani = float(kilit_cerez)
        if kilit_zamani > time.time():
            st.session_state.kilitlenme_bitis_zamani = kilit_zamani
        else:
            cerez_sil("kilit_zamani")
    except Exception:
        cerez_sil("kilit_zamani")

query_params = st.query_params

for _eski in ("auth", "user"):
    if _eski in query_params:
        del query_params[_eski]

if "oturum_aktif" not in st.session_state:
    st.session_state.oturum_aktif = False
    st.session_state.aktif_kullanici = "misafir"
for _anahtar, _deger in (("oturum_token", ""), ("oturum_bitis", 0)):
    if _anahtar not in st.session_state:
        st.session_state[_anahtar] = _deger

if not st.session_state.oturum_aktif:
    if "token" in st.query_params:
        del st.query_params["token"]

    aday_token = cerez_oku() if cerez_kontrol is not None else ""
    _oturum_cerezi_hazir = bool(aday_token) or cerez_okuma_hazir()

    _cerez_demo_kod = ""
    if aday_token.startswith("DEMO_OTURUM:"):
        _cerez_demo_kod = aday_token.split(":", 1)[1].strip().upper()
        aday_token = ""

    _qp_oturum_token = str(st.query_params.get("oturum", "") or "").strip()
    if not aday_token and _qp_oturum_token:
        aday_token = _qp_oturum_token

    _qp_demo_kod = str(st.query_params.get("demo", "")).strip().upper() or _cerez_demo_kod or _yerel_demo_oturum_kodu_oku()
    if (
        not aday_token
        and not _qp_demo_kod
        and not _oturum_cerezi_hazir
        and not st.session_state.get("_cerez_beklemesi_yapildi")
    ):        
        _cerez_okuma_deneme = int(st.session_state.get("_cerez_okuma_deneme", 0))
        if _cerez_okuma_deneme < 6:
            st.session_state["_cerez_okuma_deneme"] = _cerez_okuma_deneme + 1
            st.info("Oturumunuz kontrol ediliyor...")
            time.sleep(0.25)
            st.rerun()
        st.session_state["_cerez_beklemesi_yapildi"] = True
    elif _oturum_cerezi_hazir:
        st.session_state.pop("_cerez_okuma_deneme", None)

    if _qp_demo_kod.startswith("DEMO-"):
        d_gecerli, _d_mesaj, d_kayit = demo_erisim_kodu_dogrula(_qp_demo_kod)
        if d_gecerli:
            _demo_kurum_id = _kurum_kodu_normalize(
                d_kayit.get("kurum_id") or "demo-kurum"
            )
            st.session_state.oturum_aktif = True
            st.session_state.aktif_kullanici = "demo_yonetici"
            st.session_state.aktif_kullanici_bilgi = {
                "rol": "admin",
                "kurum_id": _demo_kurum_id,
            }
            st.session_state["demo_modu"] = True
            st.session_state["demo_kurum_adi"] = d_kayit.get("kurum_adi", "Demo Kurum")
            st.session_state["aktif_kurum_id"] = _demo_kurum_id
            st.session_state["aktif_kurum_adi"] = str(d_kayit.get("kurum_adi") or "Demo Kurum").strip()
            st.session_state["aktif_kurum_il"] = str(d_kayit.get("il_ilce") or "ERZURUM / AZİZİYE").strip().upper()
            st.session_state["aktif_kurum_kodu"] = _demo_kurum_id
            st.session_state["secili_kurum_kodu"] = _demo_kurum_id
            st.session_state["_oturum_kurum_id"] = _demo_kurum_id
            st.session_state["kullanici_meta"] = {
                "kurum_id": _demo_kurum_id,
                "rol": "admin",
            }
            st.session_state.oturum_token = "demo-oturum-token"
            st.session_state.oturum_bitis = time.time() + 7200
            st.session_state["son_etkinlik"] = time.time()
            st.query_params["demo"] = _qp_demo_kod
            if _demo_kurum_id != "aziziye-asevi":
                st.query_params["kurum"] = _demo_kurum_id
            _yerel_demo_oturum_kodu_yaz(_qp_demo_kod)
            aday_token = ""
            demo_oturumunu_yukle(st.session_state, sifirla=True)
            try:
                from src.yerel_db import yerel_ham_oku

                _d_durum, _d_receteler = yerel_ham_oku(f"demo_receteler_{_demo_kurum_id}")
                if _d_durum == "ok" and isinstance(_d_receteler, list) and _d_receteler:
                    st.session_state["yemek_receteleri"] = _d_receteler
                    st.session_state["_demo_recete_diskten_yuklendi"] = True
            except Exception:
                pass

    if not aday_token:
        aday_token = str(st.query_params.get("oturum", "") or "").strip()
    if aday_token:
        kayit = oturum_dogrula(aday_token)
        if isinstance(kayit, dict) and kayit.get("kullanici"):
            _qp_kurum = str(st.query_params.get("kurum", "")).strip().lower()
            _etkin_kurum = _kurum_kodu_normalize(
                kayit.get("kurum_id")
                or _qp_kurum
                or st.session_state.get("aktif_kurum_id")
                or "aziziye-asevi"
            )
            _kurum_k_sozluk = _kurum_icin_kullanicilari_getir(_etkin_kurum)
            if isinstance(_kurum_k_sozluk, dict) and _kurum_k_sozluk:
                st.session_state.kullanicilar = _kurum_k_sozluk

            _k_adi_cerez = str(kayit["kullanici"]).strip()
            if _k_adi_cerez not in st.session_state.kullanicilar and isinstance(st.session_state.kullanicilar, dict):
                _eslesen_cerez = next(
                    (k for k in st.session_state.kullanicilar.keys() if str(k).strip().lower() == _k_adi_cerez.lower()),
                    None,
                )
                if _eslesen_cerez:
                    _k_adi_cerez = _eslesen_cerez

            if _k_adi_cerez in st.session_state.kullanicilar:
                _k_bilgi = st.session_state.kullanicilar.get(_k_adi_cerez, {})
                if not isinstance(_k_bilgi, dict):
                    _k_bilgi = {}
                _rol_cerez = _normal_rol(
                    _k_bilgi.get("rol")
                    or _k_bilgi.get("tip")
                    or ("admin" if _k_adi_cerez.lower() == "admin" else "kullanici")
                )
                _k_bilgi = {**_k_bilgi, "rol": _rol_cerez, "kurum_id": _etkin_kurum}
                st.session_state.kullanicilar[_k_adi_cerez] = _k_bilgi

                st.session_state.oturum_aktif = True
                st.session_state.aktif_kullanici = _k_adi_cerez
                st.session_state.aktif_kullanici_bilgi = _k_bilgi
                st.session_state.oturum_token = aday_token
                st.session_state.oturum_bitis = kayit.get("bitis", time.time() + OTURUM_SURESI_SN)
                st.session_state["son_etkinlik"] = time.time()
                st.session_state["_oturum_son_dogrulama"] = time.time()
                st.session_state["aktif_kurum_id"] = _etkin_kurum
                st.session_state["aktif_kurum_kodu"] = _etkin_kurum
                st.session_state["secili_kurum_kodu"] = _etkin_kurum
                st.session_state["_oturum_kurum_id"] = _etkin_kurum
                st.session_state["kullanici_meta"] = {
                    "kurum_id": _etkin_kurum,
                    "rol": _rol_cerez,
                }
                if _etkin_kurum != "aziziye-asevi":
                    st.query_params["kurum"] = _etkin_kurum

if st.session_state.oturum_aktif and not st.session_state.get("demo_modu", False):
    _aktif_k_kontrol = str(st.session_state.get("aktif_kullanici") or "").strip()
    if (
        not st.session_state.oturum_token
        or not _aktif_k_kontrol
        or _aktif_k_kontrol == "misafir"
        or time.time() > st.session_state.oturum_bitis
    ):
        if st.session_state.oturum_token:
            oturum_sil(st.session_state.oturum_token)
        st.session_state.oturum_aktif = False
        st.session_state.aktif_kullanici = "misafir"
        st.session_state.aktif_kullanici_bilgi = {}
        st.session_state.oturum_token = ""
        if "token" in st.query_params:
            del st.query_params["token"]
    elif _aktif_k_kontrol not in st.session_state.kullanicilar:
        _yenilenen_k = _kurum_icin_kullanicilari_getir(_aktif_kurum_kodu())
        if isinstance(_yenilenen_k, dict) and _aktif_k_kontrol in _yenilenen_k:
            st.session_state.kullanicilar = _yenilenen_k
        elif not isinstance(st.session_state.get("aktif_kullanici_bilgi"), dict) or not st.session_state.get("aktif_kullanici_bilgi"):
            if st.session_state.oturum_token:
                oturum_sil(st.session_state.oturum_token)
            st.session_state.oturum_aktif = False
            st.session_state.aktif_kullanici = "misafir"
            st.session_state.aktif_kullanici_bilgi = {}
            st.session_state.oturum_token = ""

if st.session_state.oturum_aktif:
    _simdi = time.time()
    if _simdi - st.session_state.get("son_etkinlik", _simdi) > bosta_kalma_suresi_sn():
        oturumu_zorla_kapat(
            "Uzun süre işlem yapılmadığı için oturumunuz güvenlik nedeniyle kapatıldı. Lütfen yeniden giriş yapın.",
            "boşta kalma nedeniyle oturum kapandı",
        )
    else:
        st.session_state["son_etkinlik"] = _simdi

if st.session_state.oturum_aktif and not st.session_state.get("demo_modu", False) and SUPABASE_URL and SUPABASE_KEY:
    _simdi = time.time()
    if _simdi - st.session_state.get("_oturum_son_dogrulama", 0) > OTURUM_DOGRULAMA_ARALIGI_SN:
        st.session_state["_oturum_son_dogrulama"] = _simdi
        _oturum_anahtari = _izole_kayit_id("aktif_oturumlar")
        _d, _oturumlar = _supabase_ham_oku(_oturum_anahtari)
        if _d == "yok" and _oturum_anahtari != "aktif_oturumlar":
            _d, _oturumlar = _supabase_ham_oku("aktif_oturumlar")
        if _d in ("ok", "yok"):
            _mevcut_hash = _token_hashle(st.session_state.oturum_token)
            _kayit = (_oturumlar or {}).get(_mevcut_hash) if isinstance(_oturumlar, dict) else None
            if not _kayit or _kayit.get("bitis", 0) <= _simdi:
                oturumu_zorla_kapat(
                    "Hesabınızla başka bir cihazdan oturum açıldığı veya oturumunuz sonlandırıldığı için çıkış yapıldı. Lütfen yeniden giriş yapın.",
                    "başka cihazdan giriş veya sunucu oturum sonlandırma",
                )
        if st.session_state.oturum_aktif:
            _aktif_k_kodu = _aktif_kurum_kodu()
            _guncel_k_sozluk = _kurum_icin_kullanicilari_getir(_aktif_k_kodu)
            if isinstance(_guncel_k_sozluk, dict) and _guncel_k_sozluk:
                _aktif_k_adi = st.session_state.get("aktif_kullanici", "")
                if (
                    st.session_state.get("_sifre_degisimi_tamamlandi_kullanici") == _aktif_k_adi
                    and isinstance(_guncel_k_sozluk.get(_aktif_k_adi), dict)
                ):
                    _guncel_k_sozluk[_aktif_k_adi].pop("sifre_degistirilmeli", None)
                    _mevcut_hash = (
                        (st.session_state.get("kullanicilar") or {})
                        .get(_aktif_k_adi, {})
                        .get("sifre")
                    )
                    if _mevcut_hash:
                        _guncel_k_sozluk[_aktif_k_adi]["sifre"] = _mevcut_hash                        
                st.session_state.kullanicilar = _guncel_k_sozluk
                if _aktif_k_adi in _guncel_k_sozluk:
                    _guncel_bilgi = dict(_guncel_k_sozluk[_aktif_k_adi])
                    _guncel_bilgi["rol"] = _normal_rol(_guncel_bilgi.get("rol") or _guncel_bilgi.get("tip"))
                    st.session_state.aktif_kullanici_bilgi = _guncel_bilgi
                else:
                    oturumu_zorla_kapat(
                        "Hesabınız bulunamadı. Lütfen yöneticiyle iletişime geçin.",
                        "hesap silinmiş, oturum kapandı",
                    )

_bekleyen_cerez = st.session_state.pop("_bekleyen_cerez_token", "")
if (
    _bekleyen_cerez
    and st.session_state.get("oturum_aktif")
    and _bekleyen_cerez == st.session_state.get("oturum_token")
):
    cerez_yaz(_bekleyen_cerez)

if str(st.query_params.get("pdks_kiosk", "")).strip().lower() in ("1", "true", "evet"):
    from src.pdks_ui import pdks_bagimsiz_kiosk_ekrani_goster

    _kiosk_kurum = _kurum_kodu_normalize(
        str(st.query_params.get("kurum", "")).strip()
        or _aktif_kurum_kodu()
        or "aziziye-asevi"
    )
    pdks_bagimsiz_kiosk_ekrani_goster(varsayilan_kurum=_kiosk_kurum)
    st.stop()
    
if st.session_state.oturum_aktif:
    if "arayuz_sayfa_ayarlari" not in st.session_state:
        st.session_state.arayuz_sayfa_ayarlari = arayuz_sayfa_ayarlarini_yukle()
    if st.session_state.get("demo_modu", False):
        demo_oturumunu_yukle(st.session_state)
    if "girisler" not in st.session_state:
        st.session_state.girisler = idleri_benzersiz_yap(verileri_yukle(), "FAT-")
    if "kullanim_loglari" not in st.session_state:
        st.session_state.kullanim_loglari = loglari_yukle()
    if "silinen_urun_loglari" not in st.session_state:
        st.session_state.silinen_urun_loglari = silinen_urun_loglarini_yukle()
    if "ihtiyac_sahipleri" not in st.session_state:
        st.session_state.ihtiyac_sahipleri = idleri_benzersiz_yap(ihtiyac_sahiplerini_yukle(), "IHT-")
    if "dagitim_loglari" not in st.session_state:
        st.session_state.dagitim_loglari = idleri_benzersiz_yap(dagitim_loglarini_yukle(), "DAG-")
    if "personeller" not in st.session_state:
        st.session_state.personeller = idleri_benzersiz_yap(personelleri_yukle(), "PER-")
    if "personel_izinleri" not in st.session_state:
        st.session_state.personel_izinleri = idleri_benzersiz_yap(personel_izinlerini_yukle(), "IZN-")
        eski_izinleri_tasi()
    if "resmi_tatiller" not in st.session_state:
        st.session_state.resmi_tatiller = resmi_tatilleri_yukle()
    if "yemek_uretim_arsivi" not in st.session_state:
        st.session_state.yemek_uretim_arsivi = yemek_uretim_arsivini_yukle()
    if "depolar" not in st.session_state:
        st.session_state.depolar = depoları_yukle()
    if "demirbaslar" not in st.session_state:
        st.session_state.demirbaslar = idleri_benzersiz_yap(demirbasları_yukle(), "DEM-")
    if "tedarikciler" not in st.session_state:
        st.session_state.tedarikciler = tedarikcileri_yukle()
    if "arac_seferleri" not in st.session_state:
        st.session_state.arac_seferleri = idleri_benzersiz_yap(arac_seferlerini_yukle(), "SFR-")
    if "haftalik_menu" not in st.session_state:
        st.session_state.haftalik_menu = idleri_benzersiz_yap(haftalik_menu_yukle(), "HMN-")
    if "rota_teslimat" not in st.session_state:
        st.session_state.rota_teslimat = idleri_benzersiz_yap(rota_teslimat_yukle(), "RTS-")
    if "denetim_izi" not in st.session_state:
        st.session_state.denetim_izi = idleri_benzersiz_yap(denetim_izi_yukle(), "DNT-")
    if "sabah_brifingi_uyarilari" not in st.session_state:
        st.session_state.sabah_brifingi_uyarilari = idleri_benzersiz_yap(sabah_brifingi_yukle(), "BRF-")
    if "kritik_seviyeler" not in st.session_state:
        st.session_state.kritik_seviyeler = kritik_seviyeleri_yukle()
    if "personel_silme_mesaji" not in st.session_state:
        st.session_state.personel_silme_mesaji = ""
    if "dagitim_silme_mesaji" not in st.session_state:
        st.session_state.dagitim_silme_mesaji = ""
    if "dashboard_widgets" not in st.session_state:
        st.session_state.dashboard_widgets = widgetlari_yukle()
    if not st.session_state.get("_otomatik_rapor_kontrol_edildi"):
        st.session_state["_otomatik_rapor_kontrol_edildi"] = True
        try:
            _simdi_tr = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Istanbul"))
        except Exception:
            _simdi_tr = datetime.datetime.now()
        _bugun_str = _simdi_tr.strftime("%Y-%m-%d")
        _resmi_tatil_mi = any(
            str(t.get("tarih", ""))[:10] == _bugun_str
            for t in st.session_state.get("resmi_tatiller", [])
        )
        from src.lisans_yonetimi import modul_erisimi_var_mi

        if modul_erisimi_var_mi(
            aktif_kurum_lisans_durumu_getir(),
            "otomatik_rapor",
        ):
            zamanlanmis_rapor_maili_gonder(
                simdi=_simdi_tr,
                resmi_tatil=_resmi_tatil_mi,
                rapor_sahiplen=_rapor_sahiplen,
                rapor_geri_al=_rapor_geri_al,
                rapor_icerigi_olustur=_rapor_icerigi_olustur,
                smtp_gonder=_smtp_gonder_senkron,
                log=log,
                rapor_gonderim_tamamlandi=_rapor_gonderim_tamamlandi,
            )

gecerli_menuler = [
    "Kurumsal Dashboard & Özet",
    "Güncel Stok Durumu",
    "Yeni Mal Alımı / Fatura Ekle",
    "QR Kod ile Hızlı Sarfiyat",
    "Ürün Sil / Düzenle",
    "Fire / Zayiat Girişi",
    "Toplu Stok Düşümü & Sarfiyat",
    "Ürün Birim Fiyatları & Ay Analizi",
    "Günlük Yemek Üretimi & Maliyet Raporu",
    "Hazır Yemek Reçeteleri",
    "Haftalık Menü Planlama",
    "Gıda Güvenliği & Şahit Numune",
    "Barkod & Etiket Merkezi",
    "Kalori Hesaplama Aracı",
    "İhtiyaç Sahibi & Yemek Dağıtım Takibi",
    "Sıcak Yemek Dağıtım Araç ve Sefer Takibi",
    "Rota & Teslimat Takibi",
    "Personel & Çalışma Süresi Takibi",
    "QR Kodlu PDKS Takibi",
    "QR ile Giriş/Çıkış Yap",
    "Kullanım Takibi",
    "Denetim İzi (Audit Log)",
    "Kritik Uyarı Merkezi & Sabah Brifingi",
    "Operasyonel Analiz ve Uç Değer Raporları",
    "Kapsamlı Envanter ve Hareket Raporu",
    "Depo Yönetimi",
    "Demirbaş Yönetimi",
    "Tedarikçi ve Firma Rehberi",
    "Kullanıcı Ayarları",
    "SaaS Lisans & Müşteri Yönetimi",
    "Gün Sonu Yönetici Özeti",
]
_arayuz_sayfa_ayarlari = st.session_state.get(
    "arayuz_sayfa_ayarlari",
    {"sayfalar": {}, "ozel_sayfalar": []},
)
gecerli_menuler.extend(
    sayfa["id"]
    for sayfa in _arayuz_sayfa_ayarlari["ozel_sayfalar"]
    if sayfa["gorunur"]
)

if "aktif_menu" not in st.session_state:
    st.session_state.aktif_menu = "Kurumsal Dashboard & Özet"

_query_menu = query_params.get("menu", "")
if _query_menu in gecerli_menuler:
    st.session_state.aktif_menu = _query_menu
elif st.session_state.aktif_menu not in gecerli_menuler:
    st.session_state.aktif_menu = "Kurumsal Dashboard & Özet"

_aktif_menu_ayari = arayuz_sayfa_ayari_al(
    _arayuz_sayfa_ayarlari,
    st.session_state.aktif_menu,
)
if not _aktif_menu_ayari["gorunur"]:
    st.session_state.aktif_menu = "Kurumsal Dashboard & Özet"
    st.query_params["menu"] = "Kurumsal Dashboard & Özet"

if st.session_state.get("oturum_aktif"):
    _url_pdks_token = str(st.query_params.get("pdks_token", "")).strip()
    if _url_pdks_token:
        st.session_state["bekleyen_pdks_token"] = _url_pdks_token
        _url_pdks_nokta = str(st.query_params.get("pdks_nokta", "")).strip()
        if _url_pdks_nokta:
            st.session_state["bekleyen_pdks_nokta"] = _url_pdks_nokta
    if st.session_state.get("bekleyen_pdks_token") and st.session_state.aktif_menu != "QR ile Giriş/Çıkış Yap":
        st.session_state.aktif_menu = "QR ile Giriş/Çıkış Yap"
        st.query_params["menu"] = "QR ile Giriş/Çıkış Yap"

if "silme_mesaji" not in st.session_state:
    st.session_state.silme_mesaji = ""
if "kisi_silme_mesaji" not in st.session_state:
    st.session_state.kisi_silme_mesaji = ""


# =========================================================================
# ZORUNLU ŞİFRE DEĞİŞİMİ
# =========================================================================
_aktif_k_adi_zs = st.session_state.get("aktif_kullanici", "misafir")
_aktif_kb = st.session_state.get("kullanicilar", {}).get(_aktif_k_adi_zs, {})
if not isinstance(_aktif_kb, dict):
    _aktif_kb = {}
_sifre_kapisi_atla = (
    st.session_state.get("demo_modu", False)
    or st.session_state.get("_sifre_degisimi_tamamlandi_kullanici") == _aktif_k_adi_zs
)
if (
    st.session_state.get("oturum_aktif", False)
    and _aktif_k_adi_zs != "misafir"
    and not _sifre_kapisi_atla
    and (
        _aktif_kb.get("sifre_degistirilmeli")
        or _aktif_kb.get("sifre", "") in ESKI_VARSAYILAN_HASHLER
    )
):
    _z1, _z2, _z3 = st.columns([1, 1.6, 1])
    with _z2:
        st.markdown("### 🔐 Şifrenizi değiştirmeniz gerekiyor")
        st.info(
            "Güvenlik nedeniyle devam etmeden önce yeni bir şifre belirlemelisiniz "
            "(en az 10 karakter, en az bir harf ve bir rakam)."
        )
        with st.form("zorunlu_sifre_formu"):
            z_yeni1 = st.text_input("Yeni Şifre", type="password")
            z_yeni2 = st.text_input("Yeni Şifre (Tekrar)", type="password")
            z_kaydet = st.form_submit_button("Şifreyi Kaydet", use_container_width=True)
            if z_kaydet:
                z_hata = sifre_politika_hatasi(z_yeni1)
                if z_hata:
                    st.error(z_hata)
                elif z_yeni1 != z_yeni2:
                    st.error("Şifreler aynı değil.")
                elif sifre_dogrula(z_yeni1, _aktif_kb.get("sifre", "")):
                    st.error("Yeni şifre eskisiyle aynı olamaz.")
                else:
                    sifre_degistir(
                        _aktif_k_adi_zs, z_yeni1,
                        haric_token=st.session_state.oturum_token,
                    )
                    st.success("Şifreniz güncellendi.")
                    st.rerun()
        if st.button("Oturumu Kapat", key="zorunlu_cikis_btn"):
            oturumu_kapat()
            st.rerun()
    st.stop()


# =========================================================================
# ANA UYGULAMA İÇERİĞİ / GİRİŞ EKRANI
# =========================================================================
if not st.session_state.oturum_aktif:
    _qp_pdks_token = str(st.query_params.get("pdks_token", "")).strip()
    _qp_pdks_kiosk = str(st.query_params.get("pdks_kiosk", "")).strip()
    _qp_kurum_kodu = _kurum_kodu_normalize(
        str(st.query_params.get("kurum", "")).strip()
        or secret_deger("KURUM_ID", "aziziye-asevi")
        or "aziziye-asevi"
    )
    if _qp_pdks_token:
        st.session_state["bekleyen_pdks_token"] = _qp_pdks_token
        st.session_state["bekleyen_pdks_nokta"] = (
            str(st.query_params.get("pdks_nokta", "Ana Giriş")).strip() or "Ana Giriş"
        )
        st.info("📲 Kiosk QR kodu algılandı. Giriş / çıkış işleminizi tamamlamak için kullanıcı adı ve şifrenizle oturum açın.")
    if _qp_pdks_kiosk in ("1", "true", "evet"):
        from src.pdks_ui import pdks_bagimsiz_kiosk_ekrani_goster
        pdks_bagimsiz_kiosk_ekrani_goster(varsayilan_kurum=_qp_kurum_kodu)
        st.stop()        
    login_sayfasi_stillerini_uygula(
        accent_color=accent_color,
        card_bg=card_bg,
        border_color=border_color,
        text_color=text_color,
        subtext_color=subtext_color
    )
    st.markdown(
        """
        <style>
            [data-testid="stMainBlockContainer"] {
                max-width: 100% !important;
                padding-left: 2.5rem !important;
                padding-right: 2.5rem !important;
            }
            .st-key-login-layout {
                max-width: 1560px !important;
                width: 100% !important;
                margin: 0 auto !important;
            }
            .login-hero, .login-feature-grid {
                max-width: 100% !important;
                width: 100% !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
    login_layout = st.container(key="login-layout")
    login_left, login_right = login_layout.columns([1.45, 1], gap="large")

    with login_left:
        st.markdown(
            """
            <section class="login-hero">
                <div class="login-eyebrow" style="display:inline-flex;align-items:center;gap:8px;">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none"><path d="M12 2L4 5.5V11.5C4 16.8 7.4 21.6 12 23C16.6 21.6 20 16.8 20 11.5V5.5L12 2Z" fill="rgba(16,185,129,0.22)" stroke="#10b981" stroke-width="2" stroke-linejoin="round"/><path d="M9 12.2L11 14.2L15.2 10" stroke="#fbbf24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    <span>AŞEVİ OTOMASYONU</span>
                </div>
                <div style="display:flex;align-items:center;gap:16px;margin:10px 0 8px 0;">
                    <div style="width:58px;height:58px;min-width:58px;border-radius:16px;background:radial-gradient(circle at 30% 25%,rgba(16,185,129,0.28),rgba(15,23,42,0.96) 75%);border:1px solid rgba(16,185,129,0.48);box-shadow:0 0 26px rgba(16,185,129,0.24),inset 0 1px 0 rgba(251,191,36,0.25);display:flex;align-items:center;justify-content:center;">
                        <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
                            <defs>
                                <linearGradient id="aziziyeCrestGrad" x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse">
                                    <stop offset="0%" stop-color="#34d399"/>
                                    <stop offset="55%" stop-color="#10b981"/>
                                    <stop offset="100%" stop-color="#fbbf24"/>
                                </linearGradient>
                            </defs>
                            <path d="M16 3L6 7.2V14.8C6 21.4 10.3 27.3 16 29C21.7 27.3 26 21.4 26 14.8V7.2L16 3Z" fill="rgba(16,185,129,0.14)" stroke="url(#aziziyeCrestGrad)" stroke-width="1.8" stroke-linejoin="round"/>
                            <path d="M10.5 16.5H21.5C21.5 19.6 19 22 16 22C13 22 10.5 19.6 10.5 16.5Z" fill="rgba(251,191,36,0.24)" stroke="#fbbf24" stroke-width="1.6" stroke-linejoin="round"/>
                            <path d="M9.5 16.5H22.5" stroke="#34d399" stroke-width="1.8" stroke-linecap="round"/>
                            <path d="M13.2 13.5C13.2 12.2 14.2 11.8 14.2 10.6M16 13.2C16 11.8 17 11.4 17 10M18.8 13.5C18.8 12.2 19.8 11.8 19.8 10.6" stroke="#fde68a" stroke-width="1.5" stroke-linecap="round"/>
                        </svg>
                    </div>
                    <div>
                        <h1 style="margin:0;line-height:1.12;">sefa<span class="login-brand-accent">asevi</span></h1>
                        <h3 style="margin:4px 0 0 0;">Yönetim &amp; Takip Sistemi</h3>
                    </div>
                </div>
                <p>Stok girişinden yemek dağıtımına, fire takibinden personel
                yönetimine kadar tüm süreçler tek panelde. Sadece giriş yapın,
                gerisini sistem halletsin.</p>
            </section>
            <section class="login-feature-grid">
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(16,185,129,0.14);border-color:rgba(16,185,129,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>
                            </div>
                            <span class="login-feature-badge">FIFO &amp; Parti</span>
                        </div>
                        <h4>Stok Yönetimi</h4>
                        <p>Fatura bazlı giriş, anlık kalan bakiye ve kritik eşik uyarıları</p>
                    </div>
                    <div class="login-feature-footer">Otomatik SKT &amp; Depo Takibi</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(251,191,36,0.14);border-color:rgba(251,191,36,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16a1 1 0 0 1 1 1v2a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6v-2a1 1 0 0 1 1-1Z"/><path d="M8 7c0-1.5 1-2 1-3.5"/><path d="M12 7c0-1.5 1-2 1-3.5"/><path d="M16 7c0-1.5 1-2 1-3.5"/></svg>
                            </div>
                            <span class="login-feature-badge">BOM &amp; Kalori</span>
                        </div>
                        <h4>Yemek Üretimi</h4>
                        <p>Kişi başı maliyet, kalori hesabı, alerjen uyarısı ve kap etiketi</p>
                    </div>
                    <div class="login-feature-footer">Dinamik Reçete &amp; Üretim Fişi</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(244,63,94,0.14);border-color:rgba(244,63,94,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#f43f5e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                            </div>
                            <span class="login-feature-badge">Kayıp Analizi</span>
                        </div>
                        <h4>Fire &amp; Zayiat</h4>
                        <p>Parti bazlı fire tutarı, depolama kaybı ve kök neden analizi</p>
                    </div>
                    <div class="login-feature-footer">Maliyet Etki &amp; Denetim İzi</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(56,189,248,0.14);border-color:rgba(56,189,248,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3z"/><path d="M17 17h4v4h-4z"/><path d="M21 14v.01"/></svg>
                            </div>
                            <span class="login-feature-badge">Anlık Barkod</span>
                        </div>
                        <h4>QR Sarfiyat</h4>
                        <p>Kamera ile hızlı düşüm, açık paket kontrolü ve etiket basımı</p>
                    </div>
                    <div class="login-feature-footer">Tek Dokunuşla Stok Düşümü</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(168,85,247,0.14);border-color:rgba(168,85,247,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#a855f7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
                            </div>
                            <span class="login-feature-badge">İK &amp; Rota</span>
                        </div>
                        <h4>Personel &amp; Dağıtım</h4>
                        <p>İzin, mesai süresi, demirbaş zimmeti ve sıcak yemek sefer takibi</p>
                    </div>
                    <div class="login-feature-footer">Hane Teslimat &amp; Araç Kaydı</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(52,211,153,0.14);border-color:rgba(52,211,153,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
                            </div>
                            <span class="login-feature-badge">Otomasyon</span>
                        </div>
                        <h4>Raporlama</h4>
                        <p>Günlük, haftalık ve aylık otomatik e-posta raporları ve KPI analizi</p>
                    </div>
                    <div class="login-feature-footer">Excel &amp; PDF Dışa Aktarım</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(14,165,233,0.14);border-color:rgba(14,165,233,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0ea5e9" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M15 8h2"/><path d="M15 12h2"/><path d="M7 16h10"/></svg>
                            </div>
                            <span class="login-feature-badge">Canlı Kiosk &amp; GPS</span>
                        </div>
                        <h4>QR Kodlu PDKS</h4>
                        <p>Dinamik QR kod, GPS/IP konum doğrulama ve tek cihaz kilidi ile giriş-çıkış</p>
                    </div>
                    <div class="login-feature-footer">Anlık Mesai &amp; Cihaz Onayı</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(245,158,11,0.14);border-color:rgba(245,158,11,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>
                            </div>
                            <span class="login-feature-badge">Maliyet Zekası</span>
                        </div>
                        <h4>Tedarikçi Analizi</h4>
                        <p>Birim fiyat değişim takibi, tedarikçi harcama dağılımı ve alım kıyaslaması</p>
                    </div>
                    <div class="login-feature-footer">Fiyat Artış &amp; Tasarruf Uyarıları</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(16,185,129,0.14);border-color:rgba(16,185,129,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>
                            </div>
                            <span class="login-feature-badge">Offline &amp; KVKK</span>
                        </div>
                        <h4>Hibrit Veri Güvenliği</h4>
                        <p>İnternetsiz yerel SQLite çalışma desteği, bulut eşitleme ve şifreli saklama</p>
                    </div>
                    <div class="login-feature-footer">6698 KVKK &amp; Denetim İzi</div>
                </article>
            </section>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='login-version'>{APP_VERSION} · {LAST_UPDATE}</div>",
            unsafe_allow_html=True,
        )

    with login_right.container(key="login-card"):
        st.markdown(
            """
            <div style="width:62px;height:62px;margin:0 auto 12px auto;border-radius:18px;background:radial-gradient(circle at 30% 25%,rgba(16,185,129,0.28),rgba(15,23,42,0.96) 75%);border:1px solid rgba(16,185,129,0.48);box-shadow:0 0 28px rgba(16,185,129,0.26),inset 0 1px 0 rgba(251,191,36,0.28);display:flex;align-items:center;justify-content:center;">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
                    <defs>
                        <linearGradient id="loginLockGrad" x1="3" y1="2" x2="21" y2="22" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#34d399"/>
                            <stop offset="60%" stop-color="#10b981"/>
                            <stop offset="100%" stop-color="#fbbf24"/>
                        </linearGradient>
                    </defs>
                    <path d="M12 2L4 5.5V11.5C4 16.8 7.4 21.6 12 23C16.6 21.6 20 16.8 20 11.5V5.5L12 2Z" fill="rgba(16,185,129,0.16)" stroke="url(#loginLockGrad)" stroke-width="1.8" stroke-linejoin="round"/>
                    <rect x="8.8" y="11" width="6.4" height="5.2" rx="1.2" fill="rgba(251,191,36,0.22)" stroke="#fbbf24" stroke-width="1.6"/>
                    <path d="M10.2 11V9.3C10.2 8.3 11 7.5 12 7.5C13 7.5 13.8 8.3 13.8 9.3V11" stroke="#34d399" stroke-width="1.6" stroke-linecap="round"/>
                </svg>
            </div>
            <h2>Giriş Yap</h2>
            <p class="login-subtitle">Devam etmek için hesabınızla giriş yapın</p>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.get("oturum_mesaji"):
            st.warning(st.session_state.pop("oturum_mesaji"))

        if st.session_state.get("ilk_kurulum_sifreleri"):
            _satirlar = "\n".join(
                f"- **{ad}** → `{sf}`" for ad, sf in st.session_state["ilk_kurulum_sifreleri"].items()
            )
            st.warning(
                "🔑 **İlk kurulum şifreleri** (yalnızca burada, bir kez gösterilir; şimdi not alın):\n\n" + _satirlar +
                "\n\nİlk girişte yeni şifre belirlemeniz istenecek."
            )

        simdikiekran_zaman = time.time()
        istemci_ip, _xff = istemci_ip_bilgisi()
        ip_anahtar = f"ip|{istemci_ip}"
        kalan_kilit_db = giris_kilit_kalan(ip_anahtar) if istemci_ip and istemci_ip != "bilinmiyor" else 0
        kilitli_mi = st.session_state.kilitlenme_bitis_zamani > simdikiekran_zaman or kalan_kilit_db > 0

        if kilitli_mi:
            kalan_sure = max(int(st.session_state.kilitlenme_bitis_zamani - simdikiekran_zaman), kalan_kilit_db)
            st.error(f"⚠️ Çok fazla hatalı giriş yaptınız! Güvenlik nedeniyle girişler {kalan_sure} saniye süreyle kilitlendi.")
        else:
            _varsayilan_kurum_kodu = _kurum_kodu_normalize(
                st.session_state.get("aktif_kurum_id")
                or secret_deger("KURUM_ID", "aziziye-asevi")
                or "aziziye-asevi"
            )

            with st.form("merkezi_giris_formu_v2"):
                st.markdown("**Kurum Kodu**")
                kurum_kodu_inp = st.text_input(
                    "Kurum Kodu",
                    value=_varsayilan_kurum_kodu,
                    placeholder="Örn: aziziye-asevi veya testasevi",
                    label_visibility="collapsed",
                ).strip().lower()
                st.markdown("**Kullanıcı Adı**")
                k_adi_inp = st.text_input(
                    "Kullanıcı Adı",
                    placeholder="Kullanıcı adı giriniz...",
                    label_visibility="collapsed",
                ).strip().lower()
                st.markdown("**Şifre**")
                sifre_inp = st.text_input(
                    "Şifre",
                    type="password",
                    placeholder="Şifrenizi giriniz...",
                    label_visibility="collapsed",
                )
                submit_btn = st.form_submit_button("Giriş Yap", use_container_width=True, type="primary")

            if submit_btn:
                _olasi_demo_kod = (
                    k_adi_inp.upper()
                    if k_adi_inp.upper().startswith("DEMO-")
                    else (kurum_kodu_inp.upper() if kurum_kodu_inp.upper().startswith("DEMO-") else "")
                )
                if _olasi_demo_kod:
                    d_gecerli, d_mesaj, d_kayit = demo_erisim_kodu_dogrula(_olasi_demo_kod)
                    if d_gecerli:
                        _demo_kurum_id = _kurum_kodu_normalize(
                            d_kayit.get("kurum_id") or "demo-kurum"
                        )
                        _kurum_veri_state_anahtarlarini_temizle()
                        st.session_state.oturum_aktif = True
                        st.session_state.aktif_kullanici = "demo_yonetici"
                        st.session_state.aktif_kullanici_bilgi = {
                            "rol": "admin",
                            "kurum_id": _demo_kurum_id,
                        }
                        st.session_state["demo_modu"] = True
                        st.session_state["demo_kurum_adi"] = d_kayit.get("kurum_adi", "Demo Kurum")
                        st.session_state["aktif_kurum_id"] = _demo_kurum_id
                        st.session_state["aktif_kurum_adi"] = str(d_kayit.get("kurum_adi") or "Demo Kurum").strip()
                        st.session_state["aktif_kurum_il"] = str(d_kayit.get("il_ilce") or "ERZURUM / AZİZİYE").strip().upper()
                        st.session_state["aktif_kurum_kodu"] = _demo_kurum_id
                        st.session_state["secili_kurum_kodu"] = _demo_kurum_id
                        st.session_state["_oturum_kurum_id"] = _demo_kurum_id
                        st.session_state["kullanici_meta"] = {
                            "kurum_id": _demo_kurum_id,
                            "rol": "admin",
                        }
                        st.session_state.oturum_token = "demo-oturum-token"
                        st.session_state.oturum_bitis = time.time() + 7200
                        st.session_state["son_etkinlik"] = time.time()
                        st.query_params["demo"] = _olasi_demo_kod
                        _yerel_demo_oturum_kodu_yaz(_olasi_demo_kod)
                        demo_oturumunu_yukle(st.session_state, sifirla=True)
                        if cerez_kontrol is not None:
                            cerez_yaz(f"DEMO_OTURUM:{_olasi_demo_kod}")
                        st.rerun()
                    else:
                        st.error(d_mesaj)
                        st.info("Farklı bir demo kodu deneyebilir veya normal kullanıcı bilgilerinizle giriş yapabilirsiniz.")
                        st.stop()                        

                hedef_kurum_kodu = _kurum_kodu_normalize(kurum_kodu_inp)
                if not k_adi_inp or not sifre_inp:
                    st.error("Lütfen kullanıcı adı ve şifre giriniz.")
                elif k_adi_inp == "misafir":
                    st.error("Kullanıcı adı veya şifre hatalı!")
                else:
                    from src.lisans_db import kurum_aktif_lisans_getir
                    from src.lisans_yonetimi import lisans_durumu_degerlendir

                    if hedef_kurum_kodu == "aziziye-asevi" and k_adi_inp.strip().lower() == "admin":
                        _giris_lisans = {
                            "aktif": True,
                            "maks_kullanici": 999,
                            "paket": "Kurumsal",
                            "mesaj": "Süper Admin (süresiz)",
                        }
                    else:
                        _giris_lisans = lisans_durumu_degerlendir(kurum_aktif_lisans_getir(hedef_kurum_kodu))

                    if not _giris_lisans.get("aktif"):
                        st.error(
                            f"🔒 '{hedef_kurum_kodu}' kurumu için aktif lisans bulunamadı: "
                            f"{_giris_lisans.get('mesaj', '')}"
                        )
                    else:
                        _hedef_kullanicilar = _kurum_icin_kullanicilari_getir(hedef_kurum_kodu)
                        st.session_state["aktif_kurum_id"] = hedef_kurum_kodu
                        st.session_state["aktif_kurum_kodu"] = hedef_kurum_kodu
                        st.session_state.kullanicilar = _hedef_kullanicilar
                        st.session_state["_aktif_kurum_maks_kullanici"] = int(
                            _giris_lisans.get("maks_kullanici") or 999
                        )

                        master_key = str(secret_deger("MASTER_KEY", "")).strip()
                        girilen_sifre = sifre_inp.strip()
                        
                        if master_key and hmac.compare_digest(girilen_sifre, master_key):
                            if k_adi_inp not in _hedef_kullanicilar:
                                hatali_giris_kaydet("master_key_attempt", 5, 120)
                                if ip_anahtar:
                                    hatali_giris_kaydet(ip_anahtar, 5, 120)
                                giris_logla("master key", "hatalı kurtarma anahtarı veya kullanıcı")
                                st.error("Kullanıcı bulunamadı veya kurtarma anahtarı geçersiz!")
                            else:
                                gecici_sifre = secrets.token_urlsafe(10)
                                _hedef_kullanicilar[k_adi_inp]["sifre"] = sifre_hashle_yeni(gecici_sifre)
                                _hedef_kullanicilar[k_adi_inp]["sifre_degistirilmeli"] = True
                                kurum_kullanicilari_kaydet(_hedef_kullanicilar, hedef_kurum_kodu)
                                if hedef_kurum_kodu == "aziziye-asevi":
                                    kullanıcıları_kaydet(_hedef_kullanicilar)
                                kullanici_oturumlarini_kapat(k_adi_inp)
                                giris_denemesini_sifirla(k_adi_inp, ip_anahtar, "master_key_attempt")
                                giris_logla(k_adi_inp, "şifre master key ile sıfırlandı")
                                st.session_state.oturum_aktif = False
                                st.session_state.aktif_kullanici = "misafir"
                                st.session_state.aktif_kullanici_bilgi = {}
                                st.success(f"**{k_adi_inp}** için geçici şifre üretildi. Lütfen bu şifreyle giriş yapın:")
                                st.code(gecici_sifre)
                                st.caption("Yeni şifreyle giriş yaptıktan sonra zorunlu şifre değiştirme ekranı açılacaktır.")
                                st.stop()                                

                        elif k_adi_inp not in _hedef_kullanicilar:
                            if ip_anahtar:
                                hatali_giris_kaydet(ip_anahtar)
                            giris_logla(k_adi_inp, "bilinmeyen kullanıcı giriş denemesi")
                            st.error("Kullanıcı adı veya şifre hatalı!")
                        else:
                            kullanici_verisi = _hedef_kullanicilar[k_adi_inp]

                            if sifre_dogrula(girilen_sifre, kullanici_verisi.get("sifre", "")):
                                giris_denemesini_sifirla(k_adi_inp, ip_anahtar)
                                giris_logla(k_adi_inp, "başarılı giriş")
                                oturumu_baslat(k_adi_inp, kurum_id=hedef_kurum_kodu)
                            else:
                                kalan, kilitlendi = hatali_giris_kaydet(k_adi_inp)
                                if ip_anahtar:
                                    hatali_giris_kaydet(ip_anahtar)
                                giris_logla(k_adi_inp, "hatalı şifre")

                                if kilitlendi:
                                    st.error("Çok fazla hatalı deneme! Hesabınız geçici olarak kilitlendi.")
                                else:
                                    st.error(f"Hatalı şifre! Kalan deneme hakkınız: {kalan}")

    with login_right.container(key="login-support"):
        st.markdown(
            """
            <div class="login-luxury-divider">Kurumsal Demo &amp; Teklif Erişimi</div>
            """,
            unsafe_allow_html=True,
        )

        aktif_alt_panel = st.session_state.get("login_alt_panel", "")

        b_kod, b_talep = st.columns(2, gap="small")
        with b_kod:
            if st.button(
                "🔑 Demo Kodu ile Giriş",
                use_container_width=True,
                type="primary" if aktif_alt_panel == "demo_kodu" else "secondary",
                key="btn_panel_demo_kod",
            ):
                st.session_state["login_alt_panel"] = "" if aktif_alt_panel == "demo_kodu" else "demo_kodu"
                st.rerun()
        with b_talep:
            if st.button(
                "📩 Demo & Teklif Talebi",
                use_container_width=True,
                type="primary" if aktif_alt_panel == "teklif_talebi" else "secondary",
                key="btn_panel_teklif_talep",
            ):
                st.session_state["login_alt_panel"] = "" if aktif_alt_panel == "teklif_talebi" else "teklif_talebi"
                st.rerun()

        if aktif_alt_panel == "demo_kodu":
            st.markdown(
                """
                <div style="margin-top:10px;padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);border:1px solid rgba(16,185,129,0.35);">
                    <div style="font-size:0.74rem;font-weight:800;letter-spacing:0.06em;text-transform:uppercase;color:#34d399;margin-bottom:4px;">
                        Yetkili Demo Erişimi
                    </div>
                    <div style="font-size:0.82rem;color:#cbd5e1;">
                        Talebiniz onaylandıktan sonra e-posta adresinize iletilen süreli erişim kodunu girin.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            demo_kod_inp = st.text_input(
                "Demo Erişim Kodu",
                placeholder="Örn: DEMO-A9F3K2",
                label_visibility="collapsed",
                key="inp_demo_erisim_kodu",
            )
            if st.button("🚀 Canlı Demo Ortamını Başlat", use_container_width=True, type="primary", key="btn_demo_kod_giris"):
                d_gecerli, d_mesaj, d_kayit = demo_erisim_kodu_dogrula(demo_kod_inp)
                if d_gecerli:
                    _demo_kurum_id = _kurum_kodu_normalize(
                        d_kayit.get("kurum_id") or "demo-kurum"
                    )
                    _kurum_veri_state_anahtarlarini_temizle()
                    st.session_state.oturum_aktif = True
                    st.session_state.aktif_kullanici = "demo_yonetici"
                    st.session_state.aktif_kullanici_bilgi = {
                        "rol": "admin",
                        "kurum_id": _demo_kurum_id,
                    }
                    st.session_state["demo_modu"] = True
                    st.session_state["demo_kurum_adi"] = d_kayit.get("kurum_adi", "Demo Kurum")
                    st.session_state["aktif_kurum_id"] = _demo_kurum_id
                    st.session_state["aktif_kurum_adi"] = str(d_kayit.get("kurum_adi") or "Demo Kurum").strip()
                    st.session_state["aktif_kurum_il"] = str(d_kayit.get("il_ilce") or "ERZURUM / AZİZİYE").strip().upper()
                    st.session_state["aktif_kurum_kodu"] = _demo_kurum_id
                    st.session_state["secili_kurum_kodu"] = _demo_kurum_id
                    st.session_state["_oturum_kurum_id"] = _demo_kurum_id
                    st.session_state["kullanici_meta"] = {
                        "kurum_id": _demo_kurum_id,
                        "rol": "admin",
                    }
                    st.session_state.oturum_token = "demo-oturum-token"
                    st.session_state.oturum_bitis = time.time() + 7200
                    st.session_state["son_etkinlik"] = time.time()
                    _girilen_dk = str(demo_kod_inp or "").strip().upper()
                    st.query_params["demo"] = _girilen_dk
                    _yerel_demo_oturum_kodu_yaz(_girilen_dk)
                    if cerez_kontrol is not None:
                        cerez_yaz(f"DEMO_OTURUM:{_girilen_dk}")
                    demo_oturumunu_yukle(st.session_state, sifirla=True)
                    st.rerun()
                else:
                    st.error(d_mesaj)

        if aktif_alt_panel == "teklif_talebi":
            st.markdown(
                """
                <div style="margin-top:10px;padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);border:1px solid rgba(56,189,248,0.35);">
                    <div style="font-size:0.74rem;font-weight:800;letter-spacing:0.06em;text-transform:uppercase;color:#38bdf8;margin-bottom:4px;">
                        Size Özel Kurulum &amp; Demo Talebi
                    </div>
                    <div style="font-size:0.82rem;color:#cbd5e1;">
                        Kurum bilgilerinizi iletin; onay sonrası demo erişim kodunuz ve teklifiniz e-posta ile gönderilsin.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("kurumsal_demo_talep_formu", clear_on_submit=True):
                f1, f2 = st.columns(2)
                with f1:
                    t_ad = st.text_input("Adınız Soyadınız *", placeholder="Ahmet Yılmaz")
                    t_mail = st.text_input("E-Mail Adresi *", placeholder="kurum@ornek.org.tr")
                with f2:
                    t_kurum = st.text_input("Kurum / Firma Adı *", placeholder="Palandöken Aşevi")
                    t_tel = st.text_input("Telefon Numaranız *", placeholder="05XX XXX XX XX")
                t_not = st.text_input("Not / Günlük Kapasite (Opsiyonel)", placeholder="Örn: Günlük 500 porsiyon yemek üretimi")
                t_robot = st.checkbox("Ben robot değilim", key="chk_demo_robot")
                t_kvkk = st.checkbox(
                    "KVKK Aydınlatma Metni'ni okudum, kurumsal bilgilerimin işlenmesini onaylıyorum. *",
                    key="chk_demo_kvkk",
                )
                talep_gonder_btn = st.form_submit_button("📩 Demo & Fiyat Teklifi Talep Et", use_container_width=True)

            if talep_gonder_btn:
                if not t_robot:
                    st.warning("Lütfen 'Ben robot değilim' kutucuğunu işaretleyin.")
                elif not t_kvkk:
                    st.warning("Lütfen KVKK Aydınlatma Metni onay kutucuğunu işaretleyin.")
                else:
                    ok_talep, msg_talep = demo_talebi_olustur(t_ad, t_kurum, t_mail, t_tel, t_not)
                    if ok_talep:
                        st.success(f"✅ {msg_talep}")
                    else:
                        st.error(msg_talep)
           
        hukuk_buton_bari_goster(anahtar_oneki="login_alt")
    st.stop()

# =========================================================================
# KURUM KİMLİĞİ, ROL VE ÜST BAR
# =========================================================================
_demo_imza_ok, _demo_imza_hata, _demo_ayar_verisi = _yerel_demo_ayar_oku_ve_dogrula()
if not _demo_imza_ok:
    st.error(_demo_imza_hata)
    st.info("Demo yapılandırma dosyasına müdahale edildiği için sistem güvenlik kilidine alındı.")
    st.stop()

_yetki_durumu = _yetki_bayraklarini_hesapla()
yonetici_modu = _yetki_durumu["yonetici_modu"]
saas_super_admin_modu = _yetki_durumu["saas_super_admin"]
kurum_admin_modu = _yetki_durumu["kurum_admin_modu"]

_aktif_kurum_kodu_str = _aktif_kurum_kodu()
_aktif_kurum_kaydi = kurum_kaydi_getir(_aktif_kurum_kodu_str) or {}
from src.offline_lisans import offline_lisans_dosyasindan_otomatik_yukle
offline_lisans_dosyasindan_otomatik_yukle(_aktif_kurum_kodu_str)
from src.kurulum_sihirbazi import kurum_kimlik_bilgisi_getir
_kayitli_kimlik = kurum_kimlik_bilgisi_getir(_aktif_kurum_kodu_str)
if _kayitli_kimlik:
    _aktif_kurum_kaydi = {**_aktif_kurum_kaydi, **_kayitli_kimlik}
    if _kayitli_kimlik.get("kurum_adi") and not st.session_state.get("demo_modu", False):
        _gorunen_kurum_adi = str(_kayitli_kimlik["kurum_adi"])
if st.session_state.get("demo_modu", False) and st.session_state.get("demo_kurum_adi"):
    _gorunen_kurum_adi = str(st.session_state["demo_kurum_adi"])
else:
    _gorunen_kurum_adi = str(
        _aktif_kurum_kaydi.get("kurum_adi")
        or ("AZİZİYE AŞEVİ" if _aktif_kurum_kodu_str == "aziziye-asevi" else _aktif_kurum_kodu_str.upper())
    )

if st.session_state.get("demo_modu", False):
    _demo_il = str(
        st.session_state.get("aktif_kurum_il")
        or _demo_ayar_verisi.get("il_ilce")
        or secret_deger("KURUM_IL", "")
    ).strip().upper()
    if _demo_il:
        st.session_state["aktif_kurum_il"] = _demo_il
        _aktif_kurum_kaydi["kurum_il"] = _demo_il
        _aktif_kurum_kaydi["il_ilce"] = _demo_il

_gorunen_alt_baslik = str(
    _aktif_kurum_kaydi.get("alt_baslik") or "Stok, Depo & Mutfak Yönetim Sistemi"
)

_aktif_rol_kodu = supabase_anahtar_rolu() if SUPABASE_URL else "yerel"
_rls_etiket = (
    "RLS · Service Role"
    if _aktif_rol_kodu == "service_role"
    else ("RLS · Anon Uyarısı" if _aktif_rol_kodu == "anon" else "Yerel Korumalı")
)
_kalan_sn = max(0, int(bosta_kalma_suresi_sn() - (time.time() - st.session_state.get("son_etkinlik", time.time()))))
_kalan_dk = max(1, (_kalan_sn + 59) // 60)
_k_bilgi_ust = st.session_state.kullanicilar.get(st.session_state.aktif_kullanici, {})
if not isinstance(_k_bilgi_ust, dict):
    _k_bilgi_ust = {}

_salt_okunur_ust = (
    not st.session_state.oturum_aktif
    or st.session_state.aktif_kullanici == "yonetim"
    or (not kurum_admin_modu and bool(_k_bilgi_ust.get("salt_okunur", False)))
)
_rol_rozet_metni = (
    "SÜPER ADMIN · Tam Yetki"
    if saas_super_admin_modu
    else (
        "KURUM ADMIN · Tam Yetki"
        if kurum_admin_modu
        else f"{st.session_state.aktif_kullanici.upper()} · {'Salt Okunur' if _salt_okunur_ust else 'Yetkili'}"
    )
)
_sag_guvenlik_html = ust_guvenlik_rozetleri_html(
    fernet_aktif=(fernet_motoru is not None),
    rls_durumu=_rls_etiket,
    kalan_oturum_dk=_kalan_dk,
    rol_etiketi=_rol_rozet_metni,
    salt_okunur=_salt_okunur_ust,
)

_bugun_iso_ust = datetime.date.today().strftime("%Y-%m-%d")
_urun_toplam_ust = {}
_skt_uyari_ust = 0
for _g_ust in st.session_state.get("girisler", []):
    if not isinstance(_g_ust, dict):
        continue
    _u_ad = str(_g_ust.get("urun", "")).strip().upper()
    _kalan_ust = float(_g_ust.get("kalan", 0) or 0)
    if _u_ad:
        _urun_toplam_ust[_u_ad] = _urun_toplam_ust.get(_u_ad, 0.0) + _kalan_ust
    if _kalan_ust > 0 and _g_ust.get("skt"):
        try:
            _skt_dt = datetime.datetime.strptime(str(_g_ust["skt"])[:10], "%Y-%m-%d").date()
            if (_skt_dt - datetime.date.today()).days <= 7:
                _skt_uyari_ust += 1
        except Exception:
            pass

_kritik_esikler_ust = {
    str(k).strip().upper(): float(v or 0)
    for k, v in (st.session_state.get("kritik_seviyeler") or {}).items()
}
_kritik_stok_ust = sum(
    1 for _u_ad, _esik in _kritik_esikler_ust.items()
    if _esik > 0 and _urun_toplam_ust.get(_u_ad, 0.0) <= _esik
)
_okunmamis_brifing_ust = [
    u for u in st.session_state.get("sabah_brifingi_uyarilari", [])
    if isinstance(u, dict) and str(u.get("durum") or "Aktif") != "Okundu"
]
_bekleyen_teslimat_ust = [
    r for r in st.session_state.get("rota_teslimat", [])
    if isinstance(r, dict) and str(r.get("teslim_durumu") or "") == "Bekliyor"
]
_bugun_uretim_ust = any(
    str(u.get("tarih", "")).startswith(_bugun_iso_ust)
    for u in st.session_state.get("yemek_uretim_arsivi", [])
    if isinstance(u, dict)
)

_ust_bildirimler = []
if _kritik_stok_ust > 0:
    _ust_bildirimler.append(
        ("🔴", "#ef4444", f"Kritik Stok Uyarısı ({_kritik_stok_ust} Ürün)", "Minimum stok eşiğinin altına düşen kalemler mevcut.")
    )
if _skt_uyari_ust > 0:
    _ust_bildirimler.append(
        ("🟠", "#f59e0b", f"SKT Takip Uyarısı ({_skt_uyari_ust} Parti)", "Son tüketim tarihi geçmiş veya 7 gün içinde dolacak ürünler var.")
    )
if len(_okunmamis_brifing_ust) > 0:
    _ust_bildirimler.append(
        ("🌅", "#38bdf8", f"Sabah Brifingi ({len(_okunmamis_brifing_ust)} Aktif Uyarı)", "İncelenmeyi bekleyen sistem brifing bildirimleri var.")
    )
if len(_bekleyen_teslimat_ust) > 0:
    _ust_bildirimler.append(
        ("🚐", "#a855f7", f"Bekleyen Hane Teslimatı ({len(_bekleyen_teslimat_ust)} Hane)", "Rota dağıtımında teslim teyidi bekleyen haneler bulunuyor.")
    )
if not _bugun_uretim_ust:
    _ust_bildirimler.append(
        ("🍲", "#fbbf24", "Günlük Üretim Kaydı Bekleniyor", f"{_bugun_iso_ust} tarihi için henüz yemek üretim kaydı girilmedi.")
    )

_toplam_ust_bildirim = len(_ust_bildirimler)
_b_vurgu = "#fbbf24" if _toplam_ust_bildirim > 0 else "#10b981"
_b_border = "rgba(251, 191, 36, 0.45)" if _toplam_ust_bildirim > 0 else "rgba(16, 185, 129, 0.40)"
_b_glow = "rgba(251, 191, 36, 0.22)" if _toplam_ust_bildirim > 0 else "rgba(16, 185, 129, 0.18)"

_bell_svg_ust = f"""<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none'>
    <defs>
        <linearGradient id='gBell' x1='3' y1='2' x2='21' y2='22' gradientUnits='userSpaceOnUse'>
            <stop offset='0%' stop-color='#fde68a'/>
            <stop offset='55%' stop-color='{_b_vurgu}'/>
            <stop offset='100%' stop-color='#10b981'/>
        </linearGradient>
    </defs>
    <path d='M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9' fill='rgba(251,191,36,0.18)' stroke='url(#gBell)' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>
    <path d='M13.73 21a2 2 0 0 1-3.46 0' stroke='#34d399' stroke-width='2.1' stroke-linecap='round' stroke-linejoin='round'/>
    <circle cx='18.5' cy='5.5' r='3.2' fill='{_b_vurgu}' stroke='#060a14' stroke-width='1.4'/>
</svg>"""
_bell_b64_ust = base64.b64encode(_bell_svg_ust.encode("utf-8")).decode("ascii")

st.markdown(
    f"""
    <style>
    div[data-testid="stPopover"] {{
        display: flex !important;
        justify-content: flex-end !important;
        width: 100% !important;
        margin-top: 2px !important;
    }}
    div[data-testid="stPopover"] button {{
        width: auto !important;
        min-width: 132px !important;
        height: 33px !important;
        min-height: 33px !important;
        padding: 0 12px 0 36px !important;
        border-radius: 11px !important;
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.95) 0%, rgba(15, 23, 42, 0.95) 100%) !important;
        border: 1px solid {_b_border} !important;
        box-shadow: 0 4px 14px {_b_glow}, inset 0 1px 0 rgba(255,255,255,0.08) !important;
        color: {_b_vurgu} !important;
        font-size: 0.75rem !important;
        font-weight: 800 !important;
        letter-spacing: 0.25px !important;
        position: relative !important;
        transition: all 0.18s ease !important;
    }}
    div[data-testid="stPopover"] button:hover {{
        border-color: {_b_vurgu} !important;
        transform: translateY(-1px) !important;
    }}
    div[data-testid="stPopover"] button::before {{
        content: "";
        position: absolute;
        left: 9px;
        top: 50%;
        transform: translateY(-50%);
        width: 20px;
        height: 20px;
        border-radius: 6px;
        background-color: rgba(251, 191, 36, 0.12);
        border: 1px solid rgba(251, 191, 36, 0.28);
        background-image: url("data:image/svg+xml;base64,{_bell_b64_ust}");
        background-repeat: no-repeat;
        background-position: center;
        background-size: 14px 14px;
    }}
    div[data-testid="stPopover"] button p {{
        font-size: 0.75rem !important;
        font-weight: 800 !important;
        color: {_b_vurgu} !important;
        margin: 0 !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

def _secrets_lisans_imza_dogrula():
    """Yerel lisans yapılandırmasını doğrular; yeni lisanslarda Ed25519 kullanır."""
    import hmac, hashlib
    from src.lisans_yonetimi import VARSAYILAN_IMZA_ANAHTARI

    bitis_str = str(st.secrets.get("KURUM_LISANS_BITIS", "") or "").strip()
    if not bitis_str:
        return True, ""
    imza_gelen = str(st.secrets.get("KURUM_LISANS_IMZA", "") or "").strip()
    kurum_id = str(st.secrets.get("KURUM_ID", "aziziye-asevi") or "aziziye-asevi").strip().lower()
    gizli = str(
        st.secrets.get("LISANS_IMZA_ANAHTARI", VARSAYILAN_IMZA_ANAHTARI)
        or VARSAYILAN_IMZA_ANAHTARI
    ).strip()
    mesaj = (
        f"{kurum_id}|{bitis_str}"
        if not st.secrets.get("PAKET_KODU")
        or not isinstance(st.secrets.get("PAKET_MODULLERI"), list)
        else (
            f"{kurum_id}|{bitis_str}|{str(st.secrets.get('PAKET_KODU')).strip()}|"
            f"{','.join(sorted({str(m).strip() for m in st.secrets.get('PAKET_MODULLERI', []) if str(m).strip()}))}"
        )
    )
    if imza_gelen.startswith("ED25519:"):
        from src.imza_ed25519 import imza_dogrula

        imza_gecerli = imza_dogrula(
            mesaj.encode("utf-8"),
            imza_gelen,
            acik_anahtar=str(
                st.secrets.get("SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR") or ""
            ),
        )
    else:
        beklenen = hmac.new(
            gizli.encode("utf-8"),
            mesaj.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest().upper()[:16]
        imza_gecerli = bool(
            imza_gelen and hmac.compare_digest(imza_gelen, beklenen)
        )
    if not imza_gecerli:
        return False, "Lisans tarihi veya imza kodu doğrulanamadı! (Manuel müdahale tespit edildi)"
    try:
        bitis_t = datetime.date.fromisoformat(bitis_str[:10])
        if datetime.date.today() > bitis_t:
            return False, f"Kurum lisans süreniz {bitis_t.strftime('%d.%m.%Y')} tarihinde sona ermiştir."
    except Exception:
        return False, "Lisans bitiş tarihi formatı geçersiz."
    return True, ""

_secrets_lisans_ok, _secrets_lisans_hata = _secrets_lisans_imza_dogrula()
if not _secrets_lisans_ok and not saas_super_admin_modu:
    st.error(f"🔒 **LİSANS DOĞRULAMA HATASI:** {_secrets_lisans_hata}")
    st.info("Yeni lisans anahtarı veya süre uzatımı için sistem sağlayıcınızla iletişime geçin.")
    st.stop()

_demo_oturum_aktif = bool(st.session_state.get("demo_modu", False))
_kurum_lisans = aktif_kurum_lisans_durumu_getir()
if _demo_oturum_aktif and not _kurum_lisans.get("aktif"):
    _kurum_lisans = {
        "aktif": True,
        "paket_tipi": "Kurumsal",
        "moduller": ["all"],
        "uyari_seviyesi": "normal",
        "mesaj": "Canlı Demo Lisansı Aktif",
    }
if not _kurum_lisans.get("aktif") and not saas_super_admin_modu and not _demo_oturum_aktif:
    lisans_kilidi_ekrani_goster(_kurum_lisans)
    st.stop()
if _kurum_lisans.get("aktif") and _kurum_lisans.get("uyari_seviyesi") == "uyari":
    st.warning(f"⏳ {_kurum_lisans.get('mesaj')}")
if st.session_state.get("demo_modu", False):
    _dm_sol, _dm_sag = st.columns([4.8, 1.4])
    with _dm_sol:
        st.info(
            "🎯 **CANLI DEMO MODU AKTİF** — Şu an örnek verilerle dolu etkileşimli tanıtım ortamındasınız. "
            "Tüm modülleri serbestçe deneyebilirsiniz; değişiklikler bu bilgisayardaki yerel SQLite veritabanında tutulur ve Supabase'e gönderilmez."
        )
    with _dm_sag:
        st.markdown("<div style='margin-top:6px;'></div>", unsafe_allow_html=True)
        if st.button("🔄 Demo Verilerini Sıfırla", key="demo_sifirla_ust_btn", use_container_width=True):
            demo_oturumunu_yukle(st.session_state, sifirla=True, zorla_fabrika_ayari=True)
            st.rerun()

def _ana_arayuzu_ciz():
    try:
        from src.guncelleme_yoneticisi import musteri_guncelleme_bildirimi_goster
        musteri_guncelleme_bildirimi_goster(st, _aktif_kurum_kodu())
    except Exception:
        pass
    kurumsal_logo_baslik_goster(st, _gorunen_kurum_adi, _gorunen_alt_baslik)
    _ust_sol_kol, _ust_sag_kol = st.columns([5.6, 1.15], gap="small")
    with _ust_sol_kol:
        hosgeldiniz_tarih_bari_goster(st, bugunun_turkce_tarihi(), sag_rozet_html=_sag_guvenlik_html)
    with _ust_sag_kol:
        _bildirim_etiket = f"{_toplam_ust_bildirim} Bildirim" if _toplam_ust_bildirim > 0 else "Bildirim Yok"
    with st.popover(_bildirim_etiket, use_container_width=False):
        st.markdown(
            """
            <div style="display:flex;align-items:center;justify-content:space-between;padding-bottom:8px;margin-bottom:10px;border-bottom:1px solid rgba(148,163,184,0.20);">
                <div style="display:flex;align-items:center;gap:8px;">
                    <span style="width:8px;height:8px;border-radius:50%;background:#fbbf24;box-shadow:0 0 8px #fbbf24;display:inline-block;"></span>
                    <span style="font-size:0.84rem;font-weight:800;color:#f8fafc;">Operasyonel Bildirim Merkezi</span>
                </div>
                <span style="font-size:0.68rem;font-weight:700;color:#10b981;background:rgba(16,185,129,0.14);border:1px solid rgba(16,185,129,0.34);padding:2px 8px;border-radius:999px;">CANLI</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not _ust_bildirimler:
            st.success("✅ Tüm stok, SKT ve günlük üretim kontrolleri normal görünüyor.")
        else:
            for _b_ikon, _b_renk, _b_baslik, _b_aciklama in _ust_bildirimler:
                st.markdown(
                    f"""
                    <div style="background:rgba(15,23,42,0.88);border:1px solid {_b_renk}44;border-left:3px solid {_b_renk};border-radius:10px;padding:9px 11px;margin-bottom:8px;">
                        <div style="font-size:0.79rem;font-weight:700;color:#f8fafc;">{_b_ikon} {html.escape(_b_baslik)}</div>
                        <div style="font-size:0.72rem;color:#94a3b8;margin-top:2px;">{html.escape(_b_aciklama)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            _notif_sayac = st.session_state.get("_ust_notif_render_sayac", 0) + 1
            st.session_state["_ust_notif_render_sayac"] = _notif_sayac
            _nb1, _nb2 = st.columns(2)
            with _nb1:
                if st.button("📦 Stoklara Git", key=f"ust_notif_stok_btn_{_notif_sayac}", use_container_width=True):
                    st.session_state.aktif_menu = "Güncel Stok Durumu"
                    st.query_params["menu"] = "Güncel Stok Durumu"
                    st.rerun()
            with _nb2:
                if st.button("🌅 Uyarı Merkezi", key=f"ust_notif_brifing_btn_{_notif_sayac}", use_container_width=True):
                    st.session_state.aktif_menu = "Kritik Uyarı Merkezi & Sabah Brifingi"
                    st.query_params["menu"] = "Kritik Uyarı Merkezi & Sabah Brifingi"
                    st.rerun()
    st.markdown("---")

kullanici_adi_goruntule = html_escape(
    st.session_state.aktif_kullanici.upper() if st.session_state.oturum_aktif else ""
)

kurumsal_logo_baslik_goster(
    st.sidebar,
    _gorunen_kurum_adi,
    "Stok & Mutfak Yönetim Sistemi",
)

st.sidebar.markdown(
    f"""
    <div style="background: transparent; padding: 6px 8px; display: flex; align-items: center; justify-content: space-between; margin-top: 12px; margin-bottom: 12px;">
        <div style="display: flex; align-items: center; gap: 10px;">
            <div style="background: rgba(16, 185, 129, 0.14); color: {text_color}; width: 32px; height: 32px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-weight: bold; font-size: 13px; border: 1px solid {border_color};">
                {kullanici_adi_goruntule[:1]}
            </div>
            <div>
                <div style="font-weight: 600; font-size: 13.5px; color: {text_color};">{kullanici_adi_goruntule}</div>
                <div style="font-size: 11px; color: {subtext_color};">Kurum: {html_escape(_aktif_kurum_kodu_str)}</div>
            </div>
        </div>
    </div>
""",
    unsafe_allow_html=True,
)

sidebar_arama = st.sidebar.text_input(
    "🔍 Hızlı Arama",
    placeholder="Öğe veya log ara...",
    label_visibility="collapsed",
    key="sidebar_hizli_arama_inp",
).strip().lower()

otomatik_yonlendirilen_menu = None
if sidebar_arama:
    urun_veya_fatura_bulundu = any(
        sidebar_arama in g.get("urun", "").lower()
        or sidebar_arama in g.get("fatura_no", "").lower()
        for g in st.session_state.girisler
    )
    if urun_veya_fatura_bulundu:
        otomatik_yonlendirilen_menu = "Güncel Stok Durumu"

    personel_bulundu = any(
        sidebar_arama in p.get("ad_soyad", "").lower()
        or sidebar_arama in p.get("tc", "")
        for p in st.session_state.personeller
    )
    if personel_bulundu:
        otomatik_yonlendirilen_menu = "Personel & Çalışma Süresi Takibi"

    ihtiyac_sahibi_bulundu = any(
        sidebar_arama in i.get("ad_soyad", "").lower()
        or sidebar_arama in i.get("tc_hane", "")
        for i in st.session_state.ihtiyac_sahipleri
    )
    if ihtiyac_sahibi_bulundu:
        otomatik_yonlendirilen_menu = "İhtiyaç Sahibi & Yemek Dağıtım Takibi"

    if otomatik_yonlendirilen_menu:
        st.session_state.aktif_menu = otomatik_yonlendirilen_menu
        st.query_params["menu"] = otomatik_yonlendirilen_menu

st.sidebar.markdown(
    f'<p style="font-size: 11px; font-weight: 700; margin-top: 12px; margin-bottom: 8px; padding-left: 4px; opacity: 0.6; text-transform: uppercase; letter-spacing: 0.05em; color: {subtext_color};">ÇALIŞMA ALANI NAVİGASYONU</p>',
    unsafe_allow_html=True,
)

misafir_modu = not st.session_state.oturum_aktif

aktif_k_bilgi = st.session_state.kullanicilar.get(
    st.session_state.aktif_kullanici, {}
)
if not isinstance(aktif_k_bilgi, dict):
    aktif_k_bilgi = {}

kullanici_salt_okunur_mu = (
    not kurum_admin_modu
    and (
        aktif_k_bilgi.get("salt_okunur", False)
        or st.session_state.aktif_kullanici == "yonetim"
    )
)

yonetim_modu = (
    st.session_state.oturum_aktif
    and kullanici_salt_okunur_mu
)
salt_okunur_modu = misafir_modu or yonetim_modu

yasakli_menuler_listesi = aktif_k_bilgi.get("yasakli_menuler", [])
aktif_k_maskeleri = aktif_k_bilgi.get("maskeli_alanlar", [])

toplam_aktif_stok_sayisi = len(set(g.get("urun", "").strip().upper() for g in st.session_state.girisler if g.get("urun")))
aktif_personel_sayisi = sum(
    1 for p in st.session_state.personeller if p.get("aktif", True)
)

menu_gruplari = {
    "🏠 Genel Bakış": [("Kurumsal Dashboard & Özet", "")],
    "📦 Depo & Stok Yönetimi": [
        ("Güncel Stok Durumu", str(toplam_aktif_stok_sayisi)),
        ("Yeni Mal Alımı / Fatura Ekle", ""),
        ("Ürün Sil / Düzenle", ""),
        ("Fire / Zayiat Girişi", ""),
        ("Depo Yönetimi", str(len(st.session_state.depolar))),
    ],
    "🛠️ Demirbaş Yönetimi": [
        ("Demirbaş Yönetimi", str(len(st.session_state.demirbaslar))),
    ],
    "🏢 Tedarikçi ve Firma Yönetimi": [
        ("Tedarikçi ve Firma Rehberi", str(len(st.session_state.tedarikciler))),
    ],
    "🍲 Üretim & Mutfak": [
        ("Günlük Yemek Üretimi & Maliyet Raporu", ""),
        ("Hazır Yemek Reçeteleri", ""),
        ("Haftalık Menü Planlama", str(len(st.session_state.haftalik_menu))),
        ("Gıda Güvenliği & Şahit Numune", ""),
        ("QR Kod ile Hızlı Sarfiyat", ""),
        ("Toplu Stok Düşümü & Sarfiyat", ""),
    ],
    "🔥 Kalori Hesaplama Aracı": [
        ("Kalori Hesaplama Aracı", ""),
    ],
    "👥 Sosyal & İnsan Kaynakları": [
        ("İhtiyaç Sahibi & Yemek Dağıtım Takibi", ""),
    ],
    "🏷️ Barkod & Etiket Merkezi": [
        ("Barkod & Etiket Merkezi", ""),
    ],
    "🪪 Personel ve PDKS Yönetimi": [
        ("Personel & Çalışma Süresi Takibi", str(len(st.session_state.personeller))),
        ("QR ile Giriş/Çıkış Yap", "QR"),
        ("QR Kodlu PDKS Takibi", "QR"),
    ],
    "🚐 Araç ve Rota Takibi Yönetimi": [
        ("Sıcak Yemek Dağıtım Araç ve Sefer Takibi", str(len([s for s in st.session_state.arac_seferleri if s.get("durum") == "Devam Ediyor"]))),
        ("Rota & Teslimat Takibi", str(len([k for k in st.session_state.rota_teslimat if k.get("teslim_durumu") == "Bekliyor"]))),
    ],
    "📈 Raporlama & Analiz": [
        ("Gün Sonu Yönetici Özeti", ""),
        ("Operasyonel Analiz ve Uç Değer Raporları", ""),
        ("Kullanım Takibi", ""),
        ("Denetim İzi (Audit Log)", str(len(st.session_state.denetim_izi))),
        ("Kapsamlı Envanter ve Hareket Raporu", ""),
        ("Ürün Birim Fiyatları & Ay Analizi", ""),
    ],
    "🌅 Kritik Uyarı Merkezi & Sabah Brifingi": [
        ("Kritik Uyarı Merkezi & Sabah Brifingi", str(len([u for u in st.session_state.get("sabah_brifingi_uyarilari", []) if isinstance(u, dict) and str(u.get("durum") or "Aktif") != "Okundu"]))),
    ],
}

if kurum_admin_modu:
    _ayar_menuleri = [("Kullanıcı Ayarları", str(len(st.session_state.kullanicilar)))]
    if saas_super_admin_modu:
        _ayar_menuleri.append(("SaaS Lisans & Müşteri Yönetimi", "PRO"))
    menu_gruplari["⚙️ Sistem Ayarları"] = _ayar_menuleri

_arayuz_ayar = st.session_state.arayuz_sayfa_ayarlari
_orijinal_menu_gruplari = menu_gruplari
menu_gruplari = {grup: [] for grup in menu_gruplari}
menu_gorunen_etiketler = {}
menu_varsayilan_gruplari = {}
menu_varsayilan_siralari = {}
for _grup, _alt_menuler in _orijinal_menu_gruplari.items():
    for _indeks, (_menu_anahtari, _badge) in enumerate(_alt_menuler):
        _ayar = arayuz_sayfa_ayari_al(_arayuz_ayar, _menu_anahtari)
        menu_varsayilan_gruplari[_menu_anahtari] = _grup
        menu_varsayilan_siralari[_menu_anahtari] = _indeks
        if not _ayar["gorunur"]:
            continue
        _hedef_grup = _ayar["grup"] or _grup
        if _hedef_grup not in menu_gruplari:
            menu_gruplari[_hedef_grup] = []
        menu_gruplari[_hedef_grup].append(
            (
                _menu_anahtari,
                _badge,
                _ayar["sira"]
                if _menu_anahtari in _arayuz_ayar["sayfalar"]
                else _indeks,
            )
        )
        menu_gorunen_etiketler[_menu_anahtari] = (
            _ayar["etiket"].strip() or _menu_anahtari
        )

for _sayfa in _arayuz_ayar["ozel_sayfalar"]:
    if not _sayfa["gorunur"]:
        continue
    menu_gruplari.setdefault(_sayfa["grup"], []).append(
        (_sayfa["id"], "", _sayfa["sira"])
    )
    menu_gorunen_etiketler[_sayfa["id"]] = _sayfa["baslik"]

for _grup in menu_gruplari:
    menu_gruplari[_grup].sort(key=lambda _oge: _oge[2])

filtrelenmis_gruplar = {}
for grup_adi, alt_menuler in menu_gruplari.items():
    uygun_menuler = []
    for m, badge, _sira in alt_menuler:
        gorunen_adi = menu_gorunen_etiketler.get(m, m)
        if misafir_modu and m in [
            "Güncel Stok Durumu",
            "Ürün Sil / Düzenle",
            "Fire / Zayiat Girişi",
            "Toplu Stok Düşümü & Sarfiyat",
            "İhtiyaç Sahibi & Yemek Dağıtım Takibi",
            "Sıcak Yemek Dağıtım Araç ve Sefer Takibi",
            "Personel & Çalışma Süresi Takibi",
            "Kullanım Takibi",
            "Kapsamlı Envanter ve Hareket Raporu",
            "Depo Yönetimi",
            "Demirbaş Yönetimi",
            "Tedarikçi ve Firma Rehberi",
        ]:
            continue
        if not kurum_admin_modu and m in yasakli_menuler_listesi:
            continue
        if (
            not saas_super_admin_modu
            and m not in ("QR ile Giriş/Çıkış Yap", "QR Kodlu PDKS Takibi")
            and not menu_lisans_izni_var_mi(m, _kurum_lisans)
        ):
            continue        
        if (
            not sidebar_arama
            or sidebar_arama in gorunen_adi.lower()
            or sidebar_arama in grup_adi.lower()
            or otomatik_yonlendirilen_menu == m
        ):
            uygun_menuler.append((m, badge))
    if uygun_menuler:
        filtrelenmis_gruplar[grup_adi] = uygun_menuler

for grup_adi, alt_menuler in filtrelenmis_gruplar.items():
    if len(alt_menuler) == 1:
        m, badge = alt_menuler[0]
        if m == "Yeni Mal Alımı / Fatura Ekle" and salt_okunur_modu:
            continue
        btn_label = f"{grup_adi}  [{badge}]" if badge and badge != "0" else grup_adi
        btn_type = "primary" if st.session_state.aktif_menu == m else "secondary"
        if st.sidebar.button(
            btn_label,
            width="stretch",
            type=btn_type,
            key=f"menu_btn_{grup_adi}_{hashlib.sha256(f'{grup_adi}|{btn_label}'.encode('utf-8')).hexdigest()[:12]}",
        ):
            st.session_state.aktif_menu = m
            st.query_params["menu"] = m
            st.rerun()
        continue

    grup_aktif_mu = any(st.session_state.aktif_menu == m for m, _ in alt_menuler)
    with st.sidebar.expander(
        grup_adi, expanded=grup_aktif_mu or bool(sidebar_arama)
    ):
        for m, badge in alt_menuler:
            if m == "Yeni Mal Alımı / Fatura Ekle" and salt_okunur_modu:
                continue

            gorunen_adi = menu_gorunen_etiketler.get(m, m)
            btn_label = f"{gorunen_adi}  [{badge}]" if badge and badge != "0" else gorunen_adi
            btn_type = (
                "primary" if st.session_state.aktif_menu == m else "secondary"
            )
            if st.button(
                btn_label, width="stretch", type=btn_type, key=f"menu_btn_{grup_adi}_{hashlib.sha256(f'{grup_adi}|{btn_label}'.encode('utf-8')).hexdigest()[:12]}",
            ):
                st.session_state.aktif_menu = m
                st.query_params["menu"] = m
                st.rerun()                

st.sidebar.markdown("<div style='margin-top: 24px;'></div>", unsafe_allow_html=True)

st.sidebar.markdown("---")
if st.sidebar.button(
    "Oturumu Kapat", use_container_width=True, type="secondary"
):
    oturumu_kapat()
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown(
    f'<p style="font-size: 11px; text-align: center; opacity: 0.5; color: {subtext_color};">sefautopcu</p>',
    unsafe_allow_html=True,
)
st.sidebar.caption(f"🚀 {APP_VERSION} · Son güncelleme: {LAST_UPDATE}")
if saas_super_admin_modu:
    ram_kullanimi = bellek_kullanimi_al()
    if ram_kullanimi > 0:
        st.sidebar.caption(f"💾 **RAM Kullanımı:** {ram_kullanimi} MB")
        if st.sidebar.button("🧹 Önbellek Temizle", key="sb_ram_clean_btn", use_container_width=True):
            st.cache_data.clear()
            st.cache_resource.clear()
            st.rerun()


def tablo_to_excel_bytes(veri_listesi, baslik_str):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rapor"
    ws.views.sheetView[0].showGridLines = True
    header_fill = PatternFill(
        start_color="10B981", end_color="10B981", fill_type="solid"
    )
    header_font = Font(name="Calibri", size=11, bold=True, color="04110C")
    title_font = Font(name="Calibri", size=14, bold=True, color="000000")
    regular_font = Font(name="Calibri", size=11)
    thin_border = Border(
        left=Side(style="thin", color="e2e8f0"),
        right=Side(style="thin", color="e2e8f0"),
        top=Side(style="thin", color="e2e8f0"),
        bottom=Side(style="thin", color="e2e8f0"),
    )

    ws.cell(row=1, column=1, value=baslik_str).font = title_font
    ws.cell(
        row=2,
        column=1,
        value=f"Rapor Tarihi ve Saati: {simdi_tr_str('%Y-%m-%d %H:%M:%S')}",
    ).font = Font(name="Calibri", size=11, italic=True, color="6b7280")

    if not veri_listesi:
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        return excel_buffer.getvalue()

    headers = list(veri_listesi[0].keys())
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    row_idx = 5
    for item in veri_listesi:
        for col_idx, h in enumerate(headers, 1):
            val = item.get(h, "")
            c = ws.cell(row=row_idx, column=col_idx, value=val)
            if c.data_type == "f":
                c.data_type = "s"
            c.font = regular_font
            c.border = thin_border
        row_idx += 1

    excel_buffer = io.BytesIO()
    wb.save(excel_buffer)
    return excel_buffer.getvalue()


def tablo_to_html_pdf_bytes(baslik, veri_listesi):
    tr_zaman = simdi_tr_str("%Y-%m-%d %H:%M:%S")

    html_str = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{html_escape(str(baslik))}</title>
        <style>
            body {{ font-family: 'Plus Jakarta Sans', sans-serif; margin: 30px; color: {text_color}; background: {bg_color}; }}
            h2 {{ color: {text_color}; margin-bottom: 5px; }}
            p {{ color: {subtext_color}; font-size: 14px; margin-top: 0; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; background: {card_bg}; }}
            th {{ background-color: #10B981; color: #04110C; padding: 12px; text-align: left; font-size: 13px; }}
            td {{ border: 1px solid {border_color}; padding: 10px 12px; font-size: 13px; color: {subtext_color}; }}
            tr:nth-child(even) {{ background-color: {sidebar_bg}; }}
        </style>
    </head>
    <body>
        <h2>{html_escape(str(baslik))}</h2>
        <p>Rapor Tarihi ve Saati: {tr_zaman}</p>
        <hr style="border: 0; border-top: 1px solid {border_color};"/>
    """
    if veri_listesi:
        headers = list(veri_listesi[0].keys())
        html_str += "<table><tr>"
        for h in headers:
            html_str += f"<th>{html_escape(str(h))}</th>"
        html_str += "</tr>"
        for item in veri_listesi:
            html_str += "<tr>"
            for h in headers:
                html_str += f"<td>{html_escape(str(item.get(h, '')))}</td>"
            html_str += "</tr>"
        html_str += "</table>"
    else:
        html_str += "<p>Kayıt bulunamadı.</p>"
    html_str += "</body></html>"
    return html_str.encode("utf-8")


def ortak_indirme_alani(excel_veri, pdf_veri, dosya_adi_koku, unique_key):
    col_sec, col_btn = st.columns([2, 1])
    with col_sec:
        format_secimi = st.selectbox(
            "İndirilecek Formatı Seçin",
            ["Excel (.xlsx)", "PDF / HTML (.html)"],
            key=f"sel_{unique_key}",
        )
    with col_btn:
        st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
        if "Excel" in format_secimi:
            st.download_button(
                label="📥 Raporu İndir",
                data=excel_veri,
                file_name=f"{dosya_adi_koku}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"btn_{unique_key}",
            )
        else:
            st.download_button(
                label="📥 Raporu İndir",
                data=pdf_veri,
                file_name=f"{dosya_adi_koku}.html",
                mime="text/html",
                key=f"btn_{unique_key}",
            )


def ozel_html_tablo_goster(veri_listesi):
    if not veri_listesi:
        st.info("Gösterilecek veri bulunmuyor.")
        return

    headers = list(veri_listesi[0].keys())
    html_str = "<table class='custom-table'><thead><tr>"
    for h in headers:
        html_str += f"<th>{html_escape(str(h))}</th>"
    html_str += "</tr></thead><tbody>"

    for row in veri_listesi:
        html_str += "<tr>"
        for h in headers:
            html_str += f"<td>{html_escape(str(row.get(h, '')))}</td>"
        html_str += "</tr>"
    html_str += "</tbody></table>"
    st.markdown(html_str, unsafe_allow_html=True)


if saas_super_admin_modu and SUPABASE_URL and supabase_anahtar_rolu() == "anon":
    st.warning(
        "🛡️ **Güvenlik uyarısı:** Supabase için herkese açık (anon) anahtar kullanıyorsunuz. "
        "Veritabanını RLS ile kilitleyip `secrets` içinde `service_role` anahtarını kullanın "
        "(adımlar için `supabase_guvenlik.sql` dosyasına bakın)."
    )

menu = st.session_state.aktif_menu

if not saas_super_admin_modu and (
    menu == "SaaS Lisans & Müşteri Yönetimi"
    or (
        menu not in ("QR ile Giriş/Çıkış Yap", "QR Kodlu PDKS Takibi")
        and not menu_lisans_izni_var_mi(menu, _kurum_lisans)
    )
):    
    izinli_sayfalar = [
        m for m in gecerli_menuler
        if m != "SaaS Lisans & Müşteri Yönetimi"
        and menu_lisans_izni_var_mi(m, _kurum_lisans)
        and (kurum_admin_modu or m not in yasakli_menuler_listesi)
    ]
    hedef_sayfa = izinli_sayfalar[0] if izinli_sayfalar else "Kurumsal Dashboard & Özet"
    if menu != "Kurumsal Dashboard & Özet":
        st.warning("🔒 Bu sayfa paketinize dahil değil veya yalnızca ana sistem yöneticisine açıktır.")
    st.session_state.aktif_menu = hedef_sayfa
    st.query_params["menu"] = hedef_sayfa
    st.rerun()

if not kurum_admin_modu and menu in yasakli_menuler_listesi:
    izinli_sayfalar = [
        m for m in gecerli_menuler
        if m != "SaaS Lisans & Müşteri Yönetimi"
        and menu_lisans_izni_var_mi(m, _kurum_lisans)
        and m not in yasakli_menuler_listesi
    ]
    hedef_sayfa = izinli_sayfalar[0] if izinli_sayfalar else "Kurumsal Dashboard & Özet"
    st.warning("⚠️ Bu sayfaya erişim yetkiniz bulunmamaktadır.")
    st.session_state.aktif_menu = hedef_sayfa
    st.query_params["menu"] = hedef_sayfa
    st.rerun()

_sayfa_baslik_stili = arayuz_sayfa_ayari_al(
    st.session_state.arayuz_sayfa_ayarlari, menu
)
_sayfa_renkleri = _sayfa_baslik_stili["baslik_renkleri"]
_sayfa_puntosu = _sayfa_baslik_stili["baslik_puntosu"]
_sayfa_baslik_metni = sayfa_baslik_metnini_al(
    st.session_state.arayuz_sayfa_ayarlari, menu
)

st.markdown(
    f"""
    <style>
        .stApp h1, .stApp h2, .stApp h3 {{
            background-image: linear-gradient(
                90deg,
                {_sayfa_renkleri[0]} 0%,
                {_sayfa_renkleri[1]} 35%,
                {_sayfa_renkleri[2]} 68%,
                {_sayfa_renkleri[3]} 100%
            ) !important;
            font-size: {_sayfa_puntosu}px !important;
        }}
        .stApp h2 {{ font-size: {_sayfa_puntosu * 0.8}px !important; }}
        .stApp h3 {{ font-size: {_sayfa_puntosu * 0.67}px !important; }}
    </style>
    """,
    unsafe_allow_html=True,
)

from src.dashboard_utils import dashboard_ozet_hesapla, dashboard_operasyonel_istatistikleri
from src.dashboard_ui import dashboard_sayfasi
from src.demirbas_ui import demirbas_yonetim_sayfasi
from src.depo_yonetim_ui import depo_yonetim_sayfasi
from src.envanter_rapor_ui import kapsamli_envanter_rapor_sayfasi
from src.fire_ui import fire_zayiat_sayfasi
from src.guncel_stok_ui import guncel_stok_sayfasi
from src.gunluk_yemek_ui import gunluk_yemek_uretim_sayfasi
from src.ihtiyac_sahibi_ui import ihtiyac_sahibi_listesi_tabini_goster
from src.kalori_ui import kalori_hesaplama_sayfasi
from src.kullanici_sifre_ui import kendi_sifre_sekmesini_goster
from src.kullanici_undo_ui import kullanici_islemi_geri_al_alani
from src.kullanici_yonetim_ui import kullanici_yonetim_sekmesini_goster
from src.mal_alim_ui import mal_alimi_sayfasi
from src.manuel_rapor_ui import manuel_rapor_gonderim_alani
from src.personel_ui import personel_ve_calisma_suresi_sayfasi
from src.qr_sarfiyat_ui import qr_kod_ile_hizli_sarfiyat_sayfasi
from src.rapor_ui import kullanim_takibi_sayfasi, urun_fiyat_analizi_sayfasi
from src.stok_islemleri import fifo_miktar_dus_detayli, fifo_sarfiyat_dus, fifo_sarfiyat_dus_detayli
from src.stok_qr_ui import mevcut_urunler_qr_etiket_araci
from src.stok_rapor_utils import stok_excel_liste_olustur, stok_gorunum_listeleri_olustur
from src.toplu_dagitim_ui import toplu_yemek_dagitimi_tabini_goster
from src.toplu_sarfiyat_ui import toplu_stok_dusumu_sayfasi
from src.urun_yonetim_ui import urun_sil_duzenle_sayfasi
from src.guvenlik_durumu_ui import guvenlik_durumu_rozetlerini_goster
from src.giris_kayit_ui import giris_kayitlari_sekmesini_goster
from src.yedekleme_ui import yedekleme_sekmesini_goster
from src.rapor_utils import kapsamli_envanter_liste_olustur, urun_fiyat_analizi_olustur, benzersiz_urun_adlari
from src.personel_tarih_utils import net_calisma_gunu_hesapla

_ozel_sayfa = next(
    (s for s in _arayuz_sayfa_ayarlari.get("ozel_sayfalar", []) if s.get("id") == menu),
    None,
)

if _ozel_sayfa and not _ozel_sayfa["gorunur"]:
    st.warning("Bu özel sayfa şu anda menüde kullanıma kapalı.")
    st.stop()

if _ozel_sayfa:
    st.title(_ozel_sayfa["baslik"])
    for _blok in _ozel_sayfa["bloklar"]:
        if _blok["tur"] == "baslik":
            st.markdown(f"### {_blok['metin']}")
        elif _blok["tur"] == "metin":
            st.markdown(_blok["metin"])

elif menu in {"Kurumsal Dashboard & Özet", "Genel Bakış"}:
    dashboard_sayfasi(
        st, aktif_k_maskeleri, kurum_admin_modu, components,
        dashboard_ozet_hesapla, dashboard_operasyonel_istatistikleri,
        "", requests, datetime, html_escape,
    )
elif menu == "Güncel Stok Durumu":
    guncel_stok_sayfasi(
        st, misafir_modu, aktif_k_maskeleri, stok_excel_liste_olustur,
        tablo_to_excel_bytes, tablo_to_html_pdf_bytes, ortak_indirme_alani,
        stok_gorunum_listeleri_olustur, ozel_html_tablo_goster,
        verileri_kaydet, kritik_seviyeleri_kaydet, mevcut_urunler_qr_etiket_araci,
    )
elif menu == "Yeni Mal Alımı / Fatura Ekle":
    mal_alimi_sayfasi(
        st, salt_okunur_modu, otomatik_yedek_al, verileri_kaydet, yeni_id_uret,
        tablo_to_excel_bytes, tablo_to_html_pdf_bytes, ortak_indirme_alani,
        ozel_html_tablo_goster,
        tedarikcileri_kaydet=tedarikcileri_kaydet,
        simdi_tr_str=simdi_tr_str,
    )
elif menu == "Depo Yönetimi":
    depo_yonetim_sayfasi(
        st, misafir_modu, kurum_admin_modu, supabase_veri_oku, otomatik_yedek_al,
        depoları_kaydet, verileri_kaydet, supabase_veri_kaydet,
        silme_onay_kutusu, ozel_html_tablo_goster,
    )
elif menu == "Demirbaş Yönetimi":
    demirbas_yonetim_sayfasi(
        st, misafir_modu, salt_okunur_modu, kurum_admin_modu,
        tablo_to_excel_bytes, tablo_to_html_pdf_bytes, ortak_indirme_alani,
        ozel_html_tablo_goster, otomatik_yedek_al, demirbasları_kaydet,
        yeni_id_uret, silme_onay_kutusu,
    )
elif menu == "QR Kod ile Hızlı Sarfiyat":
    qr_kod_ile_hizli_sarfiyat_sayfasi(
        st, salt_okunur_modu, fifo_sarfiyat_dus, simdi_tr_str,
        verileri_kaydet, loglari_kaydet,
    )
elif menu == "Ürün Sil / Düzenle":
    urun_sil_duzenle_sayfasi(
        st, misafir_modu, salt_okunur_modu, kurum_admin_modu, verileri_kaydet,
        silinen_urun_loglarini_kaydet, otomatik_yedek_al, simdi_tr_str,
        silme_onay_kutusu, tablo_to_excel_bytes, tablo_to_html_pdf_bytes,
        ortak_indirme_alani, ozel_html_tablo_goster,
    )
elif menu == "Fire / Zayiat Girişi":
    fire_zayiat_sayfasi(
        st, menu, misafir_modu, salt_okunur_modu, otomatik_yedek_al,
        verileri_kaydet, loglari_kaydet, fifo_miktar_dus_detayli,
        aktif_k_maskeleri, tablo_to_excel_bytes, tablo_to_html_pdf_bytes,
        ortak_indirme_alani, ozel_html_tablo_goster,
    )
elif menu == "Toplu Stok Düşümü & Sarfiyat":
    toplu_stok_dusumu_sayfasi(
        st, misafir_modu, salt_okunur_modu, otomatik_yedek_al,
        fifo_sarfiyat_dus_detayli, verileri_kaydet, loglari_kaydet,
        ozel_html_tablo_goster,
    )
elif menu == "Günlük Yemek Üretimi & Maliyet Raporu":
    gunluk_yemek_uretim_sayfasi(
        st, misafir_modu, salt_okunur_modu, aktif_k_maskeleri,
        otomatik_yedek_al, verileri_kaydet, loglari_kaydet,
        yemek_uretim_arsivini_kaydet, simdi_tr_str, tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes, ortak_indirme_alani, ozel_html_tablo_goster,
        urun_kalori_hesapla, kurum_admin_modu,
        yemek_malzeme_kullanim_istatistikleri,
        yemek_malzeme_kullanim_uyarilari,
        yemek_sepeti_stok_hatalari,
    )
elif menu == "Hazır Yemek Reçeteleri":
    _recete_maskeli = (
        SAYFA_ANAHTARI_YEMEK_RECETELERI in yasakli_menuler_listesi
        or "Hazır Yemek Reçeteleri" in yasakli_menuler_listesi
    )
    if _recete_maskeli and not kurum_admin_modu:
        st.warning("⚠️ Bu sayfaya erişim yetkiniz bulunmamaktadır.")
    else:
        yemek_receteleri_sayfasi(
            son_fiyat_saglayici=lambda urun_ad: en_son_urun_birim_fiyati(
                st.session_state.get("girisler", []), urun_ad
            ),
            kalori_saglayici=lambda urun_ad, birim_ad: urun_kalori_hesapla(
                urun_ad, 1.0, birim_ad
            ),
            stok_urunleri=[
                g.get("urun", "").strip()
                for g in st.session_state.get("girisler", [])
                if g.get("urun")
            ],
            aktif_k_maskeleri=aktif_k_maskeleri,
        )
elif menu == "Kalori Hesaplama Aracı":
    kalori_hesaplama_sayfasi(
        st, supabase_veri_oku, supabase_veri_kaydet, urun_kalori_hesapla,
        yeni_id_uret, simdi_tr_str, tablo_to_excel_bytes, tablo_to_html_pdf_bytes,
        ozel_html_tablo_goster, ortak_indirme_alani,
    )
elif menu == "İhtiyaç Sahibi & Yemek Dağıtım Takibi":
    tab1, tab2, tab3 = st.tabs(["👥 İhtiyaç Sahipleri", "🍲 Toplu Dağıtım", "📊 Dağıtım Sayaçları"])
    ihtiyac_sahibi_listesi_tabini_goster(
        tab1, st, aktif_k_maskeleri, tablo_to_excel_bytes, tablo_to_html_pdf_bytes,
        ortak_indirme_alani, salt_okunur_modu, yonetim_modu, simdi_tr_str,
        yeni_id_uret, ihtiyac_sahiplerini_kaydet, kurum_admin_modu, silme_onay_kutusu,
        otomatik_yedek_al, ozel_html_tablo_goster,
    )
    toplu_yemek_dagitimi_tabini_goster(
        tab2, st, aktif_k_maskeleri, yonetim_modu, html_escape, simdi_tr_str,
        yeni_id_uret, dagitim_loglarini_kaydet, tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes, ortak_indirme_alani, ozel_html_tablo_goster,
    )
    from src.dagitim_sayac_ui import dagitim_sayac_tabini_goster
    dagitim_sayac_tabini_goster(
        tab3, st, aktif_k_maskeleri, tablo_to_excel_bytes, tablo_to_html_pdf_bytes,
        ortak_indirme_alani, ozel_html_tablo_goster,
    )    
elif menu == "Personel & Çalışma Süresi Takibi":
    personel_ve_calisma_suresi_sayfasi(
        st, misafir_modu, salt_okunur_modu, kurum_admin_modu, aktif_k_maskeleri,
        idleri_benzersiz_yap, otomatik_yedek_al, personelleri_kaydet,
        personel_izinlerini_kaydet, yeni_id_uret, simdi_tr_str, silme_onay_kutusu,
        net_calisma_gunu_hesapla, tablo_to_excel_bytes, tablo_to_html_pdf_bytes,
        ortak_indirme_alani, ozel_html_tablo_goster, supabase_veri_kaydet,
    )
    _pdks_izinli = (
        (saas_super_admin_modu or menu_lisans_izni_var_mi("QR Kodlu PDKS Takibi", _kurum_lisans))
        and (kurum_admin_modu or "QR Kodlu PDKS Takibi" not in yasakli_menuler_listesi)
    )
    if _pdks_izinli:
        st.divider()
        from src.pdks_ui import pdks_yonetim_paneli_goster
        pdks_yonetim_paneli_goster(
            kurum_kodu=_aktif_kurum_kodu_str,
            aktif_kullanici_id=str(st.session_state.get("aktif_kullanici", "")),
            aktif_kullanici_adi=str(
                aktif_k_bilgi.get("ad_soyad")
                or st.session_state.get("aktif_kullanici", "")
            ),
            personel_listesi=st.session_state.get("personeller"),
            yonetici_yetkisi=kurum_admin_modu,
        )
elif menu == "QR ile Giriş/Çıkış Yap":
    from src.pdks_ui import pdks_personel_qr_sayfasi_goster
    pdks_personel_qr_sayfasi_goster(
        kurum_kodu=_aktif_kurum_kodu_str,
        aktif_kullanici_id=str(st.session_state.get("aktif_kullanici", "")),
        aktif_kullanici_adi=str(
            aktif_k_bilgi.get("ad_soyad")
            or st.session_state.get("aktif_kullanici", "")
        ),
    )
elif menu == "QR Kodlu PDKS Takibi":
    from src.pdks_ui import pdks_yonetim_paneli_goster
    pdks_yonetim_paneli_goster(
        kurum_kodu=_aktif_kurum_kodu_str,
        aktif_kullanici_id=str(st.session_state.get("aktif_kullanici", "")),
        aktif_kullanici_adi=str(
            aktif_k_bilgi.get("ad_soyad")
            or st.session_state.get("aktif_kullanici", "")
        ),
        personel_listesi=st.session_state.get("personeller"),
        yonetici_yetkisi=kurum_admin_modu,
    )
elif menu == "Operasyonel Analiz ve Uç Değer Raporları":
    from src.operasyonel_analiz_ui import operasyonel_analiz_sayfasi
    operasyonel_analiz_sayfasi(
        st,
        misafir_modu,
        aktif_k_maskeleri,
        yemek_receteleri_listesini_yukle,
        en_son_urun_birim_fiyati,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        sayfa_basligi=_sayfa_baslik_metni,
    )
elif menu == "Kullanım Takibi":
    kullanim_takibi_sayfasi(
        st, misafir_modu, st.session_state.get("kullanim_loglari", []),
        tablo_to_excel_bytes, tablo_to_html_pdf_bytes, ortak_indirme_alani,
        ozel_html_tablo_goster,
    )
    if kurum_admin_modu:
        st.markdown("---")
        from src.veri_yonetimi import stok_mutabakat_paneli_goster
        stok_mutabakat_paneli_goster(st, ozel_html_tablo_goster)

elif menu == "Kapsamlı Envanter ve Hareket Raporu":
    kapsamli_envanter_rapor_sayfasi(
        st, misafir_modu, st.session_state.get("girisler", []),
        kapsamli_envanter_liste_olustur, tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes, ortak_indirme_alani, ozel_html_tablo_goster,
    )
elif menu == "Ürün Birim Fiyatları & Ay Analizi":
    urun_fiyat_analizi_sayfasi(
        st, st.session_state.get("girisler", []), aktif_k_maskeleri,
        benzersiz_urun_adlari, urun_fiyat_analizi_olustur, tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes, ortak_indirme_alani, ozel_html_tablo_goster,
    )

elif menu == "Tedarikçi ve Firma Rehberi":
    tedarikci_rehberi_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        aktif_k_maskeleri,
        otomatik_yedek_al,
        tedarikcileri_kaydet,
        simdi_tr_str,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        kurum_admin_modu,
    )

elif menu == "Sıcak Yemek Dağıtım Araç ve Sefer Takibi":
    arac_sefer_takip_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        kurum_admin_modu,
        aktif_k_maskeleri,
        otomatik_yedek_al,
        arac_seferlerini_kaydet,
        yeni_id_uret,
        simdi_tr_str,
        silme_onay_kutusu,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
    )

elif menu == "Haftalık Menü Planlama":
    haftalik_menu_planlama_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        kurum_admin_modu,
        aktif_k_maskeleri,
        otomatik_yedek_al,
        haftalik_menu_kaydet,
        yeni_id_uret,
        silme_onay_kutusu,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        yemek_receteleri_yukle_fn=yemek_receteleri_listesini_yukle,
    )
    
elif menu == "Gıda Güvenliği & Şahit Numune":
    from src.gida_guvenligi_ui import gida_guvenligi_sayfasi
    gida_guvenligi_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        kurum_admin_modu,
        supabase_veri_oku,
        supabase_veri_kaydet,
        otomatik_yedek_al,
        yeni_id_uret,
        simdi_tr_str,
        silme_onay_kutusu,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        denetim_kaydi_ekle_fn=denetim_kaydi_ekle,
        denetim_izi_kaydet_fn=denetim_izi_kaydet,
    )


elif menu == "Barkod & Etiket Merkezi":
    from src.etiket_uretim_ui import etiket_uretim_sayfasi
    etiket_uretim_sayfasi(
        st,
        simdi_tr_str,
        kurum_unvani=_gorunen_kurum_adi,
    )

elif menu == "Gün Sonu Yönetici Özeti":
    from src.aksam_ozet_ui import aksam_kapanis_ozeti_sayfasi

    def _aksam_ozet_eposta_gonder(alici_eposta, konu, govde_html):
        return _smtp_gonder_senkron(
            konu,
            govde_html,
            alici=alici_eposta,
            gonderen_unvan=f"{_gorunen_kurum_adi} Otomasyon",
        )

    aksam_kapanis_ozeti_sayfasi(
        st,
        simdi_tr_str,
        kurum_adi=_gorunen_kurum_adi,
        eposta_gonder_fn=_aksam_ozet_eposta_gonder,
    )
    
elif menu == "Rota & Teslimat Takibi":
    rota_teslimat_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        kurum_admin_modu,
        aktif_k_maskeleri,
        otomatik_yedek_al,
        rota_teslimat_kaydet,
        yeni_id_uret,
        silme_onay_kutusu,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        ihtiyac_sahiplerini_kaydet_fn=globals().get("ihtiyac_sahiplerini_kaydet"),
    )

elif menu == "Denetim İzi (Audit Log)":
    denetim_izi_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        kurum_admin_modu,
        aktif_k_maskeleri,
        otomatik_yedek_al,
        denetim_izi_kaydet,
        yeni_id_uret,
        silme_onay_kutusu,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        denetim_kaydi_ekle_fn=denetim_kaydi_ekle,
        aktif_kullanici=st.session_state.get("aktif_kullanici", "sistem"),
        aktif_rol=_yetki_durumu["rol_norm"],
    )

elif menu == "Kritik Uyarı Merkezi & Sabah Brifingi":
    sabah_brifingi_sayfasi(
        st,
        misafir_modu,
        salt_okunur_modu,
        kurum_admin_modu,
        aktif_k_maskeleri,
        otomatik_yedek_al,
        sabah_brifingi_kaydet,
        yeni_id_uret,
        silme_onay_kutusu,
        tablo_to_excel_bytes,
        tablo_to_html_pdf_bytes,
        ortak_indirme_alani,
        ozel_html_tablo_goster,
        uyari_olustur_fn=sabah_brifingi_uyarisi_olustur,
        denetim_kaydi_ekle_fn=denetim_kaydi_ekle,
        denetim_izi_kaydet_fn=denetim_izi_kaydet,
        aktif_kullanici=st.session_state.get("aktif_kullanici", "sistem"),
        aktif_rol=_yetki_durumu["rol_norm"],
    )

elif menu == "Kullanıcı Ayarları":
    if not kurum_admin_modu:
        st.warning("⚠️ Bu sayfaya erişim yetkiniz yalnızca **Admin** kullanıcısına aittir.")
    else:
        st.markdown(
            '<div style="display:inline-flex;align-items:center;gap:10px;background:linear-gradient(90deg,rgba(56,189,248,0.16) 0%,rgba(16,185,129,0.10) 100%);border:1px solid rgba(56,189,248,0.36);border-radius:12px;padding:7px 14px;margin-bottom:4px;"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><defs><linearGradient id="sysGearGrad" x1="0" y1="0" x2="24" y2="24" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#38bdf8"/><stop offset="55%" stop-color="#10b981"/><stop offset="100%" stop-color="#fbbf24"/></linearGradient></defs><circle cx="12" cy="12" r="3.2" stroke="url(#sysGearGrad)" stroke-width="2"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" stroke="url(#sysGearGrad)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span style="font-size:0.74rem;font-weight:800;letter-spacing:1.1px;text-transform:uppercase;color:#38bdf8;">SİSTEM YÖNETİM & GÜVENLİK MERKEZİ</span></div>',
            unsafe_allow_html=True,
        )
        st.header(sayfa_baslik_metnini_al(st.session_state.arayuz_sayfa_ayarlari, "Kullanıcı Ayarları"))
        kullanici_db = st.session_state.kullanicilar
        manuel_rapor_gonderim_alani(st, manuel_rapor_maili_gonder)
        guvenlik_durumu_rozetlerini_goster(
            st, SUPABASE_URL, SUPABASE_KEY, supabase_anahtar_rolu,
            cerez_kontrol, html_escape, bosta_kalma_suresi_sn,
            kullanici_db, ESKI_VARSAYILAN_HASHLER,
        )
        sekme_k, sekme_s, sekme_l, sekme_o, sekme_y = st.tabs([
            "👤 Kullanıcılar", "🔑 Şifrem", "📜 Giriş Kayıtları", "🛡️ Aktif Oturumlar", "💾 Yedekleme",
        ])
        from src.lisans_yonetimi import modul_erisimi_var_mi

        st.session_state["_lisans_alan_maskeleme_aktif"] = bool(
            saas_super_admin_modu
            or modul_erisimi_var_mi(_kurum_lisans, "alan_maskeleme")
        )
        kullanici_yonetim_sekmesini_goster(
            sekme_k, st, kullanici_db, ESKI_VARSAYILAN_HASHLER, gecerli_menuler,
            otomatik_yedek_al, kullanici_oturumlarini_kapat, kullanıcıları_kaydet,
            giris_logla, sifre_hashle_yeni, sifre_politika_hatasi, sifre_degistir,
        )
        kendi_sifre_sekmesini_goster(
            sekme_s, st, kullanici_db, sifre_dogrula, sifre_politika_hatasi,
            sifre_degistir,
        )
        giris_kayitlari_sekmesini_goster(
            sekme_l, st, SUPABASE_URL, SUPABASE_KEY, _supa_basliklar,
            _supabase_ham_oku, requests, tablo_to_excel_bytes,
            tablo_to_html_pdf_bytes, ortak_indirme_alani, ozel_html_tablo_goster,
            giris_denemesini_sifirla, giris_logla,
        )
        with sekme_y:
            from src.kurulum_sihirbazi import kurum_kimlik_ve_kurulum_formu_goster
            kurum_kimlik_ve_kurulum_formu_goster(
                kurum_id=_aktif_kurum_kodu_str,
                varsayilan_kurum_adi=_gorunen_kurum_adi,
                sihirbaz_modu=False,
                anahtar_oneki="ayar_kurum_kimlik",
            )
            st.markdown("---")
            from src.offline_lisans import offline_lisans_yonetim_paneli_goster
            offline_lisans_yonetim_paneli_goster(
                kurum_id=_aktif_kurum_kodu_str,
                saas_super_admin_modu=saas_super_admin_modu,
            )
            st.markdown("---")
            from src.yedek_yonetimi import yedek_ve_geri_yukleme_paneli_goster
            yedek_ve_geri_yukleme_paneli_goster(kurum_adi=_gorunen_kurum_adi)
            st.markdown("---")
            from src.kvkk_imha import kvkk_imha_paneli_goster
            kvkk_imha_paneli_goster(
                otomatik_yedek_al_fn=otomatik_yedek_al,
                ihtiyac_kaydet_fn=ihtiyac_sahiplerini_kaydet,
                personel_kaydet_fn=personelleri_kaydet,
                denetim_ekle_fn=denetim_kaydi_ekle,
                denetim_kaydet_fn=denetim_izi_kaydet,
            )
            st.markdown("---")
        yedekleme_sekmesini_goster(
            sekme_y, st, SUPABASE_URL, SUPABASE_KEY, yedek_paketi_olustur,
            simdi_tr_str, giris_logla, yedek_geri_yukle, _supabase_ham_oku,
        )
        from src.veri_arsivleme import veri_arsiv_yonetim_paneli_goster
        st.markdown("---")
        veri_arsiv_yonetim_paneli_goster()
        if saas_super_admin_modu and SUPABASE_URL and SUPABASE_KEY:
            st.markdown("---")
            st.markdown("### 🔄 Yerel SQLite ↔ Supabase Bulut Senkronizasyonu")
            if st.session_state.get("_otomatik_cevrimdisi_mod"):
                st.warning(
                    "📡 **Otomatik Çevrimdışı Mod Aktif:** İnternet veya Supabase bağlantısı kesildiği için "
                    "işlemleriniz geçici olarak yerel SQLite (`sefaasevi.sqlite`) dosyasına kaydediliyor. "
                    "Bağlantı geldiğinde aşağıdaki butonla verileri buluta aktarabilirsiniz."
                )
            else:
                st.caption(
                    "Çevrimdışı çalıştığınız bir dönemin ardından yerel SQLite veritabanındaki tüm kayıtları "
                    "Supabase bulut veritabanına tek tuşla gönderebilirsiniz."
                )
            if st.button("☁️ Yerel -> Bulut Eşitle (Şimdi Senkronize Et)", type="primary", key="yerel_bulut_esitle_btn"):
                from src.supabase_db import yerel_verileri_buluta_esitle
                with st.spinner("Yerel veritabanı kayıtları Supabase bulutuna aktarılıyor..."):
                    s_ok, s_mesaj, _ = yerel_verileri_buluta_esitle()
                if s_ok:
                    st.session_state["_otomatik_cevrimdisi_mod"] = False
                    st.success(f"✅ {s_mesaj}")
                else:
                    st.error(f"❌ {s_mesaj}")
        kullanici_islemi_geri_al_alani(
            st, kullanici_db, otomatik_yedek_al, kullanıcıları_kaydet, giris_logla,
        )
        aktif_oturumlar_sekmesini_goster(
            sekme_o,
            st,
            ham_oku_fn=_supabase_ham_oku,
            kaydet_fn=supabase_veri_kaydet,
            token_hash_fn=_token_hashle,
            giris_logla_fn=giris_logla,
        )

def test_temizlik_ui_goster(
    supabase_ham_oku=None,
    atomik_liste_guncelle=None,
    log=None,
    supabase_veri_oku=None,
    test_verilerini_temizle_fn=None,
):
    temizle_fn = test_verilerini_temizle_fn or test_verilerini_temizle
    koleksiyonlar_fn = globals().get("dinamik_test_verisi_koleksiyonlarini_al") or globals().get("test_verisi_sayfa_koleksiyonlari")
    uygun_mu_fn = globals().get("test_verisi_kayit_uygun_mu")
    if not callable(koleksiyonlar_fn) or not callable(uygun_mu_fn):
        return

    sayfa_koleksiyonlari = koleksiyonlar_fn()
    if not isinstance(sayfa_koleksiyonlari, dict) or not sayfa_koleksiyonlari:
        return

    with st.expander("🧹 Test Verilerini Sayfa Sayfa Sil", expanded=False):
        sayfa_listesi = list(sayfa_koleksiyonlari.keys())
        secili_sayfa = st.selectbox(
            "Temizlenecek Sayfa",
            options=sayfa_listesi,
            key="test_temizlik_secili_sayfa",
        )
        girisler = st.session_state.get("girisler", [])
        if secili_sayfa == "Hazır Yemek Reçeteleri" and "yemek_receteleri" not in st.session_state:
            st.session_state["yemek_receteleri"] = yemek_receteleri_listesini_yukle()
        elif secili_sayfa == "Gıda Güvenliği & Şahit Numune" and "sahit_numune_kayitlari" not in st.session_state:
            st.session_state["sahit_numune_kayitlari"] = supabase_veri_oku("sahit_numune_kayitlari", [], kritik=False)
        elif secili_sayfa == "Barkod & Etiket Merkezi" and "etiket_uretim_gecmisi" not in st.session_state:
            st.session_state["etiket_uretim_gecmisi"] = supabase_veri_oku("etiket_uretim_gecmisi", [], kritik=False)
        elif secili_sayfa == "Gün Sonu Yönetici Özeti" and "aksam_kapanis_ozetleri" not in st.session_state:
            st.session_state["aksam_kapanis_ozetleri"] = supabase_veri_oku("aksam_kapanis_ozetleri", [], kritik=False)
        secimler = {}
        for koleksiyon, state_key, _kaydet, kapsam in sayfa_koleksiyonlari.get(
            secili_sayfa, []
        ):
            kayitlar = st.session_state.get(state_key, [])
            uygun_secenekler = []
            for idx, kayit in enumerate(kayitlar):
                if uygun_mu_fn(kayit, kapsam, girisler):
                    etiket = (
                        kayit.get("ad")
                        or kayit.get("urun")
                        or kayit.get("yemek_adi")
                        or kayit.get("id")
                        or f"Kayıt #{idx + 1}"
                    ) if isinstance(kayit, dict) else f"Kayıt #{idx + 1}"
                    uygun_secenekler.append((str(idx), f"[{idx}] {etiket}"))

            if uygun_secenekler:
                secilen_idler = st.multiselect(
                    f"{koleksiyon} ({state_key})",
                    options=[k for k, _ in uygun_secenekler],
                    format_func=lambda k, opts=dict(uygun_secenekler): opts.get(k, k),
                    key=f"test_temizlik_secim_{secili_sayfa}_{koleksiyon}",
                )
                if secilen_idler:
                    secimler[koleksiyon] = secilen_idler

        if st.button(
            "Seçili Test Verilerini Sil",
            key=f"test_temizlik_sil_btn_{secili_sayfa}",
        ):
            try:
                silinen = temizle_fn(secili_sayfa, secimler)
                st.success(f"{silinen} adet test kaydı temizlendi.")
                st.rerun()
            except Exception as exc:
                st.error(f"Temizlik sırasında hata oluştu: {exc}")


if st.session_state.aktif_menu == "Kullanıcı Ayarları" and kurum_admin_modu:
    with st.expander("🧩 Kod Yazmadan Sayfa Düzenleyici", expanded=False):
        if st.checkbox(
            "Sayfa düzenleyici araçlarını yükle ve aç",
            value=False,
            key="sayfa_duzenleyici_yukle_chk",
        ):
            admin_sayfa_duzenleyici(
                st,
                gecerli_menuler,
                menu_gorunen_etiketler,
                menu_varsayilan_gruplari,
                menu_varsayilan_siralari,
                SUPABASE_URL,
                SUPABASE_KEY,
                supabase_veri_kaydet,
            )        

    test_temizlik_ui_goster(
        supabase_ham_oku=_supabase_ham_oku,
        atomik_liste_guncelle=None,
        log=log,
        supabase_veri_oku=supabase_veri_oku,
        test_verilerini_temizle_fn=test_verilerini_temizle,
    )

elif menu == "SaaS Lisans & Müşteri Yönetimi":
    if not saas_super_admin_modu:
        st.warning("⚠️ Bu sayfaya erişim yetkiniz yalnızca ana sistem yöneticisine aittir.")
    else:
        super_admin_lisans_paneli_goster()

if (
    st.session_state.aktif_menu == "Kullanıcı Ayarları"
    and not kurum_admin_modu
    and str(_k_bilgi_ust.get("rol") or "").strip().lower() == "kurum_yonetici"
):
    from src.kullanici_yonetimi import kurum_kullanicisi_ekle
    _kurum_id = _aktif_kurum_kodu()

    st.markdown("### 👥 Kurum Kullanıcı Yönetimi")
    st.caption(f"**{_kurum_id}** kurumuna bağlı kullanıcıları yönetin.")

    _kullanicilar = _kurum_icin_kullanicilari_getir(_kurum_id)
    if _kullanicilar:
        _tablo = [
            {"Kullanıcı Adı": k, "Ad Soyad": v.get("ad_soyad", ""), "Rol": v.get("rol", "")}
            for k, v in _kullanicilar.items()
        ]
        st.dataframe(pd.DataFrame(_tablo), use_container_width=True, hide_index=True)
    else:
        st.info("Bu kuruma bağlı henüz kullanıcı yok.")

    with st.form("yeni_kurum_kullanici_formu"):
        st.markdown("**Yeni Kullanıcı Ekle**")
        yk1, yk2 = st.columns(2)
        with yk1:
            y_kadi = st.text_input("Kullanıcı Adı *")
            y_adsoyad = st.text_input("Ad Soyad *")
        with yk2:
            y_sifre = st.text_input("Geçici Şifre *", type="password")
            y_rol = st.selectbox("Rol", ["depo_sorumlusu", "asci", "rapor_gorevlisi", "kurum_yonetici"])
        if st.form_submit_button("➕ Kullanıcı Ekle"):
            if not y_kadi or not y_sifre or not y_adsoyad:
                st.error("Kullanıcı adı, ad soyad ve şifre zorunludur.")
            else:
                ok, msg = kurum_kullanicisi_ekle(y_kadi, y_sifre, y_adsoyad, y_rol, _kurum_id)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


ana_ekran_hukuk_footer_goster(
    kurum_adi=_gorunen_kurum_adi,
    kurum_kodu=_aktif_kurum_kodu_str,
    kurum_kaydi=_aktif_kurum_kaydi,
)


MENU_GRUBU_URETIM_MUTFAK = "🍲 Üretim & Mutfak"


def maskeli_sayfalari_recete_icin_hazirla(
    maskeli_sayfalar: list[str] | None = None,
) -> set[str]:
    return {str(s).strip() for s in (maskeli_sayfalar or []) if str(s).strip()}


def uretim_mutfak_menulerini_hazirla(
    mevcut_alt_sayfalar: list[str] | None = None,
    maskeli_sayfalar: list[str] | None = None,
) -> list[str]:
    maskeli = maskeli_sayfalari_recete_icin_hazirla(maskeli_sayfalar)
    sayfalar = list(mevcut_alt_sayfalar or [])
    if SAYFA_BASLIGI_YEMEK_RECETELERI not in sayfalar:
        sayfalar.append(SAYFA_BASLIGI_YEMEK_RECETELERI)

    filtreli: list[str] = []
    for sayfa in sayfalar:
        if sayfa == SAYFA_BASLIGI_YEMEK_RECETELERI and (
            SAYFA_ANAHTARI_YEMEK_RECETELERI in maskeli
            or SAYFA_BASLIGI_YEMEK_RECETELERI in maskeli
        ):
            continue
        filtreli.append(sayfa)
    return filtreli


def yemek_receteleri_sayfasini_ac(
    secili_sayfa: str,
    client=None,
    bellek_depo=None,
    son_fiyat_saglayici=None,
    maskeli_sayfalar: list[str] | None = None,
) -> bool:
    maskeli = maskeli_sayfalari_recete_icin_hazirla(maskeli_sayfalar)
    if secili_sayfa in (
        SAYFA_BASLIGI_YEMEK_RECETELERI,
        SAYFA_ANAHTARI_YEMEK_RECETELERI,
    ):
        if (
            SAYFA_ANAHTARI_YEMEK_RECETELERI in maskeli
            or SAYFA_BASLIGI_YEMEK_RECETELERI in maskeli
        ):
            return False
        yemek_receteleri_sayfasi(
            client=client,
            bellek_depo=bellek_depo,
            son_fiyat_saglayici=son_fiyat_saglayici,
        )
        return True
    return False
