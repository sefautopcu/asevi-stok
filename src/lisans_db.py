# src/lisans_db.py
import datetime
from typing import Any, Dict, List, Optional, Tuple
import requests

from src.lisans_yonetimi import (
    PAKET_TANIMLARI,
    bitis_tarihi_hesapla,
    kurum_kodu_temizle,
    lisans_anahtari_uret,
)

MODUL_ETIKETLERI: Dict[str, str] = {
    "stok": "Stok, Depo, Fire ve QR Sarfiyat Yönetimi",
    "fatura": "Yeni Mal Alımı & Fatura Girişi",
    "uretim": "Günlük Yemek Üretimi & Maliyet Raporu",
    "recete": "Hazır Yemek Reçeteleri, Haftalık Menü & Kalori",
    "arac_rota": "Sıcak Yemek Dağıtım Araç/Sefer & Rota Takibi",
    "otomatik_rapor": "Otomatik Günlük/Haftalık/Aylık E-Posta Raporları",
    "alan_maskeleme": "KVKK / Hassas Alan Maskeleme Yetkileri",
    "denetim_izi": "Gelişmiş Denetim İzi (Audit Log) & Kayıt Geçmişi",
}


def _varsayilan_ana_kurum() -> Dict[str, Any]:
    return {
        "kurum_id": "aziziye-asevi",
        "kurum_adi": "AZİZİYE AŞEVİ",
        "alt_baslik": "Stok, Depo & Mutfak Yönetim Sistemi",
        "yetkili_ad_soyad": "Sistem Yöneticisi",
        "yetkili_eposta": "",
        "yetkili_telefon": "",
        "vergi_no": "",
        "durum": "Aktif",
    }


def _varsayilan_ana_lisans() -> Dict[str, Any]:
    bugun = datetime.date.today()
    return {
        "id": "master-aziziye-001",
        "kurum_id": "aziziye-asevi",
        "lisans_anahtari": "SEFA-2026-AZIZIYE-MASTER",
        "paket_tipi": "Kurumsal",
        "periyot": "Yillik",
        "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
        "bitis_tarihi": (bugun + datetime.timedelta(days=365)).strftime("%Y-%m-%d"),
        "maks_kullanici": 999,
        "maks_arac": 999,
        "durum": "Aktif",
        "notlar": "Ana yönetici kurumsal lisansı",
    }


def _supabase_bilgileri_al() -> Tuple[str, Dict[str, str]]:
    """Supabase URL ve yetkili HTTP başlıklarını doğrudan supabase_db üzerinden alır."""
    try:
        from src.supabase_db import SUPABASE_URL, _supa_basliklar

        url = str(SUPABASE_URL or "").strip().rstrip("/")
        if not url:
            return "", {}
        return url, _supa_basliklar()
    except Exception:
        return "", {}


def paket_tanimlarini_getir() -> Dict[str, Dict[str, Any]]:
    """Supabase'de kayıtlı özel paket ayarları varsa okur, yoksa varsayılan PAKET_TANIMLARI döner."""
    temel = {k: dict(v, moduller=list(v.get("moduller", []))) for k, v in PAKET_TANIMLARI.items()}
    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return temel

    try:
        resp = requests.get(
            f"{url}/rest/v1/asevi_veritabani?id=eq.saas_paket_ayarlari&select=veri",
            headers=basliklar,
            timeout=10,
        )
        if resp.status_code == 200:
            satirlar = resp.json()
            if isinstance(satirlar, list) and satirlar and isinstance(satirlar[0].get("veri"), dict):
                kayitli = satirlar[0]["veri"]
                for p_kod, p_deger in kayitli.items():
                    if p_kod in temel and isinstance(p_deger, dict):
                        temel[p_kod]["gorunen_ad"] = str(p_deger.get("gorunen_ad") or temel[p_kod]["gorunen_ad"])
                        temel[p_kod]["aylik_fiyat_tl"] = float(p_deger.get("aylik_fiyat_tl", temel[p_kod]["aylik_fiyat_tl"]))
                        temel[p_kod]["yillik_fiyat_tl"] = float(p_deger.get("yillik_fiyat_tl", temel[p_kod]["yillik_fiyat_tl"]))
                        temel[p_kod]["maks_kullanici"] = int(p_deger.get("maks_kullanici", temel[p_kod]["maks_kullanici"]))
                        temel[p_kod]["maks_arac"] = int(p_deger.get("maks_arac", temel[p_kod]["maks_arac"]))
                        if isinstance(p_deger.get("moduller"), list):
                            temel[p_kod]["moduller"] = [str(m) for m in p_deger["moduller"]]
    except Exception:
        pass
    return temel


def paket_tanimlarini_kaydet(guncel_paketler: Dict[str, Dict[str, Any]]) -> Tuple[bool, str]:
    """Düzenlenen paket içeriklerini ve ücretlerini Supabase'e kaydeder."""
    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış."

    istek_basliklari = dict(basliklar)
    istek_basliklari["Prefer"] = "resolution=merge-duplicates,return=representation"

    try:
        resp = requests.post(
            f"{url}/rest/v1/asevi_veritabani",
            headers=istek_basliklari,
            json={"id": "saas_paket_ayarlari", "veri": guncel_paketler},
            timeout=10,
        )
        if resp.status_code in (200, 201):
            return True, "Paket içerikleri ve ücretleri başarıyla güncellendi."
        return False, f"Paket ayarları kaydedilemedi (HTTP {resp.status_code})."
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"


def kurumlar_getir() -> List[Dict[str, Any]]:
    """Supabase'deki tüm kayıtlı kurumları listeler; erişim yoksa varsayılan kurumu döner."""
    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return [_varsayilan_ana_kurum()]

    try:
        resp = requests.get(
            f"{url}/rest/v1/kurumlar?select=*&order=olusturma_tarihi.desc",
            headers=basliklar,
            timeout=10,
        )
        if resp.status_code == 200:
            veri = resp.json()
            if isinstance(veri, list) and veri:
                return veri
    except Exception:
        pass
    return [_varsayilan_ana_kurum()]


def lisanslar_getir() -> List[Dict[str, Any]]:
    """Supabase'deki tüm lisans kayıtlarını listeler."""
    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return [_varsayilan_ana_lisans()]

    try:
        resp = requests.get(
            f"{url}/rest/v1/lisanslar?select=*&order=bitis_tarihi.desc",
            headers=basliklar,
            timeout=10,
        )
        if resp.status_code == 200:
            veri = resp.json()
            if isinstance(veri, list) and veri:
                return veri
    except Exception:
        pass
    return [_varsayilan_ana_lisans()]


def kurum_aktif_lisans_getir(kurum_id: str) -> Optional[Dict[str, Any]]:
    """Belirtilen kurum_id için en güncel lisans kaydını getirir."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    tum_lisanslar = lisanslar_getir()
    kurum_lisanslari = [
        kayit
        for kayit in tum_lisanslar
        if isinstance(kayit, dict) and kurum_kodu_temizle(kayit.get("kurum_id", "")) == temiz_id
    ]
    if not kurum_lisanslari:
        if temiz_id == "aziziye-asevi":
            return _varsayilan_ana_lisans()
        return None

    kurum_lisanslari.sort(
        key=lambda x: (
            1 if str(x.get("durum")) == "Aktif" else 0,
            str(x.get("bitis_tarihi") or ""),
        ),
        reverse=True,
    )
    return kurum_lisanslari[0]


def kurum_kaydet(
    kurum_id: str,
    kurum_adi: str,
    alt_baslik: str = "Stok, Depo & Mutfak Yönetim Sistemi",
    yetkili_ad_soyad: str = "",
    yetkili_eposta: str = "",
    yetkili_telefon: str = "",
    vergi_no: str = "",
) -> Tuple[bool, str]:
    """Yeni müşteri kurumunu Supabase kurumlar tablosuna kaydeder veya günceller."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    temiz_ad = str(kurum_adi or "").strip()
    if not temiz_ad:
        return False, "Kurum adı boş bırakılamaz."

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış."

    kayit = {
        "kurum_id": temiz_id,
        "kurum_adi": temiz_ad,
        "alt_baslik": str(alt_baslik or "Stok, Depo & Mutfak Yönetim Sistemi").strip(),
        "yetkili_ad_soyad": str(yetkili_ad_soyad or "").strip(),
        "yetkili_eposta": str(yetkili_eposta or "").strip(),
        "yetkili_telefon": str(yetkili_telefon or "").strip(),
        "vergi_no": str(vergi_no or "").strip(),
        "durum": "Aktif",
    }
    istek_basliklari = dict(basliklar)
    istek_basliklari["Prefer"] = "resolution=merge-duplicates,return=representation"

    try:
        resp = requests.post(
            f"{url}/rest/v1/kurumlar",
            headers=istek_basliklari,
            json=kayit,
            timeout=10,
        )
        if resp.status_code in (200, 201):
            return True, f"'{temiz_ad}' ({temiz_id}) kurumu kaydedildi."
        return False, f"Kurum kaydı başarısız (HTTP {resp.status_code}): {resp.text[:160]}"
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"


def lisans_olustur_ve_kaydet(
    kurum_id: str,
    paket_tipi: str = "Profesyonel",
    periyot: str = "Yillik",
    baslangic_tarihi: Optional[datetime.date] = None,
    notlar: str = "",
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Kurum için imzalı lisans anahtarı üretir ve Supabase lisanslar tablosuna yazar."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    guncel_paketler = paket_tanimlarini_getir()
    paket_bilgi = guncel_paketler.get(paket_tipi, guncel_paketler["Profesyonel"])
    bas_dt = baslangic_tarihi or datetime.date.today()
    bitis_dt = bitis_tarihi_hesapla(bas_dt, periyot=periyot)
    yeni_anahtar = lisans_anahtari_uret(temiz_id, paket_tipi=paket_tipi, periyot=periyot)

    kayit = {
        "kurum_id": temiz_id,
        "lisans_anahtari": yeni_anahtar,
        "paket_tipi": paket_tipi,
        "periyot": periyot,
        "baslangic_tarihi": bas_dt.strftime("%Y-%m-%d"),
        "bitis_tarihi": bitis_dt.strftime("%Y-%m-%d"),
        "maks_kullanici": int(paket_bilgi["maks_kullanici"]),
        "maks_arac": int(paket_bilgi["maks_arac"]),
        "durum": "Aktif",
        "notlar": str(notlar or "").strip(),
    }

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış.", kayit

    istek_basliklari = dict(basliklar)
    istek_basliklari["Prefer"] = "return=representation"

    try:
        resp = requests.post(
            f"{url}/rest/v1/lisanslar",
            headers=istek_basliklari,
            json=kayit,
            timeout=10,
        )
        if resp.status_code in (200, 201):
            donen = resp.json()
            kaydedilen = donen[0] if isinstance(donen, list) and donen else kayit
            return True, f"Lisans üretildi: {yeni_anahtar}", kaydedilen
        return False, f"Lisans kaydı başarısız (HTTP {resp.status_code}): {resp.text[:160]}", None
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}", None


def lisans_guncelle(
    lisans_id: str,
    yeni_durum: Optional[str] = None,
    yeni_bitis_tarihi: Optional[datetime.date] = None,
    yeni_paket_tipi: Optional[str] = None,
) -> Tuple[bool, str]:
    """Mevcut bir lisans kaydının durumunu, bitiş tarihini veya paketini günceller."""
    if not lisans_id:
        return False, "Lisans kimliği belirtilmedi."

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış."

    guncel_paketler = paket_tanimlarini_getir()
    guncel_alanlar: Dict[str, Any] = {
        "guncelleme_tarihi": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
    if yeni_durum:
        guncel_alanlar["durum"] = str(yeni_durum).strip()
    if yeni_bitis_tarihi:
        guncel_alanlar["bitis_tarihi"] = yeni_bitis_tarihi.strftime("%Y-%m-%d")
    if yeni_paket_tipi and yeni_paket_tipi in guncel_paketler:
        paket_bilgi = guncel_paketler[yeni_paket_tipi]
        guncel_alanlar["paket_tipi"] = yeni_paket_tipi
        guncel_alanlar["maks_kullanici"] = int(paket_bilgi["maks_kullanici"])
        guncel_alanlar["maks_arac"] = int(paket_bilgi["maks_arac"])

    try:
        resp = requests.patch(
            f"{url}/rest/v1/lisanslar?id=eq.{lisans_id}",
            headers=basliklar,
            json=guncel_alanlar,
            timeout=10,
        )
        if resp.status_code in (200, 204):
            return True, "Lisans kaydı güncellendi."
        return False, f"Güncelleme başarısız (HTTP {resp.status_code}): {resp.text[:160]}"
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"
