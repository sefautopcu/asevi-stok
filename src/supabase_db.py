# src/supabase_db.py
import base64
import json
import time
import requests
import streamlit as st

from src.yerel_db import (
    yerel_cas_yaz,
    yerel_db_aktif_mi,
    yerel_ham_oku,
    yerel_ham_oku_versiyonlu,
    yerel_upsert_kayit,
)


def _secret_oku(anahtar, varsayilan=""):
    try:
        return st.secrets.get(anahtar, varsayilan)
    except Exception:
        return varsayilan


SUPABASE_URL = _secret_oku("SUPABASE_URL", "")
SUPABASE_KEY = _secret_oku("SUPABASE_KEY", "")

_SON_BULUT_DURUMU = {"zaman": 0.0, "erisilebilir": True}


def _yerel_yedek_aktif_mi() -> bool:
    if yerel_db_aktif_mi():
        return False
    val = str(_secret_oku("YEREL_YEDEK_AKTIF", "true")).strip().lower()
    return val in ("1", "true", "evet", "yes", "on")


def _demo_yerel_kayit_anahtari(kayit_id: str) -> str:
    kurum = str(st.session_state.get("aktif_kurum_id") or "demo-kurum").strip().lower()
    return f"demo__{kurum}__{kayit_id}"


def _yerel_aynaya_yaz(kayit_id: str, veri_objesi) -> None:
    if st.session_state.get("demo_modu", False):
        return
    if not _yerel_yedek_aktif_mi():
        return
    try:
        yerel_upsert_kayit(kayit_id, veri_objesi)
    except Exception:
        pass


def _supa_basliklar(ekstra=None):
    h = {"apikey": SUPABASE_KEY}
    if not str(SUPABASE_KEY).startswith("sb_"):
        h["Authorization"] = f"Bearer {SUPABASE_KEY}"
    if ekstra:
        h.update(ekstra)
    return h


def supabase_anahtar_rolu():
    if yerel_db_aktif_mi():
        return "yerel_db"
    anahtar = str(SUPABASE_KEY or "")
    if anahtar.startswith("sb_publishable"):
        return "anon"
    if anahtar.startswith("sb_secret"):
        return "service_role"
    try:
        parca = anahtar.split(".")[1]
        parca += "=" * (-len(parca) % 4)
        return str(json.loads(base64.urlsafe_b64decode(parca)).get("role", "bilinmiyor"))
    except Exception:
        return "bilinmiyor"


@st.cache_resource
def get_http_session():
    session = requests.Session()
    adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=20)
    session.mount("https://", adapter)
    return session


def bulut_erisilebilir_mi(zorla_kontrol: bool = False) -> bool:
    """Supabase tanımlıysa 15 saniyede bir hızlı erişim kontrolü yapar; kesintide otomatik yerel moda düşer."""
    if yerel_db_aktif_mi():
        return False
    if not SUPABASE_URL or not SUPABASE_KEY:
        return False
    simdi = time.time()
    if not zorla_kontrol and (simdi - _SON_BULUT_DURUMU["zaman"]) < 15.0:
        return _SON_BULUT_DURUMU["erisilebilir"]
    try:
        r = get_http_session().get(
            f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
            headers=_supa_basliklar(),
            params={"select": "id", "limit": "1"},
            timeout=2.5,
        )
        ok = r.status_code == 200
    except Exception:
        ok = False
    _SON_BULUT_DURUMU["zaman"] = simdi
    _SON_BULUT_DURUMU["erisilebilir"] = ok
    return ok


def _supabase_ham_oku(kayit_id):
    if yerel_db_aktif_mi() or not bulut_erisilebilir_mi():
        return yerel_ham_oku(kayit_id)
    try:
        session = get_http_session()
        r = session.get(
            f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
            headers=_supa_basliklar(),
            params={"id": f"eq.{kayit_id}", "select": "veri"},
            timeout=10,
        )
    except Exception as e:
        return "hata", f"Bağlantı hatası: {type(e).__name__}"
    if r.status_code != 200:
        return "hata", f"HTTP {r.status_code}"
    try:
        data = r.json()
    except Exception:
        return "hata", "Geçersiz yanıt"
    if data and data[0].get("veri") is not None:
        _yerel_aynaya_yaz(kayit_id, data[0]["veri"])
        return "ok", data[0]["veri"]
    return "yok", None


@st.cache_data(ttl=60, show_spinner=False)
def _supabase_ham_oku_cached(kayit_id):
    return _supabase_ham_oku(kayit_id)


def _supabase_ham_oku_versiyonlu(kayit_id):
    if yerel_db_aktif_mi() or not bulut_erisilebilir_mi():
        return yerel_ham_oku_versiyonlu(kayit_id)
    try:
        r = get_http_session().get(
            f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
            headers=_supa_basliklar(),
            params={"id": f"eq.{kayit_id}", "select": "veri,versiyon"},
            timeout=10,
        )
    except Exception as e:
        return "hata", f"Bağlantı hatası: {type(e).__name__}", None
    if r.status_code != 200:
        return "hata", f"HTTP {r.status_code}", None
    try:
        data = r.json()
    except Exception:
        return "hata", "Geçersiz yanıt", None
    if data and data[0].get("veri") is not None:
        _yerel_aynaya_yaz(kayit_id, data[0]["veri"])
        return "ok", data[0]["veri"], int(data[0].get("versiyon") or 0)
    return "yok", None, None


def _supabase_cas_yaz(kayit_id, beklenen_versiyon, yeni_veri):
    if st.session_state.get("demo_modu", False):
        yerel_upsert_kayit(_demo_yerel_kayit_anahtari(kayit_id), yeni_veri)
        return True, (beklenen_versiyon or 0) + 1    
    if yerel_db_aktif_mi() or not bulut_erisilebilir_mi():
        return yerel_cas_yaz(kayit_id, beklenen_versiyon, yeni_veri)
    try:
        if beklenen_versiyon is None:
            r = get_http_session().post(
                f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
                headers=_supa_basliklar({
                    "Content-Type": "application/json",
                    "Prefer": "resolution=ignore-duplicates,return=representation",
                }),
                json={"id": kayit_id, "veri": yeni_veri, "versiyon": 0},
                timeout=10,
            )
            if r.status_code in (200, 201) and r.json():
                _yerel_aynaya_yaz(kayit_id, yeni_veri)
                return True, 0
            return False, "insert-çakışma"
        yeni_versiyon = beklenen_versiyon + 1
        r = get_http_session().patch(
            f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
            headers=_supa_basliklar({
                "Content-Type": "application/json",
                "Prefer": "return=representation",
            }),
            params={"id": f"eq.{kayit_id}", "versiyon": f"eq.{beklenen_versiyon}"},
            json={"veri": yeni_veri, "versiyon": yeni_versiyon},
            timeout=10,
        )
        if r.status_code == 200:
            guncellenen = r.json()
            if guncellenen:
                _yerel_aynaya_yaz(kayit_id, yeni_veri)
                return True, yeni_versiyon
            return False, "versiyon-çakışma"
        return False, f"HTTP {r.status_code}"
    except Exception as e:
        return False, f"Bağlantı hatası: {type(e).__name__}"


def _yerel_veya_supa_upsert(kayit_id, veri_objesi):
    if st.session_state.get("demo_modu", False):
        demo_anahtar = _demo_yerel_kayit_anahtari(kayit_id)
        yerel_upsert_kayit(demo_anahtar, veri_objesi)
        return True, [{"id": demo_anahtar, "veri": veri_objesi}]    
    if yerel_db_aktif_mi() or not bulut_erisilebilir_mi():
        return yerel_upsert_kayit(kayit_id, veri_objesi)
    r = get_http_session().post(
        f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
        headers=_supa_basliklar({
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=representation",
        }),
        json={"id": kayit_id, "veri": veri_objesi},
        timeout=10,
    )
    if r.status_code not in (200, 201):
        raise RuntimeError(f"HTTP {r.status_code}")
    _yerel_aynaya_yaz(kayit_id, veri_objesi)
    return True, r.json()


def _atomik_dict_guncelle(kayit_id, guncelleme_fn, max_retry=8):
    son_hata = ""
    for i in range(max_retry):
        durum, mevcut, versiyon = _supabase_ham_oku_versiyonlu(kayit_id)
        if durum == "hata":
            return "hata", mevcut
        mevcut_dict = dict(mevcut) if isinstance(mevcut, dict) else {}
        yeni = guncelleme_fn(dict(mevcut_dict))
        basarili, sonuc = _supabase_cas_yaz(kayit_id, versiyon, yeni)
        if basarili:
            return "ok", yeni
        son_hata = sonuc
        time.sleep(0.02 * (2 ** min(i, 4)))
    return "hata", f"Çakışma ({max_retry} deneme): {son_hata}"


def yerel_verileri_buluta_esitle(kayit_id_listesi: list[str] | None = None) -> tuple[bool, str, int]:
    """Yerel SQLite veritabanındaki kayıtları Supabase bulutuna aktarır (Çevrimdışı sonrası senkronizasyon)."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        return False, "Supabase URL veya Key tanımlı değil.", 0
    if not bulut_erisilebilir_mi(zorla_kontrol=True):
        return False, "Supabase bulut sunucusuna şu anda erişilemiyor. İnternet bağlantınızı kontrol edin.", 0

    from src.yerel_db import _baglanti_al

    try:
        conn = _baglanti_al()
        if kayit_id_listesi:
            yer_tutucu = ",".join("?" for _ in kayit_id_listesi)
            rows = conn.execute(
                f"SELECT id, veri_json FROM asevi_veritabani WHERE id IN ({yer_tutucu})",
                tuple(kayit_id_listesi),
            ).fetchall()
        else:
            rows = conn.execute("SELECT id, veri_json FROM asevi_veritabani").fetchall()
        conn.close()
    except Exception as exc:
        return False, f"Yerel veritabanı okunamadı: {exc}", 0

    aktarilan = 0
    hatalar = []
    for row in rows:
        k_id = str(row["id"])
        if k_id == "otomatik_yedek":
            continue
        try:
            veri_obj = json.loads(row["veri_json"])
            r = get_http_session().post(
                f"{SUPABASE_URL}/rest/v1/asevi_veritabani",
                headers=_supa_basliklar({
                    "Content-Type": "application/json",
                    "Prefer": "resolution=merge-duplicates,return=representation",
                }),
                json={"id": k_id, "veri": veri_obj},
                timeout=10,
            )
            if r.status_code in (200, 201):
                aktarilan += 1
            else:
                hatalar.append(f"{k_id} (HTTP {r.status_code})")
        except Exception as exc:
            hatalar.append(f"{k_id} ({type(exc).__name__})")

    if hatalar:
        return False, f"{aktarilan} kayıt aktarıldı, ancak şu kayıtlarda hata oluştu: {', '.join(hatalar[:5])}", aktarilan
    return True, f"Toplam {aktarilan} veri tablosu yerel SQLite'tan Supabase bulutuna başarıyla eşitlendi.", aktarilan
