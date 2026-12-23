# src/paketleme_araclari.py
import base64
import datetime
import hashlib
import io
import json
import os
import py_compile
import re
import secrets as random_secrets
import tempfile
import tomllib
import zipfile
import zlib
from typing import Any, Dict, List

import streamlit as st

from src.lisans_db import MODUL_ETIKETLERI
from src.lisans_yonetimi import kurum_kodu_temizle


def _secrets_metninden_master_key_oku(secrets_metni: str) -> str:
    try:
        veri = tomllib.loads(secrets_metni)
        return str(veri.get("MASTER_KEY") or "").strip()
    except Exception:
        return ""


def _satis_zip_src_sifrele(zip_bayt: bytes, kurum_id: str, master_key: str = "") -> bytes:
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
