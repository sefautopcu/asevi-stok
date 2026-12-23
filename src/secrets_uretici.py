# src/secrets_uretici.py
import datetime
import hashlib
import json
import secrets as random_secrets
from typing import List

import streamlit as st

from src.lisans_yonetimi import kurum_kodu_temizle


def _yeni_fernet_anahtari_uret() -> str:
    try:
        from cryptography.fernet import Fernet
        return Fernet.generate_key().decode("utf-8")
    except Exception:
        import base64
        import secrets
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
