"""
Aziziye Aşevi - Çekirdek Yardımcı Fonksiyonlar
================================================
Bu modül Streamlit'ten BAĞIMSIZDIR. Sadece Python standart kütüphanesi
ve `cryptography` kullanır. Test edilebilir olması için app.py'den ayrıldı.
"""
import hashlib
import hmac
import json
import re
import secrets

from cryptography.fernet import Fernet


# =========================================================================
# FERNET ŞİFRELEME MOTORU
# =========================================================================
class SifrelemeHatasi(RuntimeError):
    """Fernet şifreleme başarısız olduğunda fırlatılır. Düz metin kaydını engeller."""


_SON_FERNET_ANAHTAR = ""


def _aktif_fernet_anahtari_oku() -> str:
    import os
    from pathlib import Path

    anahtar = os.environ.get("FERNET_KEY", "").strip()
    if not anahtar:
        try:
            import streamlit as st
            if "FERNET_KEY" in st.secrets:
                anahtar = str(st.secrets["FERNET_KEY"]).strip()
        except Exception:
            pass
    if not anahtar:
        yerel_key_dosya = Path("data") / ".fernet_key"
        if yerel_key_dosya.exists():
            try:
                anahtar = yerel_key_dosya.read_text(encoding="utf-8").strip()
            except Exception:
                pass
    return anahtar


def _fernet_motoru_kur():
    """
    FERNET_KEY'i ortamdan, Streamlit secrets'tan veya yerel anahtar dosyasından okur.
    """
    global _SON_FERNET_ANAHTAR
    anahtar = _aktif_fernet_anahtari_oku()
    if not anahtar:
        return None
    try:
        motor = Fernet(anahtar.encode("utf-8"))
        _SON_FERNET_ANAHTAR = anahtar
        return motor
    except Exception:
        return None


fernet_motoru = _fernet_motoru_kur()


def _guncel_fernet_motoru_al():
    """Ortam değişkeni veya .fernet_key dosyası değiştiyse motoru otomatik yeniler."""
    global fernet_motoru
    guncel_anahtar = _aktif_fernet_anahtari_oku()
    if guncel_anahtar and guncel_anahtar != _SON_FERNET_ANAHTAR:
        fernet_motoru = _fernet_motoru_kur()
    elif fernet_motoru is None and guncel_anahtar:
        fernet_motoru = _fernet_motoru_kur()
    return fernet_motoru


def metni_sifrele(duz_metin):
    if not duz_metin:
        return ""
    if str(duz_metin).startswith("gAAAAA"):
        return str(duz_metin)
    motor = _guncel_fernet_motoru_al()
    if motor is None:
        raise SifrelemeHatasi(
            "FERNET_KEY tanımlı değil; şifreleme yapılamadı."
        )
    try:
        return motor.encrypt(str(duz_metin).encode("utf-8")).decode("utf-8")
    except Exception as e:
        raise SifrelemeHatasi(
            f"Şifreleme başarısız oldu ({type(e).__name__}); veri kaydedilmedi."
        ) from e


def metni_coz(sifreli_metin):
    if not sifreli_metin:
        return ""
    try:
        if not str(sifreli_metin).startswith("gAAAAA"):
            return str(sifreli_metin)
        motor = _guncel_fernet_motoru_al()
        if motor is None:
            return str(sifreli_metin)
        return motor.decrypt(str(sifreli_metin).encode("utf-8")).decode("utf-8")
    except Exception as exc:
        import logging

        logging.getLogger("sefaasevi").warning(
            "Fernet şifre çözme başarısız (%s); ham değer döndürüldü.",
            type(exc).__name__,
        )
        return str(sifreli_metin)


# =========================================================================
# ŞİFRE HASHLEME (scrypt + eski SHA-256 uyumu)
# =========================================================================
def sifre_hashle(sifre):
    """ESKİ yöntem (tuzsuz SHA-256). Yalnızca eski kayıtları doğrulamak için tutulur."""
    if not sifre:
        return ""
    return hashlib.sha256(str(sifre).encode("utf-8")).hexdigest()


# Eski sürümlerde kodda açıkça yazılı olan varsayılan şifrelerin SHA-256 hash'leri.
# Bu hash'lerle kayıtlı hesaplar ilk girişte şifre değiştirmeye zorlanır.
ESKI_VARSAYILAN_HASHLER = {
    "8110e127a1ea6d6e6b10122673400c15d112802259aeb48783b7ae3c795937c4",
    "f6595d11049c9b69670c7ce640632b5131e93032aad76a5796bfc4506c6afd65",
    "eeed6b32b495d07ee61434679ddd7640024cb7b0a7d53561bf847b11b2405a56",
}

_SCRYPT_N = 2 ** 14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_MAXMEM = 64 * 1024 * 1024


def sifre_hashle_yeni(sifre):
    """Her şifre için rastgele tuzlu, yavaş (scrypt) hash üretir: s1$tuz$hash"""
    tuz = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        str(sifre).encode("utf-8"), salt=tuz, n=_SCRYPT_N, r=_SCRYPT_R,
        p=_SCRYPT_P, dklen=32, maxmem=_SCRYPT_MAXMEM,
    )
    return f"s1${tuz.hex()}${dk.hex()}"


def sifre_dogrula(girilen, kayitli):
    """
    Hem yeni (scrypt) hem eski (SHA-256) kayıtları sabit zamanlı karşılaştırır.

    Boş kayıtlı hash hiçbir zaman geçerli sayılmaz; misafir hesabı da uygulama
    tarafından özel olarak ele alınmalı, boş hash ile doğrulanmamalıdır.
    """
    girilen = str(girilen or "")
    kayitli = str(kayitli or "")
    if kayitli == "":
        return False
    if kayitli.startswith("s1$"):
        try:
            _, tuz_hex, hash_hex = kayitli.split("$")
            dk = hashlib.scrypt(
                girilen.encode("utf-8"), salt=bytes.fromhex(tuz_hex), n=_SCRYPT_N,
                r=_SCRYPT_R, p=_SCRYPT_P, dklen=32, maxmem=_SCRYPT_MAXMEM,
            )
            return hmac.compare_digest(dk.hex(), hash_hex)
        except Exception:
            return False
    return hmac.compare_digest(sifre_hashle(girilen), kayitli)


def giris_sayaclarini_sifirla(kayitlar, anahtarlar):
    """Belirtilen giriş denemesi sayaçlarını korunan diğer kayıtları değiştirmeden siler."""
    sifirlanan = dict(kayitlar)
    for anahtar in anahtarlar:
        sifirlanan.pop(anahtar, None)
    return sifirlanan


RAPOR_VERI_ANAHTARLARI = (
    "girisler",
    "kullanim_loglari",
    "silinen_urun_loglari",
    "yemek_uretim_arsivi",
    "personel_izinleri",
)
RAPOR_YENIDEN_DENEME_SANIYE = 15 * 60
RAPOR_GONDERIM_KILIT_SANIYE = 10 * 60


def rapor_verilerini_oku(oku_fn):
    """Rapor için gerekli listeleri okur; eksik veya hatalı okumada raporu durdurur."""
    veriler = {}
    for anahtar in RAPOR_VERI_ANAHTARLARI:
        durum, veri = oku_fn(anahtar)
        if durum == "hata":
            raise RuntimeError(f"'{anahtar}' okunamadı: {veri}")
        if durum == "yok":
            veriler[anahtar] = []
        elif durum == "ok" and isinstance(veri, list):
            if not all(isinstance(kayit, dict) for kayit in veri):
                raise ValueError(f"'{anahtar}' kayıtları nesne biçiminde değil.")
            veriler[anahtar] = veri
        elif durum == "ok":
            raise ValueError(f"'{anahtar}' verisi liste biçiminde değil.")
        else:
            raise ValueError(f"'{anahtar}' için geçersiz okuma durumu: {durum}")
    return veriler


def rapor_mail_durumunu_guncelle(
    kayitlar,
    rapor_tipi,
    donem,
    simdi,
    islem,
    claim_id=None,
    kilit_saniye=RAPOR_GONDERIM_KILIT_SANIYE,
    yeniden_deneme_saniye=RAPOR_YENIDEN_DENEME_SANIYE,
):
    """Otomatik rapor e-postası için atomik güncelleme fonksiyonunun saf durum geçişi."""
    yeni = dict(kayitlar) if isinstance(kayitlar, dict) else {}
    durumlar = yeni.get("_rapor_durum")
    durumlar = dict(durumlar) if isinstance(durumlar, dict) else {}
    mevcut_durum = durumlar.get(rapor_tipi)
    ayni_donem = yeni.get(rapor_tipi) == donem

    if islem == "sahiplen":
        if not claim_id:
            raise ValueError("Rapor sahiplenme anahtarı gereklidir.")
        if ayni_donem:
            if not isinstance(mevcut_durum, dict) or mevcut_durum.get("donem") != donem:
                return yeni, False
            durum = mevcut_durum.get("durum")
            if durum == "gonderildi":
                return yeni, False
            if durum == "gonderiliyor":
                kilit_sonu = mevcut_durum.get("kilit_sonu")
                if not isinstance(kilit_sonu, (int, float)) or simdi < kilit_sonu:
                    return yeni, False
            if durum == "basarisiz":
                yeniden_deneme = mevcut_durum.get("yeniden_deneme")
                if (
                    not isinstance(yeniden_deneme, (int, float))
                    or simdi < yeniden_deneme
                ):
                    return yeni, False
            if durum not in ("gonderiliyor", "basarisiz"):
                return yeni, False

        yeni[rapor_tipi] = donem
        durumlar[rapor_tipi] = {
            "donem": donem,
            "durum": "gonderiliyor",
            "claim_id": claim_id,
            "kilit_sonu": simdi + kilit_saniye,
        }
    elif islem in ("tamamlandi", "basarisiz"):
        if (
            not isinstance(mevcut_durum, dict)
            or mevcut_durum.get("donem") != donem
            or mevcut_durum.get("durum") != "gonderiliyor"
            or mevcut_durum.get("claim_id") != claim_id
        ):
            return yeni, False
        if islem == "tamamlandi":
            durumlar[rapor_tipi] = {"donem": donem, "durum": "gonderildi"}
        else:
            durumlar[rapor_tipi] = {
                "donem": donem,
                "durum": "basarisiz",
                "yeniden_deneme": simdi + yeniden_deneme_saniye,
            }
    else:
        raise ValueError(f"Geçersiz rapor işlemi: {islem}")

    yeni["_rapor_durum"] = durumlar
    return yeni, True


def sifre_yukseltilmeli_mi(kayitli):
    """Kayıtlı hash eski biçimdeyse (SHA-256) True döner."""
    return bool(kayitli) and not str(kayitli).startswith("s1$")


def sifre_politika_hatasi(sifre):
    """Şifre kurallara uymuyorsa hata metni, uyuyorsa None döner."""
    sifre = str(sifre or "")
    if len(sifre) < 10:
        return "Şifre en az 10 karakter olmalıdır."
    if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]", sifre) or not re.search(r"\d", sifre):
        return "Şifre en az bir harf ve en az bir rakam içermelidir."
    return None


# =========================================================================
# VERİ HASH'İ (çakışma denetimi için)
# =========================================================================
def _veri_hash(veri):
    return hashlib.sha256(
        json.dumps(veri, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()


# =========================================================================
# ID ÜRETİMİ
# =========================================================================
def yeni_id_uret(onek, liste, genislik=3, anahtar="id"):
    """Mevcut en büyük numaranın bir fazlasını üretir (kayıt silinse bile kimlik tekrarlanmaz)."""
    en_buyuk = 0
    for oge in liste:
        m = re.search(r"(\d+)$", str(oge.get(anahtar, "")))
        if m:
            en_buyuk = max(en_buyuk, int(m.group(1)))
    return f"{onek}{en_buyuk + 1:0{genislik}d}"


def idleri_benzersiz_yap(liste, onek, genislik=3, anahtar="id"):
    """Eski sürümlerde (kayıt sayısına göre üretildiği için) tekrarlanmış kimlikleri düzeltir."""
    sayac = 0
    for oge in liste:
        m = re.search(r"(\d+)$", str(oge.get(anahtar, "")))
        if m:
            sayac = max(sayac, int(m.group(1)))
    gorulen = set()
    for oge in liste:
        kid = oge.get(anahtar)
        if not kid or kid in gorulen:
            sayac += 1
            kid = f"{onek}{sayac:0{genislik}d}"
            oge[anahtar] = kid
        gorulen.add(kid)
    return liste
