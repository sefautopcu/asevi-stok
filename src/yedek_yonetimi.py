import datetime
import io
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path

import streamlit as st

YEDEK_MANIFEST_ADI = "sefaasevi_yedek_manifest.json"
VARSAYILAN_SQLITE_YOLU = Path("data") / "sefaasevi.sqlite"
VARSAYILAN_ANAHTAR_YOLU = Path("data") / ".fernet_key"


def _sqlite_dosya_yolunu_bul(ozel_yol: str | Path | None = None) -> Path:
    if ozel_yol:
        return Path(ozel_yol)
    env_yol = os.environ.get("SEFAASEVI_SQLITE_YOLU", "").strip()
    if env_yol:
        return Path(env_yol)
    adaylar = [
        VARSAYILAN_SQLITE_YOLU,
        Path("sefaasevi.sqlite"),
        Path("veri") / "sefaasevi.sqlite",
    ]
    for aday in adaylar:
        if aday.exists():
            return aday
    return VARSAYILAN_SQLITE_YOLU


def _fernet_anahtarini_bul(ozel_anahtar_yolu: str | Path | None = None) -> str:
    env_key = os.environ.get("FERNET_KEY", "").strip()
    if env_key:
        return env_key
    try:
        if "FERNET_KEY" in st.secrets:
            sec_key = str(st.secrets["FERNET_KEY"]).strip()
            if sec_key:
                return sec_key
    except Exception:
        pass
    anahtar_dosya = Path(ozel_anahtar_yolu) if ozel_anahtar_yolu else VARSAYILAN_ANAHTAR_YOLU
    if anahtar_dosya.exists():
        return anahtar_dosya.read_text(encoding="utf-8").strip()
    return ""


def _sqlite_butunluk_kontrolu(db_yolu: Path) -> tuple[bool, str]:
    if not db_yolu.exists() or db_yolu.stat().st_size == 0:
        return False, "Veritabanı dosyası bulunamadı veya boş."
    try:
        baglanti = sqlite3.connect(str(db_yolu))
        try:
            sonuc = baglanti.execute("PRAGMA integrity_check;").fetchone()
            if not sonuc or str(sonuc[0]).lower() != "ok":
                return False, f"SQLite bütünlük kontrolü başarısız: {sonuc}"
            tablolar = [
                r[0]
                for r in baglanti.execute(
                    "SELECT name FROM sqlite_master WHERE type='table';"
                ).fetchall()
            ]
            if not tablolar:
                return False, "Veritabanı içinde hiçbir tablo bulunamadı."
        finally:
            baglanti.close()
        return True, "OK"
    except Exception as exc:
        return False, f"Geçersiz SQLite veritabanı dosyası: {exc}"


def _yedek_koruma_fernet_uret(kurum_adi: str, yedek_parolasi: str | None = None) -> "Fernet":
    import base64
    import hashlib
    from cryptography.fernet import Fernet

    parola = (yedek_parolasi or "").strip()
    if not parola:
        parola = os.environ.get("MASTER_KEY", "").strip()
    if not parola:
        try:
            if "MASTER_KEY" in st.secrets:
                parola = str(st.secrets["MASTER_KEY"]).strip()
        except Exception:
            pass
    if not parola:
        parola = f"sefaasevi-yedek-koruma::{str(kurum_adi or 'kurum').strip().lower()}"

    tuz = f"sefaasevi-backup-salt::{str(kurum_adi or 'kurum').strip().lower()}".encode("utf-8")
    ham_anahtar = hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, 100_000, dklen=32)
    return Fernet(base64.urlsafe_b64encode(ham_anahtar))


def tam_yedek_paketi_olustur(
    kurum_adi: str = "aziziye-asevi",
    sqlite_yolu: str | Path | None = None,
    anahtar_yolu: str | Path | None = None,
    fernet_anahtari: str | None = None,
    yedek_parolasi: str | None = None,
) -> tuple[bytes, str, dict]:
    """
    SQLite veritabanı ve şifrelenmiş FERNET_KEY bilgisini bütünlük kontrollü tek bir ZIP arşivi olarak üretir.
    """
    db_path = _sqlite_dosya_yolunu_bul(sqlite_yolu)
    ok_db, mesaj_db = _sqlite_butunluk_kontrolu(db_path)
    if not ok_db:
        raise FileNotFoundError(f"Yedek alınamadı: {mesaj_db} ({db_path})")

    anahtar = (fernet_anahtari or "").strip() or _fernet_anahtarini_bul(anahtar_yolu)
    zaman_damgasi = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    tr_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    ascii_kurum = str(kurum_adi or "kurum").translate(tr_map)
    temiz_kurum = "".join(c if (c.isascii() and c.isalnum()) or c in "-_" else "_" for c in ascii_kurum).strip("_") or "kurum"
    dosya_adi = f"sefaasevi_tam_yedek_{temiz_kurum}_{zaman_damgasi}.zip"

    manifest = {
        "uygulama": "sefaasevi",
        "surum": "2.0",
        "kurum_adi": str(kurum_adi or ""),
        "olusturma_zamani": datetime.datetime.now().isoformat(timespec="seconds"),
        "veritabani_dosyasi": "sefaasevi.sqlite",
        "anahtar_dahil": bool(anahtar),
        "anahtar_sifreli": bool(anahtar),
        "ozel_parola_kullanildi": bool((yedek_parolasi or "").strip()),
        "veritabani_boyut_byte": db_path.stat().st_size,
    }

    with tempfile.TemporaryDirectory() as gecici_dizin:
        kopya_db = Path(gecici_dizin) / "sefaasevi.sqlite"
        kaynak_conn = sqlite3.connect(str(db_path))
        hedef_conn = sqlite3.connect(str(kopya_db))
        try:
            kaynak_conn.backup(hedef_conn)
        finally:
            hedef_conn.close()
            kaynak_conn.close()

        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(kopya_db, arcname="sefaasevi.sqlite")
            zf.writestr(YEDEK_MANIFEST_ADI, json.dumps(manifest, ensure_ascii=False, indent=2))
            if anahtar:
                koruyucu = _yedek_koruma_fernet_uret(kurum_adi, yedek_parolasi=yedek_parolasi)
                sifreli_anahtar = koruyucu.encrypt(anahtar.encode("utf-8"))
                zf.writestr("fernet_key.enc", sifreli_anahtar)

    return tampon.getvalue(), dosya_adi, manifest


def tam_yedek_geri_yukle(
    zip_baytlari: bytes,
    hedef_sqlite_yolu: str | Path | None = None,
    hedef_anahtar_yolu: str | Path | None = None,
    yedek_parolasi: str | None = None,
) -> tuple[bool, str, dict]:
    """
    Yüklenen ZIP yedek paketini doğrular, mevcut veritabanının güvenlik kopyasını alır ve geri yükler.
    """
    if not zip_baytlari:
        return False, "Yüklenen yedek dosyası boş.", {}

    hedef_db = _sqlite_dosya_yolunu_bul(hedef_sqlite_yolu)
    hedef_key_dosya = Path(hedef_anahtar_yolu) if hedef_anahtar_yolu else VARSAYILAN_ANAHTAR_YOLU

    try:
        with tempfile.TemporaryDirectory() as gecici_dizin:
            gecici_path = Path(gecici_dizin)
            with zipfile.ZipFile(io.BytesIO(zip_baytlari), mode="r") as zf:
                isimler = zf.namelist()
                if "sefaasevi.sqlite" not in isimler:
                    return False, "Geçersiz yedek paketi: içinde 'sefaasevi.sqlite' bulunamadı.", {}

                manifest = {}
                if YEDEK_MANIFEST_ADI in isimler:
                    manifest = json.loads(zf.read(YEDEK_MANIFEST_ADI).decode("utf-8"))

                kurtarilan_anahtar = ""
                if "fernet_key.enc" in isimler:
                    kurum_etiket = str(manifest.get("kurum_adi") or "kurum")
                    try:
                        koruyucu = _yedek_koruma_fernet_uret(kurum_etiket, yedek_parolasi=yedek_parolasi)
                        kurtarilan_anahtar = koruyucu.decrypt(zf.read("fernet_key.enc")).decode("utf-8").strip()
                    except Exception:
                        return False, "Yedek içindeki şifreleme anahtarı çözülemedi. Yedek parolasını kontrol edin.", manifest
                elif "fernet_key.txt" in isimler:
                    kurtarilan_anahtar = zf.read("fernet_key.txt").decode("utf-8").strip()

                cikarilan_db = gecici_path / "sefaasevi.sqlite"
                cikarilan_db.write_bytes(zf.read("sefaasevi.sqlite"))

                ok_db, mesaj_db = _sqlite_butunluk_kontrolu(cikarilan_db)
                if not ok_db:
                    return False, f"Yedek içindeki veritabanı bozuk: {mesaj_db}", manifest

                hedef_db.parent.mkdir(parents=True, exist_ok=True)
                if hedef_db.exists():
                    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    guvenlik_kopya = hedef_db.parent / f"sefaasevi_geri_yukleme_oncesi_{ts}.sqlite.bak"
                    shutil.copy2(hedef_db, guvenlik_kopya)

                shutil.copy2(cikarilan_db, hedef_db)

                if kurtarilan_anahtar:
                    hedef_key_dosya.parent.mkdir(parents=True, exist_ok=True)
                    hedef_key_dosya.write_text(kurtarilan_anahtar, encoding="utf-8")
                    os.environ["FERNET_KEY"] = kurtarilan_anahtar

        return True, "Yedek başarıyla doğrulandı ve geri yüklendi. Değişikliklerin aktif olması için uygulamayı yenileyin.", manifest
    except zipfile.BadZipFile:
        return False, "Seçilen dosya geçerli bir ZIP arşivi değil.", {}
    except Exception as exc:
        return False, f"Geri yükleme sırasında hata oluştu: {exc}", {}


def yedek_ve_geri_yukleme_paneli_goster(kurum_adi: str = "aziziye-asevi") -> None:
    """
    Sistem Ayarları veya Yönetim panelinde çağrılabilen tam yedekleme ve geri yükleme arayüzü.
    """
    kart_html = (
        '<div style="padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);'
        'border:1px solid rgba(56,189,248,0.35);margin-bottom:14px;">'
        '<div style="font-size:0.98rem;font-weight:800;color:#38bdf8;margin-bottom:4px;">'
        '💾 Şifreli Tam Sistem Yedeği (.ZIP) ve Felaket Kurtarma (Restore)'
        '</div>'
        '<div style="font-size:0.82rem;color:#cbd5e1;line-height:1.5;">'
        'Yerel veritabanınızı (<code>sefaasevi.sqlite</code>) ve korumalı şifreleme anahtarınızı (<code>fernet_key.enc</code>) '
        'tek bir paket halinde bilgisayarınıza indirebilir; yeni bir bilgisayarda tek tıkla geri yükleyebilirsiniz.'
        '</div>'
        '</div>'
    )
    st.markdown(kart_html, unsafe_allow_html=True)

    col_indir, col_yukle = st.columns(2, gap="medium")

    with col_indir:
        st.markdown("##### 1. Tam Yedek Paketi Oluştur ve İndir")
        st.caption("Şifreleme anahtarı kurum MASTER_KEY veya belirlediğiniz ek parola ile kriptografik olarak korunur.")
        yedek_parola_yeni = st.text_input(
            "Ek Yedek Parolası (İsteğe Bağlı)",
            type="password",
            placeholder="Boş bırakılırsa kurum MASTER_KEY ile şifrelenir",
            key="inp_tam_yedek_parola_yeni",
        )
        if st.button("📦 Tam Yedek Paketini Hazırla", use_container_width=True, type="primary", key="btn_tam_yedek_hazirla"):
            try:
                zip_veri, dosya_adi, manifest = tam_yedek_paketi_olustur(
                    kurum_adi=kurum_adi,
                    yedek_parolasi=yedek_parola_yeni,
                )
                st.session_state["hazir_tam_yedek"] = (zip_veri, dosya_adi, manifest)
                st.success(f"Şifreli yedek paketi hazırlandı ({len(zip_veri) / 1024:.1f} KB).")
            except Exception as exc:
                st.error(str(exc))

        if "hazir_tam_yedek" in st.session_state:
            zip_veri, dosya_adi, manifest = st.session_state["hazir_tam_yedek"]
            st.download_button(
                label=f"⬇️ Yedeği İndir ({dosya_adi})",
                data=zip_veri,
                file_name=dosya_adi,
                mime="application/zip",
                use_container_width=True,
                key="btn_tam_yedek_indir",
            )
            if not manifest.get("anahtar_dahil"):
                st.warning("Uyarı: Ortamda aktif FERNET_KEY bulunamadı; pakete yalnızca veritabanı eklendi.")

    with col_yukle:
        st.markdown("##### 2. Yedek Paketinden Geri Yükle")
        st.caption("Geri yükleme öncesinde mevcut veritabanınızın otomatik güvenlik yedeği (.bak) alınır.")
        yuklenen_zip = st.file_uploader(
            "sefaasevi tam yedek (.zip) dosyasını seçin",
            type=["zip"],
            key="uploader_tam_yedek_zip",
        )
        yedek_parola_coz = st.text_input(
            "Yedek Parolası (Oluştururken belirlendiyse)",
            type="password",
            placeholder="Oluştururken boş bıraktıysanız boş bırakın",
            key="inp_tam_yedek_parola_coz",
        )
        onay_chk = st.checkbox(
            "Mevcut veritabanının üzerine yedekteki verilerin yazılacağını onaylıyorum.",
            key="chk_tam_yedek_onay",
        )
        if st.button(
            "♻️ Yedeği Doğrula ve Geri Yükle",
            use_container_width=True,
            type="secondary",
            disabled=(yuklenen_zip is None or not onay_chk),
            key="btn_tam_yedek_geri_yukle",
        ):
            ok, mesaj, _ = tam_yedek_geri_yukle(
                yuklenen_zip.getvalue(),
                yedek_parolasi=yedek_parola_coz,
            )
            if ok:
                st.success(mesaj)
            else:
                st.error(mesaj)
