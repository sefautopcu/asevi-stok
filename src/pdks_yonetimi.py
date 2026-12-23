from __future__ import annotations

import datetime
import hashlib
import hmac
import io
import json
import math
import os
import secrets
import socket
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

try:
    import qrcode
except ImportError:
    qrcode = None  # type: ignore

try:
    from supabase import create_client
except ImportError:
    create_client = None  # type: ignore


PDKS_MODLARI: Dict[str, str] = {
    "online_gps": "1. Bulut / Online (GPS Konum Doğrulamalı)",
    "yerel_wifi": "2. Yerel Sunucu + Kurum Wi-Fi Ağı (Otomatik Yerel IP)",
    "kapali_devre": "3. Tam Kapalı Devre / İnternetsiz (Yerel Ağ IP Doğrulamalı)",
}

VARSAYILAN_AYARLAR: Dict[str, Any] = {
    "calisma_modu": "online_gps",
    "merkez_enlem": 0.0,
    "merkez_boylam": 0.0,
    "izinli_yaricap_metre": 150,
    "yerel_ag_oneki": "192.168.",
    "qr_yenileme_saniye": 10,
    "okutma_noktalari": ["Ana Giriş", "Mutfak Kapısı", "Depo Girişi"],
}


def _istanbul_simdi() -> datetime.datetime:
    """Her ortamda sabit Europe/Istanbul (UTC+03:00) yerel saatini döner."""
    try:
        from zoneinfo import ZoneInfo

        return datetime.datetime.now(ZoneInfo("Europe/Istanbul")).replace(tzinfo=None)
    except Exception:
        utc_simdi = datetime.datetime.now(datetime.timezone.utc)
        return (utc_simdi + datetime.timedelta(hours=3)).replace(tzinfo=None)

def _yerel_db_yolu() -> Path:
    veri_klasoru = Path("data")
    veri_klasoru.mkdir(parents=True, exist_ok=True)
    return veri_klasoru / "pdks_yerel.db"


def _sqlite_baglanti() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_yerel_db_yolu()), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pdks_ayarlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kurum_kodu TEXT UNIQUE NOT NULL DEFAULT 'default',
            calisma_modu TEXT NOT NULL DEFAULT 'online_gps',
            merkez_enlem REAL DEFAULT 0.0,
            merkez_boylam REAL DEFAULT 0.0,
            izinli_yaricap_metre INTEGER NOT NULL DEFAULT 150,
            yerel_ag_oneki TEXT DEFAULT '192.168.',
            qr_yenileme_saniye INTEGER NOT NULL DEFAULT 10,
            okutma_noktalari TEXT DEFAULT '["Ana Giriş", "Mutfak Kapısı", "Depo Girişi"]',
            guncelleme_zamani TEXT NOT NULL
        )
        """
    )
    # Mevcut veritabanlarında eksikse okutma_noktalari sütununu güvenle ekle
    mevcut_sutunlar = [
        row["name"] for row in conn.execute("PRAGMA table_info(pdks_ayarlar)").fetchall()
    ]
    if "okutma_noktalari" not in mevcut_sutunlar:
        conn.execute(
            """
            ALTER TABLE pdks_ayarlar
            ADD COLUMN okutma_noktalari TEXT DEFAULT '["Ana Giriş", "Mutfak Kapısı", "Depo Girişi"]'
            """
        )
    conn.execute(        
        """
        CREATE TABLE IF NOT EXISTS pdks_hareketleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kurum_kodu TEXT NOT NULL DEFAULT 'default',
            personel_id TEXT NOT NULL,
            personel_adi TEXT NOT NULL,
            tarih TEXT NOT NULL,
            giris_saati TEXT,
            cikis_saati TEXT,
            toplam_dakika INTEGER DEFAULT 0,
            calisma_modu TEXT NOT NULL,
            dogrulama_tipi TEXT NOT NULL,
            konum_bilgisi TEXT,
            okutma_noktasi TEXT DEFAULT 'Ana Giriş',
            cihaz_imzasi TEXT,
            olusturma_zamani TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _supabase_istemcisi():
    """Supabase yapılandırılmışsa istemci döner; yerel kurulumlarda None döner."""
    if create_client is None:
        st.session_state["pdks_sb_hata"] = "supabase paketi yüklü değil"
        return None
    try:
        sb_bolum = st.secrets.get("supabase") if hasattr(st.secrets, "get") else None
        sb_dict = dict(sb_bolum) if isinstance(sb_bolum, dict) else {}

        url = (
            st.secrets.get("SUPABASE_URL")
            or sb_dict.get("SUPABASE_URL")
            or sb_dict.get("url")
            or os.getenv("SUPABASE_URL")
        )
        key = (
            st.secrets.get("SUPABASE_SERVICE_KEY")
            or st.secrets.get("SUPABASE_SERVICE_ROLE_KEY")
            or st.secrets.get("SUPABASE_KEY")
            or st.secrets.get("SUPABASE_ANON_KEY")
            or sb_dict.get("SUPABASE_SERVICE_KEY")
            or sb_dict.get("SUPABASE_SERVICE_ROLE_KEY")
            or sb_dict.get("SUPABASE_KEY")
            or sb_dict.get("SUPABASE_ANON_KEY")
            or sb_dict.get("key")
            or os.getenv("SUPABASE_SERVICE_KEY")
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            or os.getenv("SUPABASE_KEY")
            or os.getenv("SUPABASE_ANON_KEY")
        )

        if not url or not key or "your-project" in str(url):
            st.session_state["pdks_sb_hata"] = "SUPABASE_URL veya KEY bulunamadı"
            return None

        istemci = create_client(str(url).strip(), str(key).strip())
        st.session_state.pop("pdks_sb_hata", None)
        return istemci
    except Exception as exc:
        st.session_state["pdks_sb_hata"] = str(exc)
        return None


def _pdks_gizli_anahtar(kurum_kodu: str) -> bytes:
    try:
        ham = (
            st.secrets.get("PDKS_SECRET_KEY")
            or st.secrets.get("LISANS_IMZA_ANAHTARI")
            or "aziziye-pdks-varsayilan-anahtar-2026"
        )
    except Exception:
        ham = "aziziye-pdks-varsayilan-anahtar-2026"
    return f"{ham}:{kurum_kodu}".encode("utf-8")


def yerel_ip_bul() -> str:
    """Yerel sunucu modunda bilgisayarın ağ IP adresini (örn. 192.168.1.45) bulur."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"
    finally:
        s.close()
    return ip

def temel_url_getir(calisma_modu: str, port: int = 8501) -> str:
    """Uygulamanın o an açıldığı adresi veya seçili moda göre yerel ağ IP'sini otomatik algılar."""
    if calisma_modu in ("yerel_wifi", "kapali_devre"):
        try:
            ozel_yerel = st.secrets.get("PDKS_YEREL_URL", "")
        except Exception:
            ozel_yerel = ""
        if isinstance(ozel_yerel, str) and ozel_yerel.strip():
            return ozel_yerel.strip().rstrip("/")
        return f"http://{yerel_ip_bul()}:{port}"

    try:
        ham_host = st.context.headers.get("Host", "")
        if isinstance(ham_host, str) and ham_host.strip():
            host = ham_host.strip()
            if host.startswith("localhost") or host.startswith("127.0.0.1"):
                aktif_port = host.split(":")[1] if ":" in host else str(port)
                return f"http://{yerel_ip_bul()}:{aktif_port}"
            protokol = "http" if host.startswith(("192.168.", "10.", "172.")) else "https"
            return f"{protokol}://{host}".rstrip("/")
    except Exception:
        pass

    try:
        bulut_url = st.secrets.get("PDKS_BASE_URL") or st.secrets.get("APP_URL") or ""
    except Exception:
        bulut_url = ""
    if isinstance(bulut_url, str) and bulut_url.strip() and "share.streamlit.io" not in bulut_url:
        return bulut_url.strip().rstrip("/")
    return f"http://{yerel_ip_bul()}:{port}"


def qr_token_uret(
    kurum_kodu: str,
    nokta: str = "Ana Giriş",
    yenileme_saniye: int = 10,
    zaman_damgasi: Optional[float] = None,
) -> str:
    """Belirtilen saniye penceresi için HMAC-SHA256 imzalı tek kullanımlık QR jetonu üretir."""
    simdi = time.time() if zaman_damgasi is None else zaman_damgasi
    adim = max(5, min(30, int(yenileme_saniye)))
    pencere = int(simdi // adim)
    mesaj = f"{kurum_kodu}|{pencere}|{nokta}".encode("utf-8")
    imza = hmac.new(_pdks_gizli_anahtar(kurum_kodu), mesaj, hashlib.sha256).hexdigest()[:20]
    return f"{pencere}.{adim}.{imza}"


def qr_token_dogrula(
    token: str,
    kurum_kodu: str,
    nokta: str = "Ana Giriş",
    zaman_damgasi: Optional[float] = None,
) -> Tuple[bool, str]:
    """Gelen QR jetonunu aktif pencere ve 1 önceki pencere (kamera gecikme toleransı) ile doğrular."""
    if not token or "." not in token:
        return False, "Geçersiz QR kodu formatı."
    parcalar = token.strip().split(".")
    if len(parcalar) != 3:
        return False, "Eksik veya bozuk QR verisi."
    try:
        token_pencere = int(parcalar[0])
        adim = int(parcalar[1])
        gelen_imza = parcalar[2]
    except ValueError:
        return False, "QR zaman bilgisi çözümlenemedi."

    simdi = time.time() if zaman_damgasi is None else zaman_damgasi
    aktif_pencere = int(simdi // max(5, adim))

    if token_pencere not in (aktif_pencere, aktif_pencere - 1):
        return False, "QR kodunun süresi dolmuş. Lütfen ekrandaki yeni kodu okutun."

    mesaj = f"{kurum_kodu}|{token_pencere}|{nokta}".encode("utf-8")
    beklenen_imza = hmac.new(_pdks_gizli_anahtar(kurum_kodu), mesaj, hashlib.sha256).hexdigest()[:20]
    if not hmac.compare_digest(gelen_imza, beklenen_imza):
        return False, "QR güvenlik imzası doğrulanamadı."

    return True, "QR doğrulandı."


def qr_gorsel_bytes_uret(icerik_url: str) -> Optional[bytes]:
    """Verilen URL için PNG formatında QR kod görseli döndürür."""
    if qrcode is None:
        return None
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(icerik_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    tampon = io.BytesIO()
    img.save(tampon, format="PNG")
    return tampon.getvalue()


def haversine_mesafe_metre(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """İki GPS koordinatı arasındaki kuş uçuşu mesafeyi metre cinsinden hesaplar."""
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


@st.cache_data(ttl=60, show_spinner=False)
def _pdks_ayarlarini_getir_onbellekli(kurum_kodu: str) -> Dict[str, Any]:
    """Kurumun PDKS ayarlarını 60 saniye önbellekli olarak okur."""
    return _pdks_ayarlarini_getir_ham(kurum_kodu)


def pdks_ayarlarini_getir(kurum_kodu: str = "default") -> Dict[str, Any]:
    """Kurumun PDKS ayarlarını önce Supabase'den, yoksa yerel SQLite'tan okur."""
    return dict(_pdks_ayarlarini_getir_onbellekli(kurum_kodu))


def _pdks_ayarlarini_getir_ham(kurum_kodu: str = "default") -> Dict[str, Any]:
    sb = _supabase_istemcisi()  
    if sb is not None:
        try:
            res = (
                sb.table("pdks_ayarlar")
                .select("*")
                .eq("kurum_kodu", kurum_kodu)
                .limit(1)
                .execute()
            )
            if res.data:
                veri = dict(VARSAYILAN_AYARLAR)
                veri.update(res.data[0])
                return veri
        except Exception:
            pass

    conn = _sqlite_baglanti()
    try:
        satir = conn.execute(
            "SELECT * FROM pdks_ayarlar WHERE kurum_kodu = ?", (kurum_kodu,)
        ).fetchone()
        if satir:
            veri = dict(VARSAYILAN_AYARLAR)
            satir_dict = dict(satir)
            ham_nokta = satir_dict.get("okutma_noktalari")
            if isinstance(ham_nokta, str):
                try:
                    satir_dict["okutma_noktalari"] = json.loads(ham_nokta)
                except Exception:
                    satir_dict["okutma_noktalari"] = list(VARSAYILAN_AYARLAR["okutma_noktalari"])
            veri.update(satir_dict)
            return veri        
    finally:
        conn.close()

    return dict(VARSAYILAN_AYARLAR)


def _nokta_listesi_normalize(ham_noktalar: Any) -> List[str]:
    liste: List[str] = []
    if isinstance(ham_noktalar, list):
        for oge in ham_noktalar:
            ad = str(oge or "").strip()
            if ad and ad not in liste:
                liste.append(ad)
    if not liste:
        liste = ["Ana Giriş"]
    return liste


def pdks_ayarlarini_kaydet(kurum_kodu: str, ayarlar: Dict[str, Any]) -> Tuple[bool, str]:
    """Kurumun PDKS çalışma modunu ve konum/ağ parametrelerini kaydeder."""
    mevcut = pdks_ayarlarini_getir(kurum_kodu)
    noktalar = _nokta_listesi_normalize(
        ayarlar.get("okutma_noktalari")
        if "okutma_noktalari" in ayarlar
        else mevcut.get("okutma_noktalari")
    )
    simdi_iso = _istanbul_simdi().isoformat()
    kayit = {
        "kurum_kodu": kurum_kodu,
        "calisma_modu": str(ayarlar.get("calisma_modu", "online_gps")),
        "merkez_enlem": float(ayarlar.get("merkez_enlem", 0.0)),
        "merkez_boylam": float(ayarlar.get("merkez_boylam", 0.0)),
        "izinli_yaricap_metre": int(ayarlar.get("izinli_yaricap_metre", 150)),
        "yerel_ag_oneki": str(ayarlar.get("yerel_ag_oneki", "192.168.")).strip(),
        "qr_yenileme_saniye": max(5, min(30, int(ayarlar.get("qr_yenileme_saniye", 10)))),
        "okutma_noktalari": noktalar,
        "guncelleme_zamani": simdi_iso,
    }

    sb_uyari = ""
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sb.table("pdks_ayarlar").upsert(kayit, on_conflict="kurum_kodu").execute()
        except Exception as exc:
            sb_uyari = f" (Supabase uyarısı: {exc})"

    conn = _sqlite_baglanti()
    try:
        conn.execute(
            """
            INSERT INTO pdks_ayarlar (
                kurum_kodu, calisma_modu, merkez_enlem, merkez_boylam,
                izinli_yaricap_metre, yerel_ag_oneki, qr_yenileme_saniye,
                okutma_noktalari, guncelleme_zamani
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(kurum_kodu) DO UPDATE SET
                calisma_modu = excluded.calisma_modu,
                merkez_enlem = excluded.merkez_enlem,
                merkez_boylam = excluded.merkez_boylam,
                izinli_yaricap_metre = excluded.izinli_yaricap_metre,
                yerel_ag_oneki = excluded.yerel_ag_oneki,
                qr_yenileme_saniye = excluded.qr_yenileme_saniye,
                okutma_noktalari = excluded.okutma_noktalari,
                guncelleme_zamani = excluded.guncelleme_zamani
            """,
            (
                kayit["kurum_kodu"],
                kayit["calisma_modu"],
                kayit["merkez_enlem"],
                kayit["merkez_boylam"],
                kayit["izinli_yaricap_metre"],
                kayit["yerel_ag_oneki"],
                kayit["qr_yenileme_saniye"],
                json.dumps(kayit["okutma_noktalari"], ensure_ascii=False),
                kayit["guncelleme_zamani"],
            ),
        )            
        conn.commit()
    finally:
        conn.close()

    try:
        _pdks_ayarlarini_getir_onbellekli.clear()
    except Exception:
        pass

    if sb_uyari:
        return True, f"PDKS ayarları yerele kaydedildi{sb_uyari}"
    return True, "PDKS ayarları başarıyla kaydedildi."

def lokasyon_dogrula(
    ayarlar: Dict[str, Any],
    enlem: Optional[float] = None,
    boylam: Optional[float] = None,
    istemci_ip: str = "",
) -> Tuple[bool, str, str]:
    """Seçilen 3 çalışma modundan birine göre lokasyon/ağ doğrulaması yapar."""
    mod = ayarlar.get("calisma_modu", "online_gps")

    if mod == "online_gps":
        merkez_lat = float(ayarlar.get("merkez_enlem", 0.0))
        merkez_lon = float(ayarlar.get("merkez_boylam", 0.0))
        yaricap = int(ayarlar.get("izinli_yaricap_metre", 150))
        if merkez_lat == 0.0 and merkez_lon == 0.0:
            return True, "GPS", "Konum sınırı tanımlanmamış (Serbest)"
        if enlem is None or boylam is None:
            return False, "GPS", "Cihazdan GPS konum izni alınamadı. Lütfen konum izni verin."
        mesafe = haversine_mesafe_metre(merkez_lat, merkez_lon, float(enlem), float(boylam))
        konum_metni = f"{float(enlem):.5f}, {float(boylam):.5f} ({int(round(mesafe))}m)"
        if mesafe > yaricap:
            return False, "GPS", f"Kurum alanı dışındasınız: {konum_metni} (Sınır: {yaricap}m)"
        return True, "GPS", konum_metni

    if mod in ("yerel_wifi", "kapali_devre"):
        onek = str(ayarlar.get("yerel_ag_oneki", "192.168.")).strip()
        ip_bilgisi = istemci_ip.strip() or yerel_ip_bul()
        etiket = "Yerel Wi-Fi" if mod == "yerel_wifi" else "Kapalı Devre LAN"
        if onek and not (ip_bilgisi.startswith(onek) or ip_bilgisi == "127.0.0.1"):
            return False, etiket, f"Yetkisiz ağ bağlantısı ({ip_bilgisi})"
        return True, etiket, f"LAN: {ip_bilgisi}"

    return True, "Standart", "Doğrulandı"


def _dakika_farki(
    giris_saati: str,
    cikis_saati: str,
    giris_tarihi: Optional[str] = None,
    cikis_tarihi: Optional[str] = None,
) -> int:
    try:
        t1_saat = datetime.datetime.strptime(giris_saati[:5], "%H:%M")
        t2_saat = datetime.datetime.strptime(cikis_saati[:5], "%H:%M")
        if giris_tarihi and cikis_tarihi:
            dt1 = datetime.datetime.strptime(f"{giris_tarihi[:10]} {giris_saati[:5]}", "%Y-%m-%d %H:%M")
            dt2 = datetime.datetime.strptime(f"{cikis_tarihi[:10]} {cikis_saati[:5]}", "%Y-%m-%d %H:%M")
            return max(0, int((dt2 - dt1).total_seconds() // 60))
        fark = int((t2_saat - t1_saat).total_seconds() // 60)
        if fark < 0:
            # Gece vardiyası: çıkış ertesi güne sarkmışsa 24 saat (1440 dk) ekle
            fark += 1440
        return max(0, fark)
    except Exception:
        return 0

def pdks_okutma_isle(
    kurum_kodu: str,
    personel_id: str,
    personel_adi: str,
    token: str,
    nokta: str = "Ana Giriş",
    enlem: Optional[float] = None,
    boylam: Optional[float] = None,
    istemci_ip: str = "",
    cihaz_imzasi: str = "",
) -> Tuple[bool, str]:
    """QR token + konum/ağ doğrulaması sonrası otomatik Giriş veya Çıkış kaydı işler."""
    gecerli, mesaj = qr_token_dogrula(token=token, kurum_kodu=kurum_kodu, nokta=nokta)
    if not gecerli:
        return False, mesaj

    ayarlar = pdks_ayarlarini_getir(kurum_kodu)
    konum_ok, dogrulama_tipi, konum_bilgisi = lokasyon_dogrula(
        ayarlar=ayarlar,
        enlem=enlem,
        boylam=boylam,
        istemci_ip=istemci_ip,
    )
    if not konum_ok:
        return False, konum_bilgisi

    simdi = _istanbul_simdi()
    bugun_str = simdi.strftime("%Y-%m-%d")
    saat_str = simdi.strftime("%H:%M:%S")
    mod = ayarlar.get("calisma_modu", "online_gps")

    mevcut_kayitlar = pdks_gunluk_kayitlari_getir(kurum_kodu=kurum_kodu, tarih=bugun_str)

    # Başkasının yerine okutma koruması (aynı cihazdan 3 dk içinde farklı personel kontrolü)
    if cihaz_imzasi:
        for k in mevcut_kayitlar:
            if (
                k.get("cihaz_imzasi") == cihaz_imzasi
                and str(k.get("personel_id")) != str(personel_id)
            ):
                son_saat = k.get("cikis_saati") or k.get("giris_saati") or ""
                if son_saat and _dakika_farki(son_saat, saat_str) < 3:
                    return False, "Aynı cihazdan 3 dakika içinde farklı personel adına okutma yapılamaz."

    acik_kayit = next(
        (
            k
            for k in mevcut_kayitlar
            if str(k.get("personel_id")) == str(personel_id) and not k.get("cikis_saati")
        ),
        None,
    )
    if acik_kayit is None:
        dun_str = (simdi - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        dunku_kayitlar = pdks_gunluk_kayitlari_getir(kurum_kodu=kurum_kodu, tarih=dun_str)

        acik_kayit = next(
            (
                k
                for k in dunku_kayitlar
                if str(k.get("personel_id")) == str(personel_id) and not k.get("cikis_saati")
            ),
            None,
        )

    sb = _supabase_istemcisi()
    sb_uyari = ""

    if acik_kayit:
        acik_tarih = str(acik_kayit.get("tarih") or bugun_str)
        toplam_dk = _dakika_farki(
            str(acik_kayit.get("giris_saati", saat_str)),
            saat_str,
            giris_tarihi=acik_tarih,
            cikis_tarihi=bugun_str,
        )
        yeni_konum = f"{acik_kayit.get('konum_bilgisi', '')} -> Çıkış: {konum_bilgisi}"
        if sb is not None:
            try:
                guncelle_veri = {
                    "cikis_saati": saat_str,
                    "toplam_dakika": toplam_dk,
                    "konum_bilgisi": yeni_konum,
                }
                if acik_kayit.get("id"):
                    sb.table("pdks_hareketleri").update(guncelle_veri).eq("id", acik_kayit["id"]).execute()
                else:
                    (
                        sb.table("pdks_hareketleri")
                        .update(guncelle_veri)
                        .eq("kurum_kodu", kurum_kodu)
                        .eq("personel_id", str(personel_id))
                        .eq("tarih", acik_tarih)
                        .is_("cikis_saati", "null")
                        .execute()
                    )
            except Exception as exc:
                sb_uyari = f" (Supabase uyarısı: {exc})"

        conn = _sqlite_baglanti()
        try:
            conn.execute(
                """
                UPDATE pdks_hareketleri
                SET cikis_saati = ?, toplam_dakika = ?, konum_bilgisi = ?
                WHERE kurum_kodu = ? AND personel_id = ? AND tarih = ? AND cikis_saati IS NULL
                """,
                (
                    saat_str,
                    toplam_dk,
                    yeni_konum,
                    kurum_kodu,
                    str(personel_id),
                    acik_tarih,
                ),
            )
            conn.commit()
        finally:
            conn.close()
            
        return True, f"✅ ÇIKIŞ kaydedildi ({saat_str}) • Süre: {toplam_dk} dk • {konum_bilgisi}{sb_uyari}"

    yeni_kayit = {
        "kurum_kodu": kurum_kodu,
        "personel_id": str(personel_id),
        "personel_adi": str(personel_adi),
        "tarih": bugun_str,
        "giris_saati": saat_str,
        "cikis_saati": None,
        "toplam_dakika": 0,
        "calisma_modu": mod,
        "dogrulama_tipi": dogrulama_tipi,
        "konum_bilgisi": konum_bilgisi,
        "okutma_noktasi": nokta,
        "cihaz_imzasi": cihaz_imzasi,
        "olusturma_zamani": simdi.isoformat(),
    }

    if sb is not None:
        try:
            sb.table("pdks_hareketleri").insert(yeni_kayit).execute()
        except Exception as exc:
            sb_uyari = f" (Supabase uyarısı: {exc})"

    conn = _sqlite_baglanti()
    try:
        conn.execute(
            """
            INSERT INTO pdks_hareketleri (
                kurum_kodu, personel_id, personel_adi, tarih, giris_saati,
                cikis_saati, toplam_dakika, calisma_modu, dogrulama_tipi,
                konum_bilgisi, okutma_noktasi, cihaz_imzasi, olusturma_zamani
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                yeni_kayit["kurum_kodu"],
                yeni_kayit["personel_id"],
                yeni_kayit["personel_adi"],
                yeni_kayit["tarih"],
                yeni_kayit["giris_saati"],
                yeni_kayit["cikis_saati"],
                yeni_kayit["toplam_dakika"],
                yeni_kayit["calisma_modu"],
                yeni_kayit["dogrulama_tipi"],
                yeni_kayit["konum_bilgisi"],
                yeni_kayit["okutma_noktasi"],
                yeni_kayit["cihaz_imzasi"],
                yeni_kayit["olusturma_zamani"],
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return True, f"✅ GİRİŞ kaydedildi ({saat_str}) • {konum_bilgisi}{sb_uyari}"

def pdks_gunluk_kayitlari_getir(
    kurum_kodu: str = "default",
    tarih: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Belirli tarihe ait PDKS hareketlerini getirir."""
    hedef_tarih = tarih or _istanbul_simdi().strftime("%Y-%m-%d")
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            res = (
                sb.table("pdks_hareketleri")
                .select("*")
                .eq("kurum_kodu", kurum_kodu)
                .eq("tarih", hedef_tarih)
                .order("id", desc=True)
                .execute()
            )
            if res.data is not None:
                return list(res.data)
        except Exception:
            pass

    conn = _sqlite_baglanti()
    try:
        satirlar = conn.execute(
            """
            SELECT * FROM pdks_hareketleri
            WHERE kurum_kodu = ? AND tarih = ?
            ORDER BY id DESC
            """,
            (kurum_kodu, hedef_tarih),
        ).fetchall()
        return [dict(s) for s in satirlar]
    finally:
        conn.close()

def _izole_kv_anahtari(kurum_kodu: str, temel_ad: str) -> str:
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    return temel_ad if kid == "aziziye-asevi" else f"{kid}__{temel_ad}"


def pdks_aktif_personelleri_getir(
    kurum_kodu: str = "aziziye-asevi",
    session_personeller: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, str]]:
    """QR ekranı için sadece güvenli personel kimlik bilgilerini (id, ad_soyad, gorev) döner."""
    ham_liste: List[Dict[str, Any]] = []
    if isinstance(session_personeller, list) and session_personeller:
        ham_liste = session_personeller
    else:
        hedef_id = _izole_kv_anahtari(kurum_kodu, "personeller")
        sb = _supabase_istemcisi()
        if sb is not None:
            try:
                res = (
                    sb.table("asevi_veritabani")
                    .select("veri")
                    .eq("id", hedef_id)
                    .limit(1)
                    .execute()
                )
                if res.data and isinstance(res.data[0].get("veri"), list):
                    ham_liste = res.data[0]["veri"]
            except Exception:
                pass
        if not ham_liste:
            try:
                from src.yerel_db import yerel_ham_oku
                durum, veri = yerel_ham_oku(hedef_id)
                if durum == "ok" and isinstance(veri, list):
                    ham_liste = veri
            except Exception:
                pass

    sonuc: List[Dict[str, str]] = []
    for p in ham_liste:
        if not isinstance(p, dict):
            continue
        if p.get("aktif", True) is False:
            continue
        pid = str(p.get("id") or "").strip()
        ad = str(p.get("ad_soyad") or p.get("isim") or "").strip()
        if pid and ad:
            sonuc.append(
                {
                    "id": pid,
                    "ad_soyad": ad,
                    "gorev": str(p.get("gorev") or "").strip(),
                }
            )
    return sonuc


def pdks_pin_haritasi_getir(kurum_kodu: str = "aziziye-asevi") -> Dict[str, str]:
    """Kurumdaki personellerin 4 haneli PDKS PIN kodlarını getirir."""
    hedef_id = _izole_kv_anahtari(kurum_kodu, "pdks_pinler")
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            res = (
                sb.table("asevi_veritabani")
                .select("veri")
                .eq("id", hedef_id)
                .limit(1)
                .execute()
            )
            if res.data and isinstance(res.data[0].get("veri"), dict):
                return {str(k): str(v) for k, v in res.data[0]["veri"].items()}
        except Exception:
            pass

    conn = _sqlite_baglanti()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pdks_pinler (
                kurum_kodu TEXT NOT NULL,
                personel_id TEXT NOT NULL,
                pin_kodu TEXT NOT NULL,
                PRIMARY KEY (kurum_kodu, personel_id)
            )
            """
        )
        satirlar = conn.execute(
            "SELECT personel_id, pin_kodu FROM pdks_pinler WHERE kurum_kodu = ?",
            (kurum_kodu,),
        ).fetchall()
        return {str(s["personel_id"]): str(s["pin_kodu"]) for s in satirlar}
    finally:
        conn.close()


def pdks_pin_kaydet(kurum_kodu: str, pin_haritasi: Dict[str, str]) -> Tuple[bool, str]:
    """Personel 4 haneli PDKS PIN haritasını kaydeder."""
    temiz: Dict[str, str] = {}
    for pid, pin in pin_haritasi.items():
        p_kod = str(pin or "").strip()
        if not (len(p_kod) == 4 and p_kod.isdigit()):
            return False, f"'{pid}' için PIN kodu tam 4 rakamdan oluşmalıdır."
        temiz[str(pid).strip()] = p_kod

    hedef_id = _izole_kv_anahtari(kurum_kodu, "pdks_pinler")
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sb.table("asevi_veritabani").upsert(
                {"id": hedef_id, "veri": temiz}, on_conflict="id"
            ).execute()
        except Exception as exc:
            return False, f"Supabase PIN kayıt hatası: {exc}"

    conn = _sqlite_baglanti()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pdks_pinler (
                kurum_kodu TEXT NOT NULL,
                personel_id TEXT NOT NULL,
                pin_kodu TEXT NOT NULL,
                PRIMARY KEY (kurum_kodu, personel_id)
            )
            """
        )
        for pid, p_kod in temiz.items():
            conn.execute(
                """
                INSERT INTO pdks_pinler (kurum_kodu, personel_id, pin_kodu)
                VALUES (?, ?, ?)
                ON CONFLICT(kurum_kodu, personel_id) DO UPDATE SET pin_kodu = excluded.pin_kodu
                """,
                (kurum_kodu, pid, p_kod),
            )
        conn.commit()
    finally:
        conn.close()

    return True, "Personel PDKS PIN kodları kaydedildi."


def pdks_personel_pin_dogrula(
    kurum_kodu: str,
    personel_id: str,
    girilen_pin: str,
    otomatik_ata: bool = True,
) -> Tuple[bool, str]:
    """Girilen 4 haneli PIN'i personelin kayıtlı PIN'i ile doğrular."""
    pin_temiz = str(girilen_pin or "").strip()
    if not (len(pin_temiz) == 4 and pin_temiz.isdigit()):
        return False, "Lütfen 4 haneli kişisel PIN kodunuzu girin."

    harita = pdks_pin_haritasi_getir(kurum_kodu)
    kayitli_pin = harita.get(str(personel_id).strip())
    if not kayitli_pin and otomatik_ata:
        # Henüz PIN tanımlanmamışsa kriptografik olarak güvenli rastgele 4 haneli PIN üret
        kayitli_pin = f"{1000 + secrets.randbelow(9000)}"
        harita[str(personel_id).strip()] = kayitli_pin
        pdks_pin_kaydet(kurum_kodu, harita)        

    if not kayitli_pin or not hmac.compare_digest(pin_temiz, str(kayitli_pin)):
        return False, "Girdiğiniz 4 haneli PDKS PIN kodu hatalı!"
    return True, "PIN doğrulandı."

def pdks_kiosk_pin_ile_okutma_isle(
    kurum_kodu: str,
    personel_id: str,
    personel_adi: str,
    girilen_pin: str,
    nokta: str = "Ana Giriş (Kiosk)",
) -> Tuple[bool, str]:
    """Telefonu/şarjı olmayan personel için 4 haneli PIN ile 'Onay Bekliyor (PIN)' olarak giriş/çıkış işler."""
    pin_ok, pin_mesaj = pdks_personel_pin_dogrula(
        kurum_kodu=kurum_kodu,
        personel_id=personel_id,
        girilen_pin=girilen_pin,
    )
    if not pin_ok:
        return False, pin_mesaj

    ayarlar = pdks_ayarlarini_getir(kurum_kodu)
    simdi = _istanbul_simdi()
    bugun_str = simdi.strftime("%Y-%m-%d")
    saat_str = simdi.strftime("%H:%M:%S")
    mod = ayarlar.get("calisma_modu", "online_gps")
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"

    mevcut_kayitlar = pdks_gunluk_kayitlari_getir(kurum_kodu=kurum_kodu, tarih=bugun_str)
    acik_kayit = next(
        (
            k
            for k in mevcut_kayitlar
            if str(k.get("personel_id")) == str(personel_id) and not k.get("cikis_saati")
        ),
        None,
    )

    sb = _supabase_istemcisi()
    sb_uyari = ""
    onay_bekliyor_etiketi = "Onay Bekliyor (PIN)"

    if acik_kayit:
        toplam_dk = _dakika_farki(str(acik_kayit.get("giris_saati", saat_str)), saat_str)
        yeni_konum = f"{acik_kayit.get('konum_bilgisi', '')} -> Çıkış: PIN (Kiosk) [{onay_bekliyor_etiketi}]"
        if sb is not None:
            try:
                guncelle_veri = {
                    "cikis_saati": saat_str,
                    "toplam_dakika": toplam_dk,
                    "konum_bilgisi": yeni_konum,
                }
                if acik_kayit.get("id"):
                    sb.table("pdks_hareketleri").update(guncelle_veri).eq("id", acik_kayit["id"]).execute()
                else:
                    (
                        sb.table("pdks_hareketleri")
                        .update(guncelle_veri)
                        .eq("kurum_kodu", kurum_kodu)
                        .eq("personel_id", str(personel_id))
                        .eq("tarih", bugun_str)
                        .is_("cikis_saati", "null")
                        .execute()
                    )
            except Exception as exc:
                sb_uyari = f" (Supabase uyarısı: {exc})"

        conn = _sqlite_baglanti()
        try:
            conn.execute(
                """
                UPDATE pdks_hareketleri
                SET cikis_saati = ?, toplam_dakika = ?, konum_bilgisi = ?
                WHERE kurum_kodu = ? AND personel_id = ? AND tarih = ? AND cikis_saati IS NULL
                """,
                (saat_str, toplam_dk, yeni_konum, kurum_kodu, str(personel_id), bugun_str),
            )
            conn.commit()
        finally:
            conn.close()

        _pdks_pin_onay_kaydi_ekle(
            kurum_kodu=kid,
            kayit={
                "kurum_kodu": kid,
                "personel_id": str(personel_id),
                "personel_adi": str(personel_adi),
                "tarih": bugun_str,
                "saat": saat_str,
                "islem_tipi": "Çıkış",
                "okutma_noktasi": nokta,
                "onay_durumu": onay_bekliyor_etiketi,
                "olusturma_zamani": simdi.isoformat(),
            },
        )
        return True, f"⏳ ÇIKIŞ kaydedildi ({saat_str}) • Süre: {toplam_dk} dk • {onay_bekliyor_etiketi}{sb_uyari}"

    yeni_kayit = {
        "kurum_kodu": kurum_kodu,
        "personel_id": str(personel_id),
        "personel_adi": str(personel_adi),
        "tarih": bugun_str,
        "giris_saati": saat_str,
        "cikis_saati": None,
        "toplam_dakika": 0,
        "calisma_modu": mod,
        "dogrulama_tipi": "PIN (Kiosk)",
        "konum_bilgisi": f"PIN (Kiosk) • {onay_bekliyor_etiketi}",
        "okutma_noktasi": nokta,
        "cihaz_imzasi": "kiosk-pin",
        "olusturma_zamani": simdi.isoformat(),
    }

    if sb is not None:
        try:
            sb.table("pdks_hareketleri").insert(yeni_kayit).execute()
        except Exception as exc:
            sb_uyari = f" (Supabase uyarısı: {exc})"

    conn = _sqlite_baglanti()
    try:
        conn.execute(
            """
            INSERT INTO pdks_hareketleri (
                kurum_kodu, personel_id, personel_adi, tarih, giris_saati,
                cikis_saati, toplam_dakika, calisma_modu, dogrulama_tipi,
                konum_bilgisi, okutma_noktasi, cihaz_imzasi, olusturma_zamani
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                yeni_kayit["kurum_kodu"],
                yeni_kayit["personel_id"],
                yeni_kayit["personel_adi"],
                yeni_kayit["tarih"],
                yeni_kayit["giris_saati"],
                yeni_kayit["cikis_saati"],
                yeni_kayit["toplam_dakika"],
                yeni_kayit["calisma_modu"],
                yeni_kayit["dogrulama_tipi"],
                yeni_kayit["konum_bilgisi"],
                yeni_kayit["okutma_noktasi"],
                yeni_kayit["cihaz_imzasi"],
                yeni_kayit["olusturma_zamani"],
            ),
        )
        conn.commit()
    finally:
        conn.close()

    _pdks_pin_onay_kaydi_ekle(
        kurum_kodu=kid,
        kayit={
            "kurum_kodu": kid,
            "personel_id": str(personel_id),
            "personel_adi": str(personel_adi),
            "tarih": bugun_str,
            "saat": saat_str,
            "islem_tipi": "Giriş",
            "okutma_noktasi": nokta,
            "onay_durumu": onay_bekliyor_etiketi,
            "olusturma_zamani": simdi.isoformat(),
        },
    )
    return True, f"⏳ GİRİŞ kaydedildi ({saat_str}) • {onay_bekliyor_etiketi}{sb_uyari}"

# =========================================================================
# TEK CİHAZ KİLİDİ & ADMİN ONAYLI CİHAZ DEĞİŞİKLİĞİ (SQLITE + SUPABASE)
# =========================================================================

def _pdks_cihaz_tablosu_hazirla(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pdks_cihaz_kilitleri (
            kurum_kodu TEXT NOT NULL,
            kullanici_adi TEXT NOT NULL,
            personel_adi TEXT,
            kayitli_cihaz_imzasi TEXT,
            kayitli_cihaz_bilgisi TEXT,
            kayit_zamani TEXT,
            bekleyen_cihaz_imzasi TEXT,
            bekleyen_cihaz_bilgisi TEXT,
            talep_zamani TEXT,
            durum TEXT NOT NULL DEFAULT 'aktif',
            PRIMARY KEY (kurum_kodu, kullanici_adi)
        )
        """
    )


def _pdks_cihaz_haritasi_yukle(kurum_kodu: str) -> Dict[str, Dict[str, Any]]:
    """Hem yerel SQLite hem de varsa Supabase üzerindeki cihaz kilitlerini birleştirerek okur."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    harita: Dict[str, Dict[str, Any]] = {}

    conn = _sqlite_baglanti()
    try:
        _pdks_cihaz_tablosu_hazirla(conn)
        satirlar = conn.execute(
            "SELECT * FROM pdks_cihaz_kilitleri WHERE kurum_kodu = ?",
            (kid,),
        ).fetchall()
        for s in satirlar:
            k_ad = str(s["kullanici_adi"]).strip().lower()
            harita[k_ad] = dict(s)
    finally:
        conn.close()

    sb = _supabase_istemcisi()
    if sb is not None:
        hedef_id = _izole_kv_anahtari(kid, "pdks_cihaz_kilitleri")
        try:
            res = (
                sb.table("asevi_veritabani")
                .select("veri")
                .eq("id", hedef_id)
                .limit(1)
                .execute()
            )
            if res.data and isinstance(res.data[0].get("veri"), dict):
                for k_ad, kayit in res.data[0]["veri"].items():
                    if isinstance(kayit, dict):
                        harita[str(k_ad).strip().lower()] = kayit
                # Supabase'den gelen güncel durumu yerele de yansıt
                _pdks_cihaz_haritasi_kaydet(kid, harita, sadece_yerel=True)
        except Exception:
            pass

    return harita


def _pdks_cihaz_haritasi_kaydet(
    kurum_kodu: str,
    harita: Dict[str, Dict[str, Any]],
    sadece_yerel: bool = False,
) -> None:
    """Cihaz kilit haritasını önce yerel SQLite'a, internet/Supabase varsa buluta da yazar."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    conn = _sqlite_baglanti()
    try:
        _pdks_cihaz_tablosu_hazirla(conn)
        conn.execute("DELETE FROM pdks_cihaz_kilitleri WHERE kurum_kodu = ?", (kid,))
        for k_ad, kayit in harita.items():
            conn.execute(
                """
                INSERT INTO pdks_cihaz_kilitleri (
                    kurum_kodu, kullanici_adi, personel_adi,
                    kayitli_cihaz_imzasi, kayitli_cihaz_bilgisi, kayit_zamani,
                    bekleyen_cihaz_imzasi, bekleyen_cihaz_bilgisi, talep_zamani, durum
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    kid,
                    str(k_ad).strip().lower(),
                    str(kayit.get("personel_adi") or ""),
                    str(kayit.get("kayitli_cihaz_imzasi") or ""),
                    str(kayit.get("kayitli_cihaz_bilgisi") or ""),
                    str(kayit.get("kayit_zamani") or ""),
                    str(kayit.get("bekleyen_cihaz_imzasi") or ""),
                    str(kayit.get("bekleyen_cihaz_bilgisi") or ""),
                    str(kayit.get("talep_zamani") or ""),
                    str(kayit.get("durum") or "aktif"),
                ),
            )
        conn.commit()
    finally:
        conn.close()

    if sadece_yerel:
        return

    sb = _supabase_istemcisi()
    if sb is not None:
        hedef_id = _izole_kv_anahtari(kid, "pdks_cihaz_kilitleri")
        try:
            sb.table("asevi_veritabani").upsert(
                {"id": hedef_id, "veri": harita}, on_conflict="id"
            ).execute()
        except Exception:
            pass


def pdks_cihaz_dogrula_veya_kilitle(
    kurum_kodu: str,
    kullanici_adi: str,
    personel_adi: str,
    cihaz_imzasi: str,
    cihaz_bilgisi: str = "",
) -> Tuple[bool, str, str]:
    """
    Kullanıcının QR okuttuğu cihazı kontrol eder:
    - İlk okutmaysa cihazı otomatik kullanıcıya kilitler.
    - Kayıtlı cihazla eşleşiyorsa onay verir.
    - Farklı cihazsa engeller ve yönetici onayı için 'cihaz_degisiklik_bekliyor' kaydı açar.
    Dönüş: (izin_verildi_mi, mesaj, durum_kodu)
    """
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    k_ad = str(kullanici_adi or "").strip().lower()
    imza = str(cihaz_imzasi or "").strip()
    if not k_ad or not imza:
        return False, "Kullanıcı veya cihaz kimliği doğrulanamadı.", "gecersiz"

    harita = _pdks_cihaz_haritasi_yukle(kid)
    simdi = _istanbul_simdi().strftime("%Y-%m-%d %H:%M:%S")
    mevcut = harita.get(k_ad)
    

    if not mevcut or not mevcut.get("kayitli_cihaz_imzasi"):
        harita[k_ad] = {
            "kurum_kodu": kid,
            "kullanici_adi": k_ad,
            "personel_adi": personel_adi or k_ad,
            "kayitli_cihaz_imzasi": imza,
            "kayitli_cihaz_bilgisi": cihaz_bilgisi[:160],
            "kayit_zamani": simdi,
            "bekleyen_cihaz_imzasi": "",
            "bekleyen_cihaz_bilgisi": "",
            "talep_zamani": "",
            "durum": "aktif",
        }
        _pdks_cihaz_haritasi_kaydet(kid, harita)
        return True, "Cihazınız hesabınıza tanımlandı ve doğrulandı.", "yeni_kayit"

    if hmac.compare_digest(str(mevcut["kayitli_cihaz_imzasi"]), imza):
        return True, "Kayıtlı cihaz doğrulandı.", "eslesti"

    # Farklı bir cihazdan giriş/okutma denemesi -> Yönetici onayına düşür
    mevcut["personel_adi"] = personel_adi or mevcut.get("personel_adi") or k_ad
    mevcut["bekleyen_cihaz_imzasi"] = imza
    mevcut["bekleyen_cihaz_bilgisi"] = cihaz_bilgisi[:160]
    mevcut["talep_zamani"] = simdi
    mevcut["durum"] = "cihaz_degisiklik_bekliyor"
    harita[k_ad] = mevcut
    _pdks_cihaz_haritasi_kaydet(kid, harita)
    return (
        False,
        "Bu hesap başka bir telefona kayıtlıdır. Yeni telefonunuz için yönetici onay talebi oluşturuldu; yönetici onayladıktan sonra okutma yapabilirsiniz.",
        "cihaz_degisiklik_bekliyor",
    )


def pdks_cihaz_listesi_getir(kurum_kodu: str) -> List[Dict[str, Any]]:
    """Yönetici panelinde kayıtlı cihazları ve onay bekleyen talepleri listeler."""
    harita = _pdks_cihaz_haritasi_yukle(kurum_kodu)
    liste = list(harita.values())
    liste.sort(key=lambda x: (0 if x.get("durum") == "cihaz_degisiklik_bekliyor" else 1, str(x.get("kullanici_adi", ""))))
    return liste


def pdks_cihaz_degisikligi_onayla(kurum_kodu: str, kullanici_adi: str) -> Tuple[bool, str]:
    """Yöneticinin yeni telefon talebini onaylayıp eski cihaz kilidini yeni cihaza devretmesini sağlar."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    k_ad = str(kullanici_adi or "").strip().lower()
    harita = _pdks_cihaz_haritasi_yukle(kid)
    kayit = harita.get(k_ad)
    if not kayit or not kayit.get("bekleyen_cihaz_imzasi"):
        return False, "Onay bekleyen yeni cihaz talebi bulunamadı."

    simdi = _istanbul_simdi().strftime("%Y-%m-%d %H:%M:%S")
    kayit["kayitli_cihaz_imzasi"] = kayit["bekleyen_cihaz_imzasi"]    
    kayit["kayitli_cihaz_bilgisi"] = kayit.get("bekleyen_cihaz_bilgisi", "")
    kayit["kayit_zamani"] = simdi
    kayit["bekleyen_cihaz_imzasi"] = ""
    kayit["bekleyen_cihaz_bilgisi"] = ""
    kayit["talep_zamani"] = ""
    kayit["durum"] = "aktif"
    harita[k_ad] = kayit
    _pdks_cihaz_haritasi_kaydet(kid, harita)
    return True, f"'{k_ad}' kullanıcısının yeni cihaz değişikliği onaylandı."


def pdks_cihaz_kilidi_sifirla(kurum_kodu: str, kullanici_adi: str) -> Tuple[bool, str]:
    """Kullanıcının cihaz kaydını sıfırlar; bir sonraki QR okutmada yeni cihaz otomatik tanımlanır."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    k_ad = str(kullanici_adi or "").strip().lower()
    harita = _pdks_cihaz_haritasi_yukle(kid)
    if k_ad in harita:
        del harita[k_ad]
        _pdks_cihaz_haritasi_kaydet(kid, harita)
    return True, f"'{k_ad}' kullanıcısının cihaz kilidi sıfırlandı."

def pdks_kayitlari_filtreli_getir(
    kurum_kodu: str,
    baslangic_tarihi: Optional[str] = None,
    bitis_tarihi: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Seçilen tarih aralığına veya tüm zamanlara ait PDKS kayıtlarını
    hem yerel SQLite hem de Supabase üzerinden (pdks_kayitlari ve pdks_hareketleri)
    birleştirerek getirir.
    """
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    bas = str(baslangic_tarihi or "").strip()[:10]
    bit = str(bitis_tarihi or "").strip()[:10]

    def _tarih_uygun_mu(t_str: str) -> bool:
        t = str(t_str or "").strip()[:10]
        if not t:
            return False
        if bas and bit:
            return bas <= t <= bit
        if bas and not bit:
            return t == bas
        if not bas and bit:
            return t <= bit
        return True

    def _satir_normalize(raw: Dict[str, Any], kaynak_turu: str) -> Dict[str, Any]:
        d = dict(raw)
        tarih_degeri = str(
            d.get("tarih")
            or str(d.get("islem_zamani") or d.get("zaman") or d.get("created_at") or "")[:10]
        ).strip()[:10]

        saat_ham = str(
            d.get("giris_saati")
            or d.get("saat")
            or d.get("islem_saati")
            or ""
        ).strip()
        if not saat_ham and ("T" in str(d.get("islem_zamani") or "") or " " in str(d.get("islem_zamani") or "")):
            ayirici = "T" if "T" in str(d.get("islem_zamani")) else " "
            saat_ham = str(d.get("islem_zamani")).split(ayirici, 1)[1][:8]

        islem_tipi = str(
            d.get("islem_tipi")
            or d.get("yon")
            or d.get("hareket_tipi")
            or ("Giriş" if saat_ham else "")
        ).strip()

        personel_id = str(d.get("personel_id") or d.get("sicil_no") or d.get("personel_kodu") or "").strip()
        personel_ad = str(
            d.get("personel_ad")
            or d.get("personel_adi")
            or d.get("ad_soyad")
            or personel_id
        ).strip()
        nokta = str(d.get("okutma_noktasi") or d.get("nokta") or d.get("konum_adi") or "Ana Giriş").strip()
        durum = str(d.get("durum") or d.get("onay_durumu") or "Onaylandı").strip()

        d["tarih"] = tarih_degeri
        d["giris_saati"] = saat_ham
        d["saat"] = d.get("saat") or saat_ham
        d["islem_tipi"] = islem_tipi
        d["personel_id"] = personel_id
        d["personel_ad"] = personel_ad
        d["personel_adi"] = d.get("personel_adi") or personel_ad
        d["okutma_noktasi"] = nokta
        d["durum"] = durum
        d["kaynak_tablo"] = kaynak_turu
        return d

    kayit_haritasi: Dict[str, Dict[str, Any]] = {}

    def _ekle(item: Dict[str, Any], kaynak_turu: str, idx: int) -> None:
        norm = _satir_normalize(item, kaynak_turu)
        if not _tarih_uygun_mu(norm.get("tarih", "")):
            return

        # Aynı hareketin SQLite ve Supabase kopyalarını tekilleştir
        ortak_anahtar = (
            f"{norm.get('kurum_kodu', kid).strip().lower()}|"
            f"{norm.get('tarih', '').strip()}|"
            f"{norm.get('personel_id', '').strip().lower()}|"
            f"{norm.get('giris_saati', '').strip()}"
        )
        if any(k.strip() for k in (
            norm.get("tarih", ""),
            norm.get("personel_id", ""),
            norm.get("giris_saati", ""),
        )):
            anahtar = f"hareket:{ortak_anahtar}"
        else:
            kayit_id = str(norm.get("id") or norm.get("hareket_id") or "").strip()
            anahtar = kayit_id or f"{kaynak_turu}:{idx}"

        # Supabase kaydı varsa güncel veri olarak önceliklendir
        if anahtar not in kayit_haritasi or kaynak_turu.startswith("sb_"):
            kayit_haritasi[anahtar] = norm        

    conn = _sqlite_baglanti()
    try:
        try:
            if bas and bit:
                satirlar = conn.execute(
                    "SELECT * FROM pdks_hareketleri WHERE kurum_kodu = ? AND tarih >= ? AND tarih <= ?",
                    (kid, bas, bit),
                ).fetchall()
            elif bas:
                satirlar = conn.execute(
                    "SELECT * FROM pdks_hareketleri WHERE kurum_kodu = ? AND tarih = ?",
                    (kid, bas),
                ).fetchall()
            else:
                satirlar = conn.execute(
                    "SELECT * FROM pdks_hareketleri WHERE kurum_kodu = ?",
                    (kid,),
                ).fetchall()
            for idx, s in enumerate(satirlar):
                _ekle(dict(s), "pdks_hareketleri", idx)
        except Exception:
            pass
    finally:
        conn.close()        

    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sorgu = sb.table("pdks_hareketleri").select("*")
            if kid:
                sorgu = sorgu.eq("kurum_kodu", kid)
            if bas and bit:
                sorgu = sorgu.gte("tarih", bas).lte("tarih", bit)
            elif bas:
                sorgu = sorgu.eq("tarih", bas)
            elif bit:
                sorgu = sorgu.lte("tarih", bit)

            res = sorgu.order("id", desc=True).execute()
            for idx, item in enumerate(res.data or []):
                if isinstance(item, dict):
                    _ekle(item, "sb_pdks_hareketleri_tablo", idx)
        except Exception:
            pass            

    sonuc = list(kayit_haritasi.values())
    sonuc.sort(
        key=lambda x: (str(x.get("tarih", "")), str(x.get("giris_saati", ""))),
        reverse=True,
    )
    return sonuc

def _pin_onay_anahtari(kurum_kodu: str) -> str:
    return _izole_kv_anahtari(kurum_kodu, "pdks_pin_onay_kuyrugu")


def pdks_pin_onay_kuyrugu_getir(kurum_kodu: str) -> List[Dict[str, Any]]:
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    hedef_id = _pin_onay_anahtari(kid)
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            res = (
                sb.table("asevi_veritabani")
                .select("veri")
                .eq("id", hedef_id)
                .limit(1)
                .execute()
            )
            if res.data and isinstance(res.data[0].get("veri"), list):
                return [x for x in res.data[0]["veri"] if isinstance(x, dict)]
        except Exception:
            pass

    try:
        from src.yerel_db import yerel_ham_oku
        durum, veri = yerel_ham_oku(hedef_id)
        if durum == "ok" and isinstance(veri, list):
            return [x for x in veri if isinstance(x, dict)]
    except Exception:
        pass
    return []


def _pdks_pin_onay_kuyrugu_kaydet(kurum_kodu: str, liste: List[Dict[str, Any]]) -> None:
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    hedef_id = _pin_onay_anahtari(kid)
    try:
        from src.yerel_db import yerel_ham_yaz
        yerel_ham_yaz(hedef_id, liste)
    except Exception:
        pass

    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sb.table("asevi_veritabani").upsert(
                {"id": hedef_id, "veri": liste}, on_conflict="id"
            ).execute()
        except Exception:
            pass


def _pdks_pin_onay_kaydi_ekle(kurum_kodu: str, kayit: Dict[str, Any]) -> None:
    liste = pdks_pin_onay_kuyrugu_getir(kurum_kodu)
    talep_id = hashlib.sha256(
        f"{kayit.get('kurum_kodu')}|{kayit.get('personel_id')}|{kayit.get('tarih')}|{kayit.get('saat')}|{kayit.get('islem_tipi')}".encode()
    ).hexdigest()[:14]
    yeni = {"talep_id": talep_id, **kayit}
    liste.insert(0, yeni)
    _pdks_pin_onay_kuyrugu_kaydet(kurum_kodu, liste[:200])


def pdks_pin_kaydi_onayla_veya_reddet(
    kurum_kodu: str,
    talep_id: str,
    onaylandi: bool,
    onaylayan_kullanici: str = "admin",
) -> Tuple[bool, str]:
    """Yöneticinin PIN ile yapılan giriş/çıkış hareketini onaylamasını veya reddetmesini sağlar."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    liste = pdks_pin_onay_kuyrugu_getir(kid)
    hedef = next((x for x in liste if str(x.get("talep_id")) == str(talep_id)), None)
    if not hedef:
        return False, "Onay kaydı bulunamadı."

    yeni_durum = "Onaylandı (PIN)" if onaylandi else "Reddedildi (PIN)"
    simdi_str = _istanbul_simdi().strftime("%Y-%m-%d %H:%M:%S")
    hedef["onay_durumu"] = yeni_durum
    hedef["onaylayan"] = onaylayan_kullanici
    hedef["onay_zamani"] = simdi_str
    _pdks_pin_onay_kuyrugu_kaydet(kid, liste)

    # Supabase ve SQLite pdks_hareketleri satırında yalnızca ilgili hareketi güncelle
    not_ek = f" • {yeni_durum} ({onaylayan_kullanici})"
    hedef_saat = str(hedef.get("saat") or "").strip()
    hedef_tip = str(hedef.get("islem_tipi") or "").strip()
    saat_kolonu = "cikis_saati" if hedef_tip == "Çıkış" else "giris_saati"

    def _konum_guncelle(eski_konum_str: str) -> str:
        if hedef_tip == "Çıkış":
            return eski_konum_str.replace(" [Onay Bekliyor (PIN)]", f" [{yeni_durum} ({onaylayan_kullanici})]")
        temiz = eski_konum_str.replace(" • Onay Bekliyor (PIN)", "")
        return f"{temiz}{not_ek}"

    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sorgu = (
                sb.table("pdks_hareketleri")
                .select("id,konum_bilgisi,giris_saati,cikis_saati")
                .eq("kurum_kodu", kid)
                .eq("personel_id", str(hedef.get("personel_id")))
                .eq("tarih", str(hedef.get("tarih")))
            )
            if hedef_saat:
                sorgu = sorgu.eq(saat_kolonu, hedef_saat)
            res = sorgu.limit(1).execute()
            for row in res.data or []:
                yeni_konum = _konum_guncelle(str(row.get("konum_bilgisi") or ""))
                sb.table("pdks_hareketleri").update(
                    {"konum_bilgisi": yeni_konum}
                ).eq("id", row["id"]).execute()
        except Exception:
            pass

    conn = _sqlite_baglanti()
    try:
        if hedef_saat:
            satirlar = conn.execute(
                f"SELECT id, konum_bilgisi FROM pdks_hareketleri WHERE kurum_kodu = ? AND personel_id = ? AND tarih = ? AND {saat_kolonu} = ?",
                (kid, str(hedef.get("personel_id")), str(hedef.get("tarih")), hedef_saat),
            ).fetchall()
        else:
            satirlar = conn.execute(
                "SELECT id, konum_bilgisi FROM pdks_hareketleri WHERE kurum_kodu = ? AND personel_id = ? AND tarih = ? ORDER BY id DESC LIMIT 1",
                (kid, str(hedef.get("personel_id")), str(hedef.get("tarih"))),
            ).fetchall()
        for s in satirlar:
            yeni_konum = _konum_guncelle(str(s["konum_bilgisi"] or ""))
            conn.execute(
                "UPDATE pdks_hareketleri SET konum_bilgisi = ? WHERE id = ?",
                (yeni_konum, s["id"]),
            )
        conn.commit()
    finally:
        conn.close()        

    return True, f"PIN hareketi '{yeni_durum}' olarak güncellendi."

def pdks_puantaj_ozeti_hesapla(
    kayitlar: List[Dict[str, Any]],
    gunluk_mesai_dakika: int = 480,
    ucret_haritasi: Optional[Dict[str, Dict[str, float]]] = None,
    varsayilan_fazla_carpani: float = 1.5,
    sgk_isci_orani: float = 0.14,
    issizlik_orani: float = 0.01,
    gelir_vergisi_orani: float = 0.15,
    damga_vergisi_orani: float = 0.00759,
) -> List[Dict[str, Any]]:   
    """
    Verilen PDKS hareket listesinden (QR ve PIN) personel bazlı otomatik puantaj özeti çıkarır.
    - Onayı reddedilen PIN hareketlerini ('Reddedildi (PIN)') hesaba dahil etmez.
    - Günlük standart mesai (varsayılan 480 dk / 8 saat) üzerinden fazla mesai ve eksik süreyi hesaplar.
    """
    standart_dk = max(60, int(gunluk_mesai_dakika or 480))
    personel_map: Dict[str, Dict[str, Any]] = {}

    for k in kayitlar or []:
        konum = str(k.get("konum_bilgisi") or "")
        if "Reddedildi (PIN)" in konum:
            continue

        pid = str(k.get("personel_id") or "").strip()
        if not pid:
            continue
        pad = str(k.get("personel_adi") or k.get("personel_ad") or pid).strip()
        tarih = str(k.get("tarih") or "").strip()[:10]
        toplam_dk = int(k.get("toplam_dakika") or 0)
        giris = str(k.get("giris_saati") or "").strip()
        cikis = str(k.get("cikis_saati") or "").strip()

        # Eğer çıkış yapılmış ama toplam_dakika 0 kalmışsa yeniden hesapla
        if toplam_dk <= 0 and giris and cikis:
            toplam_dk = _dakika_farki(giris, cikis)

        if pid not in personel_map:
            personel_map[pid] = {
                "personel_id": pid,
                "personel_adi": pad,
                "gunler": set(),
                "toplam_dakika": 0,
                "acik_kayit_sayisi": 0,
                "pin_onay_bekleyen": 0,
            }

        p = personel_map[pid]
        if tarih:
            p["gunler"].add(tarih)
        p["toplam_dakika"] += max(0, toplam_dk)
        if giris and not cikis:
            p["acik_kayit_sayisi"] += 1
        if "Onay Bekliyor (PIN)" in konum:
            p["pin_onay_bekleyen"] += 1

    ozet: List[Dict[str, Any]] = []
    for p in personel_map.values():
        gun_sayisi = len(p["gunler"])
        hedef_dk = gun_sayisi * standart_dk
        calisilan_dk = p["toplam_dakika"]
        fark_dk = calisilan_dk - hedef_dk
        fazla_dk = max(0, fark_dk)
        eksik_dk = max(0, -fark_dk)

        durum_parcalari: List[str] = []
        if p["acik_kayit_sayisi"] > 0:
            durum_parcalari.append(f"{p['acik_kayit_sayisi']} Çıkış Eksik")
        if p["pin_onay_bekleyen"] > 0:
            durum_parcalari.append(f"{p['pin_onay_bekleyen']} PIN Onay Bekliyor")
        durum_metni = " | ".join(durum_parcalari) if durum_parcalari else "Tam"

        # Opsiyonel ücret & tahmini kesinti hesaplaması
        ucret_bilgi = (ucret_haritasi or {}).get(p["personel_id"], {})
        saatlik_ucret = float(ucret_bilgi.get("saatlik_ucret", 0.0) or 0.0)
        fazla_carpani = float(ucret_bilgi.get("fazla_carpani", varsayilan_fazla_carpani) or varsayilan_fazla_carpani)
        normal_saat = max(0.0, (calisilan_dk - fazla_dk) / 60.0)
        fazla_saat = fazla_dk / 60.0

        brut_hakedis = round((normal_saat * saatlik_ucret) + (fazla_saat * saatlik_ucret * fazla_carpani), 2)
        if brut_hakedis > 0:
            sgk_kesinti = round(brut_hakedis * sgk_isci_orani, 2)
            issizlik_kesinti = round(brut_hakedis * issizlik_orani, 2)
            gv_matrahi = max(0.0, brut_hakedis - sgk_kesinti - issizlik_kesinti)
            gelir_vergisi = round(gv_matrahi * gelir_vergisi_orani, 2)
            damga_vergisi = round(brut_hakedis * damga_vergisi_orani, 2)
            net_hakedis = round(brut_hakedis - sgk_kesinti - issizlik_kesinti - gelir_vergisi - damga_vergisi, 2)
        else:
            sgk_kesinti = 0.0
            issizlik_kesinti = 0.0
            gelir_vergisi = 0.0
            damga_vergisi = 0.0
            net_hakedis = 0.0

        ozet.append(
            {
                "personel_id": p["personel_id"],
                "personel_adi": p["personel_adi"],
                "calisilan_gun": gun_sayisi,
                "toplam_dakika": calisilan_dk,
                "toplam_saat": round(calisilan_dk / 60.0, 2),
                "hedef_dakika": hedef_dk,
                "fazla_mesai_dakika": fazla_dk,
                "fazla_mesai_saat": round(fazla_dk / 60.0, 2),
                "eksik_sure_dakika": eksik_dk,
                "eksik_sure_saat": round(eksik_dk / 60.0, 2),
                "saatlik_ucret_tl": round(saatlik_ucret, 2),
                "brut_hakedis_tl": brut_hakedis,
                "tahmini_kesinti_tl": round(sgk_kesinti + issizlik_kesinti + gelir_vergisi + damga_vergisi, 2),
                "tahmini_net_tl": net_hakedis,
                "durum": durum_metni,
            }
        )            

    ozet.sort(key=lambda x: str(x["personel_adi"]).lower())
    return ozet

def pdks_ucret_haritasi_getir(kurum_kodu: str = "aziziye-asevi") -> Dict[str, Dict[str, float]]:
    """Kurumdaki personellerin saatlik ücret ve kesinti parametrelerini getirir."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    hedef_id = _izole_kv_anahtari(kid, "pdks_personel_ucretler")
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            res = (
                sb.table("asevi_veritabani")
                .select("veri")
                .eq("id", hedef_id)
                .limit(1)
                .execute()
            )
            if res.data and isinstance(res.data[0].get("veri"), dict):
                return dict(res.data[0]["veri"])
        except Exception:
            pass

    try:
        from src.yerel_db import yerel_ham_oku
        durum, veri = yerel_ham_oku(hedef_id)
        if durum == "ok" and isinstance(veri, dict):
            return dict(veri)
    except Exception:
        pass
    return {}


def pdks_ucret_haritasi_kaydet(
    kurum_kodu: str,
    ucret_haritasi: Dict[str, Dict[str, float]],
) -> Tuple[bool, str]:
    """Personel bazlı saatlik ücret ve kesinti ayarlarını kaydeder."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    hedef_id = _izole_kv_anahtari(kid, "pdks_personel_ucretler")
    try:
        from src.yerel_db import yerel_ham_yaz
        yerel_ham_yaz(hedef_id, ucret_haritasi)
    except Exception:
        pass

    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sb.table("asevi_veritabani").upsert(
                {"id": hedef_id, "veri": ucret_haritasi}, on_conflict="id"
            ).execute()
        except Exception as exc:
            return True, f"Ücret ayarları yerele kaydedildi (Supabase uyarısı: {exc})"

    return True, "Personel ücret ayarları başarıyla kaydedildi."

# =========================================================================
# KARTLI GİRİŞ (RFID / NFC UID) — SQLITE + SUPABASE AYNA YAPISI
# =========================================================================

def _pdks_kart_tablosu_hazirla(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pdks_kartlar (
            kurum_kodu TEXT NOT NULL,
            personel_id TEXT NOT NULL,
            kart_uid TEXT NOT NULL,
            PRIMARY KEY (kurum_kodu, personel_id)
        )
        """
    )


def pdks_kart_haritasi_getir(kurum_kodu: str = "aziziye-asevi") -> Dict[str, str]:
    """Kurumdaki personellerin kayıtlı RFID/NFC kart UID numaralarını (personel_id -> kart_uid) getirir."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    hedef_id = _izole_kv_anahtari(kid, "pdks_kartlar")
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            res = (
                sb.table("asevi_veritabani")
                .select("veri")
                .eq("id", hedef_id)
                .limit(1)
                .execute()
            )
            if res.data and isinstance(res.data[0].get("veri"), dict):
                return {str(k).strip(): str(v).strip().upper() for k, v in res.data[0]["veri"].items() if str(v).strip()}
        except Exception:
            pass

    conn = _sqlite_baglanti()
    try:
        _pdks_kart_tablosu_hazirla(conn)
        satirlar = conn.execute(
            "SELECT personel_id, kart_uid FROM pdks_kartlar WHERE kurum_kodu = ?",
            (kid,),
        ).fetchall()
        return {str(s["personel_id"]).strip(): str(s["kart_uid"]).strip().upper() for s in satirlar if str(s["kart_uid"]).strip()}
    finally:
        conn.close()


def pdks_kart_kaydet(kurum_kodu: str, kart_haritasi: Dict[str, str]) -> Tuple[bool, str]:
    """Personel kart UID haritasını hem yerel SQLite'a hem de varsa Supabase'e kaydeder."""
    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    temiz: Dict[str, str] = {}
    kullanilan_uidler: Dict[str, str] = {}

    for pid, raw_uid in (kart_haritasi or {}).items():
        pid_t = str(pid).strip()
        uid_t = str(raw_uid or "").strip().upper()
        if not pid_t or not uid_t:
            continue
        if uid_t in kullanilan_uidler and kullanilan_uidler[uid_t] != pid_t:
            return False, f"'{uid_t}' kart numarası birden fazla personele ({kullanilan_uidler[uid_t]} ve {pid_t}) atanamaz."
        kullanilan_uidler[uid_t] = pid_t
        temiz[pid_t] = uid_t

    hedef_id = _izole_kv_anahtari(kid, "pdks_kartlar")
    sb_uyari = ""
    sb = _supabase_istemcisi()
    if sb is not None:
        try:
            sb.table("asevi_veritabani").upsert(
                {"id": hedef_id, "veri": temiz}, on_conflict="id"
            ).execute()
        except Exception as exc:
            sb_uyari = f" (Supabase uyarısı: {exc})"

    conn = _sqlite_baglanti()
    try:
        _pdks_kart_tablosu_hazirla(conn)
        conn.execute("DELETE FROM pdks_kartlar WHERE kurum_kodu = ?", (kid,))
        for pid_t, uid_t in temiz.items():
            conn.execute(
                """
                INSERT INTO pdks_kartlar (kurum_kodu, personel_id, kart_uid)
                VALUES (?, ?, ?)
                ON CONFLICT(kurum_kodu, personel_id) DO UPDATE SET kart_uid = excluded.kart_uid
                """,
                (kid, pid_t, uid_t),
            )
        conn.commit()
    finally:
        conn.close()

    if sb_uyari:
        return True, f"Kart tanımları yerele kaydedildi{sb_uyari}"
    return True, "Personel kart tanımları başarıyla kaydedildi."


def pdks_kiosk_kart_ile_okutma_isle(
    kurum_kodu: str,
    kart_uid: str,
    nokta: str = "Ana Giriş (Kiosk)",
) -> Tuple[bool, str]:
    """Bluetooth/USB HID okuyucudan gelen kart UID'si ile otomatik Giriş veya Çıkış kaydı işler."""
    uid_temiz = str(kart_uid or "").strip().upper()
    if not uid_temiz:
        return False, "Kart numarası okunamadı."

    kid = str(kurum_kodu or "aziziye-asevi").strip().lower() or "aziziye-asevi"
    kart_haritasi = pdks_kart_haritasi_getir(kid)
    personel_id = next((pid for pid, uid in kart_haritasi.items() if uid == uid_temiz), "")
    if not personel_id:
        return False, f"Tanımsız kart ({uid_temiz}). Lütfen yöneticiden bu kartı bir personele tanımlamasını isteyin."

    personeller = pdks_aktif_personelleri_getir(kurum_kodu=kid)
    personel_adi = next(
        (str(p.get("ad_soyad", "")).strip() for p in personeller if str(p.get("id", "")).strip() == personel_id),
        personel_id,
    )

    ayarlar = pdks_ayarlarini_getir(kid)
    simdi = _istanbul_simdi()
    bugun_str = simdi.strftime("%Y-%m-%d")
    saat_str = simdi.strftime("%H:%M:%S")
    mod = ayarlar.get("calisma_modu", "online_gps")

    mevcut_kayitlar = pdks_gunluk_kayitlari_getir(kurum_kodu=kid, tarih=bugun_str)
    acik_kayit = next(
        (
            k
            for k in mevcut_kayitlar
            if str(k.get("personel_id")) == str(personel_id) and not k.get("cikis_saati")
        ),
        None,
    )

    sb = _supabase_istemcisi()
    sb_uyari = ""

    if acik_kayit:
        toplam_dk = _dakika_farki(str(acik_kayit.get("giris_saati", saat_str)), saat_str)
        yeni_konum = f"{acik_kayit.get('konum_bilgisi', '')} -> Çıkış: Kart (Kiosk)"
        if sb is not None:
            try:
                guncelle_veri = {
                    "cikis_saati": saat_str,
                    "toplam_dakika": toplam_dk,
                    "konum_bilgisi": yeni_konum,
                }
                if acik_kayit.get("id"):
                    sb.table("pdks_hareketleri").update(guncelle_veri).eq("id", acik_kayit["id"]).execute()
                else:
                    (
                        sb.table("pdks_hareketleri")
                        .update(guncelle_veri)
                        .eq("kurum_kodu", kid)
                        .eq("personel_id", str(personel_id))
                        .eq("tarih", bugun_str)
                        .is_("cikis_saati", "null")
                        .execute()
                    )
            except Exception as exc:
                sb_uyari = f" (Supabase uyarısı: {exc})"

        conn = _sqlite_baglanti()
        try:
            conn.execute(
                """
                UPDATE pdks_hareketleri
                SET cikis_saati = ?, toplam_dakika = ?, konum_bilgisi = ?
                WHERE kurum_kodu = ? AND personel_id = ? AND tarih = ? AND cikis_saati IS NULL
                """,
                (saat_str, toplam_dk, yeni_konum, kid, str(personel_id), bugun_str),
            )
            conn.commit()
        finally:
            conn.close()

        return True, f"✅ {personel_adi} — ÇIKIŞ kaydedildi ({saat_str}) • Süre: {toplam_dk} dk{sb_uyari}"

    yeni_kayit = {
        "kurum_kodu": kid,
        "personel_id": str(personel_id),
        "personel_adi": str(personel_adi),
        "tarih": bugun_str,
        "giris_saati": saat_str,
        "cikis_saati": None,
        "toplam_dakika": 0,
        "calisma_modu": mod,
        "dogrulama_tipi": "Kart (RFID/NFC)",
        "konum_bilgisi": f"Kart (Kiosk • {uid_temiz})",
        "okutma_noktasi": nokta,
        "cihaz_imzasi": f"kart-{uid_temiz}",
        "olusturma_zamani": simdi.isoformat(),
    }

    if sb is not None:
        try:
            sb.table("pdks_hareketleri").insert(yeni_kayit).execute()
        except Exception as exc:
            sb_uyari = f" (Supabase uyarısı: {exc})"

    conn = _sqlite_baglanti()
    try:
        conn.execute(
            """
            INSERT INTO pdks_hareketleri (
                kurum_kodu, personel_id, personel_adi, tarih, giris_saati,
                cikis_saati, toplam_dakika, calisma_modu, dogrulama_tipi,
                konum_bilgisi, okutma_noktasi, cihaz_imzasi, olusturma_zamani
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                yeni_kayit["kurum_kodu"],
                yeni_kayit["personel_id"],
                yeni_kayit["personel_adi"],
                yeni_kayit["tarih"],
                yeni_kayit["giris_saati"],
                yeni_kayit["cikis_saati"],
                yeni_kayit["toplam_dakika"],
                yeni_kayit["calisma_modu"],
                yeni_kayit["dogrulama_tipi"],
                yeni_kayit["konum_bilgisi"],
                yeni_kayit["okutma_noktasi"],
                yeni_kayit["cihaz_imzasi"],
                yeni_kayit["olusturma_zamani"],
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return True, f"✅ {personel_adi} — GİRİŞ kaydedildi ({saat_str}){sb_uyari}"
