import datetime
import hashlib
import hmac
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from typing import Any, Dict, List, Optional, Tuple

VARSAYILAN_SURUM = "2.1.0"
VARSAYILAN_REPO = "sefautopcu/asevi-stok"
VARSAYILAN_ZIP_URL = f"https://github.com/{VARSAYILAN_REPO}/archive/refs/heads/main.zip"
VARSAYILAN_SURUM_URL = f"https://raw.githubusercontent.com/{VARSAYILAN_REPO}/main/surum.json"

KORUNAN_YOLLAR = {
    "data",
    ".streamlit",
    "yerel_yedekler",
    "baslatici_ayar.json",
    "demo_ayar.json",
    "DEMO_GIRISI_OKU.txt",
}


def _proje_koku_bul(kok_dizin: Optional[str] = None) -> str:
    if kok_dizin:
        return os.path.abspath(kok_dizin)
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def surum_demeti(surum_str: str) -> Tuple[int, ...]:
    temiz = str(surum_str or "0.0.0").strip().lstrip("vV")
    parcalar: List[int] = []
    for p in temiz.split("."):
        rakam = "".join(ch for ch in p if ch.isdigit())
        parcalar.append(int(rakam) if rakam else 0)
    while len(parcalar) < 3:
        parcalar.append(0)
    return tuple(parcalar)


def yeni_surum_var_mi(mevcut: str, uzak: str) -> bool:
    return surum_demeti(uzak) > surum_demeti(mevcut)


def _zip_guvenli_cikar(zf: zipfile.ZipFile, hedef_dizin: str) -> None:
    """Güncelleme ZIP'ini yol taşması, link ve aşırı büyük arşivlere karşı koruyarak açar."""
    kok = os.path.abspath(hedef_dizin)
    toplam_boyut = 0
    for uye in zf.infolist():
        ad = uye.filename.replace("\\", "/")
        parcalar = ad.split("/")
        if (
            not ad
            or "\x00" in ad
            or ad.startswith("/")
            or (parcalar and ":" in parcalar[0])
            or any(parca in (".", "..") for parca in parcalar)
        ):
            raise ValueError("Güncelleme arşivinde güvenli olmayan bir dosya yolu var.")
        toplam_boyut += uye.file_size
        if toplam_boyut > 500 * 1024 * 1024:
            raise ValueError("Güncelleme arşivi izin verilen 500 MiB sınırını aşıyor.")

        hedef = os.path.abspath(os.path.join(kok, *[p for p in parcalar if p]))
        if os.path.commonpath((kok, hedef)) != kok:
            raise ValueError("Güncelleme arşivinde hedef dizin dışına çıkan bir yol var.")
        mod = (uye.external_attr >> 16) & 0xFFFF
        if stat.S_IFMT(mod) not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise ValueError("Güncelleme arşivinde desteklenmeyen bir dosya türü var.")
        if uye.is_dir():
            os.makedirs(hedef, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        with zf.open(uye, "r") as kaynak, open(hedef, "wb") as cikti:
            shutil.copyfileobj(kaynak, cikti)


def _guncelleme_feed_bilgileri_al() -> Tuple[str, str]:
    try:
        import streamlit as st

        url = str(st.secrets.get("GUNCELLEME_FEED_SUPABASE_URL") or "").strip().rstrip("/")
        anahtar = str(st.secrets.get("GUNCELLEME_FEED_SUPABASE_ANON_KEY") or "").strip()
    except Exception:
        url = os.getenv("GUNCELLEME_FEED_SUPABASE_URL", "").strip().rstrip("/")
        anahtar = os.getenv("GUNCELLEME_FEED_SUPABASE_ANON_KEY", "").strip()
    return url, anahtar


def _guncelleme_imzali_mi(veri: Dict[str, Any]) -> bool:
    from src.imza_ed25519 import ayar_degerini_al, imza_dogrula

    acik_anahtar = ayar_degerini_al("SEFAASEVI_UPDATE_DOGRULAMA_ACIK_ANAHTAR")
    if not acik_anahtar:
        return False
    ozet = str(veri.get("paket_sha256") or "").strip().lower()
    if len(ozet) != 64 or any(ch not in "0123456789abcdef" for ch in ozet):
        return False
    imzalanan_alanlar = (
        "surum",
        "baslik",
        "notlar",
        "zorunlu",
        "hedef_kurumlar",
        "indirme_url",
        "paket_sha256",
        "yayin_tarihi",
    )
    imzasiz = {anahtar: veri[anahtar] for anahtar in imzalanan_alanlar if anahtar in veri}
    if len(imzasiz) != len(imzalanan_alanlar):
        return False
    kanonik = json.dumps(
        imzasiz,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return imza_dogrula(
        kanonik,
        str(veri.get("imza") or ""),
        acik_anahtar=acik_anahtar,
    )


def _kurum_id_coz(kurum_id: str, kok_dizin: Optional[str] = None) -> str:
    temiz_kurum = str(kurum_id or "").strip().lower()
    if temiz_kurum:
        return temiz_kurum
    temiz_kurum = os.getenv("KURUM_ID", "").strip().lower()
    if temiz_kurum:
        return temiz_kurum

    try:
        import tomllib

        secrets_yolu = os.path.join(_proje_koku_bul(kok_dizin), ".streamlit", "secrets.toml")
        with open(secrets_yolu, "rb") as dosya:
            secrets = tomllib.load(dosya)
        return str(secrets.get("KURUM_ID") or "").strip().lower()
    except (OSError, ValueError):
        return ""


def yerel_surum_bilgisi_oku(kok_dizin: Optional[str] = None) -> Dict[str, Any]:
    kok = _proje_koku_bul(kok_dizin)
    yol = os.path.join(kok, "surum.json")
    if os.path.isfile(yol):
        try:
            with open(yol, "r", encoding="utf-8") as f:
                veri = json.load(f)
            if isinstance(veri, dict) and veri.get("surum"):
                return veri
        except Exception:
            pass
    return {
        "surum": VARSAYILAN_SURUM,
        "baslik": "Kararl\u0131 Kurumsal S\u00fcr\u00fcm",
        "notlar": "Temel stok, \u00fcretim, da\u011f\u0131t\u0131m ve lisans y\u00f6netimi mod\u00fclleri.",
        "zorunlu": False,
        "indirme_url": VARSAYILAN_ZIP_URL,
        "yayin_tarihi": "2026-12-10",
    }


def yerel_surum_bilgisi_yaz(veri: Dict[str, Any], kok_dizin: Optional[str] = None) -> None:
    kok = _proje_koku_bul(kok_dizin)
    yol = os.path.join(kok, "surum.json")
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


def uzak_surum_kontrol_et(
    kurum_id: str = "",
    kok_dizin: Optional[str] = None,
    zaman_asimi: float = 3.5,
) -> Dict[str, Any]:
    yerel = yerel_surum_bilgisi_oku(kok_dizin)
    mevcut_s = str(yerel.get("surum") or VARSAYILAN_SURUM).strip()
    uzak_veri: Optional[Dict[str, Any]] = None

    try:
        import requests

        feed_url, feed_anahtar = _guncelleme_feed_bilgileri_al()
        if feed_url:
            feed_basliklar = {}
            if feed_anahtar:
                feed_basliklar = {
                    "apikey": feed_anahtar,
                    "Authorization": f"Bearer {feed_anahtar}",
                }
            r = requests.get(
                f"{feed_url}/rest/v1/asevi_veritabani?id=eq.saas_surum_yonetimi&select=veri",
                headers=feed_basliklar,
                timeout=zaman_asimi,
            )
            if r.status_code == 200 and r.json():
                kayit = r.json()[0].get("veri") or {}
                if isinstance(kayit, dict) and kayit.get("aktif_surum"):
                    uzak_veri = kayit["aktif_surum"]
    except Exception:
        pass

    try:
        from src.lisans_db import _supabase_bilgileri_al
        import requests

        url, basliklar = _supabase_bilgileri_al()
        if url and not uzak_veri:
            r = requests.get(
                f"{url}/rest/v1/asevi_veritabani?id=eq.saas_surum_yonetimi&select=veri",
                headers=basliklar,
                timeout=zaman_asimi,
            )
            if r.status_code == 200 and r.json():
                kayit = r.json()[0].get("veri") or {}
                if isinstance(kayit, dict) and kayit.get("aktif_surum"):
                    uzak_veri = kayit["aktif_surum"]
    except Exception:
        pass

    if not uzak_veri:
        try:
            req = urllib.request.Request(
                VARSAYILAN_SURUM_URL,
                headers={"User-Agent": "sefaasevi-updater/1.0"},
            )
            with urllib.request.urlopen(req, timeout=zaman_asimi) as resp:
                if resp.status == 200:
                    uzak_veri = json.loads(resp.read().decode("utf-8"))
        except Exception:
            pass

    if not isinstance(uzak_veri, dict) or not uzak_veri.get("surum"):
        return {
            "guncelleme_var": False,
            "mevcut_surum": mevcut_s,
            "uzak_surum": mevcut_s,
            "cevrimdisi": True,
        }
    if not _guncelleme_imzali_mi(uzak_veri):
        return {
            "guncelleme_var": False,
            "mevcut_surum": mevcut_s,
            "uzak_surum": mevcut_s,
            "cevrimdisi": True,
            "guvenlik_hatasi": (
                "Güncelleme bildirimi imzası doğrulanamadı veya doğrulama açık anahtarı "
                "yapılandırılmamış."
            ),
        }

    hedef_kurumlar = uzak_veri.get("hedef_kurumlar") or []
    temiz_kurum = _kurum_id_coz(kurum_id, kok_dizin)
    if hedef_kurumlar and temiz_kurum not in [str(x).strip().lower() for x in hedef_kurumlar]:
        return {
            "guncelleme_var": False,
            "mevcut_surum": mevcut_s,
            "uzak_surum": mevcut_s,
            "cevrimdisi": False,
        }

    uzak_s = str(uzak_veri.get("surum") or mevcut_s).strip()
    return {
        "guncelleme_var": yeni_surum_var_mi(mevcut_s, uzak_s),
        "mevcut_surum": mevcut_s,
        "surum": uzak_s,
        "uzak_surum": uzak_s,
        "baslik": str(uzak_veri.get("baslik") or f"S\u00fcr\u00fcm {uzak_s}"),
        "notlar": str(uzak_veri.get("notlar") or ""),
        "zorunlu": bool(uzak_veri.get("zorunlu", False)),
        "hedef_kurumlar": list(hedef_kurumlar),
        "indirme_url": str(uzak_veri.get("indirme_url") or VARSAYILAN_ZIP_URL).strip(),
        "yayin_tarihi": str(uzak_veri.get("yayin_tarihi") or ""),
        "paket_sha256": str(uzak_veri.get("paket_sha256") or ""),
        "imza": str(uzak_veri.get("imza") or ""),
        "cevrimdisi": False,
    }


def guncelleme_oncesi_yedek_al(kok_dizin: Optional[str] = None) -> str:
    kok = _proje_koku_bul(kok_dizin)
    yedek_klasor = os.path.join(kok, "yerel_yedekler")
    os.makedirs(yedek_klasor, exist_ok=True)
    mevcut_s = yerel_surum_bilgisi_oku(kok).get("surum", VARSAYILAN_SURUM)
    zaman = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    yedek_yol = os.path.join(yedek_klasor, f"guncelleme_oncesi_v{mevcut_s}_{zaman}.zip")

    with zipfile.ZipFile(yedek_yol, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for alt in ("src", "data", "app.py", "baslat.py", "surum.json"):
            tam = os.path.join(kok, alt)
            if os.path.isfile(tam):
                zf.write(tam, alt)
            elif os.path.isdir(tam):
                for k, _, dosyalar in os.walk(tam):
                    if "__pycache__" in k:
                        continue
                    for d in dosyalar:
                        dyol = os.path.join(k, d)
                        bagil = os.path.relpath(dyol, kok)
                        zf.write(dyol, bagil)
    return yedek_yol


def korumali_guncelleme_uygula(
    indirme_url: str = VARSAYILAN_ZIP_URL,
    yeni_surum_veri: Optional[Dict[str, Any]] = None,
    kok_dizin: Optional[str] = None,
    zip_baytlari: Optional[bytes] = None,
) -> Tuple[bool, str]:
    kok = _proje_koku_bul(kok_dizin)
    try:
        if zip_baytlari is None:
            req = urllib.request.Request(
                indirme_url or VARSAYILAN_ZIP_URL,
                headers={"User-Agent": "sefaasevi-updater/1.0"},
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                zip_baytlari = resp.read()

        if not yeni_surum_veri or not _guncelleme_imzali_mi(yeni_surum_veri):
            return False, "Güncelleme paketi imzası doğrulanamadı; dosyalar değiştirilmedi."
        beklenen_ozet = str(yeni_surum_veri.get("paket_sha256") or "").strip().lower()
        gercek_ozet = hashlib.sha256(zip_baytlari).hexdigest()
        if not hmac.compare_digest(beklenen_ozet, gercek_ozet):
            return False, "Güncelleme paketinin SHA-256 özeti eşleşmiyor; dosyalar değiştirilmedi."

        try:
            yedek_yol = guncelleme_oncesi_yedek_al(kok)
        except Exception as exc:
            return False, f"G\u00fcvenlik yede\u011fi al\u0131namad\u0131\u011f\u0131 i\u00e7in g\u00fcncelleme durduruldu: {exc}"

        with tempfile.TemporaryDirectory() as gecici_dizin:
            with zipfile.ZipFile(io.BytesIO(zip_baytlari), "r") as zf:
                _zip_guvenli_cikar(zf, gecici_dizin)

            kaynak_kok = gecici_dizin
            for kok_aday, klasorler, dosyalar in os.walk(gecici_dizin):
                if "app.py" in dosyalar and "src" in klasorler:
                    kaynak_kok = kok_aday
                    break

            if not os.path.isdir(os.path.join(kaynak_kok, "src")):
                return False, "\u0130ndirilen g\u00fcncelleme paketi ge\u00e7erli uygulama dosyalar\u0131n\u0131 i\u00e7ermiyor."

            hedef_src = os.path.join(kok, "src")
            kaynak_src = os.path.join(kaynak_kok, "src")
            stage_dizin = tempfile.mkdtemp(prefix=".guncelleme-", dir=kok)
            eski_src = os.path.join(stage_dizin, "src-eski")
            yeni_src = os.path.join(stage_dizin, "src-yeni")
            degisen_dosyalar: List[Tuple[str, str]] = []
            src_degisti = False
            try:
                shutil.copytree(
                    kaynak_src,
                    yeni_src,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
                for tek_dosya in ("app.py", "baslat.py", "requirements.txt"):
                    k_dosya = os.path.join(kaynak_kok, tek_dosya)
                    if os.path.isfile(k_dosya):
                        shutil.copy2(k_dosya, os.path.join(stage_dizin, tek_dosya))

                yeni_req = os.path.join(stage_dizin, "requirements.txt")
                if os.path.isfile(yeni_req) and not os.environ.get("PYTEST_CURRENT_TEST"):
                    sonuc = subprocess.run(
                        [sys.executable, "-m", "pip", "install", "-r", yeni_req, "--quiet"],
                        timeout=120,
                        check=False,
                    )
                    if sonuc.returncode:
                        raise RuntimeError("Güncelleme bağımlılıkları kurulamadı.")

                if os.path.isdir(hedef_src):
                    os.replace(hedef_src, eski_src)
                os.replace(yeni_src, hedef_src)
                src_degisti = True

                for tek_dosya in ("app.py", "baslat.py", "requirements.txt"):
                    yeni_dosya = os.path.join(stage_dizin, tek_dosya)
                    if not os.path.isfile(yeni_dosya):
                        continue
                    hedef_dosya = os.path.join(kok, tek_dosya)
                    eski_dosya = os.path.join(stage_dizin, f"eski-{tek_dosya}")
                    if os.path.isfile(hedef_dosya):
                        os.replace(hedef_dosya, eski_dosya)
                    os.replace(yeni_dosya, hedef_dosya)
                    degisen_dosyalar.append((hedef_dosya, eski_dosya))
            except Exception:
                for hedef_dosya, eski_dosya in reversed(degisen_dosyalar):
                    if os.path.exists(hedef_dosya):
                        os.remove(hedef_dosya)
                    if os.path.exists(eski_dosya):
                        os.replace(eski_dosya, hedef_dosya)
                if src_degisti and os.path.isdir(hedef_src):
                    shutil.rmtree(hedef_src)
                if os.path.isdir(eski_src):
                    os.replace(eski_src, hedef_src)
                raise
            finally:
                shutil.rmtree(stage_dizin, ignore_errors=True)

            guncel_meta = dict(yeni_surum_veri or {})
            if not guncel_meta.get("surum"):
                k_surum = os.path.join(kaynak_kok, "surum.json")
                if os.path.isfile(k_surum):
                    with open(k_surum, "r", encoding="utf-8") as f:
                        guncel_meta = json.load(f)
            if guncel_meta.get("surum"):
                yerel_surum_bilgisi_yaz(guncel_meta, kok)

        return True, f"G\u00fcncelleme ba\u015far\u0131yla tamamland\u0131 (Yedek: {os.path.basename(yedek_yol)})."
    except Exception as exc:
        return False, f"G\u00fcncelleme s\u0131ras\u0131nda hata olu\u015ftu (Verileriniz korundu): {exc}"


def surum_yayinla(
    yeni_surum: str,
    baslik: str,
    notlar: str,
    zorunlu: bool = False,
    hedef_kurumlar: Optional[List[str]] = None,
    indirme_url: str = VARSAYILAN_ZIP_URL,
    paket_sha256: str = "",
    kok_dizin: Optional[str] = None,
) -> Tuple[bool, str]:
    temiz_s = str(yeni_surum or "").strip().lstrip("vV")
    if not temiz_s or not all(parca.isdigit() for parca in temiz_s.split(".")):
        return False, "L\u00fctfen ge\u00e7erli bir s\u00fcr\u00fcm numaras\u0131 girin (\u00d6rn: 2.2.0)."
    paket_url = str(indirme_url or VARSAYILAN_ZIP_URL).strip()
    if not paket_url.startswith("https://"):
        return False, "G\u00fcncelleme paketi i\u00e7in HTTPS adresi girilmelidir."
    paket_ozeti = str(paket_sha256 or "").strip().lower()
    if len(paket_ozeti) != 64 or any(ch not in "0123456789abcdef" for ch in paket_ozeti):
        return False, "Yayınlanacak ZIP dosyasının 64 karakterli SHA-256 özeti gereklidir."

    kayit_veri = {
        "surum": temiz_s,
        "baslik": str(baslik or f"S\u00fcr\u00fcm {temiz_s}").strip(),
        "notlar": str(notlar or "").strip(),
        "zorunlu": bool(zorunlu),
        "hedef_kurumlar": [str(k).strip().lower() for k in (hedef_kurumlar or []) if str(k).strip()],
        "indirme_url": paket_url,
        "paket_sha256": paket_ozeti,
        "yayin_tarihi": datetime.date.today().strftime("%Y-%m-%d"),
    }

    try:
        from src.imza_ed25519 import imza_uret

        imzasiz_kanonik = json.dumps(
            kayit_veri,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        kayit_veri["imza"] = imza_uret(
            imzasiz_kanonik,
            ayar_adi="SEFAASEVI_UPDATE_IMZALAMA_OZEL_ANAHTAR",
        )
        if not _guncelleme_imzali_mi(kayit_veri):
            return False, "Sürüm yayınlanamadı: güncelleme imza anahtarları eksik veya eşleşmiyor."
        from src.lisans_db import _supabase_bilgileri_al
        import requests

        url, basliklar = _supabase_bilgileri_al()
        if not url:
            return False, "S\u00fcr\u00fcm yay\u0131nlanamad\u0131: Supabase yay\u0131n ba\u011flant\u0131s\u0131 yap\u0131land\u0131r\u0131lmam\u0131\u015f."
        gecmis: List[Dict[str, Any]] = []
        r_oku = requests.get(
            f"{url}/rest/v1/asevi_veritabani?id=eq.saas_surum_yonetimi&select=veri",
            headers=basliklar,
            timeout=8,
        )
        if r_oku.status_code != 200:
            return False, f"S\u00fcr\u00fcm ge\u00e7mi\u015fi okunamad\u0131 (HTTP {r_oku.status_code}); yay\u0131n yap\u0131lmad\u0131."
        satirlar = r_oku.json()
        if satirlar:
            eski_v = satirlar[0].get("veri") or {}
            if isinstance(eski_v, dict) and isinstance(eski_v.get("gecmis"), list):
                gecmis = eski_v["gecmis"]
        gecmis.insert(0, kayit_veri)
        payload = {
            "id": "saas_surum_yonetimi",
            "veri": {
                "aktif_surum": kayit_veri,
                "gecmis": gecmis[:25],
                "guncelleme_zamani": time.time(),
            },
        }
        h_upsert = dict(basliklar)
        h_upsert["Prefer"] = "resolution=merge-duplicates"
        r_yayin = requests.post(
            f"{url}/rest/v1/asevi_veritabani",
            headers=h_upsert,
            json=payload,
            timeout=8,
        )
        if r_yayin.status_code not in (200, 201, 204):
            return False, f"S\u00fcr\u00fcm yay\u0131nlanamad\u0131 (HTTP {r_yayin.status_code})."
        yerel_surum_bilgisi_yaz(kayit_veri, kok_dizin)
    except Exception as exc:
        return False, f"S\u00fcr\u00fcm yay\u0131nlanamad\u0131: {exc}"

    return True, (
        f"v{temiz_s} s\u00fcr\u00fcm bilgisi Supabase'e imzal\u0131 olarak yay\u0131nland\u0131. "
        f"ZIP paketi {paket_url} adresinde SHA-256 ile ayn\u0131 olmal\u0131d\u0131r. "
        "Yeni da\u011f\u0131t\u0131m paketleri g\u00fcncelleme ak\u0131\u015f\u0131na eri\u015fmek i\u00e7in "
        "GUNCELLEME_FEED_SUPABASE_URL ve GUNCELLEME_FEED_SUPABASE_ANON_KEY de\u011ferleriyle \u00fcretilmelidir; "
        "eski paketlerde surum.json dosyas\u0131n\u0131n yay\u0131nlanan depodaki s\u00fcr\u00fcm\u00fc de g\u00fcncellenmelidir."
    )


def musteri_guncelleme_bildirimi_goster(st: Any, kurum_id: str) -> None:
    if st.session_state.get("demo_modu", False):
        return
    if "_uzak_surum_durumu" not in st.session_state:
        st.session_state["_uzak_surum_durumu"] = uzak_surum_kontrol_et(kurum_id=kurum_id)

    durum = st.session_state.get("_uzak_surum_durumu") or {}
    if not durum.get("guncelleme_var"):
        return

    yeni_s = durum.get("uzak_surum", "")
    baslik = durum.get("baslik", "")
    notlar = durum.get("notlar", "")
    zorunlu = bool(durum.get("zorunlu", False))

    sol, sag = st.columns([4.6, 1.4])
    with sol:
        etiket = "\U0001f6a8 ZORUNLU G\u00dcNCELLEME" if zorunlu else "\U0001f680 YEN\u0130 S\u00dcR\u00dcM MEVCUT"
        st.info(f"**{etiket} (v{yeni_s} \u2014 {baslik})**: {notlar or 'Performans ve g\u00fcvenlik iyile\u015ftirmeleri haz\u0131r.'}")
    with sag:
        st.markdown("<div style='margin-top:6px;'></div>", unsafe_allow_html=True)
        if st.button("\u2b07\ufe0f \u015eimdi G\u00fcncelle", key="musteri_tek_tik_guncelle_btn", type="primary", use_container_width=True):
            with st.spinner("Otomatik yedek al\u0131n\u0131yor ve yeni s\u00fcr\u00fcm y\u00fckleniyor..."):
                ok, msg = korumali_guncelleme_uygula(
                    indirme_url=durum.get("indirme_url", VARSAYILAN_ZIP_URL),
                    yeni_surum_veri=durum,
                )
            if ok:
                st.session_state.pop("_uzak_surum_durumu", None)
                st.success(f"\u2705 {msg} De\u011fi\u015fikliklerin ge\u00e7erli olmas\u0131 i\u00e7in sayfay\u0131 yenileyin (F5).")
            else:
                st.error(msg)


def saas_surum_yonetimi_sekmesi_goster(st: Any, kurumlar: List[Dict[str, Any]]) -> None:
    st.subheader("\U0001f680 Uzaktan S\u00fcr\u00fcm & G\u00fcncelleme Y\u00f6netimi")
    mevcut = yerel_surum_bilgisi_oku()
    st.caption(
        f"Aktif Merkez S\u00fcr\u00fcm\u00fc: **v{mevcut.get('surum', VARSAYILAN_SURUM)}** \u00b7 "
        "Yay\u0131nlanan g\u00fcncellemeler m\u00fc\u015fteri bilgisayarlar\u0131n\u0131n veritaban\u0131 (`data/`) ve lisans dosyalar\u0131na dokunmadan yaln\u0131zca uygulama kodlar\u0131n\u0131 yeniler."
    )

    c1, c2 = st.columns(2)
    with c1:
        yeni_s = st.text_input("Yeni S\u00fcr\u00fcm Numaras\u0131 *", value="2.2.0", key="saas_yeni_surum_inp")
        baslik = st.text_input("S\u00fcr\u00fcm Ba\u015fl\u0131\u011f\u0131 *", value="Performans ve Raporlama G\u00fcncellemesi", key="saas_surum_baslik_inp")
    with c2:
        indirme_url = st.text_input("G\u00fcncelleme Paketi URL (GitHub ZIP)", value=VARSAYILAN_ZIP_URL, key="saas_surum_url_inp")
        zorunlu = st.checkbox("Zorunlu G\u00fcncelleme (M\u00fc\u015fteri a\u00e7\u0131l\u0131\u015f\u0131nda otomatik uygulans\u0131n)", value=False, key="saas_surum_zorunlu_chk")
    paket_sha256 = st.text_input(
        "Yay\u0131nlanan ZIP SHA-256 \u00f6zeti *",
        key="saas_surum_sha256_inp",
        help="PowerShell: Get-FileHash .\\guncelleme.zip -Algorithm SHA256",
    )

    kurum_secenekleri = [
        str(k.get("kurum_id") or "").strip().lower()
        for k in kurumlar
        if isinstance(k, dict) and str(k.get("kurum_id") or "").strip() not in ("", "aziziye-asevi")
    ]
    hedef_kurumlar = st.multiselect(
        "Hedef M\u00fc\u015fteri Kurumlar (Bo\u015f b\u0131rak\u0131l\u0131rsa t\u00fcm lisansl\u0131 m\u00fc\u015fterilere yay\u0131nlan\u0131r)",
        options=kurum_secenekleri,
        key="saas_surum_hedef_kurumlar",
    )
    notlar = st.text_area(
        "S\u00fcr\u00fcm De\u011fi\u015fiklik Notlar\u0131",
        value="\u2022 Hata d\u00fczeltmeleri ve h\u0131z iyile\u015ftirmeleri\n\u2022 Yeni raporlama ve bildirim geli\u015ftirmeleri",
        height=90,
        key="saas_surum_notlar_inp",
    )

    if st.button("\U0001f4e2 G\u00fcncellemeyi Yay\u0131nla", type="primary", use_container_width=True, key="saas_surum_yayinla_btn"):
        ok, msg = surum_yayinla(
            yeni_surum=yeni_s,
            baslik=baslik,
            notlar=notlar,
            zorunlu=zorunlu,
            hedef_kurumlar=hedef_kurumlar,
            indirme_url=indirme_url,
            paket_sha256=paket_sha256,
        )
        if ok:
            st.success(f"\u2705 {msg}")
        else:
            st.error(msg)


def kaynak_kodlari_pyc_koru(kok_dizin: Optional[str] = None) -> int:
    """src/ klasorundeki acik .py dosyalarini .pyc ikili dosyalarina derler ve .py kaynaklarini siler."""
    import py_compile
    kok = _proje_koku_bul(kok_dizin)
    src_dizin = os.path.join(kok, "src")
    if not os.path.isdir(src_dizin):
        return 0
    derlenen = 0
    for kok_yol, _, dosyalar in os.walk(src_dizin):
        for d in dosyalar:
            if d.endswith(".py") and d != "__init__.py":
                py_yol = os.path.join(kok_yol, d)
                pyc_yol = py_yol + "c"
                try:
                    py_compile.compile(py_yol, cfile=pyc_yol, doraise=True)
                    os.remove(py_yol)
                    derlenen += 1
                except Exception:
                    pass
    return derlenen


def _kurum_anahtari_uret(kurum_id: str, master_key: str = "") -> bytes:
    import hashlib
    temiz_k = str(kurum_id or "").strip().lower()
    m_key = str(master_key or "").strip()
    parola = f"sefaasevi-koruma-2026::{temiz_k}::{m_key}".encode("utf-8")
    tuz = f"sefaasevi-salt::{temiz_k}".encode("utf-8")
    return hashlib.pbkdf2_hmac("sha256", parola, tuz, 100_000, dklen=32)


def _bayt_sifrele_xor(veri: bytes, anahtar: bytes) -> bytes:
    import hashlib
    uzunluk = len(veri)
    akis = bytearray()
    sayac = 0
    while len(akis) < uzunluk:
        akis.extend(hashlib.sha256(anahtar + sayac.to_bytes(4, "big")).digest())
        sayac += 1
    return bytes(a ^ b for a, b in zip(veri, akis[:uzunluk]))


_PAKET_AEAD_BASLIK = b"SFAG1\x00"


def _bayt_sifrele_aead(veri: bytes, anahtar: bytes) -> bytes:
    import os as _os
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    nonce = _os.urandom(12)
    return _PAKET_AEAD_BASLIK + nonce + AESGCM(anahtar).encrypt(nonce, veri, _PAKET_AEAD_BASLIK)


def src_sifreli_pakete_donustur(src_dizin: str, kurum_id: str, master_key: str = "") -> None:
    """src/ icindeki tum .py dosyalarini siler, yerine kurum_id ve anahtara kilitli AES-256-GCM sifreli cekirdek_paket.bin koyar."""
    import json
    import zlib

    moduller = {}
    for kok, _, dosyalar in os.walk(src_dizin):
        for d in dosyalar:
            if d.endswith(".py") and d != "__init__.py":
                tam_yol = os.path.join(kok, d)
                bagil = os.path.relpath(tam_yol, src_dizin).replace("\\", "/")
                modul_adi = "src." + bagil[:-3].replace("/", ".")
                with open(tam_yol, "r", encoding="utf-8") as f:
                    moduller[modul_adi] = f.read()
                os.remove(tam_yol)

    if not moduller:
        return

    ham_json = json.dumps(moduller, ensure_ascii=False).encode("utf-8")
    sikisik = zlib.compress(ham_json, level=9)
    sifreli = _bayt_sifrele_aead(sikisik, _kurum_anahtari_uret(kurum_id, master_key=master_key))

    with open(os.path.join(src_dizin, "cekirdek_paket.bin"), "wb") as f:
        f.write(sifreli)

    yukleyici_init = '''import hashlib
import importlib.abc
import importlib.util
import json
import os
import sys
import tomllib
import zlib

_PAKET_DIZIN = os.path.dirname(os.path.abspath(__file__))
_BIN_YOL = os.path.join(_PAKET_DIZIN, "cekirdek_paket.bin")
_PAKET_AEAD_BASLIK = b"SFAG1\\x00"
_MODUL_ONBELLEK = None


def _aktif_kurum_ve_master_bul() -> tuple[str, str]:
    for aday in (
        os.path.join(os.getcwd(), ".streamlit", "secrets.toml"),
        os.path.abspath(os.path.join(_PAKET_DIZIN, "..", ".streamlit", "secrets.toml")),
    ):
        if os.path.isfile(aday):
            try:
                with open(aday, "rb") as f:
                    v = tomllib.load(f)
                kurum = ""
                master = str(v.get("PAKET_SIFRE_ANAHTARI") or v.get("MASTER_KEY") or "").strip()
                for k, val in v.items():
                    if str(k).lower() in ("kurum_id", "kurum_kodu") and isinstance(val, str) and val.strip():
                        kurum = val.strip().lower()
                for val in v.values():
                    if isinstance(val, dict):
                        if not master and (val.get("PAKET_SIFRE_ANAHTARI") or val.get("MASTER_KEY")):
                            master = str(val.get("PAKET_SIFRE_ANAHTARI") or val.get("MASTER_KEY")).strip()
                        for k2, val2 in val.items():
                            if not kurum and str(k2).lower() in ("kurum_id", "kurum_kodu") and isinstance(val2, str) and val2.strip():
                                kurum = val2.strip().lower()
                if kurum:
                    return kurum, master
            except Exception:
                pass
    return "", ""


def _modulleri_coz():
    global _MODUL_ONBELLEK
    if _MODUL_ONBELLEK is not None:
        return _MODUL_ONBELLEK
    if not os.path.isfile(_BIN_YOL):
        _MODUL_ONBELLEK = {}
        return _MODUL_ONBELLEK
    kurum, master = _aktif_kurum_ve_master_bul()
    parola = f"sefaasevi-koruma-2026::{kurum}::{master}".encode("utf-8")
    tuz = f"sefaasevi-salt::{kurum}".encode("utf-8")
    anahtar = hashlib.pbkdf2_hmac("sha256", parola, tuz, 100_000, dklen=32)
    with open(_BIN_YOL, "rb") as f:
        sifreli = f.read()
    if sifreli.startswith(_PAKET_AEAD_BASLIK):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        baslik_uz = len(_PAKET_AEAD_BASLIK)
        nonce = sifreli[baslik_uz:baslik_uz + 12]
        govde = sifreli[baslik_uz + 12:]
        cozulmus = AESGCM(anahtar).decrypt(nonce, govde, _PAKET_AEAD_BASLIK)
    else:
        akis = bytearray()
        sayac = 0
        while len(akis) < len(sifreli):
            akis.extend(hashlib.sha256(anahtar + sayac.to_bytes(4, "big")).digest())
            sayac += 1
        cozulmus = bytes(a ^ b for a, b in zip(sifreli, akis[:len(sifreli)]))
    _MODUL_ONBELLEK = json.loads(zlib.decompress(cozulmus).decode("utf-8"))
    return _MODUL_ONBELLEK


class _SefaAseviYukleyici(importlib.abc.MetaPathFinder, importlib.abc.InspectLoader):
    def find_spec(self, fullname, path, target=None):
        if fullname == "src" or not fullname.startswith("src."):
            return None
        if fullname in _modulleri_coz():
            parcalar = fullname.split(".")[1:]
            modul_dizini = os.path.join(_PAKET_DIZIN, *parcalar[:-1])
            modul_adi = parcalar[-1]
            if os.path.isdir(modul_dizini) and any(
                dosya.startswith(modul_adi + ".") and dosya.endswith(".pyd")
                for dosya in os.listdir(modul_dizini)
            ):
                return None
            spec = importlib.util.spec_from_loader(fullname, self, origin=_BIN_YOL)
            spec.has_location = True
            return spec
        return None

    def is_package(self, fullname):
        return fullname == "src"

    def get_source(self, fullname):
        return _modulleri_coz().get(fullname)

    def get_code(self, fullname):
        kaynak = self.get_source(fullname)
        if kaynak is None:
            return None
        return compile(kaynak, f"<sefaasevi:{fullname}>", "exec")

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        kod = self.get_code(module.__name__)
        if kod is not None:
            module.__file__ = _BIN_YOL
            exec(kod, module.__dict__)




if not any(isinstance(x, _SefaAseviYukleyici) for x in sys.meta_path):
    sys.meta_path.insert(0, _SefaAseviYukleyici())
'''
    with open(os.path.join(src_dizin, "__init__.py"), "w", encoding="utf-8") as f:
        f.write(yukleyici_init)
