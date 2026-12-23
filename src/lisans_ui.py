# src/lisans_ui.py
import datetime
import io
import json
import os
import py_compile
import re
import secrets as random_secrets
import tempfile
import zipfile
from typing import Any, Dict, List, Tuple
import streamlit as st
import hashlib


def _secrets_metninden_master_key_oku(secrets_metni: str) -> str:
    import tomllib
    try:
        veri = tomllib.loads(secrets_metni)
        return str(veri.get("MASTER_KEY") or "").strip()
    except Exception:
        return ""


def _satis_zip_src_sifrele(zip_bayt: bytes, kurum_id: str, master_key: str = "") -> bytes:
    import io
    import os
    import tempfile
    import zipfile
    from src.guncelleme_yoneticisi import src_sifreli_pakete_donustur

    with tempfile.TemporaryDirectory() as gecici:
        with zipfile.ZipFile(io.BytesIO(zip_bayt), "r") as zf_oku:
            zf_oku.extractall(gecici)

        cekirdek_yolu = ""
        for kok, klasorler, _ in os.walk(gecici):
            if "src" in klasorler:
                src_dizin = os.path.join(kok, "src")
                src_sifreli_pakete_donustur(src_dizin, kurum_id, master_key=master_key)
                cekirdek_yolu = os.path.join(src_dizin, "cekirdek_paket.bin")
                break
            
        if not cekirdek_yolu or not os.path.isfile(cekirdek_yolu):
            raise ValueError("Dağıtım ZIP'inde korumalı src/cekirdek_paket.bin üretilemedi.")

        yeni_buf = io.BytesIO()
        with zipfile.ZipFile(yeni_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf_yaz:
            for kok, _, dosyalar in os.walk(gecici):
                for d in dosyalar:
                    tam = os.path.join(kok, d)
                    bagil = os.path.relpath(tam, gecici).replace("\\", "/")
                    zf_yaz.write(tam, bagil)
        return yeni_buf.getvalue()


def _kaynak_kod_paketle_bayt(ham_bayt: bytes, dosya_adi: str) -> bytes:
    """Satis ZIP icinde kaynak kodlari okunamaz sikistirilmis ikili yukleyiciye donusturur."""
    if not dosya_adi.endswith(".py") or dosya_adi.endswith("__init__.py"):
        return ham_bayt
    import base64
    import zlib
    sikisik = base64.b64encode(zlib.compress(ham_bayt, level=9))
    stub = (
        b"# sefaasevi korumali modul\n"
        b"import base64, zlib\n"
        b"exec(compile(zlib.decompress(base64.b64decode(" + repr(sikisik).encode("ascii") + b")), __file__, 'exec'))\n"
    )
    st.caption(
        "İçerik listesi kayıtlı paket tanımından gelir; müşterinin bilgisayarındaki "
        "yerel yapılandırma okunmaz."
    )
    return stub

from src.lisans_db import (
    MODUL_ETIKETLERI,
    PAKET_MODUL_GRUPLARI,
    demo_kurum_ve_lisans_hazirla,
    kurum_kaydet,
    kurumlar_getir,
    lisans_guncelle,
    lisans_olustur_ve_kaydet,
    lisanslar_getir,
    paket_tanimlarini_getir,
    paket_tanimlarini_kaydet,
)
from src.lisans_yonetimi import (
    PAKET_TANIMLARI,
    kurum_kodu_temizle,
    lisans_durumu_degerlendir,
    modulleri_genislet,
)
from src.demo_ortami import (
    demo_erisim_kodu_tanimla,
    demo_talepleri_ve_kodlari_getir,
)


def _tl_bicimlendir(tutar: Any) -> str:
    """Sayısal tutarı Türkçe para formatında (***.***,**) gösterir."""
    try:
        sayi = float(tutar or 0)
    except (TypeError, ValueError):
        sayi = 0.0
    negatif = sayi < 0
    sayi = abs(sayi)
    tam, kesir = f"{sayi:,.2f}".split(".")
    tam_tr = tam.replace(",", ".")
    isaret = "-" if negatif else ""
    return f"{isaret}{tam_tr},{kesir} ₺"


def _paket_secenek_listesi(paket_tanimlari: Dict[str, Dict[str, Any]]) -> List[str]:
    oncelik = ["Baslangic", "Profesyonel", "Kurumsal"]
    kalan = [k for k in paket_tanimlari.keys() if k not in oncelik]
    return oncelik + kalan


def _mevcut_musteri_lisans_secimleri(
    kurumlar: List[Dict[str, Any]],
    lisanslar: List[Dict[str, Any]],
    paket_tanimlari: Dict[str, Dict[str, Any]],
    bugun: datetime.date,
) -> List[Dict[str, Any]]:
    kurum_haritasi = {
        kurum_kodu_temizle(k.get("kurum_id", "")): k
        for k in kurumlar
        if isinstance(k, dict) and kurum_kodu_temizle(k.get("kurum_id", ""))
    }
    en_guncel_lisanslar: Dict[str, Dict[str, Any]] = {}

    for lisans in lisanslar:
        if not isinstance(lisans, dict) or not lisans.get("id"):
            continue
        kurum_id = kurum_kodu_temizle(lisans.get("kurum_id", ""))
        if not kurum_id or kurum_id == "aziziye-asevi":
            continue
        if str(lisans.get("lisans_anahtari") or "").strip().upper().startswith("DEMO-"):
            continue
        if str(lisans.get("durum") or "Aktif").strip().lower() != "aktif":
            continue

        try:
            bitis_tarihi = datetime.date.fromisoformat(
                str(lisans.get("bitis_tarihi") or "")[:10]
            )
        except ValueError:
            continue
        if bitis_tarihi < bugun:
            continue

        onceki = en_guncel_lisanslar.get(kurum_id)
        if onceki and str(onceki.get("bitis_tarihi") or "") >= bitis_tarihi.isoformat():
            continue
        kurum = kurum_haritasi.get(kurum_id, {})
        paket_kodu = str(lisans.get("paket_tipi") or "Profesyonel")
        paket = paket_tanimlari.get(paket_kodu, {})
        kurum_adi = str(
            kurum.get("kurum_adi") or lisans.get("kurum_adi") or kurum_id
        ).strip()
        en_guncel_lisanslar[kurum_id] = {
            "kurum": kurum,
            "kurum_adi": kurum_adi,
            "kurum_id": kurum_id,
            "lisans": lisans,
            "paket_kodu": paket_kodu,
            "bitis_tarihi": bitis_tarihi,
            "etiket": (
                f"{kurum_adi} · {kurum_id} · "
                f"{paket.get('gorunen_ad', paket_kodu)} · {bitis_tarihi.isoformat()}"
            ),
        }

    return sorted(
        en_guncel_lisanslar.values(),
        key=lambda kayit: kayit["etiket"].casefold(),
    )


def _dagitim_imza_ayarlarini_dogrula() -> None:
    from src.imza_ed25519 import ayar_degerini_al, imza_dogrula, imza_uret

    lisans_ozel = ayar_degerini_al("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR")
    lisans_acik = ayar_degerini_al("SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR")
    guncelleme_acik = ayar_degerini_al("SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR")
    eksikler = []
    if not lisans_ozel:
        eksikler.append("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR")
    if not guncelleme_acik:
        eksikler.append("SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR")
    if eksikler:
        raise RuntimeError(
            "Güvenli dağıtım için yönetici ortamında şu anahtarları yapılandırın: "
            + ", ".join(eksikler)
        )

    if lisans_acik and not imza_dogrula(
        b"sefaasevi-lisans-anahtar-eslesme",
        imza_uret(b"sefaasevi-lisans-anahtar-eslesme", ozel_anahtar=lisans_ozel),
        acik_anahtar=lisans_acik,
    ):
        raise RuntimeError("Lisans imzalama ve doğrulama anahtarları eşleşmiyor.")


def _yeni_fernet_anahtari_uret() -> str:
    try:
        from cryptography.fernet import Fernet
        return Fernet.generate_key().decode("utf-8")
    except Exception:
        import base64, secrets
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8")


def _secrets_lisans_imzasi_hesapla(
    kurum_id: str,
    bitis_tarihi_str: str,
    paket_kodu: str = "",
    paket_modulleri: List[str] | None = None,
) -> str:
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    tarih_parca = str(bitis_tarihi_str or "").strip()[:10]
    mesaj = (
        f"{temiz_kurum}|{tarih_parca}"
        if not paket_kodu or paket_modulleri is None
        else f"{temiz_kurum}|{tarih_parca}|{paket_kodu}|{','.join(sorted(set(paket_modulleri)))}"
    )
    from src.imza_ed25519 import ayar_degerini_al

    ozel_anahtar = ayar_degerini_al("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR")
    if not ozel_anahtar:
        raise RuntimeError(
            "Yeni lisans üretmek için SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR yapılandırılmalıdır."
        )
    from src.imza_ed25519 import imza_uret

    return imza_uret(
        mesaj.encode("utf-8"),
        ozel_anahtar=ozel_anahtar,
    )

def _pdks_secrets_satirlari_uret(
    paket_turu: str,          # "musteri" | "demo" | "admin"
    kurum_kodu: str,
    fernet_key: str,
    yerel_port: int = 8501,
    yerel_ip: str = "",
    bulut_url: str = "",
) -> list[str]:
    paket = (paket_turu or "musteri").strip().lower()
    kid = (kurum_kodu or "kurum").strip().lower()

    pdks_secret = hashlib.sha256(
        f"pdks|{paket}|{kid}|{fernet_key}".encode("utf-8")
    ).hexdigest()

    satirlar = [f'PDKS_SECRET_KEY = "{pdks_secret}"']

    if paket == "admin":
        if bulut_url:
            satirlar.append(f'PDKS_BASE_URL = "{bulut_url.rstrip("/")}"')
    else:
        hedef_ip = (yerel_ip or "").strip() or "192.168.1.50"
        satirlar.append(f'PDKS_YEREL_URL = "http://{hedef_ip}:{yerel_port}"')

    return satirlar

def _musteri_secrets_toml_olustur(
    kurum_id: str,
    kurum_adi: str,
    kurum_il: str,
    bitis_tarihi_str: str,
    fernet_key: str = "",
    master_key: str = "",
    paket_kodu: str = "",
    paket_adi: str = "Kurumsal",
    paket_modulleri: List[str] | None = None,
) -> str:
    temiz_kurum = kurum_kodu_temizle(kurum_id or kurum_adi)
    ad_temiz = str(kurum_adi or temiz_kurum.upper()).strip()
    il_temiz = str(kurum_il or "ANKARA").strip().upper()
    tarih_str = str(bitis_tarihi_str or "").strip()[:10]
    imza_kodu = _secrets_lisans_imzasi_hesapla(
        temiz_kurum,
        tarih_str,
        paket_kodu=paket_kodu,
        paket_modulleri=paket_modulleri,
    )
    f_key = fernet_key.strip() or _yeni_fernet_anahtari_uret()
    _pdks_blok = "\n".join(
     _pdks_secrets_satirlari_uret(
         paket_turu="musteri",
         kurum_kodu=temiz_kurum,
         fernet_key=f_key,
         yerel_port=8501,
     )
 )
    m_key = master_key.strip() or random_secrets.token_urlsafe(32)
    urun_adi = str(
        st.secrets.get("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    ).strip()
    destek_eposta = str(st.secrets.get("DESTEK_EPOSTA", "sefaunaltopcu@gmail.com")).strip()
    destek_tel = str(st.secrets.get("DESTEK_TELEFON", "05384003011")).strip()
    guncelleme_feed_url = str(st.secrets.get("GUNCELLEME_FEED_SUPABASE_URL", "") or "").strip()
    guncelleme_feed_anahtar = str(st.secrets.get("GUNCELLEME_FEED_SUPABASE_ANON_KEY", "") or "").strip()
    from src.imza_ed25519 import ayar_degerini_al, acik_anahtari_ozelden_uret

    lisans_dogrulama_anahtari = ayar_degerini_al(
        "SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR"
    )
    lisans_imzalama_anahtari = ayar_degerini_al(
        "SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR"
    )
    if not lisans_dogrulama_anahtari and lisans_imzalama_anahtari:
        lisans_dogrulama_anahtari = acik_anahtari_ozelden_uret(
            lisans_imzalama_anahtari
        )
    update_dogrulama_anahtari = ayar_degerini_al(
        "SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR"
    )
    update_imzalama_anahtari = ayar_degerini_al(
        "SEFAASEVI_UPDATE_IMZALAMA_OZEL_ANAHTAR"
    )
    if not update_dogrulama_anahtari and update_imzalama_anahtari:
        update_dogrulama_anahtari = acik_anahtari_ozelden_uret(
            update_imzalama_anahtari
        )
    kurum_veri_dizini = f"C:/sefaasevi_yerel/{temiz_kurum}"

    paket_modul_satiri = (
        f"\nPAKET_MODULLERI = [{', '.join(json.dumps(m, ensure_ascii=False) for m in paket_modulleri)}]"
        if paket_modulleri is not None
        else ""
    )
    paket_kodu_satiri = f'\nPAKET_KODU = "{paket_kodu}"' if paket_kodu else ""
    return f"""# ==============================================================================
# sefaasevi — Müşteri Kurulum Yapılandırması (.streamlit/secrets.toml)
# ==============================================================================

YEREL_VERITABANI_AKTIF = true
YEREL_DB_YOLU = {json.dumps(kurum_veri_dizini + "/sefaasevi.sqlite", ensure_ascii=False)}
YEREL_YEDEK_KLASORU = {json.dumps(kurum_veri_dizini + "/yedekler", ensure_ascii=False)}

SUPABASE_URL = ""
SUPABASE_KEY = ""

# Bu kuruma özel şifreleme anahtarı (Teslimattan sonra değiştirmeyin)
FERNET_KEY = {json.dumps(f_key, ensure_ascii=False)}
{_pdks_blok}
MASTER_KEY = {json.dumps(m_key, ensure_ascii=False)}

# Lisans ve Süre Doğrulama (Tarihe müdahale edilirse imza uyuşmaz ve sistem kilitlenir)
PAKET_ADI = {json.dumps(paket_adi, ensure_ascii=False)}
KURUM_ID = {json.dumps(temiz_kurum, ensure_ascii=False)}
KURUM_ADI = {json.dumps(ad_temiz, ensure_ascii=False)}
KURUM_IL = {json.dumps(il_temiz, ensure_ascii=False)}
KURUM_LISANS_BITIS = {json.dumps(tarih_str, ensure_ascii=False)}
KURUM_LISANS_IMZA = {json.dumps(imza_kodu, ensure_ascii=False)}{paket_kodu_satiri}{paket_modul_satiri}
SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR = {json.dumps(lisans_dogrulama_anahtari, ensure_ascii=False)}
SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR = {json.dumps(update_dogrulama_anahtari, ensure_ascii=False)}

URUN_ADI = "{urun_adi}"
APP_URL = "http://localhost:8501"
DESTEK_EPOSTA = "{destek_eposta}"
DESTEK_TELEFON = "{destek_tel}"

MAIL_SENDER = ""
MAIL_PASSWORD = ""
MAIL_RECIPIENT = ""
MAIL_SERVER = "smtp.gmail.com"
MAIL_PORT = "587"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = ""
SMTP_PASS = ""
GUNCELLEME_FEED_SUPABASE_URL = {json.dumps(guncelleme_feed_url, ensure_ascii=False)}
GUNCELLEME_FEED_SUPABASE_ANON_KEY = {json.dumps(guncelleme_feed_anahtar, ensure_ascii=False)}
"""


def _demo_secrets_toml_olustur(
    kurum_id: str,
    kurum_adi: str,
    kurum_il: str,
    gecerlilik_gun: int = 3,
    demo_kodu: str = "",
) -> str:
    """Süreli Demo Paketi (Demo_Dosyasi) için izole secrets.toml içeriği üretir."""
    temiz_kurum = kurum_kodu_temizle(kurum_id or kurum_adi or "demo-asevi")
    ad_temiz = str(kurum_adi or "DEMO AŞEVİ").strip()
    il_temiz = str(kurum_il or "ERZURUM / AZİZİYE").strip().upper()
    bitis_tarihi_str = (
        datetime.date.today() + datetime.timedelta(days=max(1, int(gecerlilik_gun)))
    ).strftime("%Y-%m-%d")
    imza_kodu = _secrets_lisans_imzasi_hesapla(temiz_kurum, bitis_tarihi_str)
    f_key = _yeni_fernet_anahtari_uret()        
    _pdks_blok = "\n".join(
        _pdks_secrets_satirlari_uret(
            paket_turu="demo",
            kurum_kodu=temiz_kurum,
            fernet_key=f_key,
            yerel_port=8503,
        )
    )
    from src.imza_ed25519 import ayar_degerini_al, acik_anahtari_ozelden_uret

    lisans_dogrulama_anahtari = ayar_degerini_al(
        "SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR"
    )
    lisans_imzalama_anahtari = ayar_degerini_al(
        "SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR"
    )
    if not lisans_dogrulama_anahtari and lisans_imzalama_anahtari:
        lisans_dogrulama_anahtari = acik_anahtari_ozelden_uret(
            lisans_imzalama_anahtari
        )
    update_dogrulama_anahtari = ayar_degerini_al(
        "SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR"
    )
    update_imzalama_anahtari = ayar_degerini_al(
        "SEFAASEVI_UPDATE_IMZALAMA_OZEL_ANAHTAR"
    )
    if not update_dogrulama_anahtari and update_imzalama_anahtari:
        update_dogrulama_anahtari = acik_anahtari_ozelden_uret(
            update_imzalama_anahtari
        )
    urun_adi = str(
        st.secrets.get("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    ).strip()
    destek_eposta = str(st.secrets.get("DESTEK_EPOSTA", "sefaunaltopcu@gmail.com")).strip()
    destek_tel = str(st.secrets.get("DESTEK_TELEFON", "05384003011")).strip()

    return f"""# ==============================================================================
# sefaasevi — SÜRELİ DEMO KURULUM YAPILANDIRMASI (.streamlit/secrets.toml)
# ==============================================================================

YEREL_VERITABANI_AKTIF = true
YEREL_DB_YOLU = {json.dumps(f"C:/sefaasevi_demo_yerel/{temiz_kurum}/sefaasevi_demo.sqlite")}
YEREL_YEDEK_KLASORU = {json.dumps(f"C:/sefaasevi_demo_yerel/{temiz_kurum}/yedekler")}

SUPABASE_URL = ""
SUPABASE_KEY = ""

FERNET_KEY = "{f_key}"
{_pdks_blok}
MASTER_KEY = "{random_secrets.token_urlsafe(32)}"

# Süreli Demo Kimlik & Lisans İmza Doğrulaması
KURUM_ID = "{temiz_kurum}"
KURUM_ADI = "{ad_temiz} (DEMO)"
KURUM_IL = "{il_temiz}"
KURUM_LISANS_BITIS = "{bitis_tarihi_str}"
KURUM_LISANS_IMZA = "{imza_kodu}"
DEMO_ERISIM_KODU = "{demo_kodu}"
SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR = {json.dumps(lisans_dogrulama_anahtari, ensure_ascii=False)}
SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR = {json.dumps(update_dogrulama_anahtari, ensure_ascii=False)}

URUN_ADI = "{urun_adi}"
APP_URL = "http://localhost:8503"
DESTEK_EPOSTA = "{destek_eposta}"
DESTEK_TELEFON = "{destek_tel}"

MAIL_SENDER = ""
MAIL_PASSWORD = ""
MAIL_RECIPIENT = ""
MAIL_SERVER = "smtp.gmail.com"
MAIL_PORT = "587"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = ""
SMTP_PASS = ""
"""


def _admin_secrets_toml_olustur(
    master_key: str = "",
    mail_sifre: str = "",
) -> str:
    """Süper Admin (aziziye-asevi / admin) klasörü için sabit secrets.toml içeriği üretir."""
    f_key = _yeni_fernet_anahtari_uret()
    _pdks_blok = "\n".join(
     _pdks_secrets_satirlari_uret(
         paket_turu="admin",
         kurum_kodu="aziziye-asevi",
         fernet_key=f_key,
         yerel_port=8502,
         bulut_url="https://aziziyeasevitakip.streamlit.app",
     )
 )
    urun_adi = str(
        st.secrets.get("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    ).strip()
    destek_eposta = str(st.secrets.get("DESTEK_EPOSTA", "sefaunaltopcu@gmail.com")).strip()
    destek_tel = str(st.secrets.get("DESTEK_TELEFON", "05384003011")).strip()
    m_recipient = str(st.secrets.get("MAIL_RECIPIENT", "sefaunaltopcu@gmail.com")).strip()

    admin_master_key = (
        master_key.strip()
        or random_secrets.token_urlsafe(32)
    )
    return f"""# ==============================================================================
# sefaasevi — SÜPER ADMİN (aziziye-asevi / admin) SABİT YAPILANDIRMASI
# ==============================================================================

YEREL_VERITABANI_AKTIF = true
YEREL_DB_YOLU = "C:/sefaasevi_admin_yerel/sefaasevi_admin.sqlite"
YEREL_YEDEK_KLASORU = "C:/sefaasevi_admin_yerel/yedekler"

SUPABASE_URL = ""
SUPABASE_KEY = ""

FERNET_KEY = {json.dumps(f_key, ensure_ascii=False)}
{_pdks_blok}
MASTER_KEY = {json.dumps(admin_master_key, ensure_ascii=False)}

# Süper Admin Kimliği
KURUM_ID = "aziziye-asevi"
KURUM_ADI = "AZİZİYE AŞEVİ (SÜPER ADMİN)"
KURUM_IL = "ERZURUM / AZİZİYE"

URUN_ADI = "{urun_adi}"
APP_URL = "http://localhost:8502"
DESTEK_EPOSTA = "{destek_eposta}"
DESTEK_TELEFON = "{destek_tel}"

MAIL_SENDER = ""
MAIL_PASSWORD = ""
MAIL_RECIPIENT = {json.dumps(m_recipient, ensure_ascii=False)}
MAIL_SERVER = "smtp.gmail.com"
MAIL_PORT = "587"

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = ""
SMTP_PASS = ""
SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR = ""
SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR = ""
SEFAASEVI_UPDATE_IMZALAMA_OZEL_ANAHTAR = ""
SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR = ""
"""


def _kurulum_bat_icerigi(
    vbs_dosya_adi: str = "sefaasevi_Baslat.vbs",
    kisayol_adi: str = "sefaasevi",
) -> str:
    """Müşteri, Demo veya Admin bilgisayarında gömülü/sistem Python ile kütüphaneleri kuran ve kısayol oluşturan Kurulum.bat metni."""
    return (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        "title sefaasevi - Otomatik Sistem Kurulumu\r\n"
        'cd /d "%~dp0"\r\n'
        "echo ======================================================\r\n"
        "echo   sefaasevi - Kurumsal Asevi Yonetim Sistemi Kurulumu\r\n"
        "echo ======================================================\r\n"
        "echo.\r\n"
        'set "PY_EXE=%PYTHON_EXE%"\r\n'
        'if not defined PY_EXE set "PY_EXE=python"\r\n'
        "echo [1/4] Paket yoneticisi kontrol ediliyor...\r\n"
        '"%PY_EXE%" -m pip --version >nul 2>&1 && "%PY_EXE%" -m pip install --upgrade pip >nul 2>&1\r\n'
        "echo.\r\n"
        "echo [2/4] Gerekli kutuphaneler yukleniyor...\r\n"
        'if exist "%~dp0wheels" (\r\n'
        '    if exist requirements.txt (\r\n'
        '        "%PY_EXE%" -m pip install --no-index --find-links="%~dp0wheels" -r requirements.txt\r\n'
        "    ) else (\r\n"
        '        "%PY_EXE%" -m pip install --no-index --find-links="%~dp0wheels" streamlit pandas openpyxl cryptography fpdf2 plotly requests\r\n'
        "    )\r\n"
        ") else (\r\n"
        '    if exist requirements.txt (\r\n'
        '        "%PY_EXE%" -m pip install -r requirements.txt\r\n'
        "    ) else (\r\n"
        '        "%PY_EXE%" -m pip install streamlit pandas openpyxl cryptography fpdf2 plotly requests\r\n'
        "    )\r\n"
        ")\r\n"
        "echo.\r\n"
        "echo [3/4] Yerel veritabani ve yedekleme klasorleri hazirlaniyor...\r\n"
        'if not exist "C:\\sefaasevi_yerel\\yedekler" mkdir "C:\\sefaasevi_yerel\\yedekler"\r\n'
        'if not exist "C:\\sefaasevi_admin_yerel\\yedekler" mkdir "C:\\sefaasevi_admin_yerel\\yedekler"\r\n'
        'if not exist "C:\\sefaasevi_demo_yerel\\yedekler" mkdir "C:\\sefaasevi_demo_yerel\\yedekler"\r\n'
        "echo.\r\n"
        "echo [4/4] Masaustu kisayolu olusturuluyor...\r\n"
        f'powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath(\'Desktop\') + \'\\{kisayol_adi}.lnk\'); $s.TargetPath = \'%~dp0{vbs_dosya_adi}\'; $s.WorkingDirectory = \'%~dp0\'; $s.IconLocation = \'shell32.dll,21\'; $s.Save()" >nul 2>&1\r\n'
        "echo.\r\n"
        "echo ======================================================\r\n"
        "echo   KURULUM BASARIYLA TAMAMLANDI!\r\n"
        f"echo   Masaustundeki '{kisayol_adi}' kisayoluna cift tiklayarak baslatabilirsiniz.\r\n"
        "echo ======================================================\r\n"
        "pause\r\n"
    )


def _uyumlu_pyc_derle(kaynak_py: str, hedef_pyc: str) -> None:
    """Aktif Python yorumlayıcısının geçerli magic number başlığı ile .pyc dosyası üretir."""
    py_compile.compile(kaynak_py, cfile=hedef_pyc, doraise=True)


def _toplu_pyd_derle(py_dosya_yollari: List[str], cikti_klasoru: str) -> Dict[str, str]:
    """Verilen .py dosyalarını tek seferlik toplu Cython çağrısıyla .pyd ikili modüllerine derler."""
    sonuc_haritasi: Dict[str, str] = {}
    if not py_dosya_yollari:
        return sonuc_haritasi
    try:
        import shutil
        import subprocess
        import sys

        gecici_calisma = os.path.join(cikti_klasoru, "_cy_toplu")
        os.makedirs(gecici_calisma, exist_ok=True)
        kopya_listesi: List[str] = []
        for kaynak in py_dosya_yollari:
            ad = os.path.basename(kaynak)
            hedef = os.path.join(gecici_calisma, ad)
            shutil.copy2(kaynak, hedef)
            kopya_listesi.append(hedef)

        setup_py = os.path.join(gecici_calisma, "setup_build.py")
        with open(setup_py, "w", encoding="utf-8") as sf:
            sf.write(
                "from setuptools import setup\n"
                "from Cython.Build import cythonize\n"
                f"setup(ext_modules=cythonize({kopya_listesi!r}, compiler_directives={{'language_level': '3'}}, quiet=True))\n"
            )

        res = subprocess.run(
            [sys.executable, setup_py, "build_ext", "--inplace"],
            cwd=gecici_calisma,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=180,
        )
        if res.returncode == 0:
            for dosya in os.listdir(gecici_calisma):
                if dosya.endswith(".pyd"):
                    mod_kok = dosya.split(".")[0]
                    hedef_pyd = os.path.join(cikti_klasoru, dosya)
                    shutil.move(os.path.join(gecici_calisma, dosya), hedef_pyd)
                    sonuc_haritasi[mod_kok] = hedef_pyd
    except Exception:
        pass
    return sonuc_haritasi


def _python_surum_kontrol_bat_icerigi(beklenen_surum: str) -> str:
    """Find or install the packaged Python minor version and export its executable paths."""
    import sys

    tam_surum = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    return (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        'cd /d "%~dp0"\r\n'
        f'set "BEKLENEN_PY={beklenen_surum}"\r\n'
        f'set "BEKLENEN_PY_DIR={beklenen_surum.replace(".", "")}"\r\n'
        'set "PYTHON_EXE="\r\n'
        'set "PYTHONW_EXE="\r\n\r\n'
        'if exist "%~dp0python_embed\\python.exe" (\r\n'
        '    "%~dp0python_embed\\python.exe" -c "import sys; sys.exit(0 if f\'{sys.version_info.major}.{sys.version_info.minor}\' == \'%BEKLENEN_PY%\' else 1)" >nul 2>&1\r\n'
        '    if not errorlevel 1 set "PYTHON_EXE=%~dp0python_embed\\python.exe"\r\n'
        ")\r\n\r\n"
        'if not defined PYTHON_EXE (\r\n'
        '    where py >nul 2>&1\r\n'
        "    if not errorlevel 1 (\r\n"
        '        for /f "delims=" %%P in (\'py -%BEKLENEN_PY% -c "import sys; print(sys.executable)" 2^>nul\') do set "PYTHON_EXE=%%P"\r\n'
        "    )\r\n"
        ")\r\n\r\n"
        'if not defined PYTHON_EXE (\r\n'
        '    where python >nul 2>&1\r\n'
        "    if not errorlevel 1 (\r\n"
        '        python -c "import sys; sys.exit(0 if f\'{sys.version_info.major}.{sys.version_info.minor}\' == \'%BEKLENEN_PY%\' else 1)" >nul 2>&1\r\n'
        '        if not errorlevel 1 for /f "delims=" %%P in (\'python -c "import sys; print(sys.executable)" 2^>nul\') do set "PYTHON_EXE=%%P"\r\n'
        "    )\r\n"
        ")\r\n\r\n"
        'if not defined PYTHON_EXE (\r\n'
        "    where winget >nul 2>&1\r\n"
        "    if not errorlevel 1 (\r\n"
        '        winget install --id Python.Python.%BEKLENEN_PY% --exact --silent --accept-package-agreements --accept-source-agreements >nul 2>&1\r\n'
        "    )\r\n"
        '    if not defined PYTHON_EXE where py >nul 2>&1\r\n'
        '    if not defined PYTHON_EXE if not errorlevel 1 for /f "delims=" %%P in (\'py -%BEKLENEN_PY% -c "import sys; print(sys.executable)" 2^>nul\') do set "PYTHON_EXE=%%P"\r\n'
        '    for %%P in ("%LocalAppData%\\Programs\\Python\\Python%BEKLENEN_PY_DIR%\\python.exe" "%ProgramFiles%\\Python%BEKLENEN_PY_DIR%\\python.exe") do (\r\n'
        '        if not defined PYTHON_EXE if exist "%%~P" (\r\n'
        '            "%%~P" -c "import sys; sys.exit(0 if f\'{sys.version_info.major}.{sys.version_info.minor}\' == \'%BEKLENEN_PY%\' else 1)" >nul 2>&1\r\n'
        '            if not errorlevel 1 set "PYTHON_EXE=%%~P"\r\n'
        "        )\r\n"
        "    )\r\n"
        ")\r\n\r\n"
        'if not defined PYTHON_EXE (\r\n'
        f'    echo [BILGI] Python {beklenen_surum} bulunamadi; resmi kurulum paketi indiriliyor...\r\n'
        '    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference=\'Stop\'; $url=\'https://www.python.org/ftp/python/'
        f'{tam_surum}/python-{tam_surum}-amd64.exe\'; $installer=Join-Path $env:TEMP \'sefaasevi-python-{tam_surum}-amd64.exe\'; Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $installer; Start-Process -FilePath $installer -ArgumentList \'/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=1 Include_pip=1\' -Wait; Remove-Item $installer -Force"\r\n'
        '    if not defined PYTHON_EXE where py >nul 2>&1\r\n'
        '    if not defined PYTHON_EXE if not errorlevel 1 for /f "delims=" %%P in (\'py -%BEKLENEN_PY% -c "import sys; print(sys.executable)" 2^>nul\') do set "PYTHON_EXE=%%P"\r\n'
        '    for %%P in ("%LocalAppData%\\Programs\\Python\\Python%BEKLENEN_PY_DIR%\\python.exe" "%ProgramFiles%\\Python%BEKLENEN_PY_DIR%\\python.exe") do (\r\n'
        '        if not defined PYTHON_EXE if exist "%%~P" (\r\n'
        '            "%%~P" -c "import sys; sys.exit(0 if f\'{sys.version_info.major}.{sys.version_info.minor}\' == \'%BEKLENEN_PY%\' else 1)" >nul 2>&1\r\n'
        '            if not errorlevel 1 set "PYTHON_EXE=%%~P"\r\n'
        "        )\r\n"
        '    )\r\n'
        ")\r\n\r\n"
        'if not defined PYTHON_EXE (\r\n'
        '    echo [HATA] Python %BEKLENEN_PY% otomatik olarak kurulamadi.\r\n'
        '    echo Internet baglantisini ve kurulum izinlerini kontrol edip Kurulum.bat dosyasini tekrar calistirin.\r\n'
        "    exit /b 1\r\n"
        ")\r\n"
        'for %%I in ("%PYTHON_EXE%") do set "PYTHONW_EXE=%%~dpIpythonw.exe"\r\n'
        'if not exist "%PYTHONW_EXE%" set "PYTHONW_EXE=%PYTHON_EXE%"\r\n'
        "exit /b 0\r\n"
    )


def _ortak_kurulum_ve_baslat_hazirla(
    ana_klasor: str,
    port: int,
    baslatici_onek: str,
    beklenen_surum: str,
    guncel_python_sarti: bool = True,
    gomulu_python_tercih: bool = True,
) -> tuple[str, str, str, str, str]:
    """Demo, Satış ve Admin paketleri için ortak kurulum, engel kaldırma ve başlatıcı dosyalarını üretir."""
    bat_adi = f"{baslatici_onek}_ArkaPlan.bat"
    vbs_adi = f"{baslatici_onek}_Baslat.vbs"
    py_kontrol_adi = "PYTHON_SURUM_KONTROL.bat"

    unblock_satiri = (
        'powershell -NoProfile -ExecutionPolicy Bypass -Command '
        '"Get-ChildItem -Path \'%~dp0\' -Recurse -File -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue" >nul 2>&1\r\n'
    )

    if gomulu_python_tercih:
        py_calistir_satiri = (
            'if defined PYTHONW_EXE (\r\n'
            f'    start "" /B "%PYTHONW_EXE%" -m streamlit run app.py --server.headless true --server.port {port} --browser.gatherUsageStats false\r\n'
            ") else (\r\n"
            f'    start "" /B pythonw -m streamlit run app.py --server.headless true --server.port {port} --browser.gatherUsageStats false\r\n'
            ")\r\n"
        )
    else:
        py_calistir_satiri = (
            f'start "" /B pythonw -m streamlit run app.py --server.headless true --server.port {port} --browser.gatherUsageStats false\r\n'
        )

    if guncel_python_sarti:
        surum_kontrol_metni = _python_surum_kontrol_bat_icerigi(beklenen_surum)
        on_kontrol_satiri = (
            f'call "%~dp0{py_kontrol_adi}"\r\n'
            "if %errorlevel% neq 0 exit /b 1\r\n"
        )
    else:
        surum_kontrol_metni = ""
        on_kontrol_satiri = ""

    kurulum_icerigi = (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        'cd /d "%~dp0"\r\n'
        + unblock_satiri
        + on_kontrol_satiri
        + _kurulum_bat_icerigi(
            vbs_dosya_adi=vbs_adi,
            kisayol_adi=baslatici_onek,
        )
    )

    bat_icerik = (
        "@echo off\r\n"
        'cd /d "%~dp0"\r\n'
        + unblock_satiri
        + on_kontrol_satiri
        + py_calistir_satiri
        + "timeout /t 4 /nobreak >nul\r\n"
        + f'start "" "http://localhost:{port}"\r\n'
    )

    vbs_icerik = (
        'Set WshShell = CreateObject("WScript.Shell")\r\n'
        'strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)\r\n'
        f'WshShell.Run Chr(34) & strPath & "\\{bat_adi}" & Chr(34), 0, False\r\n'
    )

    return bat_adi, vbs_adi, py_kontrol_adi, surum_kontrol_metni, kurulum_icerigi + "\r\n" + bat_icerik + "\r\n" + vbs_icerik


def _derlenmis_paket_zip_uret(
    secrets_toml_metni: str,
    ana_klasor: str = "Satis_Dosyasi",
    port: int = 8501,
    baslatici_onek: str = "sefaasevi",
    ek_dosyalar: Dict[str, str | bytes] | None = None,
    pyd_derle: bool = False,
    guncel_python_sarti: bool = True,
) -> bytes:
    """Proje dosyalarından .pyc (veya isteğe bağlı .pyd) korumalı, gömülü Python destekli ZIP arşivi üretir."""
    import sys

    proje_koku = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    beklenen_surum = f"{sys.version_info.major}.{sys.version_info.minor}"
    buf = io.BytesIO()

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for kok_dosya in ("app.py", "requirements.txt"):
            tam_yol = os.path.join(proje_koku, kok_dosya)
            if os.path.isfile(tam_yol):
                zf.write(tam_yol, f"{ana_klasor}/{kok_dosya}")

        cfg_yol = os.path.join(proje_koku, ".streamlit", "config.toml")
        if os.path.isfile(cfg_yol):
            zf.write(cfg_yol, f"{ana_klasor}/.streamlit/config.toml")
        zf.writestr(f"{ana_klasor}/Kurulum_ve_Baslat.bat", '@echo off\nchcp 65001 >nul\ntitle sefaasevi - Kurumsal Kurulum ve Baslatma\ncd /d "%~dp0"\n\necho [1/4] Python ortami kontrol ediliyor...\npython --version >nul 2>&1\nif %errorlevel% neq 0 (\n    echo Bilgisayarda Python bulunamadi. Resmi Python 3.12 indiriliyor ve sessizce kuruluyor...\n    powershell -Command "Invoke-WebRequest -Uri \'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe\' -OutFile \'%TEMP%\\python_kur.exe\'"\n    "%TEMP%\\python_kur.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0\n    set "PATH=%LOCALAPPDATA%\\Programs\\Python\\Python312;%LOCALAPPDATA%\\Programs\\Python\\Python312\\Scripts;%PATH%"\n)\n\nif not exist ".venv\\Scripts\\python.exe" (\n    echo [2/4] Izole uygulama ortami hazirlaniyor...\n    python -m venv .venv\n)\n\necho [3/4] Gerekli kutuphaneler ve kaynak kod korumasi uygulaniyor...\n".venv\\Scripts\\python.exe" -m pip install --upgrade pip --quiet\nif exist "requirements.txt" (\n    ".venv\\Scripts\\python.exe" -m pip install -r requirements.txt --quiet\n)\n\n".venv\\Scripts\\python.exe" -c "from src.guncelleme_yoneticisi import kaynak_kodlari_pyc_koru; kaynak_kodlari_pyc_koru(\'.\')"\n\necho [4/4] Masaustu kisayolu olusturuluyor ve uygulama baslatiliyor...\npowershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath(\'Desktop\') + \'\\sefaasevi.lnk\'); $s.TargetPath = \'%~dp0.venv\\Scripts\\pythonw.exe\'; $s.Arguments = \'\\"%~dp0baslat.py\\"\'; $s.WorkingDirectory = \'%~dp0\'; $s.Save()"\n\nstart "" ".venv\\Scripts\\pythonw.exe" "%~dp0baslat.py"\nexit\n')
        zf.writestr(f"{ana_klasor}/.streamlit/secrets.toml", secrets_toml_metni.encode("utf-8"))

        for ops_klasor in ("python_embed", "wheels"):
            ops_yol = os.path.join(proje_koku, ops_klasor)
            if os.path.isdir(ops_yol):
                for r_dir, _, f_list in os.walk(ops_yol):
                    rel_o = os.path.relpath(r_dir, ops_yol)
                    for f_item in f_list:
                        tam_o = os.path.join(r_dir, f_item)
                        arc_o = (
                            f"{ana_klasor}/{ops_klasor}/{f_item}"
                            if rel_o == "."
                            else f"{ana_klasor}/{ops_klasor}/{rel_o}/{f_item}"
                        )
                        zf.write(tam_o, arc_o)

        src_koku = os.path.join(proje_koku, "src")
        with tempfile.TemporaryDirectory() as tmp_dir:
            derlenecek_py_listesi: List[str] = []
            if os.path.isdir(src_koku):
                for root, dirs, files in os.walk(src_koku):
                    dirs[:] = [d for d in dirs if d != "__pycache__"]
                    rel_dir = os.path.relpath(root, src_koku)
                    for fn in files:
                        if not fn.endswith(".py"):
                            continue
                        kaynak_py = os.path.join(root, fn)
                        if fn == "__init__.py":
                            arc_init = (
                                f"{ana_klasor}/src/{fn}"
                                if rel_dir == "."
                                else f"{ana_klasor}/src/{rel_dir}/{fn}"
                            )
                            zf.write(kaynak_py, arc_init)
                        else:
                            derlenecek_py_listesi.append(kaynak_py)

            pyd_haritasi: Dict[str, str] = {}
            if pyd_derle and derlenecek_py_listesi:
                try:
                    ham_pyd = _toplu_pyd_derle(derlenecek_py_listesi, tmp_dir)
                    if isinstance(ham_pyd, dict):
                        pyd_haritasi = ham_pyd
                except Exception:
                    pyd_haritasi = {}

            for kaynak_py in derlenecek_py_listesi:
                rel_dir = os.path.relpath(os.path.dirname(kaynak_py), src_koku)
                fn = os.path.basename(kaynak_py)
                mod_kok = fn[:-3]

                pyd_aday = pyd_haritasi.get(mod_kok)
                if pyd_aday and os.path.isfile(pyd_aday):
                    pyd_adi = os.path.basename(pyd_aday)
                    arc_pyd = (
                        f"{ana_klasor}/src/{pyd_adi}"
                        if rel_dir == "."
                        else f"{ana_klasor}/src/{rel_dir}/{pyd_adi}"
                    )
                    zf.write(pyd_aday, arc_pyd)
                    # Güvenlik: Derlenmiş .pyd dosyası varken açık kaynak .py dosyası pakete eklenmez
                    continue

                arc_py = (
                    f"{ana_klasor}/src/{fn}"
                    if rel_dir == "."
                    else f"{ana_klasor}/src/{rel_dir}/{fn}"
                )
                zf.write(kaynak_py, arc_py)

        import json as _json_pkt

        from src.imzali_baslatici import baslat_py_icerigi, kur_ve_baslat_ps1_icerigi, powershell_kisayol_lnk_uret

        ayar_icerik = _json_pkt.dumps(
            {
                "port": int(port),
                "kisayol_adi": baslatici_onek,
                "beklenen_surum": beklenen_surum,
            },
            ensure_ascii=False,
            indent=2,
        )
        zf.writestr(f"{ana_klasor}/baslatici_ayar.json", ayar_icerik.encode("utf-8"))
        zf.writestr(f"{ana_klasor}/baslat.py", baslat_py_icerigi().encode("utf-8"))
        zf.writestr(f"{ana_klasor}/kur_ve_baslat.ps1", kur_ve_baslat_ps1_icerigi().encode("utf-8"))
        zf.writestr(f"{ana_klasor}/{baslatici_onek}.lnk", powershell_kisayol_lnk_uret("kur_ve_baslat.ps1"))        
        zf.writestr(f"{ana_klasor}/data/.gitkeep", b"")

        if ek_dosyalar:
            for d_adi, d_icerik in ek_dosyalar.items():
                if isinstance(d_icerik, bytes):
                    zf.writestr(f"{ana_klasor}/{d_adi}", d_icerik)
                else:
                    zf.writestr(f"{ana_klasor}/{d_adi}", str(d_icerik).encode("utf-8"))

    return buf.getvalue()


def _satis_paketi_zip_uret(
    secrets_toml_metni: str,
    kurum_id: str = "",
    bitis_tarihi: str = "",
    max_kullanici: int = 15,
    paket_adi: str = "Kurumsal",
    paket_modulleri: List[str] | None = None,
    pyd_derle: bool = False,
    max_arac: int | None = None,
) -> bytes:
    """Müşteri Satış Dosyası ZIP arşivi ve içine gömülü offline_lisans.lic üretir."""
    _dagitim_imza_ayarlarini_dogrula()
    ek_dosyalar: Dict[str, str | bytes] = {}
    if kurum_id and bitis_tarihi:
        from src.offline_lisans import satis_paketi_lisans_dosyasi_hazirla

        lic_yol, lic_kod = satis_paketi_lisans_dosyasi_hazirla(
            kurum_id=kurum_id,
            bitis_tarihi=bitis_tarihi,
            max_kullanici=max_kullanici,
            paket_adi=paket_adi,
            moduller=paket_modulleri,
            max_arac=max_arac,
        )
        ek_dosyalar[lic_yol] = lic_kod

    m_key = _secrets_metninden_master_key_oku(secrets_toml_metni)
    return _satis_zip_src_sifrele(_derlenmis_paket_zip_uret(
        secrets_toml_metni=secrets_toml_metni,
        ana_klasor="Satis_Dosyasi",
        port=8501,
        baslatici_onek="sefaasevi",
        ek_dosyalar=ek_dosyalar or None,
        pyd_derle=pyd_derle,
        guncel_python_sarti=True,
    ), kurum_id, master_key=m_key)


def _mevcut_musteri_paket_guncelleme_zipi_uret(
    kurum_id: str,
    bitis_tarihi: str,
    paket_kodu: str,
    paket_tanimlari: Dict[str, Dict[str, Any]],
) -> bytes:
    """Var olan kuruluma yalnızca imzalı lisans dosyasını taşıyan güvenli ZIP üretir."""
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    if temiz_kurum == "aziziye-asevi":
        raise ValueError("Ana yönetici lisansı için müşteri paket güncellemesi üretilemez.")
    if paket_kodu not in paket_tanimlari:
        raise ValueError("Seçilen paket tanımı bulunamadı.")

    try:
        bitis_dt = datetime.date.fromisoformat(str(bitis_tarihi or "")[:10])
    except ValueError as exc:
        raise ValueError("Lisans bitiş tarihi geçerli değil.") from exc
    if bitis_dt < datetime.date.today():
        raise ValueError("Süresi dolmuş lisans için önce geçerli bir bitiş tarihi belirleyin.")

    paket_bilgi = paket_tanimlari[paket_kodu]
    moduller = paket_bilgi.get("moduller")
    if not isinstance(moduller, list):
        raise ValueError("Seçilen paketin modül bilgileri geçerli değil.")

    from src.imza_ed25519 import ayar_degerini_al, imza_dogrula, imza_uret

    lisans_ozel_anahtar = ayar_degerini_al(
        "SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR"
    )
    lisans_acik_anahtar = ayar_degerini_al(
        "SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR"
    )
    if not lisans_ozel_anahtar:
        raise RuntimeError(
            "Paket güncellemesi için SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR yapılandırılmalıdır."
        )
    if lisans_acik_anahtar and not imza_dogrula(
        b"sefaasevi-lisans-anahtar-eslesme",
        imza_uret(
            b"sefaasevi-lisans-anahtar-eslesme",
            ozel_anahtar=lisans_ozel_anahtar,
        ),
        acik_anahtar=lisans_acik_anahtar,
    ):
        raise RuntimeError("Lisans imzalama ve doğrulama anahtarları eşleşmiyor.")

    from src.offline_lisans import satis_paketi_lisans_dosyasi_hazirla

    lisans_yolu, lisans_kodu = satis_paketi_lisans_dosyasi_hazirla(
        kurum_id=temiz_kurum,
        bitis_tarihi=bitis_dt.isoformat(),
        max_kullanici=int(paket_bilgi.get("maks_kullanici") or 1),
        paket_adi=paket_kodu,
        moduller=[str(modul) for modul in moduller],
        max_arac=int(paket_bilgi.get("maks_arac") or 0),
    )
    modul_adlari = [
        MODUL_ETIKETLERI.get(str(modul), str(modul))
        for modul in moduller
    ]
    kilavuz = (
        "sefaasevi — MEVCUT MÜŞTERİ PAKET GÜNCELLEMESİ\n"
        "================================================\n"
        f"Kurum kodu: {temiz_kurum}\n"
        f"Yeni paket: {paket_bilgi.get('gorunen_ad', paket_kodu)}\n"
        f"Lisans bitiş tarihi: {bitis_dt.isoformat()}\n"
        f"Kullanıcı limiti: {int(paket_bilgi.get('maks_kullanici') or 1)}\n"
        f"Araç limiti: {int(paket_bilgi.get('maks_arac') or 0)}\n"
        "Yeni paket içeriği:\n"
        + "".join(f"- {ad}\n" for ad in modul_adlari)
        + "\nUYGULAMA ADIMLARI\n"
        "1. Uygulamayı kapatın ve mevcut kurulum klasörünün yedeğini alın.\n"
        "2. Bu ZIP'i mevcut sefaasevi kurulum klasörüne çıkartın.\n"
        "3. Yalnızca data/offline_lisans.lic dosyasının üzerine yazılmasına izin verin.\n"
        "4. Uygulamayı yeniden başlatın. Yeni paket bilgisi imza doğrulamasından sonra uygulanır.\n\n"
        "Bu ZIP uygulama dosyalarını, .streamlit/secrets.toml dosyasını, veritabanını "
        "ve şifreleme anahtarlarını içermez; mevcut müşteri verileri korunur.\n"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(lisans_yolu, lisans_kodu.encode("utf-8"))
        zf.writestr("PAKET_GUNCELLEME_KILAVUZU.txt", kilavuz.encode("utf-8"))
    return buf.getvalue()


def _demo_ayar_imzasi_hesapla(veri_sozluk: Dict[str, Any]) -> str:
    """demo_ayar.json içeriğini yayıncıya özel Ed25519 anahtarıyla imzalar."""
    from src.imza_ed25519 import ayar_degerini_al, imza_uret

    imzasiz = {k: v for k, v in veri_sozluk.items() if k != "imza"}
    kanonik = json.dumps(imzasiz, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return imza_uret(
        kanonik.encode("utf-8"),
        ayar_adi="SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR",
    )


def _demo_paketi_zip_uret(
    demo_secrets_metni: str,
    kurum_adi: str,
    kurum_kodu: str,
    gecerlilik_gun: int,
    demo_kodu: str = "",
    kurum_il: str = "ERZURUM / AZİZİYE",
    pyd_derle: bool = False,
) -> bytes:
    """Süreli Demo Paketi (Demo_Dosyasi) ZIP arşivi ve imzalı demo doğrulama dosyalarını üretir."""
    _dagitim_imza_ayarlarini_dogrula()
    import json

    gun_sayisi = max(1, int(gecerlilik_gun))
    temiz_il = str(kurum_il or "ERZURUM / AZİZİYE").strip().upper()
    bitis_tarihi_str = (
        datetime.date.today() + datetime.timedelta(days=gun_sayisi)
    ).strftime("%Y-%m-%d")

    bilgi_notu = (
        f"sefaasevi — DEMO KURULUM BİLGİLERİ\n"
        f"=====================================\n"
        f"Kurum Adı      : {kurum_adi}\n"
        f"Kurum Kodu     : {kurum_kodu}\n"
        f"İl / İlçe      : {temiz_il}\n"
        f"Geçerlilik     : {gun_sayisi} Gün (Bitiş: {bitis_tarihi_str})\n"
        f"Demo Kodu      : {demo_kodu or 'Giriş ekranında Demo Kodu ile Giriş butonunu kullanın'}\n"
        f"Adres          : http://localhost:8503\n\n"
        f"KURULUM ADIMLARI:\n"
        f"1. İndirdiğiniz ZIP dosyasını klasöre çıkartın.\n"
        f"2. Klasör içindeki 'sefaasevi_Demo.exe' dosyasına çift tıklayın (gerekirse uyumlu kütüphaneler otomatik kurulur ve masaüstüne kısayol eklenir).\n"
        f"3. Açılan giriş ekranında 'Demo Kodu ile Giriş' veya Kurum Kodu ({kurum_kodu}) ile giriş yapın.\n"        
    )

    ek_dosyalar: Dict[str, str | bytes] = {
        "DEMO_GIRISI_OKU.txt": bilgi_notu,
    }

    if kurum_kodu:
        try:
            from src.offline_lisans import satis_paketi_lisans_dosyasi_hazirla

            lic_yol, lic_kod = satis_paketi_lisans_dosyasi_hazirla(
                kurum_id=kurum_kodu,
                bitis_tarihi=bitis_tarihi_str,
                max_kullanici=10,
                paket_adi="Kurumsal",
            )
            ek_dosyalar[lic_yol] = lic_kod
        except Exception:
            pass

    temiz_demo_kodu = str(demo_kodu or "").strip().upper()
    bugun_str = datetime.date.today().strftime("%Y-%m-%d")
    tek_musteri_kodlari: Dict[str, Any] = {}
    if temiz_demo_kodu:
        tek_musteri_kodlari[temiz_demo_kodu] = {
            "kod": temiz_demo_kodu,
            "kurum_id": kurum_kodu,
            "kurum_adi": kurum_adi,
            "il_ilce": temiz_il,
            "baslangic": bugun_str,
            "bitis": bitis_tarihi_str,
            "gecerlilik_gun": gun_sayisi,
            "aktif": True,
        }

    demo_ayar_icerik: Dict[str, Any] = {
        "demo_modu": True,
        "kurum_id": kurum_kodu,
        "kurum_adi": kurum_adi,
        "il_ilce": temiz_il,
        "demo_kodu": temiz_demo_kodu,
        "bitis_tarihi": bitis_tarihi_str,
        "demo_kodlari": tek_musteri_kodlari,
    }
    demo_ayar_icerik["imza"] = _demo_ayar_imzasi_hesapla(demo_ayar_icerik)

    ek_dosyalar["demo_ayar.json"] = json.dumps(
        demo_ayar_icerik, ensure_ascii=False, indent=2
    )

    return _satis_zip_src_sifrele(_derlenmis_paket_zip_uret(
        secrets_toml_metni=demo_secrets_metni,
        ana_klasor="Demo_Dosyasi",
        port=8503,
        baslatici_onek="sefaasevi_Demo",
        ek_dosyalar=ek_dosyalar,
        pyd_derle=pyd_derle,
        guncel_python_sarti=True,
    ), kurum_kodu)

def _admin_paketi_zip_uret(admin_secrets_metni: str) -> bytes:
    """Süper Admin (aziziye-asevi / admin) için orijinal kaynak kodlu, test klasörlü ve 8502 portlu Admin_Dosyasi ZIP üretir."""
    import sys

    proje_koku = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    beklenen_surum = f"{sys.version_info.major}.{sys.version_info.minor}"
    buf = io.BytesIO()
    ana_klasor = "Admin_Dosyasi"

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for kok_dosya in ("app.py", "requirements.txt", "pytest.ini", "pyproject.toml"):
            tam_yol = os.path.join(proje_koku, kok_dosya)
            if os.path.isfile(tam_yol):
                zf.write(tam_yol, f"{ana_klasor}/{kok_dosya}")

        cfg_yol = os.path.join(proje_koku, ".streamlit", "config.toml")
        if os.path.isfile(cfg_yol):
            zf.write(cfg_yol, f"{ana_klasor}/.streamlit/config.toml")
        guvenli_secrets = re.sub(
            r"(?im)^(\s*(?:LISANS_IMZA_ANAHTARI|SEFAASEVI_LISANS_SECRET|"
            r"SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR|"
            r"SEFAASEVI_UPDATE_IMZALAMA_OZEL_ANAHTAR|MAIL_PASSWORD|SMTP_PASS|SUPABASE_KEY|"
            r"SUPABASE_SERVICE_ROLE_KEY|SUPABASE_ANON_KEY)\s*=\s*).*$",
            r'\1""',
            admin_secrets_metni,
        )
        zf.writestr(f"{ana_klasor}/.streamlit/secrets.toml", guvenli_secrets.encode("utf-8"))
        zf.writestr(
            f"{ana_klasor}/ADMIN_GUVENLIK_KURULUMU.txt",
            (
                "Bu kurulum arşivi özel lisans imzalama anahtarı, Supabase anahtarı ve SMTP parolası içermez.\n"
                "Gerekliyse bu değerleri yalnızca güvenilir yönetici cihazında, arşiv açıldıktan sonra "
                ".streamlit/secrets.toml içine ekleyin. Arşivi veya yapılandırma dosyasını müşterilerle paylaşmayın.\n"
                "Yeni satış/demo dağıtımları için Ed25519 lisans özel anahtarı ve güncelleme doğrulama açık anahtarı "
                "yapılandırılmalıdır. Güncelleme yayınlamak için ayrıca eşleşen güncelleme imzalama özel anahtarı gerekir. "
                "Özel anahtarları ZIP dosyalarına veya müşteri cihazlarına koymayın.\n"
                "Müşteri verisi varsayılan olarak yerel cihazda tutulur; Supabase bağlantısını ancak RLS "
                "politikalarını yapılandırıp test ettikten sonra açın.\n"
            ).encode("utf-8"),
        )

        for alt_klasor in ("src", "tests"):
            klasor_yolu = os.path.join(proje_koku, alt_klasor)
            if not os.path.isdir(klasor_yolu):
                continue
            for root, dirs, files in os.walk(klasor_yolu):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                rel_dir = os.path.relpath(root, klasor_yolu)
                for fn in files:
                    if fn.endswith(".pyc"):
                        continue
                    kaynak_dosya = os.path.join(root, fn)
                    arc_yol = (
                        f"{ana_klasor}/{alt_klasor}/{fn}"
                        if rel_dir == "."
                        else f"{ana_klasor}/{alt_klasor}/{rel_dir}/{fn}"
                    )
                    zf.write(kaynak_dosya, arc_yol)

        import json as _json_adm

        from src.imzali_baslatici import baslat_py_icerigi, kur_ve_baslat_ps1_icerigi, powershell_kisayol_lnk_uret

        baslatici_onek = "sefaasevi_Admin"
        ayar_icerik = _json_adm.dumps(
            {
                "port": 8502,
                "kisayol_adi": baslatici_onek,
                "beklenen_surum": beklenen_surum,
            },
            ensure_ascii=False,
            indent=2,
        )
        zf.writestr(f"{ana_klasor}/baslatici_ayar.json", ayar_icerik.encode("utf-8"))
        zf.writestr(f"{ana_klasor}/baslat.py", baslat_py_icerigi().encode("utf-8"))
        zf.writestr(f"{ana_klasor}/kur_ve_baslat.ps1", kur_ve_baslat_ps1_icerigi().encode("utf-8"))
        zf.writestr(f"{ana_klasor}/{baslatici_onek}.lnk", powershell_kisayol_lnk_uret("kur_ve_baslat.ps1"))        
        zf.writestr(f"{ana_klasor}/data/.gitkeep", b"")
    return buf.getvalue()

def _zip_baytindan_kurulum_exe_uret(zip_bytes: bytes, zip_dosya_adi: str) -> tuple[bytes | None, str]:
    """Uretilen paket ZIP baytlarini Inno Setup ile tek dosyalik Kurulum.exe baytlarina donusturur."""
    try:
        from src.kurulum_exe_uret import zip_to_kurulum_exe

        with tempfile.TemporaryDirectory() as tmp_dir:
            gecici_zip = os.path.join(tmp_dir, zip_dosya_adi)
            with open(gecici_zip, "wb") as f:
                f.write(zip_bytes)
            exe_yolu = zip_to_kurulum_exe(gecici_zip, cikti_klasoru=tmp_dir)
            if exe_yolu and os.path.isfile(exe_yolu):
                with open(exe_yolu, "rb") as ef:
                    return ef.read(), ""
            return None, "Derleme tamamlandi ancak cikti .exe dosyasi olusmadi."
    except Exception as exc:
        return None, str(exc)


def _tum_kullanicilari_topla() -> List[Dict[str, Any]]:
    """Sistemdeki tüm kurum ve yerel/bulut kullanıcı hesaplarını toplar."""
    sonuc: List[Dict[str, Any]] = []
    gorulen: set[tuple[str, str]] = set()
    try:
        from src.supabase_db import _supabase_ham_oku
        for kayit_id in ("kullanicilar", "saas_kullanicilar", "kurum_kullanicilari"):
            durum, veri = _supabase_ham_oku(kayit_id)
            if durum != "ok" or not veri:
                continue
            if isinstance(veri, dict):
                # {"kurum_kodu": {"admin": {...}}} veya {"admin": {...}} yapıları
                for k1, v1 in veri.items():
                    if isinstance(v1, dict) and any(isinstance(sub, dict) for sub in v1.values()):
                        for k2, u_bilgi in v1.items():
                            if isinstance(u_bilgi, dict):
                                anahtar = (str(k1).lower(), str(k2).lower())
                                if anahtar not in gorulen:
                                    gorulen.add(anahtar)
                                    sonuc.append({
                                        "kurum_id": str(k1),
                                        "kullanici_adi": str(k2),
                                        "ad_soyad": str(u_bilgi.get("ad_soyad") or u_bilgi.get("isim") or "-"),
                                        "rol": str(u_bilgi.get("rol") or "Kullanıcı"),
                                        "durum": "Pasif" if u_bilgi.get("pasif") else "Aktif",
                                    })
                    elif isinstance(v1, dict):
                        k_id = str(v1.get("kurum_id") or "aziziye-asevi")
                        anahtar = (k_id.lower(), str(k1).lower())
                        if anahtar not in gorulen:
                            gorulen.add(anahtar)
                            sonuc.append({
                                "kurum_id": k_id,
                                "kullanici_adi": str(k1),
                                "ad_soyad": str(v1.get("ad_soyad") or v1.get("isim") or "-"),
                                "rol": str(v1.get("rol") or "Kullanıcı"),
                                "durum": "Pasif" if v1.get("pasif") else "Aktif",
                            })
            elif isinstance(veri, list):
                for item in veri:
                    if isinstance(item, dict):
                        k_id = str(item.get("kurum_id") or "aziziye-asevi")
                        k_ad = str(item.get("kullanici_adi") or item.get("username") or "-")
                        anahtar = (k_id.lower(), k_ad.lower())
                        if anahtar not in gorulen:
                            gorulen.add(anahtar)
                            sonuc.append({
                                "kurum_id": k_id,
                                "kullanici_adi": k_ad,
                                "ad_soyad": str(item.get("ad_soyad") or "-"),
                                "rol": str(item.get("rol") or "Kullanıcı"),
                                "durum": "Pasif" if item.get("pasif") else "Aktif",
                            })
    except Exception:
        pass

    if not sonuc:
        sonuc.append({
            "kurum_id": "aziziye-asevi",
            "kullanici_adi": "admin",
            "ad_soyad": "Sefa Ünal Topcu (Sistem Yöneticisi)",
            "rol": "Süper Admin",
            "durum": "Aktif",
        })
    return sonuc


def _super_admin_rapor_html_uret(
    kurumlar: List[Dict[str, Any]],
    lisanslar: List[Dict[str, Any]],
    kullanicilar: List[Dict[str, Any]],
    demo_verisi: Dict[str, Any],
    paket_tanimlari: Dict[str, Dict[str, Any]],
    tetikleme_tipi: str = "Sistem Değişikliği Bildirimi",
) -> str:
    """Süper Admin için kurumsal koyu/altın temalı, zengin HTML rapor e-postası üretir."""
    import html as _html

    simdi_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    bugun = datetime.date.today()
    talepler = list(demo_verisi.get("talepler") or [])
    kodlar = list(demo_verisi.get("kodlar") or [])

    aktif_musteri_sayisi = 0
    yillik_hacim = 0.0
    for kayit in lisanslar:
        k_norm = str(kayit.get("kurum_id") or "").strip().lower()
        if k_norm == "aziziye-asevi":
            continue
        deger = lisans_durumu_degerlendir(kayit, bugun=bugun, paket_tanimlari=paket_tanimlari)
        if deger["aktif"]:
            aktif_musteri_sayisi += 1
            p_tipi = str(kayit.get("paket_tipi") or "Profesyonel")
            p_bilgi = paket_tanimlari.get(p_tipi) or PAKET_TANIMLARI.get("Profesyonel", {})
            periyot = str(kayit.get("periyot") or "Yillik").lower()
            if periyot.startswith("ay"):
                yillik_hacim += float(p_bilgi.get("aylik_fiyat_tl", 0)) * 12
            else:
                yillik_hacim += float(p_bilgi.get("yillik_fiyat_tl", 0))

    # 1. Kullanıcı Satırları
    kul_satirlari_html = ""
    for u in kullanicilar:
        durum_renk = "#10b981" if u.get("durum") == "Aktif" else "#ef4444"
        kul_satirlari_html += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#e2e8f0;font-weight:600;">{_html.escape(str(u.get('kurum_id', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#38bdf8;font-family:monospace;">{_html.escape(str(u.get('kullanici_adi', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#cbd5e1;">{_html.escape(str(u.get('ad_soyad', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#fbbf24;">{_html.escape(str(u.get('rol', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;">
            <span style="background:rgba(16,185,129,0.15);color:{durum_renk};padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;">
              {_html.escape(str(u.get('durum', 'Aktif')))}
            </span>
          </td>
        </tr>
        """

    # 2. Kurum & Lisans Satırları
    lisans_satirlari_html = ""
    for kayit in lisanslar:
        k_kod = str(kayit.get("kurum_id") or "-")
        is_sahip = k_kod.strip().lower() == "aziziye-asevi"
        deger = lisans_durumu_degerlendir(kayit, bugun=bugun, paket_tanimlari=paket_tanimlari)
        durum_txt = "Süresiz Aktif" if is_sahip else ("Aktif" if deger["aktif"] else str(kayit.get("durum") or "Pasif"))
        badge_bg = "rgba(245,158,11,0.18)" if is_sahip else ("rgba(16,185,129,0.16)" if deger["aktif"] else "rgba(239,68,68,0.16)")
        badge_fg = "#fbbf24" if is_sahip else ("#34d399" if deger["aktif"] else "#f87171")
        bitis_txt = "Süresiz (∞)" if is_sahip else f"{kayit.get('bitis_tarihi', '-')} ({deger['kalan_gun']} gün)"
        lisans_satirlari_html += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#f8fafc;font-weight:600;">{_html.escape(k_kod)}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#94a3b8;font-family:monospace;font-size:12px;">{_html.escape(str(kayit.get('lisans_anahtari', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#e2e8f0;">{_html.escape('Süper Admin' if is_sahip else str(kayit.get('paket_tipi', '-')))}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;color:#cbd5e1;">{_html.escape(bitis_txt)}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #1e293b;">
            <span style="background:{badge_bg};color:{badge_fg};padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;">
              {_html.escape(durum_txt)}
            </span>
          </td>
        </tr>
        """

    if not lisans_satirlari_html:
        lisans_satirlari_html = '<tr><td colspan="5" style="padding:12px;color:#94a3b8;text-align:center;">Kayıtlı lisans bulunmuyor.</td></tr>'

    # 3. Demo Talepleri Özeti
    demo_satirlari_html = ""
    for t in talepler[:10]:
        demo_satirlari_html += f"""
        <tr>
          <td style="padding:9px 12px;border-bottom:1px solid #1e293b;color:#f8fafc;">{_html.escape(str(t.get('kurum_adi', '-')))}</td>
          <td style="padding:9px 12px;border-bottom:1px solid #1e293b;color:#cbd5e1;">{_html.escape(str(t.get('ad_soyad', '-')))} ({_html.escape(str(t.get('eposta', '-')))})</td>
          <td style="padding:9px 12px;border-bottom:1px solid #1e293b;color:#38bdf8;">{_html.escape(str(t.get('durum', 'Bekliyor')))}</td>
        </tr>
        """
    if not demo_satirlari_html:
        demo_satirlari_html = '<tr><td colspan="3" style="padding:12px;color:#94a3b8;text-align:center;">Aktif demo talebi bulunmuyor.</td></tr>'

    return f"""
    <!DOCTYPE html>
    <html lang="tr">
    <head><meta charset="UTF-8"></head>
    <body style="margin:0;padding:24px;background-color:#040711;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#f8fafc;">
      <div style="max-width:780px;margin:0 auto;background:#0b1120;border:1px solid #1e293b;border-radius:16px;overflow:hidden;box-shadow:0 20px 45px rgba(0,0,0,0.55);">
        
        <!-- Üst Başlık Bandı -->
        <div style="background:linear-gradient(135deg,#064e3b 0%,#0f172a 60%,#1e1b4b 100%);padding:28px 32px;border-bottom:1px solid #1e293b;">
          <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
              <td>
                <div style="display:inline-block;background:rgba(245,158,11,0.16);border:1px solid rgba(245,158,11,0.45);color:#fbbf24;font-size:11px;font-weight:700;letter-spacing:0.8px;padding:4px 10px;border-radius:999px;text-transform:uppercase;">
                  🛡️ SÜPER ADMİN GÜVENLİK &amp; KULLANICI RAPORU
                </div>
                <h1 style="margin:12px 0 4px 0;font-size:22px;color:#ffffff;letter-spacing:-0.3px;">sefaasevi — Sistem &amp; Müşteri Özeti</h1>
                <p style="margin:0;font-size:13px;color:#94a3b8;">Tetikleme: <strong style="color:#e2e8f0;">{_html.escape(tetikleme_tipi)}</strong> &bull; Tarih: <strong style="color:#e2e8f0;">{simdi_str}</strong></p>
              </td>
            </tr>
          </table>
        </div>

        <!-- 4'lü KPI Özet Kartları -->
        <div style="padding:24px 32px 8px 32px;">
          <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:separate;border-spacing:10px 0;margin:0 -10px;">
            <tr>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Toplam Kullanıcı</div>
                <div style="font-size:22px;font-weight:800;color:#38bdf8;margin-top:4px;">{len(kullanicilar)}</div>
              </td>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Kayıtlı Kurum</div>
                <div style="font-size:22px;font-weight:800;color:#f8fafc;margin-top:4px;">{len(kurumlar)}</div>
              </td>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Aktif Müşteri</div>
                <div style="font-size:22px;font-weight:800;color:#34d399;margin-top:4px;">{aktif_musteri_sayisi}</div>
              </td>
              <td width="25%" style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;">
                <div style="font-size:11px;color:#94a3b8;text-transform:uppercase;">Yıllık Hacim</div>
                <div style="font-size:18px;font-weight:800;color:#fbbf24;margin-top:6px;">{_html.escape(_tl_bicimlendir(yillik_hacim))}</div>
              </td>
            </tr>
          </table>
        </div>

        <!-- Bölüm 1: Tüm Kullanıcı Hesapları -->
        <div style="padding:18px 32px;">
          <h2 style="margin:0 0 10px 0;font-size:15px;color:#fbbf24;border-left:3px solid #fbbf24;padding-left:10px;">
            👥 Sistemdeki Tüm Kullanıcı Hesapları ({len(kullanicilar)})
          </h2>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;overflow:hidden;font-size:13px;">
            <thead>
              <tr style="background:#1e293b;color:#94a3b8;text-align:left;font-size:11px;text-transform:uppercase;">
                <th style="padding:10px 12px;">Kurum Kodu</th>
                <th style="padding:10px 12px;">Kullanıcı Adı</th>
                <th style="padding:10px 12px;">Ad Soyad</th>
                <th style="padding:10px 12px;">Yetki Rolü</th>
                <th style="padding:10px 12px;">Durum</th>
              </tr>
            </thead>
            <tbody>{kul_satirlari_html}</tbody>
          </table>
        </div>

        <!-- Bölüm 2: Kurumlar & Lisans Durumları -->
        <div style="padding:8px 32px 18px 32px;">
          <h2 style="margin:0 0 10px 0;font-size:15px;color:#34d399;border-left:3px solid #34d399;padding-left:10px;">
            🏢 Kayıtlı Kurumlar ve Lisans Durumları ({len(lisanslar)})
          </h2>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;overflow:hidden;font-size:13px;">
            <thead>
              <tr style="background:#1e293b;color:#94a3b8;text-align:left;font-size:11px;text-transform:uppercase;">
                <th style="padding:10px 12px;">Kurum</th>
                <th style="padding:10px 12px;">Lisans Anahtarı</th>
                <th style="padding:10px 12px;">Paket</th>
                <th style="padding:10px 12px;">Bitiş / Süre</th>
                <th style="padding:10px 12px;">Durum</th>
              </tr>
            </thead>
            <tbody>{lisans_satirlari_html}</tbody>
          </table>
        </div>

        <!-- Bölüm 3: Demo Talepleri -->
        <div style="padding:8px 32px 24px 32px;">
          <h2 style="margin:0 0 10px 0;font-size:15px;color:#38bdf8;border-left:3px solid #38bdf8;padding-left:10px;">
            📩 Demo Talepleri ({len(talepler)} Talep &bull; {len(kodlar)} Kod)
          </h2>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;overflow:hidden;font-size:13px;">
            <thead>
              <tr style="background:#1e293b;color:#94a3b8;text-align:left;font-size:11px;text-transform:uppercase;">
                <th style="padding:9px 12px;">Kurum Adı</th>
                <th style="padding:9px 12px;">Yetkili &amp; E-Posta</th>
                <th style="padding:9px 12px;">Durum</th>
              </tr>
            </thead>
            <tbody>{demo_satirlari_html}</tbody>
          </table>
        </div>

        <!-- Alt Bilgi -->
        <div style="background:#070b14;padding:16px 32px;border-top:1px solid #1e293b;text-align:center;font-size:11px;color:#64748b;">
          Bu bildirim yalnızca <strong>aziziye-asevi / admin</strong> oturumunda yapılan kurum, lisans, paket ve demo değişikliklerinde veya manuel talepte <strong>sefaunaltopcu@gmail.com</strong> adresine gönderilmektedir.
        </div>
      </div>
    </body>
    </html>
    """


def _super_admin_rapor_mail_gonder(
    kurumlar: List[Dict[str, Any]],
    lisanslar: List[Dict[str, Any]],
    paket_tanimlari: Dict[str, Dict[str, Any]],
    tetikleme_tipi: str = "Sistem Değişikliği Bildirimi",
) -> Tuple[bool, str]:
    """Süper Admin kullanıcı & lisans özetini HTML e-posta olarak sefaunaltopcu@gmail.com adresine gönderir."""
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    alici = str(st.secrets.get("MAIL_RECIPIENT") or st.secrets.get("DESTEK_EPOSTA") or "").strip()
    if not alici:
        return False, "Alıcı e-posta adresi (secrets.toml -> MAIL_RECIPIENT) tanımlı değil."
    gonderen = str(st.secrets.get("MAIL_SENDER") or st.secrets.get("SMTP_USER") or "").strip()
    sifre = str(st.secrets.get("MAIL_PASSWORD") or st.secrets.get("SMTP_PASS") or "").strip()
    smtp_host = str(st.secrets.get("SMTP_HOST") or st.secrets.get("MAIL_SERVER") or "smtp.gmail.com").strip()
    smtp_port = int(str(st.secrets.get("SMTP_PORT") or st.secrets.get("MAIL_PORT") or 587).strip())

    if not gonderen or not sifre:
        return False, "SMTP gönderici veya uygulama şifresi (secrets.toml -> MAIL_SENDER / MAIL_PASSWORD) tanımlı değil."

    kullanicilar = _tum_kullanicilari_topla()
    demo_verisi = demo_talepleri_ve_kodlari_getir()
    html_icerik = _super_admin_rapor_html_uret(
        kurumlar=kurumlar,
        lisanslar=lisanslar,
        kullanicilar=kullanicilar,
        demo_verisi=demo_verisi,
        paket_tanimlari=paket_tanimlari,
        tetikleme_tipi=tetikleme_tipi,
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🛡️ sefaasevi Süper Admin Raporu ({len(kullanicilar)} Kullanıcı / {len(kurumlar)} Kurum)"
    msg["From"] = f"sefaasevi Güvenlik Merkezi <{gonderen}>"
    msg["To"] = alici

    duz_metin = (
        f"sefaasevi Süper Admin Raporu ({tetikleme_tipi})\n"
        f"Toplam Kullanıcı: {len(kullanicilar)} | Kayıtlı Kurum: {len(kurumlar)} | Lisans: {len(lisanslar)}\n"
        f"Detaylı tablo görünümü için HTML destekli e-posta görünümünü açınız."
    )
    msg.attach(MIMEText(duz_metin, "plain", "utf-8"))
    msg.attach(MIMEText(html_icerik, "html", "utf-8"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=12) as server:
            server.ehlo()
            server.starttls()
            server.login(gonderen, sifre)
            server.sendmail(gonderen, [alici], msg.as_string())
        return True, f"Tüm kullanıcı ve kurum raporu {alici} adresine başarıyla gönderildi."
    except Exception as exc:
        return False, f"E-posta gönderim hatası: {exc}"


def super_admin_lisans_paneli_goster() -> None:
    """Ana sistem yöneticisine özel SaaS Kurum, Paket Fiyat/İçerik ve Lisans Yönetim Ekranı."""
    _aktif_kurum_super = str(st.session_state.get("aktif_kurum_id") or "").strip().lower()
    _aktif_kul_super = str(st.session_state.get("aktif_kullanici") or "").strip().lower()
    _aktif_rol_super = str(
        st.session_state.get("aktif_rol")
        or st.session_state.get("kullanici_rolu")
        or st.session_state.get("rol")
        or "admin"
    ).strip().lower()
    if _aktif_kul_super != "admin" or _aktif_kurum_super != "aziziye-asevi" or _aktif_rol_super != "admin":
        st.error("🔒 Bu yönetim paneline yalnızca ana sistem sahibi (aziziye-asevi / admin) erişebilir.")
        st.stop()
        return

    st.markdown("## 🛡️ SaaS Lisans, Paket ve Müşteri Kurum Yönetimi")
    st.caption(
        "Müşteri kurumları tanımlayın, paket içeriklerini ve ücretlerini düzenleyin, "
        "imzalı lisans anahtarları ve hazır kurulum paketleri üretin."
    )

    paket_tanimlari = paket_tanimlarini_getir()
    paket_anahtarlari = _paket_secenek_listesi(paket_tanimlari)
    kurumlar = kurumlar_getir()
    lisanslar = lisanslar_getir()
    bugun = datetime.date.today()

    # Sadece değişiklik yapıldığında otomatik + istenirse manuel rapor maili
    col_mail_bilgi, col_mail_btn = st.columns([3, 1])
    with col_mail_bilgi:
        son_durum = st.session_state.get("saas_admin_son_mail_durum")
        if son_durum:
            if son_durum[0]:
                st.caption(f"📧 {son_durum[1]}")
            else:
                st.caption(f"⚠️ {son_durum[1]}")
        else:
            st.caption(
                "📧 Kurum, lisans, paket veya demo değişikliği yapıldığında güncel rapor "
                "otomatik olarak sefaunaltopcu@gmail.com adresine iletilir."
            )
    with col_mail_btn:
        if st.button("📨 Kullanıcı Raporunu Şimdi Mail Gönder", use_container_width=True, key="manuel_admin_rapor_mail_btn"):
            with st.spinner("Zengin HTML kullanıcı ve kurum raporu hazırlanıp gönderiliyor..."):
                _man_ok, _man_msg = _super_admin_rapor_mail_gonder(
                    kurumlar=kurumlar,
                    lisanslar=lisanslar,
                    paket_tanimlari=paket_tanimlari,
                    tetikleme_tipi="Manuel Süper Admin Talebi",
                )
                st.session_state["saas_admin_son_mail_durum"] = (_man_ok, _man_msg)
                if _man_ok:
                    st.toast(_man_msg, icon="✅")
                else:
                    st.error(_man_msg)

    # Üst Özet Metrikleri
    aktif_lisans_sayisi = 0
    yaklasan_bitis_sayisi = 0
    toplam_yillik_hacim = 0.0

    for kayit in lisanslar:
        deger = lisans_durumu_degerlendir(kayit, bugun=bugun, paket_tanimlari=paket_tanimlari)
        if deger["aktif"]:
            aktif_lisans_sayisi += 1
            k_id_norm = str(kayit.get("kurum_id") or "").strip().lower()
            if k_id_norm == "aziziye-asevi":
                continue
            if deger["kalan_gun"] <= 15:
                yaklasan_bitis_sayisi += 1
            p_tipi = str(kayit.get("paket_tipi") or "Profesyonel")
            p_bilgi = paket_tanimlari.get(p_tipi) or PAKET_TANIMLARI.get("Profesyonel", {})
            periyot = str(kayit.get("periyot") or "Yillik").lower()
            if periyot.startswith("ay"):
                toplam_yillik_hacim += float(p_bilgi.get("aylik_fiyat_tl", 0)) * 12
            else:
                toplam_yillik_hacim += float(p_bilgi.get("yillik_fiyat_tl", 0))

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Kayıtlı Kurum", len(kurumlar))
    m2.metric("Aktif Lisans", aktif_lisans_sayisi)
    m3.metric("15 Gün İçinde Bitecek", yaklasan_bitis_sayisi)
    m4.metric("Yıllık Tahmini Hacim", _tl_bicimlendir(toplam_yillik_hacim))

    sekme1, sekme2, sekme3, sekme4, sekme5, sekme6, sekme7 = st.tabs([
            "➕ Yeni Kurum & Lisans Üret",
            "📋 Lisanslar & Süre Yönetimi",
            "🏢 Kurum Rehberi",
            "💳 Paket & Fiyat Ayarları",
            "📩 Demo Talepleri & Kodları",
            "📦 Satış, Demo & Admin Dosyası Üretici",
        "🚀 Sürüm & Güncelleme",
    ])

    # ------------------------------------------------------------------
    # SEKME 1: YENİ KURUM VE LİSANS ANAHTARI ÜRETİMİ
    # ------------------------------------------------------------------
    with sekme1:
        st.subheader("Yeni Müşteri Kurumu ve Lisans Anahtarı Oluştur")
        with st.form("yeni_kurum_lisans_formu", clear_on_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                yeni_kurum_adi = st.text_input(
                    "Kurum Adı *",
                    placeholder="Örn: Palandöken Sosyal Yardımlaşma Vakfı",
                )
                yeni_kurum_kodu = st.text_input(
                    "Kurum Kodu (Kısa Ad) *",
                    placeholder="Örn: palandoken-sydv",
                    help="Boş bırakılırsa kurum adından otomatik üretilir.",
                )
                yeni_kurum_il = st.text_input(
                    "Kurum İli / İlçesi *",
                    value="ERZURUM / PALANDÖKEN",
                    placeholder="Örn: BURSA / OSMANGAZİ",
                )
                yetkili_ad = st.text_input("Yetkili Ad Soyad", placeholder="Örn: Ahmet Yılmaz")
            with col2:
                yetkili_mail = st.text_input("Yetkili E-Posta", placeholder="Örn: bilgi@kurum.org.tr")
                yetkili_tel = st.text_input("Yetkili Telefon", placeholder="Örn: 0442 000 00 00")
                vergi_no = st.text_input("Vergi / Kurum No", placeholder="Örn: 1234567890")
                secilen_paket = st.selectbox(
                    "Lisans Paketi",
                    options=paket_anahtarlari,
                    format_func=lambda k: (
                        f"{paket_tanimlari[k]['gorunen_ad']} "
                        f"({_tl_bicimlendir(paket_tanimlari[k]['yillik_fiyat_tl'])}/yıl)"
                    ),
                )
                secilen_periyot = st.selectbox(
                    "Abonelik Periyodu",
                    options=["Yillik", "Aylik"],
                    format_func=lambda p: "Yıllık (365 Gün)" if p == "Yillik" else "Aylık (30 Gün)",
                )

            lisans_notu = st.text_input(
                "Lisans Notu / Sözleşme Referansı",
                placeholder="Örn: 2026 Yıllık Havale Ödemesi",
            )
            mail_gonder_secimi = st.checkbox(
                "Lisans, ürün ve ilk yönetici giriş bilgilerini yetkili e-posta adresine gönder",
                value=True,
                key="yeni_kurum_mail_gonder_chk",
            )
            kaydet_btn = st.form_submit_button(
                "🔐 Kurumu Kaydet ve Lisans Anahtarı Üret",
                use_container_width=True,
            )

        if kaydet_btn:
            temiz_kod = kurum_kodu_temizle(yeni_kurum_kodu or yeni_kurum_adi)
            if not yeni_kurum_adi.strip():
                st.warning("Lütfen kurum adını girin.")
            else:
                k_ok, k_mesaj = kurum_kaydet(
                    kurum_id=temiz_kod,
                    kurum_adi=yeni_kurum_adi,
                    yetkili_ad_soyad=yetkili_ad,
                    yetkili_eposta=yetkili_mail,
                    yetkili_telefon=yetkili_tel,
                    vergi_no=vergi_no,
                )
                if not k_ok:
                    st.error(k_mesaj)
                else:
                    l_ok, l_mesaj, uretilen = lisans_olustur_ve_kaydet(
                        kurum_id=temiz_kod,
                        paket_tipi=secilen_paket,
                        periyot=secilen_periyot,
                        notlar=lisans_notu,
                        kurum_adi=yeni_kurum_adi.strip(),
                        yetkili_ad_soyad=yetkili_ad.strip(),
                        yetkili_eposta=yetkili_mail.strip(),
                        mail_gonder=bool(mail_gonder_secimi),
                    )
                    if l_ok and uretilen:
                        st.success(f"✅ {k_mesaj} — {l_mesaj}")
                        _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                            kurumlar=kurumlar_getir(),
                            lisanslar=lisanslar_getir(),
                            paket_tanimlari=paket_tanimlari,
                            tetikleme_tipi=f"Yeni Kurum & Lisans Eklendi ({temiz_kod})",
                        )
                        st.session_state["saas_admin_son_mail_durum"] = (_oto_ok, _oto_msg)
                        st.code(uretilen.get("lisans_anahtari", ""), language="text")
                        y_bilgi = uretilen.get("_ilk_yonetici") or {}
                        if y_bilgi.get("kullanici_adi"):
                            st.info(
                                f"👤 **İlk Kurum Yöneticisi:** `{y_bilgi.get('kullanici_adi')}` "
                                f"(Kurum Kodu: `{temiz_kod}`)"
                                + (
                                    f"\n🔑 **Geçici Şifre:** `{y_bilgi.get('gecici_sifre')}` (İlk girişte değiştirilmelidir)"
                                    if y_bilgi.get("gecici_sifre")
                                    else ""
                                )
                            )
                        if mail_gonder_secimi and not uretilen.get("_mail_gonderildi"):
                            st.warning(
                                f"⚠️ E-posta gönderilemedi: {uretilen.get('_mail_mesaji', 'Bilinmeyen hata')}"
                            )

                        try:
                            hazir_secrets = _musteri_secrets_toml_olustur(
                                kurum_id=temiz_kod,
                                kurum_adi=yeni_kurum_adi.strip(),
                                kurum_il=yeni_kurum_il.strip(),
                                bitis_tarihi_str=str(uretilen.get("bitis_tarihi", "")),
                                paket_kodu=secilen_paket,
                                paket_adi=str(paket_tanimlari[secilen_paket]["gorunen_ad"]),
                                paket_modulleri=list(paket_tanimlari[secilen_paket]["moduller"]),
                            )
                            _p_bilgi_zip = paket_tanimlari.get(secilen_paket) or {}
                            satis_zip = _satis_paketi_zip_uret(
                                secrets_toml_metni=hazir_secrets,
                                kurum_id=temiz_kod,
                                bitis_tarihi=str(uretilen.get("bitis_tarihi", "")),
                                max_kullanici=int(_p_bilgi_zip.get("maks_kullanici", 15)),
                                max_arac=int(_p_bilgi_zip.get("maks_arac", 0)),
                                paket_adi=secilen_paket,
                                paket_modulleri=list(_p_bilgi_zip.get("moduller", [])),
                            )
                        except (RuntimeError, ValueError) as exc:
                            st.error(
                                "Lisans kaydı oluşturuldu ancak güvenli müşteri ZIP'i üretilemedi. "
                                f"İmzalama yapılandırmasını tamamlayın: {exc}"
                            )
                        else:
                            st.markdown("#### 📄 Bu Kuruma Özel `secrets.toml` Dosyası")
                            st.code(hazir_secrets, language="toml")
                            st.download_button(
                                "📦 Bu Kurum İçin Hazır Satış Dosyası (.zip) İndir",
                                data=satis_zip,
                                file_name=f"Satis_Dosyasi_{temiz_kod}.zip",
                                mime="application/zip",
                                key=f"dl_satis_zip_{temiz_kod}",
                            )
                    else:
                        st.error(l_mesaj)

    # ------------------------------------------------------------------
    # SEKME 2: LİSANSLAR VE SÜRE / DURUM / PAKET YÖNETİMİ
    # ------------------------------------------------------------------
    with sekme2:
        st.subheader("Tüm Lisans Kayıtları ve Abonelik İşlemleri")
        if not lisanslar:
            st.info("Henüz kayıtlı lisans bulunmuyor.")
        else:
            tablo_satirlari = []
            for kayit in lisanslar:
                deger = lisans_durumu_degerlendir(
                    kayit,
                    bugun=bugun,
                    paket_tanimlari=paket_tanimlari,
                )
                p_tipi = str(kayit.get("paket_tipi") or "Profesyonel")
                p_bilgi = paket_tanimlari.get(p_tipi) or PAKET_TANIMLARI.get("Profesyonel", {})
                periyot = str(kayit.get("periyot") or "Yillik")
                ucret_str = (
                    _tl_bicimlendir(p_bilgi.get("aylik_fiyat_tl", 0)) + "/ay"
                    if periyot.lower().startswith("ay")
                    else _tl_bicimlendir(p_bilgi.get("yillik_fiyat_tl", 0)) + "/yıl"
                )
                is_ana_sahip = str(kayit.get("kurum_id") or "").strip().lower() == "aziziye-asevi"
                tablo_satirlari.append(
                    {
                        "Kurum Kodu": kayit.get("kurum_id", ""),
                        "Lisans Anahtarı": kayit.get("lisans_anahtari", ""),
                        "Paket": "Süper Admin (Tam Yetki)" if is_ana_sahip else p_bilgi.get("gorunen_ad", p_tipi),
                        "Ücret": "Ana Sistem (Ücretsiz)" if is_ana_sahip else ucret_str,
                        "Periyot": "Süresiz" if is_ana_sahip else periyot,
                        "Başlangıç": kayit.get("baslangic_tarihi", ""),
                        "Bitiş": "Süresiz" if is_ana_sahip else kayit.get("bitis_tarihi", ""),
                        "Kalan Gün": "∞ (Süresiz)" if is_ana_sahip else deger["kalan_gun"],
                        "Durum": "Süresiz Aktif" if is_ana_sahip else ("Aktif" if deger["aktif"] else str(kayit.get("durum") or "Pasif")),
                    }
                )
            st.dataframe(tablo_satirlari, use_container_width=True, hide_index=True)

            st.markdown("#### Lisans Süresi Uzat, Paket Değiştir veya Durum Güncelle")
            secenek_map = {
                f"{k.get('kurum_id')} · {k.get('lisans_anahtari')} ({k.get('paket_tipi')})": k
                for k in lisanslar
                if k.get("id")
            }
            if secenek_map:
                secili_etiket = st.selectbox("İşlem Yapılacak Lisans", list(secenek_map.keys()))
                secili_kayit = secenek_map[secili_etiket]
                mevcut_p = str(secili_kayit.get("paket_tipi") or "Profesyonel")
                if mevcut_p not in paket_anahtarlari:
                    mevcut_p = paket_anahtarlari[0]

                c1, c2, c3 = st.columns(3)
                with c1:
                    yeni_durum = st.selectbox(
                        "Yeni Durum",
                        ["Aktif", "Askiya_Alindi", "Iptal"],
                        index=(
                            ["Aktif", "Askiya_Alindi", "Iptal"].index(secili_kayit.get("durum"))
                            if secili_kayit.get("durum") in ["Aktif", "Askiya_Alindi", "Iptal"]
                            else 0
                        ),
                    )
                with c2:
                    yeni_paket = st.selectbox(
                        "Paket Tipi",
                        options=paket_anahtarlari,
                        index=paket_anahtarlari.index(mevcut_p),
                        format_func=lambda k: paket_tanimlari[k]["gorunen_ad"],
                    )
                with c3:
                    try:
                        mevcut_bitis = datetime.date.fromisoformat(
                            str(secili_kayit.get("bitis_tarihi"))[:10]
                        )
                    except Exception:
                        mevcut_bitis = bugun + datetime.timedelta(days=365)
                    yeni_bitis = st.date_input("Yeni Bitiş Tarihi", value=mevcut_bitis)

                if st.button("💾 Lisans Kaydını Güncelle", use_container_width=True):
                    g_ok, g_mesaj = lisans_guncelle(
                        lisans_id=str(secili_kayit.get("id")),
                        yeni_durum=yeni_durum,
                        yeni_bitis_tarihi=yeni_bitis,
                        yeni_paket_tipi=yeni_paket,
                    )
                    if g_ok:
                        hedef_paket = str(secili_kayit.get("paket_tipi") or yeni_paket or "Kurumsal").strip()
                        secili_p_bilgi = paket_tanimlari.get(hedef_paket) or PAKET_TANIMLARI.get("Kurumsal", {})
                        yeni_imza = _secrets_lisans_imzasi_hesapla(
                            str(secili_kayit.get("kurum_id", "")),
                            yeni_bitis.strftime("%Y-%m-%d"),
                            paket_kodu=hedef_paket,
                            paket_modulleri=list(secili_p_bilgi.get("moduller", [])),
                        )

                        
                        st.success(f"✅ {g_mesaj}")
                        _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                            kurumlar=kurumlar_getir(),
                            lisanslar=lisanslar_getir(),
                            paket_tanimlari=paket_tanimlari,
                            tetikleme_tipi=f"Lisans Güncellendi ({secili_kayit.get('kurum_id', '')} → {yeni_durum})",
                        )
                        st.session_state["saas_admin_son_mail_durum"] = (_oto_ok, _oto_msg)
                        st.info(
                            "Yerel kurulum kullanan müşterinin `secrets.toml` dosyasını güncellemek isterseniz "
                            "yeni tarih ve imza satırları:"
                        )
                        st.code(
                            f'KURUM_LISANS_BITIS = "{yeni_bitis.strftime("%Y-%m-%d")}"\n'
                            f'KURUM_LISANS_IMZA = "{yeni_imza}"',
                            language="toml",
                        )
                    else:
                        st.error(g_mesaj)

    # ------------------------------------------------------------------
    # SEKME 3: KURUM REHBERİ
    # ------------------------------------------------------------------
    with sekme3:
        st.subheader("Kayıtlı Müşteri Kurumları")
        st.dataframe(kurumlar, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # SEKME 4: PAKET İÇERİĞİ VE ÜCRET AYARLARI
    # ------------------------------------------------------------------
    with sekme4:
        st.subheader("Paket Ücretleri, Kullanıcı/Araç Limitleri ve Modül Yetkileri")
        st.caption(
            "Burada yaptığınız fiyat, limit ve modül değişiklikleri yeni lisans satışlarına "
            "ve lisans durum değerlendirmelerine anında yansır."
        )

        duzenlenecek_paketler: Dict[str, Dict[str, Any]] = {}
        for p_kod in paket_anahtarlari:
            p_veri = paket_tanimlari[p_kod]
            with st.expander(
                f"📦 {p_veri['gorunen_ad']} ({p_kod}) — "
                f"Aylık {_tl_bicimlendir(p_veri['aylik_fiyat_tl'])} | "
                f"Yıllık {_tl_bicimlendir(p_veri['yillik_fiyat_tl'])}",
                expanded=(p_kod == "Profesyonel"),
            ):
                col_a, col_b = st.columns(2)
                with col_a:
                    g_ad = st.text_input(
                        "Paket Görünen Adı",
                        value=str(p_veri.get("gorunen_ad", p_kod)),
                        key=f"pkg_ad_{p_kod}",
                    )
                    aylik_tl = st.number_input(
                        "Aylık Ücret (TL)",
                        min_value=0.0,
                        step=100.0,
                        value=float(p_veri.get("aylik_fiyat_tl", 0.0)),
                        key=f"pkg_aylik_{p_kod}",
                    )
                    yillik_tl = st.number_input(
                        "Yıllık Ücret (TL)",
                        min_value=0.0,
                        step=500.0,
                        value=float(p_veri.get("yillik_fiyat_tl", 0.0)),
                        key=f"pkg_yillik_{p_kod}",
                    )
                with col_b:
                    maks_kul = st.number_input(
                        "Maksimum Kullanıcı Sayısı",
                        min_value=1,
                        max_value=9999,
                        step=1,
                        value=int(p_veri.get("maks_kullanici", 10)),
                        key=f"pkg_kul_{p_kod}",
                    )
                    maks_arac = st.number_input(
                        "Maksimum Araç Sayısı",
                        min_value=0,
                        max_value=9999,
                        step=1,
                        value=int(p_veri.get("maks_arac", 0)),
                        key=f"pkg_arac_{p_kod}",
                    )

                st.markdown("**Pakete Dahil Sayfalar ve Özellikler**")
                mevcut_moduller = modulleri_genislet(p_veri.get("moduller", []))
                secili_moduller: List[str] = []

                for grup_baslik, grup_anahtarlari in PAKET_MODUL_GRUPLARI.items():
                    st.markdown(
                        f"<div style='margin-top:8px;font-weight:700;color:#38bdf8;'>{grup_baslik}</div>",
                        unsafe_allow_html=True,
                    )
                    m_cols = st.columns(2)
                    for idx, m_kod in enumerate(grup_anahtarlari):
                        m_etiket = MODUL_ETIKETLERI.get(m_kod, m_kod)
                        with m_cols[idx % 2]:
                            if st.checkbox(
                                m_etiket,
                                value=(m_kod in mevcut_moduller),
                                key=f"pkg_mod_{p_kod}_{m_kod}",
                            ):
                                secili_moduller.append(m_kod)

                duzenlenecek_paketler[p_kod] = {
                    "gorunen_ad": g_ad.strip() or p_kod,
                    "aylik_fiyat_tl": float(aylik_tl),
                    "yillik_fiyat_tl": float(yillik_tl),
                    "maks_kullanici": int(maks_kul),
                    "maks_arac": int(maks_arac),
                    "moduller": secili_moduller,
                }

        if st.button("💾 Tüm Paket Ücretlerini ve İçeriklerini Kaydet", use_container_width=True):
            p_ok, p_mesaj = paket_tanimlarini_kaydet(duzenlenecek_paketler)
            if p_ok:
                st.success(f"✅ {p_mesaj}")
                _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                    kurumlar=kurumlar_getir(),
                    lisanslar=lisanslar_getir(),
                    paket_tanimlari=paket_tanimlarini_getir(),
                    tetikleme_tipi="Paket & Fiyat Ayarları Güncellendi",
                )
                st.session_state["saas_admin_son_mail_durum"] = (_oto_ok, _oto_msg)
                st.rerun()
            else:
                st.error(p_mesaj)

    # ------------------------------------------------------------------
    # SEKME 5: DEMO TALEPLERİ & KODLARI
    # ------------------------------------------------------------------
    with sekme5:
        st.subheader("Gelen Demo Talepleri ve Tanımlı Demo Erişim Kodları")
        st.caption(
            "Giriş ekranından gelen demo taleplerini inceleyin, onayladığınızda otomatik "
            "demo kodu üretip kurum/lisans kaydını hazırlayın ve talep sahibine e-posta ile gönderin."
        )

        demo_verisi = demo_talepleri_ve_kodlari_getir()
        talepler = list(demo_verisi.get("talepler") or [])
        kodlar = list(demo_verisi.get("kodlar") or [])

        if talepler:
            st.markdown("#### Gelen Demo Talepleri")
            st.dataframe(talepler, use_container_width=True, hide_index=True)

            talep_map = {
                f"{t.get('id', '')} · {t.get('kurum_adi', 'Kurum')} · "
                f"{t.get('ad_soyad', 'Yetkili')} ({t.get('eposta', '-')}) "
                f"[{t.get('durum', 'Bekliyor')}]": t
                for t in talepler
            }
            secili_talep_etiket = st.selectbox(
                "Onaylanacak Talep",
                options=list(talep_map.keys()),
                key="demo_talep_sec_box",
            )
            secili_talep = talep_map[secili_talep_etiket]
            gecerlilik_gun = st.number_input(
                "Demo Erişim Kodu Geçerlilik Süresi (Gün)",
                min_value=1,
                max_value=90,
                value=3,
                step=1,
                key="demo_talep_gun_inp",
            )
            if st.button("✅ Talebi Onayla, Demo Kodu Üret ve Mail Gönder", use_container_width=True):
                ok, msg, uretilen_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=str(secili_talep.get("kurum_adi") or ""),
                    yetkili_eposta=str(secili_talep.get("eposta") or ""),
                    gecerlilik_gun=int(gecerlilik_gun),
                    talep_id=str(secili_talep.get("id") or ""),
                )
                if ok:
                    hazir_ok, hazir_msg, hazir_kurum_id = demo_kurum_ve_lisans_hazirla(
                        kurum_adi=str(secili_talep.get("kurum_adi") or ""),
                        yetkili_ad_soyad=str(secili_talep.get("ad_soyad") or ""),
                        yetkili_eposta=str(secili_talep.get("eposta") or ""),
                        gecerlilik_gun=int(gecerlilik_gun),
                        demo_kodu=str(uretilen_kod or ""),
                    )
                    if hazir_ok:
                        st.success(f"✅ {msg} ({hazir_msg})")
                    else:
                        st.error(f"{msg} Lisans kaydı hazırlanamadı: {hazir_msg}")
                    if uretilen_kod:
                        st.code(uretilen_kod, language="text")
                    if hazir_ok:
                        st.caption(f"Otomatik hazırlanan Kurum Kodu: `{hazir_kurum_id}`")
                    _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                        kurumlar=kurumlar_getir(),
                        lisanslar=lisanslar_getir(),
                        paket_tanimlari=paket_tanimlari,
                        tetikleme_tipi=f"Demo Talebi Onaylandı ({uretilen_kod})",
                    )
                    st.session_state["saas_admin_son_mail_durum"] = (_oto_ok, _oto_msg)
                else:
                    st.error(msg)
        else:
            st.info("Henüz kayıtlı demo talebi bulunmuyor.")

        st.markdown("---")
        st.markdown("#### Yeni Demo Erişim Kodu Tanımla ve Gönder")
        with st.form("manuel_demo_kod_formu"):
            mc1, mc2, mc3, mc4 = st.columns([1.2, 1.1, 1.2, 0.8])
            with mc1:
                m_kurum = st.text_input("Kurum Adı *", placeholder="Örn: Palandöken Aşevi")
            with mc2:
                m_il_ilce = st.text_input("İl / İlçe *", value="ERZURUM / AZİZİYE", placeholder="Örn: BURSA / OSMANGAZİ")
            with mc3:
                m_eposta = st.text_input("Yetkili E-Posta *", placeholder="Örn: yetkili@kurum.org.tr")
            with mc4:
                m_gun = st.number_input("Süre (Gün)", min_value=1, max_value=90, value=3, step=1)
            m_btn = st.form_submit_button("🔑 Demo Kodu Üret ve E-Posta Gönder", use_container_width=True)

        if m_btn:
            if not m_kurum.strip():
                st.warning("Lütfen kurum adını girin.")
            else:
                m_ok, m_msg, m_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=m_kurum.strip(),
                    yetkili_eposta=m_eposta.strip(),
                    gecerlilik_gun=int(m_gun),
                    il_ilce=m_il_ilce.strip(),
                )
                if m_ok:
                    m_hazir_ok, m_hazir_msg, m_kurum_id = demo_kurum_ve_lisans_hazirla(
                        kurum_adi=m_kurum.strip(),
                        yetkili_eposta=m_eposta.strip(),
                        gecerlilik_gun=int(m_gun),
                        demo_kodu=str(m_kod or ""),
                    )
                    if m_hazir_ok:
                        st.success(f"✅ {m_msg} ({m_hazir_msg})")
                    else:
                        st.error(f"{m_msg} Lisans kaydı hazırlanamadı: {m_hazir_msg}")
                    if m_kod:
                        st.code(m_kod, language="text")
                    if m_hazir_ok:
                        st.caption(f"Otomatik hazırlanan Kurum Kodu: `{m_kurum_id}`")
                    _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                        kurumlar=kurumlar_getir(),
                        lisanslar=lisanslar_getir(),
                        paket_tanimlari=paket_tanimlari,
                        tetikleme_tipi=f"Yeni Demo Tanımlandı ({m_kod})",
                    )
                    st.session_state["saas_admin_son_mail_durum"] = (_oto_ok, _oto_msg)
                else:
                    st.error(m_msg)

        if kodlar:
            st.markdown("---")
            st.markdown("#### Üretilmiş Demo Erişim Kodları")
            st.dataframe(kodlar, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # SEKME 6: SATIŞ, DEMO & SÜPER ADMİN PAKETİ (.ZIP) ÜRETİCİ
    # ------------------------------------------------------------------
    with sekme6:
        from src.kurulum_exe_uret import iscc_yolu_bul as _iscc_bul
        _inno_aktif = bool(_iscc_bul())
        if not _inno_aktif:
            st.info("ℹ️ Tek dosyalık kurulum sihirbazı (.exe) üretimi yalnızca Inno Setup yüklü yerel Windows bilgisayarınızda (localhost:8501) aktiftir; bulut panelinden .zip paketlerini indirebilirsiniz.")
        col_musteri, col_demo, col_admin = st.columns(3)

        with col_musteri:
            st.subheader("📦 1. Müşteri Satış Dosyası (.zip)")
            st.caption(
                "Müşteri bilgisayarına tek tıkla kurulum yapan `Kurulum.bat`, `.pyc` korumalı kodlar "
                "ve müşteriye özel imzalı `secrets.toml` içerir (Port: `8501`)."
            )
            st.markdown("#### Mevcut müşteri paket değişikliği")
            mevcut_musteri_modu = st.checkbox(
                "Kayıtlı müşteriyi seç ve paketini değiştir",
                key="satis_pkt_mevcut_musteri_modu",
            )
            if mevcut_musteri_modu:
                st.caption(
                    "Kayıtlı aktif lisanslar otomatik listelenir; yeni oluşturduğunuz müşteri "
                    "lisansları da bu listede yer alır. Müşteri bilgisayarındaki veriler okunmaz."
                )
                secilebilir_lisanslar = _mevcut_musteri_lisans_secimleri(
                    kurumlar=kurumlar,
                    lisanslar=lisanslar,
                    paket_tanimlari=paket_tanimlari,
                    bugun=bugun,
                )
                if not secilebilir_lisanslar:
                    st.info(
                        "Paket değişikliği için aktif ve süresi dolmamış müşteri lisansı bulunamadı. "
                        "Demo, ana yönetici ve süresi dolmuş lisanslar bu listede gösterilmez."
                    )
                else:
                    lisans_secim_haritasi = {
                        str(kayit["lisans"]["id"]): kayit
                        for kayit in secilebilir_lisanslar
                    }
                    secili_lisans_id = st.selectbox(
                        "Mevcut müşteri",
                        options=list(lisans_secim_haritasi),
                        format_func=lambda lisans_id: lisans_secim_haritasi[lisans_id]["etiket"],
                        key="satis_pkt_mevcut_lisans_id",
                    )
                    secili_musteri = lisans_secim_haritasi[secili_lisans_id]
                    mevcut_paket = secili_musteri["paket_kodu"]
                    mevcut_paket_bilgi = paket_tanimlari.get(mevcut_paket, {})
                    yetkili = str(
                        secili_musteri["kurum"].get("yetkili_ad_soyad") or ""
                    ).strip()
                    yetkili_eposta = str(
                        secili_musteri["kurum"].get("yetkili_eposta") or ""
                    ).strip()
                    st.caption(
                        f"Kurum: {secili_musteri['kurum_adi']} · "
                        f"Kurum kodu: {secili_musteri['kurum_id']}"
                        + (f" · Yetkili: {yetkili}" if yetkili else "")
                        + (f" · E-posta: {yetkili_eposta}" if yetkili_eposta else "")
                    )
                    mevcut_moduller = mevcut_paket_bilgi.get("moduller", [])
                    st.markdown(
                        "**SaaS kayıtlarındaki mevcut paket içeriği:** "
                        + (
                            " · ".join(
                                MODUL_ETIKETLERI.get(str(modul), str(modul))
                                for modul in mevcut_moduller
                            )
                            if mevcut_moduller
                            else "Paket içeriği tanımlı değil."
                        )
                    )
                    hedef_paket = st.selectbox(
                        "Yeni paket",
                        options=paket_anahtarlari,
                        index=(
                            paket_anahtarlari.index(mevcut_paket)
                            if mevcut_paket in paket_anahtarlari
                            else 0
                        ),
                        format_func=lambda kod: paket_tanimlari[kod]["gorunen_ad"],
                        key=f"satis_pkt_hedef_paket_{secili_lisans_id}",
                    )
                    hedef_paket_bilgi = paket_tanimlari[hedef_paket]
                    hedef_moduller = list(hedef_paket_bilgi.get("moduller", []))
                    st.caption(
                        f"Yeni pakette kullanıcı limiti: "
                        f"{int(hedef_paket_bilgi.get('maks_kullanici', 1))} · "
                        f"Araç limiti: {int(hedef_paket_bilgi.get('maks_arac', 0))}"
                    )
                    st.markdown(
                        "**Yeni paket içeriği:** "
                        + (
                            " · ".join(
                                MODUL_ETIKETLERI.get(str(modul), str(modul))
                                for modul in hedef_moduller
                            )
                            if hedef_moduller
                            else "Paket içeriği tanımlı değil."
                        )
                    )
                    st.warning(
                        "Bu, mevcut kurulum için lisans güncelleme ZIP'idir; yeni kurulum ZIP'i değildir. "
                        "İmzalı `data/offline_lisans.lic` dosyasını ve kısa kurulum kılavuzunu içerir. "
                        "Müşterinin veritabanı, `secrets.toml` ve şifreleme anahtarları pakete konmaz."
                    )
                    if st.button(
                        "Paket güncelleme ZIP'ini oluştur ve lisansı güncelle",
                        key="satis_pkt_mevcut_zip_uret",
                        width="stretch",
                    ):
                        lisans_kaydi = secili_musteri["lisans"]
                        bitis_tarihi = secili_musteri["bitis_tarihi"].isoformat()
                        try:
                            guncelleme_zipi = _mevcut_musteri_paket_guncelleme_zipi_uret(
                                kurum_id=secili_musteri["kurum_id"],
                                bitis_tarihi=bitis_tarihi,
                                paket_kodu=hedef_paket,
                                paket_tanimlari=paket_tanimlari,
                            )
                        except (RuntimeError, ValueError) as exc:
                            st.error(f"Paket güncelleme ZIP'i üretilemedi: {exc}")
                        else:
                            g_ok, g_mesaj = lisans_guncelle(
                                lisans_id=str(lisans_kaydi["id"]),
                                yeni_paket_tipi=hedef_paket,
                            )
                            if not g_ok:
                                st.error(
                                    "İmzalı ZIP hazırlandı ancak lisans kaydı güncellenemedi; "
                                    f"müşteriye ZIP vermeyin. {g_mesaj}"
                                )
                            else:
                                zip_dosya_adi = (
                                    f"Paket_Guncelleme_{secili_musteri['kurum_id']}.zip"
                                )
                                st.session_state["mevcut_musteri_paket_zip"] = {
                                    "lisans_id": str(lisans_kaydi["id"]),
                                    "kurum_id": secili_musteri["kurum_id"],
                                    "paket_kodu": hedef_paket,
                                    "bitis_tarihi": bitis_tarihi,
                                    "dosya_adi": zip_dosya_adi,
                                    "icerik": guncelleme_zipi,
                                }
                                st.success(
                                    f"✅ {g_mesaj} Müşterinin veritabanı ve şifreleme anahtarları "
                                    "değiştirilmeden güncelleme ZIP'i oluşturuldu."
                                )
                                _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                                    kurumlar=kurumlar_getir(),
                                    lisanslar=lisanslar_getir(),
                                    paket_tanimlari=paket_tanimlari,
                                    tetikleme_tipi=(
                                        f"Müşteri Paketi Değiştirildi "
                                        f"({secili_musteri['kurum_id']} → {hedef_paket})"
                                    ),
                                )
                                st.session_state["saas_admin_son_mail_durum"] = (
                                    _oto_ok,
                                    _oto_msg,
                                )

                    hazir_guncelleme = st.session_state.get(
                        "mevcut_musteri_paket_zip", {}
                    )
                    if (
                        hazir_guncelleme.get("lisans_id") == secili_lisans_id
                        and hazir_guncelleme.get("kurum_id")
                        == secili_musteri["kurum_id"]
                        and hazir_guncelleme.get("paket_kodu") == hedef_paket
                        and hazir_guncelleme.get("bitis_tarihi")
                        == secili_musteri["bitis_tarihi"].isoformat()
                    ):
                        st.download_button(
                            "Mevcut müşterinin paket güncelleme ZIP'ini indir",
                            data=hazir_guncelleme["icerik"],
                            file_name=hazir_guncelleme["dosya_adi"],
                            mime="application/zip",
                            type="primary",
                            key="satis_pkt_mevcut_zip_indir",
                            width="stretch",
                        )

            st.markdown("#### Yeni müşteri için yeni kurulum ZIP'i")
            s_kurum_adi = st.text_input(
                "Kurum Adı",
                value="Bursa Osmangazi Aşevi",
                key="satis_pkt_kurum_adi",
            )
            s_kurum_kodu = st.text_input(
                "Kurum Kodu (KURUM_ID)",
                value="bursa-osmangazi",
                key="satis_pkt_kurum_kodu",
            )
            s_kurum_il = st.text_input(
                "Kurum İli / İlçesi",
                value="BURSA / OSMANGAZİ",
                key="satis_pkt_kurum_il",
            )
            s_bitis = st.date_input(
                "Lisans Bitiş Tarihi",
                value=bugun + datetime.timedelta(days=365),
                key="satis_pkt_bitis",
            )
            s_paket = st.selectbox(
                "Lisans Paketi",
                options=paket_anahtarlari,
                format_func=lambda k: paket_tanimlari[k]["gorunen_ad"],
                key="satis_pkt_paket",
            )
            s_paket_bilgi = paket_tanimlari[s_paket]

            temiz_s_kod = kurum_kodu_temizle(s_kurum_kodu or s_kurum_adi)
            try:
                onizleme_secrets = _musteri_secrets_toml_olustur(
                    kurum_id=temiz_s_kod,
                    kurum_adi=s_kurum_adi.strip(),
                    kurum_il=s_kurum_il.strip(),
                    bitis_tarihi_str=s_bitis.strftime("%Y-%m-%d"),
                    paket_kodu=s_paket,
                    paket_adi=str(s_paket_bilgi["gorunen_ad"]),
                    paket_modulleri=list(s_paket_bilgi["moduller"]),
                )
            except (RuntimeError, ValueError) as exc:
                onizleme_secrets = None
                st.warning(f"Güvenli müşteri paketi için imzalama anahtarı gerekli: {exc}")
            if onizleme_secrets:
                with st.expander("📄 Müşteri `secrets.toml` Önizle", expanded=False):
                    st.code(onizleme_secrets, language="toml")

            s_pyd_secimi = st.checkbox(
                "🔒 Cython (.pyd) İkili Kod Koruması Kullan (Derleyici gerektirir)",
                value=False,
                key="satis_pkt_pyd_chk",
            )

            _satis_kurum_temiz = kurum_kodu_temizle(s_kurum_kodu or s_kurum_adi)
            if st.button("🔐 Müşteri Kurumunu & Admin Şifresini Hazırla", key="satis_kurum_admin_hazirla_btn", use_container_width=True):
                from src.lisans_db import demo_kurum_ve_lisans_hazirla, kurum_ilk_yonetici_olustur
                l_ok, l_msg, _ = demo_kurum_ve_lisans_hazirla(
                    kurum_id=_satis_kurum_temiz,
                    kurum_adi=s_kurum_adi.strip(),
                    bitis_tarihi=s_bitis,
                    paket_tipi=s_paket,
                )
                if not l_ok:
                    st.error(l_msg)
                else:
                    y_ok, y_msg, y_bilgi = kurum_ilk_yonetici_olustur(
                        kurum_id=_satis_kurum_temiz,
                        kurum_adi=s_kurum_adi.strip(),
                    )
                    if not y_ok:
                        st.error(y_msg)
                    else:
                        st.session_state["satis_hazir_bilgi"] = {
                            "kurum_id": _satis_kurum_temiz,
                            "kullanici": y_bilgi["kullanici_adi"],
                            "sifre": y_bilgi["gecici_sifre"],
                        }
            if st.session_state.get("satis_hazir_bilgi", {}).get("kurum_id") == _satis_kurum_temiz:
                _sb = st.session_state["satis_hazir_bilgi"]
                st.success(f"✅ Müşteri Giriş Bilgileri Hazır — Kurum Kodu: `{_sb['kurum_id']}` | Kullanıcı: `admin` | Şifre: `{_sb['sifre']}`")

            try:
                _satis_zip_verisi = (
                    _satis_paketi_zip_uret(
                        secrets_toml_metni=onizleme_secrets,
                        kurum_id=temiz_s_kod,
                        bitis_tarihi=s_bitis.strftime("%Y-%m-%d"),
                        max_kullanici=int(s_paket_bilgi.get("maks_kullanici", 15)),
                        max_arac=int(s_paket_bilgi.get("maks_arac", 0)),
                        paket_adi=s_paket,
                        paket_modulleri=list(s_paket_bilgi["moduller"]),
                        pyd_derle=bool(s_pyd_secimi),
                    )
                    if onizleme_secrets
                    else None
                )
            except (RuntimeError, ValueError) as exc:
                _satis_zip_verisi = None
                st.warning(f"Güvenli satış ZIP'i üretilemedi: {exc}")
            st.download_button(
                "⬇️ Müşteri Satış Dosyasını (.zip) İndir",
                data=_satis_zip_verisi or b"",
                file_name=f"Satis_Dosyasi_{temiz_s_kod}.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True,
                disabled=_satis_zip_verisi is None,
                key="satis_pkt_indir_btn",
            )
            if _satis_zip_verisi and _inno_aktif and st.button("💿 Kurulum Sihirbazı (.exe) Hazırla", use_container_width=True, key="satis_exe_hazirla_btn"):
                with st.spinner("Inno Setup ile kurulum sihirbazı derleniyor..."):
                    _s_exe, _s_hata = _zip_baytindan_kurulum_exe_uret(_satis_zip_verisi, f"Satis_Dosyasi_{temiz_s_kod}.zip")
                    if _s_exe:
                        st.session_state["hazir_satis_exe"] = _s_exe
                        st.session_state["hazir_satis_exe_ad"] = f"Satis_Dosyasi_{temiz_s_kod}_Kurulum.exe"
                    else:
                        st.error("Inno Setup (ISCC.exe) bulunamadı veya derleme başarısız oldu.")
            if st.session_state.get("hazir_satis_exe"):
                st.download_button(
                    "⬇️ Müşteri Kurulum Sihirbazını (.exe) İndir",
                    data=st.session_state["hazir_satis_exe"],
                    file_name=st.session_state.get("hazir_satis_exe_ad", f"Satis_Dosyasi_{temiz_s_kod}_Kurulum.exe"),
                    mime="application/octet-stream",
                    type="primary",
                    use_container_width=True,
                    key="satis_exe_indir_btn",
                )

        with col_demo:
            st.subheader("🎯 2. Demo Dosyası (.zip)")
            st.caption(
                "Otomatik demo kodu ve süreli lisans üreterek `C:/sefaasevi_demo_yerel` veritabanı "
                "ve `8503` portunda çalışan hazır demo klasörü üretir."
            )
            d_kurum_adi = st.text_input(
                "Demo Kurum Adı",
                value="Palandöken Aşevi Demo",
                key="demo_pkt_kurum_adi",
            )
            d_kurum_kodu = st.text_input(
                "Demo Kurum Kodu",
                value="palandoken-demo",
                key="demo_pkt_kurum_kodu",
            )
            d_kurum_il = st.text_input(
                "Demo Kurum İli / İlçesi",
                value="ERZURUM / PALANDÖKEN",
                key="demo_pkt_kurum_il",
            )
            d_gun = st.number_input(
                "Demo Geçerlilik Süresi (Gün)",
                min_value=1,
                max_value=90,
                value=3,
                step=1,
                key="demo_pkt_gun",
            )
            d_eposta = st.text_input(
                "Yetkili E-Posta (Opsiyonel - Mail Gönderimi İçin)",
                value="",
                placeholder="ornek@kurum.org.tr",
                key="demo_pkt_eposta",
            )

            temiz_d_kod = kurum_kodu_temizle(d_kurum_kodu or d_kurum_adi)
            if st.button(
                "⚡ Otomatik Demo Tanımla & ZIP Hazırla",
                use_container_width=True,
                key="demo_pkt_hazirla_btn",
            ):
                st.session_state.pop("hazir_demo_kodu", None)
                st.session_state.pop("hazir_demo_kurum", None)
                d_ok, d_msg, d_uretilen_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=d_kurum_adi.strip(),
                    yetkili_eposta=d_eposta.strip(),
                    gecerlilik_gun=int(d_gun),
                    il_ilce=d_kurum_il.strip(),
                )
                if not d_ok:
                    st.error(d_msg)
                else:
                    hazir_ok, hazir_msg, _hazir_kurum_id = demo_kurum_ve_lisans_hazirla(
                        kurum_adi=d_kurum_adi.strip(),
                        yetkili_eposta=d_eposta.strip(),
                        gecerlilik_gun=int(d_gun),
                        demo_kodu=str(d_uretilen_kod or ""),
                    )
                    if not hazir_ok:
                        st.error(f"Demo kodu kaydedildi ancak lisans hazırlanamadı: {hazir_msg}")
                    else:
                        st.session_state["hazir_demo_kodu"] = str(d_uretilen_kod or "")
                        st.session_state["hazir_demo_kurum"] = temiz_d_kod
                        st.success(f"✅ {d_msg} Erişim Kodu: `{d_uretilen_kod}` ({hazir_msg})")
                        _oto_ok, _oto_msg = _super_admin_rapor_mail_gonder(
                            kurumlar=kurumlar_getir(),
                            lisanslar=lisanslar_getir(),
                            paket_tanimlari=paket_tanimlari,
                            tetikleme_tipi=f"Demo ZIP Paketi Tanımlandı ({d_uretilen_kod})",
                        )
                        st.session_state["saas_admin_son_mail_durum"] = (_oto_ok, _oto_msg)

            aktif_demo_kodu = str(st.session_state.get("hazir_demo_kodu") or "")
            if aktif_demo_kodu:
                st.info(f"🔑 Aktif Demo Erişim Kodu: `{aktif_demo_kodu}`")
            else:
                st.warning("⚠️ ZIP indirmeden önce yukarıdaki **Otomatik Demo Tanımla & ZIP Hazırla** butonuna basarak demo kodu üretin.")

            try:
                onizleme_demo_secrets = _demo_secrets_toml_olustur(
                    kurum_id=temiz_d_kod,
                    kurum_adi=d_kurum_adi.strip(),
                    kurum_il=d_kurum_il.strip(),
                    gecerlilik_gun=int(d_gun),
                    demo_kodu=aktif_demo_kodu,
                )
            except (RuntimeError, ValueError) as exc:
                onizleme_demo_secrets = None
                st.warning(f"Güvenli demo paketi için imzalama anahtarı gerekli: {exc}")
            if onizleme_demo_secrets:
                with st.expander("📄 Demo `secrets.toml` Önizle", expanded=False):
                    st.code(onizleme_demo_secrets, language="toml")

            try:
                demo_zip_verisi = (
                    _demo_paketi_zip_uret(
                        demo_secrets_metni=onizleme_demo_secrets,
                        kurum_adi=d_kurum_adi.strip(),
                        kurum_kodu=temiz_d_kod,
                        gecerlilik_gun=int(d_gun),
                        demo_kodu=aktif_demo_kodu,
                        kurum_il=d_kurum_il.strip(),
                    )
                    if onizleme_demo_secrets and aktif_demo_kodu
                    else None
                )
            except (RuntimeError, ValueError) as exc:
                demo_zip_verisi = None
                st.warning(f"Güvenli demo ZIP'i üretilemedi: {exc}")

            st.download_button(
                "⬇️ Demo Dosyasını (.zip) İndir",
                data=demo_zip_verisi or b"",
                file_name=f"Demo_Dosyasi_{temiz_d_kod}.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True,
                disabled=not bool(aktif_demo_kodu) or demo_zip_verisi is None,
                key="demo_pkt_indir_btn",
            )
            if demo_zip_verisi and _inno_aktif and st.button("💿 Demo Kurulum Sihirbazı (.exe) Hazırla",
                use_container_width=True,
                key="demo_exe_hazirla_btn",
            ):
                with st.spinner("Demo tanımlanıyor ve kurulum sihirbazı derleniyor..."):
                    if not aktif_demo_kodu:
                        _, _, _yeni_kod = demo_erisim_kodu_tanimla(
                            kurum_adi=d_kurum_adi.strip(),
                            yetkili_eposta=d_eposta.strip(),
                            gecerlilik_gun=int(d_gun),
                            il_ilce=d_kurum_il.strip(),
                        )
                        demo_kurum_ve_lisans_hazirla(
                            kurum_adi=d_kurum_adi.strip(),
                            yetkili_eposta=d_eposta.strip(),
                            gecerlilik_gun=int(d_gun),
                            demo_kodu=str(_yeni_kod or ""),
                        )
                        aktif_demo_kodu = str(_yeni_kod or "")
                        st.session_state["hazir_demo_kodu"] = aktif_demo_kodu
                        st.session_state["hazir_demo_kurum"] = temiz_d_kod

                    _guncel_demo_secrets = _demo_secrets_toml_olustur(
                        kurum_id=temiz_d_kod,
                        kurum_adi=d_kurum_adi.strip(),
                        kurum_il=d_kurum_il.strip(),
                        gecerlilik_gun=int(d_gun),
                        demo_kodu=aktif_demo_kodu,
                    )
                    _d_zip = _demo_paketi_zip_uret(
                        demo_secrets_metni=_guncel_demo_secrets,
                        kurum_adi=d_kurum_adi.strip(),
                        kurum_kodu=temiz_d_kod,
                        gecerlilik_gun=int(d_gun),
                        demo_kodu=aktif_demo_kodu,
                        kurum_il=d_kurum_il.strip(),
                    )
                    _d_exe, _d_hata = _zip_baytindan_kurulum_exe_uret(_d_zip, f"Demo_Dosyasi_{temiz_d_kod}.zip")
                    if _d_exe:
                        st.session_state["hazir_demo_exe"] = _d_exe
                        st.session_state["hazir_demo_exe_ad"] = f"Demo_Dosyasi_{temiz_d_kod}_Kurulum.exe"
                        st.success(f"? Demo Kodu (`{aktif_demo_kodu}`) ve Kurulum Sihirbaz? haz?r!")
                    else:
                        st.error(f"Derleme hatas\u0131: {_d_hata if '_d_hata' in locals() else (_s_hata if '_s_hata' in locals() else _a_hata)}")

            if st.session_state.get("hazir_demo_exe"):
                st.download_button(
                    "⬇️ Demo Kurulum Sihirbazını (.exe) İndir",
                    data=st.session_state["hazir_demo_exe"],
                    file_name=st.session_state.get("hazir_demo_exe_ad", f"Demo_Dosyasi_{temiz_d_kod}_Kurulum.exe"),
                    mime="application/octet-stream",
                    type="primary",
                    use_container_width=True,
                    key="demo_exe_indir_btn",
                )

        with col_admin:
            st.subheader("🛡️ 3. Süper Admin Dosyası (.zip)")
            st.caption(
                "Sizin `aziziye-asevi / admin` olarak gireceğiniz, orijinal `.py` kaynak kodlu, "
                "ayrı veritabanlı (`C:/sefaasevi_admin_yerel`) ve `8502` portunda çalışan yönetim klasörü."
            )
            if st.session_state.get("_admin_pkt_master_source") != "fresh-per-admin-package":
                st.session_state["_admin_pkt_master_default"] = (
                    random_secrets.token_urlsafe(32)
                )
                st.session_state["_admin_pkt_master_source"] = "fresh-per-admin-package"
            a_master_key = st.text_input(
                "Master Kurtarma Anahtarı (MASTER_KEY)",
                value=st.session_state["_admin_pkt_master_default"],
                type="password",
                key="admin_pkt_master",
            )
            st.caption(
                "E-posta ve Supabase sırları ZIP'e eklenmez; Admin kurulumundan sonra "
                "yalnızca güvenilir yönetici cihazında yapılandırılmalıdır."
            )

            onizleme_admin_secrets = _admin_secrets_toml_olustur(
                master_key=a_master_key,
            )
            with st.expander("📄 Admin `secrets.toml` Önizle", expanded=False):
                st.code(onizleme_admin_secrets, language="toml")

            st.download_button(
                "⬇️ Süper Admin Dosyasını (.zip) İndir",
                data=_admin_paketi_zip_uret(onizleme_admin_secrets),
                file_name="Admin_Dosyasi.zip",
                mime="application/zip",
                use_container_width=True,
                key="admin_pkt_indir_btn",
            )
            if _inno_aktif and st.button("💿 Admin Kurulum Sihirbazı (.exe) Hazırla", use_container_width=True, key="admin_exe_hazirla_btn"):
                with st.spinner("Admin kurulum sihirbazı derleniyor..."):
                    _a_zip = _admin_paketi_zip_uret(onizleme_admin_secrets)
                    _a_exe, _a_hata = _zip_baytindan_kurulum_exe_uret(_a_zip, "Admin_Dosyasi.zip")
                    if _a_exe:
                        st.session_state["hazir_admin_exe"] = _a_exe
                    else:
                        st.error("Inno Setup (ISCC.exe) bulunamadı veya derleme başarısız oldu.")
            if st.session_state.get("hazir_admin_exe"):
                st.download_button(
                    "⬇️ Admin Kurulum Sihirbazını (.exe) İndir",
                    data=st.session_state["hazir_admin_exe"],
                    file_name="Admin_Dosyasi_Kurulum.exe",
                    mime="application/octet-stream",
                    type="primary",
                    use_container_width=True,
                    key="admin_exe_indir_btn",
                )

    with sekme7:
        from src.guncelleme_yoneticisi import saas_surum_yonetimi_sekmesi_goster
        saas_surum_yonetimi_sekmesi_goster(st, kurumlar)
