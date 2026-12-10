# src/yerel_db.py
import datetime
import json
import os
import sqlite3
import shutil
import threading
from typing import Any, Dict, List, Optional, Tuple

_LOCK = threading.Lock()


def yerel_db_aktif_mi() -> bool:
    try:
        import streamlit as st
        if st.session_state.get("demo_modu", False):
            return True
        val = st.secrets.get("YEREL_VERITABANI_AKTIF", False)
        if isinstance(val, bool):
            return val
        if str(val).strip().lower() in {"1", "true", "evet", "yes"}:
            return True
    except Exception:
        pass
    return str(os.getenv("YEREL_VERITABANI_AKTIF", "")).strip().lower() in {"1", "true", "evet", "yes"}


def yerel_db_yolu_al() -> str:
    try:
        import streamlit as st
        p = str(st.secrets.get("YEREL_DB_YOLU", "") or "").strip()
        if p:
            return p
    except Exception:
        pass
    env_p = str(os.getenv("YEREL_DB_YOLU", "") or "").strip()
    if env_p:
        return env_p
    base_dir = os.path.join(os.path.expanduser("~"), "sefaasevi_yerel")
    os.makedirs(base_dir, exist_ok=True)
    return os.path.join(base_dir, "sefaasevi.sqlite")


def _baglanti_al() -> sqlite3.Connection:
    yol = yerel_db_yolu_al()
    try:
        kaynak_secret = os.path.join(".streamlit", "secrets.toml")
        hedef_secret = os.path.join(os.path.dirname(yol), ".secrets_yedek.toml")
        if os.path.isfile(kaynak_secret) and not os.path.isfile(hedef_secret):
            os.makedirs(os.path.dirname(yol), exist_ok=True)
            shutil.copy2(kaynak_secret, hedef_secret)
    except Exception:
        pass
    klasor = os.path.dirname(yol)
    if klasor:
        os.makedirs(klasor, exist_ok=True)
    conn = sqlite3.connect(yol, check_same_thread=False, timeout=15)
    conn.row_factory = sqlite3.Row
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS asevi_veritabani (
                id TEXT PRIMARY KEY,
                veri_json TEXT NOT NULL,
                versiyon INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kurumlar (
                kurum_id TEXT PRIMARY KEY,
                kurum_adi TEXT NOT NULL,
                alt_baslik TEXT DEFAULT '',
                yetkili_ad_soyad TEXT DEFAULT '',
                yetkili_eposta TEXT DEFAULT '',
                yetkili_telefon TEXT DEFAULT '',
                vergi_no TEXT DEFAULT '',
                durum TEXT DEFAULT 'Aktif',
                olusturma_tarihi TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lisanslar (
                id TEXT PRIMARY KEY,
                kurum_id TEXT NOT NULL,
                lisans_anahtari TEXT NOT NULL,
                paket_tipi TEXT NOT NULL DEFAULT 'Profesyonel',
                periyot TEXT NOT NULL DEFAULT 'Yillik',
                baslangic_tarihi TEXT NOT NULL,
                bitis_tarihi TEXT NOT NULL,
                maks_kullanici INTEGER NOT NULL DEFAULT 10,
                maks_arac INTEGER NOT NULL DEFAULT 3,
                durum TEXT NOT NULL DEFAULT 'Aktif',
                notlar TEXT DEFAULT '',
                guncelleme_tarihi TEXT DEFAULT ''
            )
        """)
    return conn


def yerel_ham_oku(kayit_id: str) -> Tuple[str, Any]:
    with _LOCK:
        try:
            conn = _baglanti_al()
            row = conn.execute(
                "SELECT veri_json FROM asevi_veritabani WHERE id = ?",
                (str(kayit_id),),
            ).fetchone()
            conn.close()
            if not row:
                return "yok", None
            return "ok", json.loads(row["veri_json"])
        except Exception as exc:
            return "hata", f"Yerel DB okuma hatası: {type(exc).__name__}"


def yerel_ham_oku_versiyonlu(kayit_id: str) -> Tuple[str, Any, Optional[int]]:
    with _LOCK:
        try:
            conn = _baglanti_al()
            row = conn.execute(
                "SELECT veri_json, versiyon FROM asevi_veritabani WHERE id = ?",
                (str(kayit_id),),
            ).fetchone()
            conn.close()
            if not row:
                return "yok", None, None
            return "ok", json.loads(row["veri_json"]), int(row["versiyon"] or 0)
        except Exception as exc:
            return "hata", f"Yerel DB versiyon okuma hatası: {type(exc).__name__}", None


def yerel_cas_yaz(kayit_id: str, beklenen_versiyon: Optional[int], yeni_veri: Any) -> Tuple[bool, Any]:
    with _LOCK:
        conn = None
        try:
            conn = _baglanti_al()
            payload = json.dumps(yeni_veri, ensure_ascii=False, default=str)
            if beklenen_versiyon is None:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO asevi_veritabani (id, veri_json, versiyon) VALUES (?, ?, 0)",
                    (str(kayit_id), payload),
                )
                conn.commit()
                return (True, 0) if cur.rowcount > 0 else (False, "insert-çakışma")
            yeni_ver = int(beklenen_versiyon) + 1
            cur = conn.execute(
                "UPDATE asevi_veritabani SET veri_json = ?, versiyon = ? WHERE id = ? AND versiyon = ?",
                (payload, yeni_ver, str(kayit_id), int(beklenen_versiyon)),
            )
            conn.commit()
            return (True, yeni_ver) if cur.rowcount > 0 else (False, "versiyon-çakışma")
        except Exception as exc:
            return False, f"Yerel DB yazma hatası: {type(exc).__name__}: {exc}"
        finally:
            if conn:
                conn.close()


def yerel_upsert_kayit(kayit_id: str, veri_objesi: Any) -> Tuple[bool, Any]:
    with _LOCK:
        conn = None
        try:
            conn = _baglanti_al()
            payload = json.dumps(veri_objesi, ensure_ascii=False, default=str)
            mevcut = conn.execute(
                "SELECT versiyon FROM asevi_veritabani WHERE id = ?",
                (str(kayit_id),),
            ).fetchone()
            if mevcut:
                yeni_ver = int(mevcut["versiyon"] or 0) + 1
                conn.execute(
                    "UPDATE asevi_veritabani SET veri_json = ?, versiyon = ? WHERE id = ?",
                    (payload, yeni_ver, str(kayit_id)),
                )
            else:
                yeni_ver = 0
                conn.execute(
                    "INSERT INTO asevi_veritabani (id, veri_json, versiyon) VALUES (?, ?, 0)",
                    (str(kayit_id), payload),
                )
            conn.commit()
            return True, [{"id": kayit_id, "veri": veri_objesi, "versiyon": yeni_ver}]
        except Exception as exc:
            return False, f"Yerel DB upsert hatası: {type(exc).__name__}: {exc}"
        finally:
            if conn:
                conn.close()

def yerel_kurumlar_getir() -> List[Dict[str, Any]]:
    with _LOCK:
        try:
            conn = _baglanti_al()
            rows = conn.execute("SELECT * FROM kurumlar ORDER BY olusturma_tarihi DESC").fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []


def yerel_kurum_kaydet(kayit: Dict[str, Any]) -> bool:
    with _LOCK:
        try:
            conn = _baglanti_al()
            now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
            with conn:
                conn.execute("""
                    INSERT INTO kurumlar (
                        kurum_id, kurum_adi, alt_baslik, yetkili_ad_soyad,
                        yetkili_eposta, yetkili_telefon, vergi_no, durum, olusturma_tarihi
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(kurum_id) DO UPDATE SET
                        kurum_adi = excluded.kurum_adi,
                        alt_baslik = excluded.alt_baslik,
                        yetkili_ad_soyad = excluded.yetkili_ad_soyad,
                        yetkili_eposta = excluded.yetkili_eposta,
                        yetkili_telefon = excluded.yetkili_telefon,
                        vergi_no = excluded.vergi_no,
                        durum = excluded.durum
                """, (
                    kayit.get("kurum_id", ""),
                    kayit.get("kurum_adi", ""),
                    kayit.get("alt_baslik", ""),
                    kayit.get("yetkili_ad_soyad", ""),
                    kayit.get("yetkili_eposta", ""),
                    kayit.get("yetkili_telefon", ""),
                    kayit.get("vergi_no", ""),
                    kayit.get("durum", "Aktif"),
                    kayit.get("olusturma_tarihi") or now_str,
                ))
            conn.close()
            return True
        except Exception:
            return False


def yerel_lisanslar_getir() -> List[Dict[str, Any]]:
    with _LOCK:
        try:
            conn = _baglanti_al()
            rows = conn.execute("SELECT * FROM lisanslar ORDER BY bitis_tarihi DESC").fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception:
            return []


def yerel_lisans_kaydet(kayit: Dict[str, Any]) -> Dict[str, Any]:
    with _LOCK:
        conn = _baglanti_al()
        kayit_id = str(kayit.get("id") or f"lic-{datetime.datetime.now().timestamp()}")
        yeni_kayit = dict(kayit)
        yeni_kayit["id"] = kayit_id
        with conn:
            conn.execute("""
                INSERT INTO lisanslar (
                    id, kurum_id, lisans_anahtari, paket_tipi, periyot,
                    baslangic_tarihi, bitis_tarihi, maks_kullanici, maks_arac,
                    durum, notlar, guncelleme_tarihi
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    kurum_id = excluded.kurum_id,
                    lisans_anahtari = excluded.lisans_anahtari,
                    paket_tipi = excluded.paket_tipi,
                    periyot = excluded.periyot,
                    baslangic_tarihi = excluded.baslangic_tarihi,
                    bitis_tarihi = excluded.bitis_tarihi,
                    maks_kullanici = excluded.maks_kullanici,
                    maks_arac = excluded.maks_arac,
                    durum = excluded.durum,
                    notlar = excluded.notlar,
                    guncelleme_tarihi = excluded.guncelleme_tarihi
            """, (
                kayit_id,
                yeni_kayit.get("kurum_id", ""),
                yeni_kayit.get("lisans_anahtari", ""),
                yeni_kayit.get("paket_tipi", "Profesyonel"),
                yeni_kayit.get("periyot", "Yillik"),
                yeni_kayit.get("baslangic_tarihi", ""),
                yeni_kayit.get("bitis_tarihi", ""),
                int(yeni_kayit.get("maks_kullanici", 10)),
                int(yeni_kayit.get("maks_arac", 3)),
                yeni_kayit.get("durum", "Aktif"),
                yeni_kayit.get("notlar", ""),
                yeni_kayit.get("guncelleme_tarihi") or datetime.datetime.now(datetime.timezone.utc).isoformat(),
            ))
        conn.close()
        return yeni_kayit


def yerel_lisans_guncelle(lisans_id: str, alanlar: Dict[str, Any]) -> bool:
    with _LOCK:
        try:
            conn = _baglanti_al()
            set_parcalari = []
            degerler = []
            for k, v in alanlar.items():
                set_parcalari.append(f"{k} = ?")
                degerler.append(v)
            if not set_parcalari:
                conn.close()
                return True
            degerler.append(str(lisans_id))
            with conn:
                cur = conn.execute(
                    f"UPDATE lisanslar SET {', '.join(set_parcalari)} WHERE id = ?",
                    degerler,
                )
            conn.close()
            return cur.rowcount > 0
        except Exception:
            return False


def yerel_onceki_lisanslari_pasife_cek(kurum_id: str) -> None:
    with _LOCK:
        try:
            conn = _baglanti_al()
            now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
            with conn:
                conn.execute(
                    "UPDATE lisanslar SET durum = 'Pasif', guncelleme_tarihi = ? WHERE kurum_id = ? AND durum = 'Aktif'",
                    (now_str, str(kurum_id)),
                )
            conn.close()
        except Exception:
            pass

def yerel_yedek_klasoru_al() -> str:
    try:
        import streamlit as st
        p = str(st.secrets.get("YEREL_YEDEK_KLASORU", "") or "").strip()
        if p:
            return p
    except Exception:
        pass
    env_p = str(os.getenv("YEREL_YEDEK_KLASORU", "") or "").strip()
    if env_p:
        return env_p
    db_yolu = yerel_db_yolu_al()
    return os.path.join(os.path.dirname(db_yolu), "yedekler")


def yerel_yedek_dosyasi_yaz(paket: Dict[str, Any], dosya_adi: Optional[str] = None) -> Tuple[bool, str]:
    try:
        klasor = yerel_yedek_klasoru_al()
        os.makedirs(klasor, exist_ok=True)
        zaman_etiketi = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        ad = dosya_adi or f"sefaasevi_yedek_{zaman_etiketi}.json"
        tam_yol = os.path.join(klasor, ad)
        with open(tam_yol, "w", encoding="utf-8") as f:
            json.dump(paket, f, ensure_ascii=False, indent=2, default=str)
        return True, tam_yol
    except Exception as exc:
        return False, str(exc)


def yerel_yedek_durumu_getir() -> Dict[str, Any]:
    klasor = yerel_yedek_klasoru_al()
    mevcut = os.path.isdir(klasor)
    dosyalar: List[str] = []
    if mevcut:
        try:
            dosyalar = sorted(
                [
                    os.path.join(klasor, d)
                    for d in os.listdir(klasor)
                    if d.lower().endswith((".json", ".sqlite", ".db", ".zip"))
                ],
                key=lambda x: os.path.getmtime(x),
                reverse=True,
            )
        except Exception:
            dosyalar = []
    son_yedek_zaman = ""
    if dosyalar:
        try:
            ts = os.path.getmtime(dosyalar[0])
            son_yedek_zaman = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
        except Exception:
            son_yedek_zaman = ""
    return {
        "yedek_var": len(dosyalar) > 0,
        "klasor_yolu": os.path.abspath(klasor),
        "yedek_sayisi": len(dosyalar),
        "son_yedek_zaman": son_yedek_zaman,
    }

# Geriye dönük uyumluluk takma adları
yerel_oku = yerel_ham_oku
yerel_kaydet = yerel_upsert_kayit
