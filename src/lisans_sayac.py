# src/lisans_sayac.py
import os
from typing import Tuple
import streamlit as st

from src.cekirdek import metni_coz, metni_sifrele
from src.yerel_db import yerel_db_aktif_mi, yerel_ham_oku, yerel_upsert_kayit


def _secret_veya_env(anahtar: str, varsayilan: str = "") -> str:
    try:
        if hasattr(st, "secrets") and anahtar in st.secrets and st.secrets[anahtar] not in (None, ""):
            return str(st.secrets[anahtar]).strip()
    except Exception:
        pass
    env_val = str(os.getenv(anahtar, "") or "").strip()
    return env_val if env_val else varsayilan


def lisans_sayac_kilidi_aktif_mi() -> bool:
    val = _secret_veya_env("LISANS_SAYAC_KILIT_AKTIF", "false").lower()
    return val in {"1", "true", "evet", "yes"}


def _sayac_kayit_anahtari(kurum_id: str) -> str:
    temiz = str(kurum_id or "aziziye-asevi").strip().lower()
    return f"lisans_sayac_{temiz}"


def lisans_sayac_oku(kurum_id: str) -> int:
    if not lisans_sayac_kilidi_aktif_mi():
        return -1

    anahtar_id = _sayac_kayit_anahtari(kurum_id)
    yapilandirilan_ham = _secret_veya_env("LISANS_KULLANIM_SAYACI", "")
    yapilandirilan_sayi = int(yapilandirilan_ham) if yapilandirilan_ham.isdigit() else None

    durum, veri = yerel_ham_oku(anahtar_id) if yerel_db_aktif_mi() else ("yok", None)
    if durum == "ok" and isinstance(veri, dict):
        sifreli_deger = str(veri.get("kalan_sifreli") or "")
        cozulen = metni_coz(sifreli_deger)
        try:
            kalan_db = int(str(cozulen).strip())
            if yapilandirilan_sayi is not None and veri.get("kaynak_sayac") != yapilandirilan_sayi:
                lisans_sayac_yaz(kurum_id, yapilandirilan_sayi, kaynak_sayac=yapilandirilan_sayi)
                return yapilandirilan_sayi
            return max(0, kalan_db)
        except Exception:
            pass

    baslangic = yapilandirilan_sayi if yapilandirilan_sayi is not None else 0
    lisans_sayac_yaz(kurum_id, baslangic, kaynak_sayac=baslangic)
    return max(0, baslangic)


def lisans_sayac_yaz(kurum_id: str, kalan_deger: int, kaynak_sayac: int | None = None) -> None:
    if not lisans_sayac_kilidi_aktif_mi():
        return
    anahtar_id = _sayac_kayit_anahtari(kurum_id)
    temiz_sayi = max(0, int(kalan_deger))
    try:
        sifreli = metni_sifrele(str(temiz_sayi))
    except Exception:
        sifreli = str(temiz_sayi)

    payload = {
        "kurum_id": str(kurum_id or "aziziye-asevi").strip().lower(),
        "kalan_sifreli": sifreli,
        "kaynak_sayac": kaynak_sayac if kaynak_sayac is not None else temiz_sayi,
    }
    if yerel_db_aktif_mi():
        yerel_upsert_kayit(anahtar_id, payload)


def lisans_sayac_tuket(kurum_id: str, adet: int = 1) -> Tuple[bool, int, str]:
    if not lisans_sayac_kilidi_aktif_mi():
        return True, -1, ""

    kalan = lisans_sayac_oku(kurum_id)
    if kalan <= 0:
        return False, 0, "Lisans kullanım sayacınız doldu (0 hak kaldı). Yeni lisans tanımlayın."

    yeni_kalan = max(0, kalan - max(1, int(adet)))
    lisans_sayac_yaz(kurum_id, yeni_kalan)

    cache_key = f"_kurum_lisans_durumu_{str(kurum_id).strip().lower()}"
    st.session_state.pop(cache_key, None)

    return True, yeni_kalan, f"Kalan lisans hakkı: {yeni_kalan}"
