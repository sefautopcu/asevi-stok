# kurulum_kontrol.py
import os
import sys
import tomllib
from pathlib import Path


def _secrets_yukle(kok: Path) -> dict:
    secrets_yolu = kok / ".streamlit" / "secrets.toml"
    if not secrets_yolu.is_file():
        return {}
    try:
        with open(secrets_yolu, "rb") as f:
            return tomllib.load(f)
    except Exception as exc:
        print(f"[HATA] secrets.toml okunamadı: {exc}")
        return {}


def _deger_al(veri: dict, anahtar: str) -> str:
    val = os.getenv(anahtar, "")
    if val and str(val).strip():
        return str(val).strip()
    if anahtar in veri and veri[anahtar] not in (None, ""):
        return str(veri[anahtar]).strip()
    return ""


def _durum_yaz(etiket: str, ok: bool, detay: str = "", zorunlu: bool = True) -> bool:
    if ok:
        simge = "[TAMAM]"
    else:
        simge = "[EKSİK]" if zorunlu else "[UYARI]"
    satir = f"  {simge:<8} {etiket}"
    if detay:
        satir += f" — {detay}"
    print(satir)
    return ok


def main() -> int:
    kok = Path(__file__).resolve().parent
    print("=" * 68)
    print("  sefaasevi — Kurulum & Yapılandırma Kontrol Aracı")
    print("=" * 68)
    print(f"Proje Dizini : {kok}")
    print(f"Python Sürümü: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    print("-" * 68)

    secrets_yolu = kok / ".streamlit" / "secrets.toml"
    secrets_var = secrets_yolu.is_file()
    veri = _secrets_yukle(kok) if secrets_var else {}

    kritik_eksik = 0

    print("\n1) Temel Dosya ve Klasörler")
    if not _durum_yaz(".streamlit/secrets.toml", secrets_var, "Yapılandırma dosyası", zorunlu=True):
        kritik_eksik += 1
    _durum_yaz("app.py", (kok / "app.py").is_file(), "Ana giriş noktası", zorunlu=True)
    _durum_yaz("data/offline_lisans.lic", (kok / "data" / "offline_lisans.lic").is_file(), "Mevcutsa yerel offline lisans", zorunlu=False)

    print("\n2) Güvenlik ve Şifreleme Anahtarları (Zorunlu)")
    for anahtar, aciklama in [
        ("FERNET_KEY", "Hassas veri şifreleme anahtarı"),
        ("MASTER_KEY", "Donanım kilidi ve kurtarma anahtarı"),
        ("LISANS_IMZA_ANAHTARI", "HMAC lisans imzalama/doğrulama anahtarı"),
        ("KURUM_ID", "Aktif kurum kodu"),
    ]:
        mevcut = bool(_deger_al(veri, anahtar))
        if not _durum_yaz(anahtar, mevcut, aciklama, zorunlu=True):
            kritik_eksik += 1

    print("\n3) Asimetrik Ed25519 Anahtarları (Satış / Güncelleme İçin)")
    _durum_yaz(
        "SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR",
        bool(_deger_al(veri, "SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR")),
        "Müşteri/Demo Ed25519 lisans doğrulama",
        zorunlu=False,
    )
    _durum_yaz(
        "SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR",
        bool(_deger_al(veri, "SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR")),
        "Yalnızca Süper Admin cihazında olmalı",
        zorunlu=False,
    )
    _durum_yaz(
        "SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR",
        bool(_deger_al(veri, "SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR")),
        "Güncelleme paketi doğrulama",
        zorunlu=False,
    )

    print("\n4) Veritabanı ve E-Posta Ayarları (Opsiyonel)")
    yerel_aktif = str(veri.get("YEREL_VERITABANI_AKTIF", "")).lower() == "true"
    supa_var = bool(_deger_al(veri, "SUPABASE_URL")) and bool(_deger_al(veri, "SUPABASE_KEY"))
    _durum_yaz(
        "Veritabanı Modu",
        yerel_aktif or supa_var,
        "Yerel SQLite" if yerel_aktif else ("Supabase" if supa_var else "Tanımlı değil"),
        zorunlu=False,
    )
    smtp_ok = (
        bool(_deger_al(veri, "MAIL_SENDER") or _deger_al(veri, "SMTP_USER"))
        and bool(_deger_al(veri, "MAIL_PASSWORD") or _deger_al(veri, "SMTP_PASS"))
        and bool(_deger_al(veri, "MAIL_RECIPIENT") or _deger_al(veri, "DESTEK_EPOSTA"))
    )
    _durum_yaz("SMTP E-Posta Bildirimi", smtp_ok, "MAIL_SENDER / MAIL_PASSWORD / MAIL_RECIPIENT", zorunlu=False)

    print("\n" + "=" * 68)
    if kritik_eksik == 0:
        print("  SONUÇ: Tüm zorunlu yapılandırmalar TAMAM. Çalıştırmaya hazır.")
        print("=" * 68)
        return 0
    print(f"  SONUÇ: {kritik_eksik} adet ZORUNLU eksik bulundu. Lütfen yukarıyı kontrol edin.")
    print("=" * 68)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
