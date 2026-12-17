import base64
import os
from typing import Optional

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)


def _ayar_oku(ad: str) -> str:
    deger = str(os.getenv(ad) or "").strip()
    if deger:
        return deger
    try:
        import streamlit as st

        return str(st.secrets.get(ad) or "").strip()
    except Exception:
        return ""


def ayar_degerini_al(ad: str) -> str:
    return _ayar_oku(ad)


def _ozel_anahtar_yukle(anahtar: str | bytes) -> Ed25519PrivateKey:
    ham = anahtar.encode("utf-8") if isinstance(anahtar, str) else anahtar
    if ham.startswith(b"-----BEGIN"):
        yuklenen = serialization.load_pem_private_key(ham, password=None)
        if not isinstance(yuklenen, Ed25519PrivateKey):
            raise ValueError("İmzalama anahtarı Ed25519 özel anahtarı değil.")
        return yuklenen
    try:
        ham = base64.urlsafe_b64decode(ham + b"=" * (-len(ham) % 4))
    except Exception as exc:
        raise ValueError("Ed25519 özel anahtar biçimi geçersiz.") from exc
    if len(ham) != 32:
        raise ValueError("Ed25519 özel anahtar 32 bayt olmalıdır.")
    return Ed25519PrivateKey.from_private_bytes(ham)


def _acik_anahtar_yukle(anahtar: str | bytes) -> Ed25519PublicKey:
    ham = anahtar.encode("utf-8") if isinstance(anahtar, str) else anahtar
    if ham.startswith(b"-----BEGIN"):
        yuklenen = serialization.load_pem_public_key(ham)
        if not isinstance(yuklenen, Ed25519PublicKey):
            raise ValueError("Doğrulama anahtarı Ed25519 açık anahtarı değil.")
        return yuklenen
    try:
        ham = base64.urlsafe_b64decode(ham + b"=" * (-len(ham) % 4))
    except Exception as exc:
        raise ValueError("Ed25519 açık anahtar biçimi geçersiz.") from exc
    if len(ham) != 32:
        raise ValueError("Ed25519 açık anahtar 32 bayt olmalıdır.")
    return Ed25519PublicKey.from_public_bytes(ham)


def imzalama_anahtari_var_mi(ayar_adi: str) -> bool:
    return bool(_ayar_oku(ayar_adi))


def acik_anahtari_ozelden_uret(ozel_anahtar: str | bytes) -> str:
    acik = _ozel_anahtar_yukle(ozel_anahtar).public_key()
    return acik.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")


def ed25519_anahtar_cifti_uret() -> tuple[str, str]:
    ozel = Ed25519PrivateKey.generate()
    ozel_pem = ozel.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")
    acik_pem = ozel.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    return ozel_pem, acik_pem


def imza_uret(metin: bytes, ozel_anahtar: Optional[str] = None, ayar_adi: str = "") -> str:
    secilen = ozel_anahtar or (_ayar_oku(ayar_adi) if ayar_adi else "")
    if not secilen:
        raise RuntimeError(f"Güvenli imzalama yapılandırılmamış: {ayar_adi or 'özel anahtar'} eksik.")
    imza = _ozel_anahtar_yukle(secilen).sign(metin)
    return "ED25519:" + base64.urlsafe_b64encode(imza).decode("ascii").rstrip("=")


def imza_dogrula(
    metin: bytes,
    imza: str,
    acik_anahtar: Optional[str] = None,
    ayar_adi: str = "",
) -> bool:
    secilen = acik_anahtar or (_ayar_oku(ayar_adi) if ayar_adi else "")
    if not secilen or not str(imza or "").startswith("ED25519:"):
        return False
    try:
        imza_bayt = str(imza).split(":", 1)[1].encode("ascii")
        imza_bayt += b"=" * (-len(imza_bayt) % 4)
        _acik_anahtar_yukle(secilen).verify(
            base64.urlsafe_b64decode(imza_bayt),
            metin,
        )
        return True
    except Exception:
        return False
