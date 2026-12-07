# src/lisans_ui.py
import datetime
import hashlib
import hmac
import io
import os
import py_compile
import tempfile
import zipfile
from typing import Any, Dict, List
import streamlit as st

from src.lisans_db import (
    MODUL_ETIKETLERI,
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
    VARSAYILAN_IMZA_ANAHTARI,
    kurum_kodu_temizle,
    lisans_durumu_degerlendir,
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


def _yeni_fernet_anahtari_uret() -> str:
    try:
        from cryptography.fernet import Fernet
        return Fernet.generate_key().decode("utf-8")
    except Exception:
        import base64, secrets
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode("utf-8")


def _secrets_lisans_imzasi_hesapla(kurum_id: str, bitis_tarihi_str: str) -> str:
    gizli = str(
        st.secrets.get("LISANS_IMZA_ANAHTARI", VARSAYILAN_IMZA_ANAHTARI)
        or VARSAYILAN_IMZA_ANAHTARI
    ).strip()
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    tarih_parca = str(bitis_tarihi_str or "").strip()[:10]
    return (
        hmac.new(
            gizli.encode("utf-8"),
            f"{temiz_kurum}|{tarih_parca}".encode("utf-8"),
            hashlib.sha256,
        )
        .hexdigest()
        .upper()[:16]
    )


def _musteri_secrets_toml_olustur(
    kurum_id: str,
    kurum_adi: str,
    kurum_il: str,
    bitis_tarihi_str: str,
    fernet_key: str = "",
    master_key: str = "",
) -> str:
    temiz_kurum = kurum_kodu_temizle(kurum_id or kurum_adi)
    ad_temiz = str(kurum_adi or temiz_kurum.upper()).strip()
    il_temiz = str(kurum_il or "ANKARA").strip().upper()
    tarih_str = str(bitis_tarihi_str or "").strip()[:10]
    imza_kodu = _secrets_lisans_imzasi_hesapla(temiz_kurum, tarih_str)
    f_key = fernet_key.strip() or _yeni_fernet_anahtari_uret()
    m_key = master_key.strip() or f"{temiz_kurum.upper()}-KURTARMA-2026"
    imza_anahtari = str(
        st.secrets.get("LISANS_IMZA_ANAHTARI", VARSAYILAN_IMZA_ANAHTARI)
        or VARSAYILAN_IMZA_ANAHTARI
    ).strip()
    urun_adi = str(
        st.secrets.get("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    ).strip()
    destek_eposta = str(st.secrets.get("DESTEK_EPOSTA", "sefaunaltopcu@gmail.com")).strip()
    destek_tel = str(st.secrets.get("DESTEK_TELEFON", "05384003011")).strip()

    return f"""# ==============================================================================
# sefaasevi — Müşteri Kurulum Yapılandırması (.streamlit/secrets.toml)
# ==============================================================================

YEREL_VERITABANI_AKTIF = true
YEREL_DB_YOLU = "C:/sefaasevi_yerel/sefaasevi.sqlite"
YEREL_YEDEK_KLASORU = "C:/sefaasevi_yerel/yedekler"

SUPABASE_URL = ""
SUPABASE_KEY = ""

# Bu kuruma özel şifreleme anahtarı (Teslimattan sonra değiştirmeyin)
FERNET_KEY = "{f_key}"
MASTER_KEY = "{m_key}"

# Lisans ve Süre Doğrulama (Tarihe müdahale edilirse imza uyuşmaz ve sistem kilitlenir)
LISANS_IMZA_ANAHTARI = "{imza_anahtari}"
KURUM_ID = "{temiz_kurum}"
KURUM_ADI = "{ad_temiz}"
KURUM_IL = "{il_temiz}"
KURUM_LISANS_BITIS = "{tarih_str}"
KURUM_LISANS_IMZA = "{imza_kodu}"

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
    imza_anahtari = str(
        st.secrets.get("LISANS_IMZA_ANAHTARI", VARSAYILAN_IMZA_ANAHTARI)
        or VARSAYILAN_IMZA_ANAHTARI
    ).strip()
    urun_adi = str(
        st.secrets.get("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    ).strip()
    destek_eposta = str(st.secrets.get("DESTEK_EPOSTA", "sefaunaltopcu@gmail.com")).strip()
    destek_tel = str(st.secrets.get("DESTEK_TELEFON", "05384003011")).strip()

    return f"""# ==============================================================================
# sefaasevi — SÜRELİ DEMO KURULUM YAPILANDIRMASI (.streamlit/secrets.toml)
# ==============================================================================

YEREL_VERITABANI_AKTIF = true
YEREL_DB_YOLU = "C:/sefaasevi_demo_yerel/sefaasevi_demo.sqlite"
YEREL_YEDEK_KLASORU = "C:/sefaasevi_demo_yerel/yedekler"

SUPABASE_URL = ""
SUPABASE_KEY = ""

FERNET_KEY = "{f_key}"
MASTER_KEY = "DEMO-KURTARMA-2026"

# Süreli Demo Kimlik & Lisans İmza Doğrulaması
LISANS_IMZA_ANAHTARI = "{imza_anahtari}"
KURUM_ID = "{temiz_kurum}"
KURUM_ADI = "{ad_temiz} (DEMO)"
KURUM_IL = "{il_temiz}"
KURUM_LISANS_BITIS = "{bitis_tarihi_str}"
KURUM_LISANS_IMZA = "{imza_kodu}"
DEMO_ERISIM_KODU = "{demo_kodu}"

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
    master_key: str = "AZIZIYE-MASTER-2026",
    mail_sifre: str = "",
) -> str:
    """Süper Admin (aziziye-asevi / admin) klasörü için sabit secrets.toml içeriği üretir."""
    f_key = str(
        st.secrets.get("FERNET_KEY", "y47lyQIeg0er-ICKPf5vfQka0nqyNxdJqfbJlymFpTo=")
    ).strip()
    imza_anahtari = str(
        st.secrets.get("LISANS_IMZA_ANAHTARI", VARSAYILAN_IMZA_ANAHTARI)
        or VARSAYILAN_IMZA_ANAHTARI
    ).strip()
    urun_adi = str(
        st.secrets.get("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    ).strip()
    destek_eposta = str(st.secrets.get("DESTEK_EPOSTA", "sefaunaltopcu@gmail.com")).strip()
    destek_tel = str(st.secrets.get("DESTEK_TELEFON", "05384003011")).strip()
    m_sender = str(st.secrets.get("MAIL_SENDER", "aziziyeasevi@gmail.com")).strip()
    m_recipient = str(st.secrets.get("MAIL_RECIPIENT", "sefaunaltopcu@gmail.com")).strip()
    smtp_user = str(st.secrets.get("SMTP_USER", "sefaunaltopcu@gmail.com")).strip()
    sifre_val = mail_sifre.strip() or str(st.secrets.get("MAIL_PASSWORD", "")).strip()

    return f"""# ==============================================================================
# sefaasevi — SÜPER ADMİN (aziziye-asevi / admin) SABİT YAPILANDIRMASI
# ==============================================================================

YEREL_VERITABANI_AKTIF = true
YEREL_DB_YOLU = "C:/sefaasevi_admin_yerel/sefaasevi_admin.sqlite"
YEREL_YEDEK_KLASORU = "C:/sefaasevi_admin_yerel/yedekler"

SUPABASE_URL = ""
SUPABASE_KEY = ""

FERNET_KEY = "{f_key}"
MASTER_KEY = "{master_key.strip() or 'AZIZIYE-MASTER-2026'}"

# Süper Admin Kimliği ve Lisans İmza Anahtarı
KURUM_ID = "aziziye-asevi"
KURUM_ADI = "AZİZİYE AŞEVİ (SÜPER ADMİN)"
KURUM_IL = "ERZURUM / AZİZİYE"
LISANS_IMZA_ANAHTARI = "{imza_anahtari}"

URUN_ADI = "{urun_adi}"
APP_URL = "http://localhost:8502"
DESTEK_EPOSTA = "{destek_eposta}"
DESTEK_TELEFON = "{destek_tel}"

MAIL_SENDER = "{m_sender}"
MAIL_PASSWORD = "{sifre_val}"
MAIL_RECIPIENT = "{m_recipient}"
MAIL_SERVER = "smtp.gmail.com"
MAIL_PORT = "587"

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "{smtp_user}"
SMTP_PASS = "{sifre_val}"
"""


def _kurulum_bat_icerigi() -> str:
    """Müşteri, Demo veya Admin bilgisayarında Python ve kütüphaneleri tek tıkla kuran Kurulum.bat metni."""
    return (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        "title sefaasevi - Otomatik Sistem Kurulumu\r\n"
        'cd /d "%~dp0"\r\n'
        "echo ======================================================\r\n"
        "echo   sefaasevi - Kurumsal Asevi Yonetim Sistemi Kurulumu\r\n"
        "echo ======================================================\r\n"
        "echo.\r\n"
        "python --version >nul 2>&1\r\n"
        "if errorlevel 1 (\r\n"
        "    echo [HATA] Bu bilgisayarda Python yuklu degil veya PATH'e eklenmemis!\r\n"
        "    echo Lutfen Python 3.11+ kurulumunda 'Add Python to PATH' kutucugunu isaretleyin.\r\n"
        "    pause\r\n"
        "    exit /b 1\r\n"
        ")\r\n"
        "echo [1/3] pip paket yoneticisi guncelleniyor...\r\n"
        "python -m pip install --upgrade pip\r\n"
        "echo.\r\n"
        "echo [2/3] Gerekli kutuphaneler yukleniyor (requirements.txt)...\r\n"
        "if exist requirements.txt (\r\n"
        "    python -m pip install -r requirements.txt\r\n"
        ") else (\r\n"
        "    python -m pip install streamlit pandas openpyxl cryptography fpdf2 plotly requests\r\n"
        ")\r\n"
        "echo.\r\n"
        "echo [3/3] Yerel veritabani klasorleri hazirlaniyor...\r\n"
        'if not exist "C:\\sefaasevi_yerel\\yedekler" mkdir "C:\\sefaasevi_yerel\\yedekler"\r\n'
        'if not exist "C:\\sefaasevi_admin_yerel\\yedekler" mkdir "C:\\sefaasevi_admin_yerel\\yedekler"\r\n'
        'if not exist "C:\\sefaasevi_demo_yerel\\yedekler" mkdir "C:\\sefaasevi_demo_yerel\\yedekler"\r\n'
        "echo.\r\n"
        "echo ======================================================\r\n"
        "echo   KURULUM BASARIYLA TAMAMLANDI!\r\n"
        "echo   Programi baslatmak icin VBS dosyasina cift tiklayin.\r\n"
        "echo ======================================================\r\n"
        "pause\r\n"
    )


def _derlenmis_paket_zip_uret(
    secrets_toml_metni: str,
    ana_klasor: str = "Satis_Dosyasi",
    port: int = 8501,
    baslatici_onek: str = "sefaasevi",
    ek_dosyalar: Dict[str, str] | None = None,
) -> bytes:
    """Proje dosyalarından .pyc korumalı, Kurulum.bat ve .vbs başlatıcılı ZIP arşivi üretir."""
    proje_koku = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    buf = io.BytesIO()

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for kok_dosya in ("app.py", "requirements.txt"):
            tam_yol = os.path.join(proje_koku, kok_dosya)
            if os.path.isfile(tam_yol):
                zf.write(tam_yol, f"{ana_klasor}/{kok_dosya}")

        cfg_yol = os.path.join(proje_koku, ".streamlit", "config.toml")
        if os.path.isfile(cfg_yol):
            zf.write(cfg_yol, f"{ana_klasor}/.streamlit/config.toml")
        zf.writestr(f"{ana_klasor}/.streamlit/secrets.toml", secrets_toml_metni.encode("utf-8"))

        # src/ klasörünü .pyc bytecode olarak derle (kaynak kod koruması)
        src_koku = os.path.join(proje_koku, "src")
        with tempfile.TemporaryDirectory() as tmp_dir:
            for root, dirs, files in os.walk(src_koku):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                rel_dir = os.path.relpath(root, src_koku)
                for fn in files:
                    if not fn.endswith(".py"):
                        continue
                    kaynak_py = os.path.join(root, fn)
                    if fn == "__init__.py":
                        arc_init = f"{ana_klasor}/src/{fn}" if rel_dir == "." else f"{ana_klasor}/src/{rel_dir}/{fn}"
                        zf.write(kaynak_py, arc_init)
                        continue
                    pyc_adi = fn[:-3] + ".pyc"
                    hedef_pyc = os.path.join(tmp_dir, pyc_adi)
                    try:
                        py_compile.compile(kaynak_py, cfile=hedef_pyc, doraise=True)
                        arc_pyc = (
                            f"{ana_klasor}/src/{pyc_adi}"
                            if rel_dir == "."
                            else f"{ana_klasor}/src/{rel_dir}/{pyc_adi}"
                        )
                        zf.write(hedef_pyc, arc_pyc)
                    except Exception:
                        arc_py = (
                            f"{ana_klasor}/src/{fn}"
                            if rel_dir == "."
                            else f"{ana_klasor}/src/{rel_dir}/{fn}"
                        )
                        zf.write(kaynak_py, arc_py)

        bat_adi = f"{baslatici_onek}_ArkaPlan.bat"
        vbs_adi = f"{baslatici_onek}_Baslat.vbs"
        bat_icerik = (
            "@echo off\r\n"
            'cd /d "%~dp0"\r\n'
            f'start "" /B pythonw -m streamlit run app.py --server.headless true --server.port {port} --browser.gatherUsageStats false\r\n'
            "timeout /t 3 /nobreak >nul\r\n"
            f'start "" "http://localhost:{port}"\r\n'
        )
        vbs_icerik = (
            'Set WshShell = CreateObject("WScript.Shell")\r\n'
            'strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)\r\n'
            f'WshShell.Run Chr(34) & strPath & "\\{bat_adi}" & Chr(34), 0, False\r\n'
        )
        zf.writestr(f"{ana_klasor}/Kurulum.bat", _kurulum_bat_icerigi().encode("utf-8"))
        zf.writestr(f"{ana_klasor}/{bat_adi}", bat_icerik.encode("ascii"))
        zf.writestr(f"{ana_klasor}/{vbs_adi}", vbs_icerik.encode("ascii"))
        zf.writestr(f"{ana_klasor}/data/.gitkeep", b"")

        if ek_dosyalar:
            for d_adi, d_icerik in ek_dosyalar.items():
                zf.writestr(f"{ana_klasor}/{d_adi}", d_icerik.encode("utf-8"))

    return buf.getvalue()


def _satis_paketi_zip_uret(secrets_toml_metni: str) -> bytes:
    """Müşteri Satış Dosyası ZIP arşivi üretir."""
    return _derlenmis_paket_zip_uret(
        secrets_toml_metni=secrets_toml_metni,
        ana_klasor="Satis_Dosyasi",
        port=8501,
        baslatici_onek="sefaasevi",
    )


def _demo_paketi_zip_uret(
    demo_secrets_metni: str,
    kurum_adi: str,
    kurum_kodu: str,
    gecerlilik_gun: int,
    demo_kodu: str = "",
) -> bytes:
    """Süreli Demo Paketi (Demo_Dosyasi) ZIP arşivi üretir."""
    bilgi_notu = (
        f"sefaasevi — DEMO KURULUM BİLGİLERİ\n"
        f"=====================================\n"
        f"Kurum Adı      : {kurum_adi}\n"
        f"Kurum Kodu     : {kurum_kodu}\n"
        f"Geçerlilik     : {gecerlilik_gun} Gün\n"
        f"Demo Kodu      : {demo_kodu or 'Giriş ekranında Demo Kodu ile Giriş butonunu kullanın'}\n"
        f"Adres          : http://localhost:8503\n\n"
        f"KURULUM ADIMLARI:\n"
        f"1. İlk kurulumda 'Kurulum.bat' dosyasına çift tıklayın.\n"
        f"2. Kurulum bitince 'sefaasevi_Demo_Baslat.vbs' dosyasına çift tıklayın.\n"
        f"3. Açılan giriş ekranında 'Demo Kodu ile Giriş' veya Kurum Kodu ({kurum_kodu}) ile giriş yapın.\n"
    )
    return _derlenmis_paket_zip_uret(
        secrets_toml_metni=demo_secrets_metni,
        ana_klasor="Demo_Dosyasi",
        port=8503,
        baslatici_onek="sefaasevi_Demo",
        ek_dosyalar={"DEMO_GIRISI_OKU.txt": bilgi_notu},
    )


def _admin_paketi_zip_uret(admin_secrets_metni: str) -> bytes:
    """Süper Admin (aziziye-asevi / admin) için orijinal kaynak kodlu, test klasörlü ve 8502 portlu Admin_Dosyasi ZIP üretir."""
    proje_koku = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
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
        zf.writestr(f"{ana_klasor}/.streamlit/secrets.toml", admin_secrets_metni.encode("utf-8"))

        # Admin klasöründe geliştirmeye ve testlere devam edebilmeniz için src/ ve tests/ korunur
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

        bat_icerik = (
            "@echo off\r\n"
            'cd /d "%~dp0"\r\n'
            'start "" /B pythonw -m streamlit run app.py --server.headless true --server.port 8502 --browser.gatherUsageStats false\r\n'
            "timeout /t 3 /nobreak >nul\r\n"
            'start "" "http://localhost:8502"\r\n'
        )
        vbs_icerik = (
            'Set WshShell = CreateObject("WScript.Shell")\r\n'
            'strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)\r\n'
            'WshShell.Run Chr(34) & strPath & "\\sefaasevi_Admin_ArkaPlan.bat" & Chr(34), 0, False\r\n'
        )
        zf.writestr(f"{ana_klasor}/Kurulum.bat", _kurulum_bat_icerigi().encode("utf-8"))
        zf.writestr(f"{ana_klasor}/sefaasevi_Admin_ArkaPlan.bat", bat_icerik.encode("ascii"))
        zf.writestr(f"{ana_klasor}/sefaasevi_Admin_Baslat.vbs", vbs_icerik.encode("ascii"))
        zf.writestr(f"{ana_klasor}/data/.gitkeep", b"")

    return buf.getvalue()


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

    sekme1, sekme2, sekme3, sekme4, sekme5, sekme6 = st.tabs(
        [
            "➕ Yeni Kurum & Lisans Üret",
            "📋 Lisanslar & Süre Yönetimi",
            "🏢 Kurum Rehberi",
            "💳 Paket & Fiyat Ayarları",
            "📩 Demo Talepleri & Kodları",
            "📦 Satış, Demo & Admin Dosyası Üretici",
        ]
    )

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

                        hazir_secrets = _musteri_secrets_toml_olustur(
                            kurum_id=temiz_kod,
                            kurum_adi=yeni_kurum_adi.strip(),
                            kurum_il=yeni_kurum_il.strip(),
                            bitis_tarihi_str=str(uretilen.get("bitis_tarihi", "")),
                        )
                        st.markdown("#### 📄 Bu Kuruma Özel `secrets.toml` Dosyası")
                        st.code(hazir_secrets, language="toml")
                        st.download_button(
                            "📦 Bu Kurum İçin Hazır Satış Dosyası (.zip) İndir",
                            data=_satis_paketi_zip_uret(hazir_secrets),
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
                        yeni_imza = _secrets_lisans_imzasi_hesapla(
                            str(secili_kayit.get("kurum_id", "")),
                            yeni_bitis.strftime("%Y-%m-%d"),
                        )
                        st.success(f"✅ {g_mesaj}")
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

                st.markdown("**Pakete Dahil Modüller**")
                mevcut_moduller = set(p_veri.get("moduller", []))
                secili_moduller: List[str] = []
                m_cols = st.columns(2)
                for idx, (m_kod, m_etiket) in enumerate(MODUL_ETIKETLERI.items()):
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
                    st.success(f"✅ {msg} ({hazir_msg})")
                    if uretilen_kod:
                        st.code(uretilen_kod, language="text")
                    if hazir_ok:
                        st.caption(f"Otomatik hazırlanan Kurum Kodu: `{hazir_kurum_id}`")
                    st.rerun()
                else:
                    st.error(msg)
        else:
            st.info("Henüz kayıtlı demo talebi bulunmuyor.")

        st.markdown("---")
        st.markdown("#### Yeni Demo Erişim Kodu Tanımla ve Gönder")
        with st.form("manuel_demo_kod_formu"):
            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                m_kurum = st.text_input("Kurum Adı *", placeholder="Örn: Palandöken Aşevi")
            with mc2:
                m_eposta = st.text_input("Yetkili E-Posta *", placeholder="Örn: yetkili@kurum.org.tr")
            with mc3:
                m_gun = st.number_input("Geçerlilik Süresi (Gün)", min_value=1, max_value=90, value=3, step=1)
            m_btn = st.form_submit_button("🔑 Demo Kodu Üret ve E-Posta Gönder", use_container_width=True)

        if m_btn:
            if not m_kurum.strip():
                st.warning("Lütfen kurum adını girin.")
            else:
                m_ok, m_msg, m_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=m_kurum.strip(),
                    yetkili_eposta=m_eposta.strip(),
                    gecerlilik_gun=int(m_gun),
                )
                if m_ok:
                    m_hazir_ok, m_hazir_msg, m_kurum_id = demo_kurum_ve_lisans_hazirla(
                        kurum_adi=m_kurum.strip(),
                        yetkili_eposta=m_eposta.strip(),
                        gecerlilik_gun=int(m_gun),
                        demo_kodu=str(m_kod or ""),
                    )
                    st.success(f"✅ {m_msg} ({m_hazir_msg})")
                    if m_kod:
                        st.code(m_kod, language="text")
                    if m_hazir_ok:
                        st.caption(f"Otomatik hazırlanan Kurum Kodu: `{m_kurum_id}`")
                    st.rerun()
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
        col_musteri, col_demo, col_admin = st.columns(3)

        with col_musteri:
            st.subheader("📦 1. Müşteri Satış Dosyası (.zip)")
            st.caption(
                "Müşteri bilgisayarına tek tıkla kurulum yapan `Kurulum.bat`, `.pyc` korumalı kodlar "
                "ve müşteriye özel imzalı `secrets.toml` içerir (Port: `8501`)."
            )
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

            temiz_s_kod = kurum_kodu_temizle(s_kurum_kodu or s_kurum_adi)
            onizleme_secrets = _musteri_secrets_toml_olustur(
                kurum_id=temiz_s_kod,
                kurum_adi=s_kurum_adi.strip(),
                kurum_il=s_kurum_il.strip(),
                bitis_tarihi_str=s_bitis.strftime("%Y-%m-%d"),
            )
            with st.expander("📄 Müşteri `secrets.toml` Önizle", expanded=False):
                st.code(onizleme_secrets, language="toml")

            st.download_button(
                "⬇️ Müşteri Satış Dosyasını (.zip) İndir",
                data=_satis_paketi_zip_uret(onizleme_secrets),
                file_name=f"Satis_Dosyasi_{temiz_s_kod}.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True,
                key="satis_pkt_indir_btn",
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
                d_ok, d_msg, d_uretilen_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=d_kurum_adi.strip(),
                    yetkili_eposta=d_eposta.strip(),
                    gecerlilik_gun=int(d_gun),
                )
                demo_kurum_ve_lisans_hazirla(
                    kurum_adi=d_kurum_adi.strip(),
                    yetkili_eposta=d_eposta.strip(),
                    gecerlilik_gun=int(d_gun),
                    demo_kodu=str(d_uretilen_kod or ""),
                )
                st.session_state["hazir_demo_kodu"] = str(d_uretilen_kod or "")
                st.session_state["hazir_demo_kurum"] = temiz_d_kod
                st.success(f"✅ Demo tanımlandı! Erişim Kodu: `{d_uretilen_kod}`")

            aktif_demo_kodu = str(st.session_state.get("hazir_demo_kodu") or "")
            if aktif_demo_kodu:
                st.info(f"🔑 Aktif Demo Erişim Kodu: `{aktif_demo_kodu}`")

            onizleme_demo_secrets = _demo_secrets_toml_olustur(
                kurum_id=temiz_d_kod,
                kurum_adi=d_kurum_adi.strip(),
                kurum_il=d_kurum_il.strip(),
                gecerlilik_gun=int(d_gun),
                demo_kodu=aktif_demo_kodu,
            )
            with st.expander("📄 Demo `secrets.toml` Önizle", expanded=False):
                st.code(onizleme_demo_secrets, language="toml")

            st.download_button(
                "⬇️ Demo Dosyasını (.zip) İndir",
                data=_demo_paketi_zip_uret(
                    demo_secrets_metni=onizleme_demo_secrets,
                    kurum_adi=d_kurum_adi.strip(),
                    kurum_kodu=temiz_d_kod,
                    gecerlilik_gun=int(d_gun),
                    demo_kodu=aktif_demo_kodu,
                ),
                file_name=f"Demo_Dosyasi_{temiz_d_kod}.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True,
                key="demo_pkt_indir_btn",
            )

        with col_admin:
            st.subheader("🛡️ 3. Süper Admin Dosyası (.zip)")
            st.caption(
                "Sizin `aziziye-asevi / admin` olarak gireceğiniz, orijinal `.py` kaynak kodlu, "
                "ayrı veritabanlı (`C:/sefaasevi_admin_yerel`) ve `8502` portunda çalışan yönetim klasörü."
            )
            a_master_key = st.text_input(
                "Master Kurtarma Anahtarı (MASTER_KEY)",
                value=str(st.secrets.get("MASTER_KEY", "AZIZIYE-MASTER-2026")),
                type="password",
                key="admin_pkt_master",
            )
            a_mail_pass = st.text_input(
                "Gmail Uygulama Şifresi (Opsiyonel)",
                value=str(st.secrets.get("MAIL_PASSWORD", "")),
                type="password",
                help="Boş bırakırsanız sonradan Admin_Dosyasi/.streamlit/secrets.toml içine yazabilirsiniz.",
                key="admin_pkt_mail",
            )

            onizleme_admin_secrets = _admin_secrets_toml_olustur(
                master_key=a_master_key,
                mail_sifre=a_mail_pass,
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
