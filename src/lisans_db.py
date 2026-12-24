# src/lisans_db.py
import datetime
import html
import os
import secrets
import smtplib
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple
import requests

from src.cekirdek import sifre_hashle_yeni
from src.lisans_yonetimi import (
    PAKET_TANIMLARI,
    bitis_tarihi_hesapla,
    kurum_kodu_temizle,
    lisans_anahtari_uret,
)
from src.smtp_utils import smtp_gonder

from src.yerel_db import (
    yerel_db_aktif_mi,
    yerel_ham_oku,
    yerel_kurum_kaydet,
    yerel_kurumlar_getir,
    yerel_lisans_guncelle,
    yerel_lisans_kaydet,
    yerel_lisanslar_getir,
    yerel_onceki_lisanslari_pasife_cek,
    yerel_upsert_kayit,
)

MODUL_ETIKETLERI: Dict[str, str] = {
    # Genel Bakış & Sistem Özellikleri
    "sayfa_dashboard": "Kurumsal Dashboard & Özet",
    "sayfa_kullanici_ayarlari": "Kullanıcı Ayarları & Yedekleme",
    "otomatik_rapor": "Otomatik Günlük/Haftalık/Aylık E-Posta Raporları",
    "alan_maskeleme": "KVKK / Hassas Alan Maskeleme Yetkileri",
    # Depo & Stok Yönetimi
    "sayfa_guncel_stok": "Güncel Stok Durumu",
    "sayfa_mal_alimi": "Yeni Mal Alımı / Fatura Ekle",
    "sayfa_qr_sarfiyat": "QR Kod ile Hızlı Sarfiyat",
    "sayfa_urun_sil_duzenle": "Ürün Sil / Düzenle",
    "sayfa_fire_zayiat": "Fire / Zayiat Girişi",
    "sayfa_toplu_sarfiyat": "Toplu Stok Düşümü & Sarfiyat",
    "sayfa_birim_fiyat": "Ürün Birim Fiyatları & Ay Analizi",
    "sayfa_depo_yonetimi": "Depo Yönetimi",
    "sayfa_demirbas_yonetimi": "Demirbaş Yönetimi",
    "sayfa_tedarikci_rehberi": "Tedarikçi ve Firma Rehberi",
    # Üretim & Mutfak
    "sayfa_gunluk_uretim": "Günlük Yemek Üretimi & Maliyet Raporu",
    "sayfa_yemek_receteleri": "Hazır Yemek Reçeteleri",
    "sayfa_haftalik_menu": "Haftalık Menü Planlama",
    "sayfa_gida_guvenligi": "Gıda Güvenliği & Şahit Numune",
    "sayfa_kalori_hesaplama": "Kalori Hesaplama Aracı",
    # Sosyal & İnsan Kaynakları
    "sayfa_ihtiyac_dagitim": "İhtiyaç Sahibi & Yemek Dağıtım Takibi",
    "sayfa_barkod_etiket": "Barkod & Etiket Merkezi",
    "sayfa_arac_sefer": "Sıcak Yemek Dağıtım Araç ve Sefer Takibi",
    "sayfa_rota_teslimat": "Rota & Teslimat Takibi",
    "sayfa_personel_takip": "Personel & Çalışma Süresi Takibi",
    "sayfa_pdks_qr": "QR Kodlu PDKS Takibi (Giriş/Çıkış & Konum)",
    # Raporlama & Analiz
    "sayfa_gun_sonu_ozeti": "Gün Sonu Yönetici Özeti",
    "sayfa_operasyonel_analiz": "Operasyonel Analiz ve Uç Değer Raporları",
    "sayfa_kullanim_takibi": "Kullanım Takibi",
    "sayfa_denetim_izi": "Denetim İzi (Audit Log)",
    "sayfa_sabah_brifingi": "Kritik Uyarı Merkezi & Sabah Brifingi",
    "sayfa_kapsamli_envanter": "Kapsamlı Envanter ve Hareket Raporu",
}

PAKET_MODUL_GRUPLARI: Dict[str, List[str]] = {
    "🏠 Genel Bakış": [
        "sayfa_dashboard",
    ],
    "📦 Depo & Stok Yönetimi": [
        "sayfa_guncel_stok",
        "sayfa_mal_alimi",
        "sayfa_urun_sil_duzenle",
        "sayfa_fire_zayiat",
        "sayfa_depo_yonetimi",
    ],
    "🛠️ Demirbaş Yönetimi": [
        "sayfa_demirbas_yonetimi",
    ],
    "🏢 Tedarikçi ve Firma Yönetimi": [
        "sayfa_tedarikci_rehberi",
    ],
    "🍲 Üretim & Mutfak": [
        "sayfa_gunluk_uretim",
        "sayfa_yemek_receteleri",
        "sayfa_haftalik_menu",
        "sayfa_gida_guvenligi",
        "sayfa_qr_sarfiyat",
        "sayfa_toplu_sarfiyat",
    ],
    "🔥 Kalori Hesaplama Aracı": [
        "sayfa_kalori_hesaplama",
    ],
    "👥 Sosyal & İnsan Kaynakları": [
        "sayfa_ihtiyac_dagitim",
    ],
    "🏷️ Barkod & Etiket Merkezi": [
        "sayfa_barkod_etiket",
    ],
    "🪪 Personel ve PDKS Yönetimi": [
        "sayfa_personel_takip",
        "sayfa_pdks_qr",
    ],
    "🚐 Araç ve Rota Takibi Yönetimi": [
        "sayfa_arac_sefer",
        "sayfa_rota_teslimat",
    ],
    "📈 Raporlama & Analiz": [
        "sayfa_gun_sonu_ozeti",
        "sayfa_operasyonel_analiz",
        "sayfa_kullanim_takibi",
        "sayfa_denetim_izi",
        "sayfa_kapsamli_envanter",
        "sayfa_birim_fiyat",
    ],
    "🌅 Kritik Uyarı Merkezi & Sabah Brifingi": [
        "sayfa_sabah_brifingi",
    ],
    "⚙️ Sistem Ayarları & Özellikler": [
        "sayfa_kullanici_ayarlari",
        "otomatik_rapor",
        "alan_maskeleme",
    ],
}

def _secret_deger_oku(anahtar: str, varsayilan: str = "") -> str:
    """Önce Streamlit secrets.toml'dan, yoksa ortam değişkeninden değer okur."""
    try:
        import streamlit as st

        if hasattr(st, "secrets") and anahtar in st.secrets:
            val = st.secrets[anahtar]
            if val is not None and str(val).strip() != "":
                return str(val).strip()
    except Exception:
        pass
    env_val = os.getenv(anahtar, "")
    return str(env_val).strip() if str(env_val).strip() != "" else varsayilan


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


def _ana_yonetici_ortami_mi() -> bool:
    """Yalnızca ana sistem yöneticisi (Supabase, özel imzalama anahtarı veya test) ortamında True döner."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return True
    if _secret_deger_oku("SEFAASEVI_LISANS_IMZALAMA_OZEL_ANAHTAR", ""):
        return True
    if _secret_deger_oku("SUPABASE_URL", "") and _secret_deger_oku("SUPABASE_KEY", ""):
        return True
    return False

def _varsayilan_ana_lisans() -> Dict[str, Any]:
    bugun = datetime.date.today()
    if not _ana_yonetici_ortami_mi():
        return {
            "id": "master-aziziye-pasif",
            "kurum_id": "aziziye-asevi",
            "lisans_anahtari": "GECERSIZ-YEREL-KOPYA",
            "paket_tipi": "Yok",
            "periyot": "Yillik",
            "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
            "bitis_tarihi": (bugun - datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
            "maks_kullanici": 1,
            "maks_arac": 0,
            "durum": "Pasif",
            "notlar": "Yetkisiz yerel aziziye-asevi kopyası engellendi.",
        }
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


def _tarih_cevir(deger: Any, varsayilan: Optional[datetime.date] = None) -> datetime.date:
    """Farklı formatlardaki tarih değerlerini güvenli şekilde datetime.date nesnesine çevirir."""
    fallback = varsayilan or datetime.date.today()
    if isinstance(deger, datetime.datetime):
        return deger.date()
    if isinstance(deger, datetime.date):
        return deger
    if deger:
        try:
            return datetime.datetime.strptime(str(deger)[:10], "%Y-%m-%d").date()
        except Exception:
            pass
    return fallback


def kurum_kaydi_getir(kurum_id: str) -> Optional[Dict[str, Any]]:
    """Belirtilen kurum_id için kurum kaydını döndürür."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    if temiz_id == "aziziye-asevi":
        varsayilan = _varsayilan_ana_kurum()
        for k in kurumlar_getir():
            if isinstance(k, dict) and kurum_kodu_temizle(k.get("kurum_id", "")) == temiz_id:
                merged = dict(varsayilan)
                merged.update({kk: vv for kk, vv in k.items() if vv not in (None, "")})
                return merged
        return varsayilan

    for k in kurumlar_getir():
        if isinstance(k, dict) and kurum_kodu_temizle(k.get("kurum_id", "")) == temiz_id:
            return k
    return None


def kurum_kullanici_kayit_anahtari(kurum_id: str) -> str:
    """Kuruma özel kullanıcı yetkileri depolama anahtarını üretir."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    if temiz_id == "aziziye-asevi":
        return "kullanici_yetkileri"
    return f"kurum_kullanicilari_{temiz_id}"


def kurum_kullanicilarini_yukle(kurum_id: str) -> Dict[str, Any]:
    """Belirtilen kurumun kullanıcı sözlüğünü okur."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    kayit_anahtari = kurum_kullanici_kayit_anahtari(temiz_id)
    if yerel_db_aktif_mi():
        durum, veri = yerel_ham_oku(kayit_anahtari)
        if durum == "ok" and isinstance(veri, dict):
            return dict(veri)
        return {}

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return {}
    try:
        resp = requests.get(
            f"{url}/rest/v1/asevi_veritabani",
            headers=basliklar,
            params={"id": f"eq.{kayit_anahtari}", "select": "veri"},
            timeout=10,
        )
        if resp.status_code == 200:
            satirlar = resp.json()
            if isinstance(satirlar, list) and satirlar and isinstance(satirlar[0].get("veri"), dict):
                return dict(satirlar[0]["veri"])
    except Exception:
        pass
    return {}


def kurum_kullanicilarini_kaydet(kurum_id: str, kullanici_sozlugu: Dict[str, Any]) -> Tuple[bool, str]:
    """Belirtilen kurumun kullanıcı sözlüğünü yazar."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    kayit_anahtari = kurum_kullanici_kayit_anahtari(temiz_id)
    if yerel_db_aktif_mi():
        ok, sonuc = yerel_upsert_kayit(kayit_anahtari, kullanici_sozlugu)
        if ok:
            return True, "Kurum kullanıcıları yerel veritabanına kaydedildi."
        return False, str(sonuc)

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış."

    istek_basliklari = dict(basliklar)
    istek_basliklari["Prefer"] = "resolution=merge-duplicates,return=representation"
    try:
        resp = requests.post(
            f"{url}/rest/v1/asevi_veritabani",
            headers=istek_basliklari,
            json={"id": kayit_anahtari, "veri": kullanici_sozlugu},
            timeout=10,
        )
        if resp.status_code in (200, 201):
            return True, "Kurum kullanıcıları kaydedildi."
        return False, f"Kullanıcı kaydı başarısız (HTTP {resp.status_code})."
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"


def guclu_gecici_sifre_uret(uzunluk: int = 12) -> str:
    """Şifre politikasına (en az 10 karakter, harf ve rakam) uyumlu parola üretir."""
    harfler = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    rakamlar = "23456789"
    ozel = "!@#$"
    parcalar = [
        secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ"),
        secrets.choice("abcdefghijkmnopqrstuvwxyz"),
        secrets.choice(rakamlar),
        secrets.choice(ozel),
    ]
    havuz = harfler + rakamlar + ozel
    hedef_uzunluk = max(10, int(uzunluk))
    while len(parcalar) < hedef_uzunluk:
        parcalar.append(secrets.choice(havuz))
    secrets.SystemRandom().shuffle(parcalar)
    return "".join(parcalar)


def kurum_ilk_yonetici_olustur(
    kurum_id: str,
    kurum_adi: str = "",
    yetkili_ad_soyad: str = "",
    yetkili_eposta: str = "",
    kullanici_adi: str = "admin",
) -> Tuple[bool, str, Dict[str, str]]:
    """
    Lisans oluşturma sonrasında yeni kurum için ilk yönetici hesabını oluşturur.
    Geçici şifre teslim amacıyla döndürülür; veritabanında scrypt hash saklanır.
    """
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    temiz_kullanici = str(kullanici_adi or "admin").strip().lower() or "admin"
    gecici_sifre = guclu_gecici_sifre_uret(12)

    mevcut_kullanicilar = kurum_kullanicilarini_yukle(temiz_kurum)
    if temiz_kullanici not in mevcut_kullanicilar:
        mevcut_kullanicilar[temiz_kullanici] = {
            "sifre": sifre_hashle_yeni(gecici_sifre),
            "tip": "admin",
            "rol": "Admin",
            "ad_soyad": str(yetkili_ad_soyad or kurum_adi or temiz_kurum).strip(),
            "eposta": str(yetkili_eposta or "").strip(),
            "yasakli_menuler": [],
            "maskeli_alanlar": [],
            "salt_okunur": False,
            "sifre_degistirilmeli": True,
        }
        kaydedildi, mesaj = kurum_kullanicilarini_kaydet(temiz_kurum, mevcut_kullanicilar)
        if not kaydedildi:
            return False, mesaj, {
                "kurum_id": temiz_kurum,
                "kullanici_adi": temiz_kullanici,
                "gecici_sifre": gecici_sifre,
                "yeni_olusturuldu": "0",
            }
        return True, "İlk kurum yöneticisi hesabı oluşturuldu.", {
            "kurum_id": temiz_kurum,
            "kullanici_adi": temiz_kullanici,
            "gecici_sifre": gecici_sifre,
            "yeni_olusturuldu": "1",
        }

    return True, "Kurum yöneticisi hesabı zaten mevcut.", {
        "kurum_id": temiz_kurum,
        "kullanici_adi": temiz_kullanici,
        "gecici_sifre": "",
        "yeni_olusturuldu": "0",
    }


def _smtp_ayarlari_yukle(alici_eposta: str) -> Optional[Dict[str, Any]]:
    """SMTP bilgilerini secrets.toml (veya ortam değişkenleri) üzerinden okur."""
    sender = _secret_deger_oku("MAIL_SENDER", "")
    password = _secret_deger_oku("MAIL_PASSWORD", "")
    server = _secret_deger_oku("MAIL_SERVER", "smtp.gmail.com")
    port_str = _secret_deger_oku("MAIL_PORT", "587")
    alici = str(alici_eposta or "").strip()
    if not sender or not password or not alici:
        return None
    try:
        port = int(port_str)
    except Exception:
        port = 587
    return {
        "MAIL_SENDER": sender,
        "MAIL_PASSWORD": password,
        "MAIL_RECIPIENT": alici,
        "MAIL_SERVER": server,
        "MAIL_PORT": port,
    }


def lisans_ve_urun_bilgilendirme_maili_gonder(
    kurum_id: str,
    kurum_adi: str,
    yetkili_ad_soyad: str,
    yetkili_eposta: str,
    lisans_kaydi: Dict[str, Any],
    yonetici_bilgisi: Optional[Dict[str, str]] = None,
    paket_bilgisi: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, str]:
    """
    Lisans satışı sonrasında lisans bilgileriyle birlikte ürün, giriş ve ilk yönetici
    bilgilerini yetkili e-posta adresine gönderir.
    """
    alici = str(yetkili_eposta or "").strip()
    if not alici or "@" not in alici:
        return False, "Yetkili e-posta adresi girilmediği için bilgilendirme maili gönderilmedi."

    ayarlar = _smtp_ayarlari_yukle(alici)
    if not ayarlar:
        return False, "secrets.toml içinde MAIL_SENDER / MAIL_PASSWORD ayarlanmadığı için mail gönderilemedi."

    paket_harita = paket_bilgisi or paket_tanimlarini_getir().get(
        str(lisans_kaydi.get("paket_tipi") or "Profesyonel"),
        PAKET_TANIMLARI["Profesyonel"],
    )
    app_url = _secret_deger_oku("APP_URL", "https://aziziyeasevitakip.streamlit.app")
    urun_adi = _secret_deger_oku("URUN_ADI", "sefaasevi — Kurumsal Aşevi, Stok & Mutfak Yönetim Sistemi")
    destek_eposta = _secret_deger_oku("DESTEK_EPOSTA", ayarlar["MAIL_SENDER"])
    destek_telefon = _secret_deger_oku("DESTEK_TELEFON", "")

    temiz_kurum = html.escape(kurum_kodu_temizle(kurum_id))
    temiz_kurum_adi = html.escape(str(kurum_adi or temiz_kurum))
    temiz_yetkili = html.escape(str(yetkili_ad_soyad or "Değerli Yöneticimiz"))
    lisans_anahtari = html.escape(str(lisans_kaydi.get("lisans_anahtari") or ""))
    paket_adi = html.escape(str(paket_harita.get("gorunen_ad") or lisans_kaydi.get("paket_tipi") or "Profesyonel"))
    periyot = html.escape(str(lisans_kaydi.get("periyot") or "Yillik"))
    baslangic_tarihi = html.escape(str(lisans_kaydi.get("baslangic_tarihi") or ""))
    bitis_tarihi = html.escape(str(lisans_kaydi.get("bitis_tarihi") or ""))
    maks_kullanici = int(lisans_kaydi.get("maks_kullanici") or paket_harita.get("maks_kullanici") or 10)
    maks_arac = int(lisans_kaydi.get("maks_arac") or paket_harita.get("maks_arac") or 0)
    moduller_liste = [
        html.escape(MODUL_ETIKETLERI.get(m, m))
        for m in paket_harita.get("moduller", [])
    ]
    moduller_html = "".join(f"<li style='margin-bottom:4px;'>{m}</li>" for m in moduller_liste) or "<li>Temel Stok &amp; Mutfak Modülleri</li>"

    y_bilgi = yonetici_bilgisi or {}
    y_kullanici = html.escape(str(y_bilgi.get("kullanici_adi") or "admin"))
    y_sifre_raw = str(y_bilgi.get("gecici_sifre") or "").strip()
    if y_sifre_raw:
        sifre_satiri_html = (
            f"<tr><td style='padding:6px 0;color:#475569;'><strong>Geçici Yönetici Şifresi:</strong></td>"
            f"<td style='padding:6px 0;color:#0f172a;'><code>{html.escape(y_sifre_raw)}</code> "
            f"<span style='color:#b45309;font-size:12px;'>(İlk girişte değiştirmeniz zorunludur)</span></td></tr>"
        )
    else:
        sifre_satiri_html = (
            "<tr><td style='padding:6px 0;color:#475569;'><strong>Yönetici Şifresi:</strong></td>"
            "<td style='padding:6px 0;color:#0f172a;'>Mevcut tanımlı şifrenizle giriş yapabilirsiniz.</td></tr>"
        )

    destek_satiri = f"E-posta: {html.escape(destek_eposta)}"
    if destek_telefon:
        destek_satiri += f" | Telefon: {html.escape(destek_telefon)}"

    konu = f"[{temiz_kurum_adi}] Lisans Aktivasyonu, Ürün & Giriş Bilgileri"
    html_icerik = f"""
    <div style="font-family:Segoe UI,Arial,sans-serif;max-width:640px;margin:0 auto;padding:24px;border:1px solid #e2e8f0;border-radius:12px;background:#ffffff;color:#0f172a;">
        <h2 style="margin:0 0 8px 0;color:#047857;">{html.escape(urun_adi)}</h2>
        <p style="margin:0 0 18px 0;color:#334155;">Sayın <strong>{temiz_yetkili}</strong>, <strong>{temiz_kurum_adi}</strong> kurumu için lisansınız aktif edilmiştir.</p>

        <h3 style="margin:16px 0 8px 0;font-size:15px;color:#0f172a;border-bottom:1px solid #e2e8f0;padding-bottom:6px;">1. Lisans ve Paket Bilgileri</h3>
        <table style="width:100%;border-collapse:collapse;font-size:14px;">
            <tr><td style="padding:5px 0;color:#475569;width:210px;"><strong>Kurum Adı:</strong></td><td style="padding:5px 0;">{temiz_kurum_adi}</td></tr>
            <tr><td style="padding:5px 0;color:#475569;"><strong>Kurum Kodu:</strong></td><td style="padding:5px 0;"><code>{temiz_kurum}</code></td></tr>
            <tr><td style="padding:5px 0;color:#475569;"><strong>Lisans Anahtarı:</strong></td><td style="padding:5px 0;"><code>{lisans_anahtari}</code></td></tr>
            <tr><td style="padding:5px 0;color:#475569;"><strong>Paket &amp; Periyot:</strong></td><td style="padding:5px 0;">{paket_adi} ({periyot})</td></tr>
            <tr><td style="padding:5px 0;color:#475569;"><strong>Geçerlilik Süresi:</strong></td><td style="padding:5px 0;">{baslangic_tarihi} &rarr; {bitis_tarihi}</td></tr>
            <tr><td style="padding:5px 0;color:#475569;"><strong>Kullanıcı / Araç Limiti:</strong></td><td style="padding:5px 0;">{maks_kullanici} Kullanıcı / {maks_arac} Araç</td></tr>
        </table>

        <h3 style="margin:18px 0 8px 0;font-size:15px;color:#0f172a;border-bottom:1px solid #e2e8f0;padding-bottom:6px;">2. Uygulama Giriş ve İlk Yönetici Bilgileri</h3>
        <table style="width:100%;border-collapse:collapse;font-size:14px;">
            <tr><td style="padding:6px 0;color:#475569;width:210px;"><strong>Uygulama Giriş Adresi:</strong></td><td style="padding:6px 0;"><a href="{html.escape(app_url)}">{html.escape(app_url)}</a></td></tr>
            <tr><td style="padding:6px 0;color:#475569;"><strong>Girişte Kurum Kodu:</strong></td><td style="padding:6px 0;"><code>{temiz_kurum}</code></td></tr>
            <tr><td style="padding:6px 0;color:#475569;"><strong>Yönetici Kullanıcı Adı:</strong></td><td style="padding:6px 0;"><code>{y_kullanici}</code></td></tr>
            {sifre_satiri_html}
        </table>

        <h3 style="margin:18px 0 8px 0;font-size:15px;color:#0f172a;border-bottom:1px solid #e2e8f0;padding-bottom:6px;">3. Paket Kapsamındaki Modüller</h3>
        <ul style="margin:6px 0 16px 18px;padding:0;font-size:14px;color:#334155;">
            {moduller_html}
        </ul>

        <h3 style="margin:18px 0 8px 0;font-size:15px;color:#0f172a;border-bottom:1px solid #e2e8f0;padding-bottom:6px;">4. İlk Adımlar</h3>
        <ol style="margin:6px 0 16px 18px;padding:0;font-size:14px;color:#334155;">
            <li style="margin-bottom:4px;">Uygulama bağlantısına girin ve <strong>Kurum Kodu</strong> alanına <code>{temiz_kurum}</code> yazın.</li>
            <li style="margin-bottom:4px;">Yönetici kullanıcı adınız ve şifrenizle oturum açıp yeni şifrenizi belirleyin.</li>
            <li style="margin-bottom:4px;"><strong>Kullanıcı Ayarları &rarr; Kullanıcılar</strong> sekmesinden mutfak, depo ve dağıtım personeli hesaplarınızı tanımlayın.</li>
            <li>Depoları, mal alımlarını, yemek reçetelerini ve günlük üretim/dağıtım kayıtlarını girmeye başlayın.</li>
        </ol>

        <p style="margin:16px 0 0 0;padding-top:12px;border-top:1px solid #e2e8f0;font-size:12px;color:#64748b;">
            Destek Bilgileri: {destek_satiri}
        </p>
    </div>
    """
    return smtp_gonder(konu, html_icerik, ayarlar, smtplib.SMTP)


def _paket_sozlugu_birlestir(temel: Dict[str, Dict[str, Any]], kayitli: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    for p_kod, p_deger in kayitli.items():
        if p_kod in temel and isinstance(p_deger, dict):
            temel[p_kod]["gorunen_ad"] = str(p_deger.get("gorunen_ad") or temel[p_kod]["gorunen_ad"])
            temel[p_kod]["aylik_fiyat_tl"] = float(p_deger.get("aylik_fiyat_tl", temel[p_kod]["aylik_fiyat_tl"]))
            temel[p_kod]["yillik_fiyat_tl"] = float(p_deger.get("yillik_fiyat_tl", temel[p_kod]["yillik_fiyat_tl"]))
            temel[p_kod]["maks_kullanici"] = int(p_deger.get("maks_kullanici", temel[p_kod]["maks_kullanici"]))
            temel[p_kod]["maks_arac"] = int(p_deger.get("maks_arac", temel[p_kod]["maks_arac"]))
            if isinstance(p_deger.get("moduller"), list):
                temel[p_kod]["moduller"] = [str(m) for m in p_deger["moduller"]]
    return temel


def paket_tanimlarini_getir() -> Dict[str, Dict[str, Any]]:
    """Kayıtlı özel paket ayarları varsa okur, yoksa varsayılan PAKET_TANIMLARI döner."""
    temel = {k: dict(v, moduller=list(v.get("moduller", []))) for k, v in PAKET_TANIMLARI.items()}
    if yerel_db_aktif_mi():
        durum, veri = yerel_ham_oku("saas_paket_ayarlari")
        if durum == "ok" and isinstance(veri, dict):
            return _paket_sozlugu_birlestir(temel, veri)
        return temel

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
                return _paket_sozlugu_birlestir(temel, satirlar[0]["veri"])
    except Exception:
        pass
    return temel


def paket_tanimlarini_kaydet(guncel_paketler: Dict[str, Dict[str, Any]]) -> Tuple[bool, str]:
    """Düzenlenen paket içeriklerini ve ücretlerini kaydeder."""
    if yerel_db_aktif_mi():
        ok, sonuc = yerel_upsert_kayit("saas_paket_ayarlari", guncel_paketler)
        if ok:
            return True, "Paket içerikleri ve ücretleri başarıyla güncellendi."
        return False, str(sonuc)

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
    """Tüm kayıtlı kurumları listeler; erişim yoksa varsayılan kurumu döner."""
    if yerel_db_aktif_mi():
        veri = yerel_kurumlar_getir()
        return veri if veri else [_varsayilan_ana_kurum()]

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
    """Tüm lisans kayıtlarını listeler."""
    if yerel_db_aktif_mi():
        veri = yerel_lisanslar_getir()
        return veri if veri else [_varsayilan_ana_lisans()]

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
    from src.lisans_yonetimi import _yerel_lisans_dogrulama_bilgisi

    yerel_bilgi = _yerel_lisans_dogrulama_bilgisi(kurum_id)
    if yerel_bilgi is not None:
        return {
            "kurum_id": kurum_kodu_temizle(kurum_id),
            "lisans_anahtari": f"YEREL-{str(kurum_id).upper()}-AKTIF",
            "paket_tipi": yerel_bilgi.get("paket_tipi", "Kurumsal"),
            "paket_adi": yerel_bilgi.get("paket_tipi", "Kurumsal"),
            "durum": "Aktif" if yerel_bilgi.get("gecerli") else "Pasif",
            "bitis_tarihi": yerel_bilgi.get("bitis_tarihi", ""),
            "maks_kullanici": yerel_bilgi.get("maks_kullanici"),
            "maks_arac": yerel_bilgi.get("maks_arac"),
            "moduller": yerel_bilgi.get("moduller"),
        }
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
    """Yeni müşteri kurumunu kurumlar tablosuna kaydeder veya günceller."""
    temiz_id = kurum_kodu_temizle(kurum_id)
    temiz_ad = str(kurum_adi or "").strip()
    if not temiz_ad:
        return False, "Kurum adı boş bırakılamaz."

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

    if yerel_db_aktif_mi():
        if yerel_kurum_kaydet(kayit):
            return True, f"'{temiz_ad}' ({temiz_id}) kurumu kaydedildi."
        return False, "Yerel veritabanına kurum kaydı başarısız oldu."

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış."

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


def demo_kurum_ve_lisans_hazirla(
    kurum_adi: str,
    kurum_id: Optional[str] = None,
    yetkili_ad_soyad: str = "",
    yetkili_eposta: str = "",
    bitis_tarihi: Optional[Any] = None,
    gecerlilik_gun: int = 3,
    demo_kodu: str = "",
    paket_tipi: str = "Profesyonel",
) -> Tuple[bool, str, str]:
    """
    Demo talebi onaylandığında veya demo kodu kullanıldığında ilgili kurumun
    `kurumlar` ve `lisanslar` kayıtlarını otomatik ve kalıcı şekilde oluşturur/günceller.
    Döndürür: (basarili_mi, mesaj, temiz_kurum_id)
    """
    ad = str(kurum_adi or "").strip() or str(kurum_id or "").strip() or "Demo Kurum"
    temiz_id = kurum_kodu_temizle(kurum_id or ad)
    bugun = datetime.date.today()
    bitis_dt = _tarih_cevir(bitis_tarihi, bugun + datetime.timedelta(days=max(1, int(gecerlilik_gun or 3))))
    if bitis_dt < bugun:
        bitis_dt = bugun + datetime.timedelta(days=max(1, int(gecerlilik_gun or 3)))

    k_ok, k_mesaj = kurum_kaydet(
        kurum_id=temiz_id,
        kurum_adi=ad,
        alt_baslik=f"{ad} — Demo Ortamı",
        yetkili_ad_soyad=yetkili_ad_soyad,
        yetkili_eposta=yetkili_eposta,
    )
    if not k_ok:
        return False, k_mesaj, temiz_id

    guncel_paketler = paket_tanimlarini_getir()
    paket_bilgi = guncel_paketler.get(paket_tipi, PAKET_TANIMLARI["Profesyonel"])
    anahtar_degeri = str(demo_kodu or "").strip().upper() or lisans_anahtari_uret(temiz_id, paket_tipi=paket_tipi, periyot="Aylik")
    not_metni = f"Demo erişim kodu ({anahtar_degeri}) için otomatik tanımlandı."

    mevcut_lisanslar = [
        k for k in lisanslar_getir()
        if isinstance(k, dict) and kurum_kodu_temizle(k.get("kurum_id", "")) == temiz_id
    ]
    mevcut_lisanslar.sort(
        key=lambda x: (
            1 if str(x.get("durum")) == "Aktif" else 0,
            str(x.get("bitis_tarihi") or ""),
        ),
        reverse=True,
    )

    if yerel_db_aktif_mi():
        if mevcut_lisanslar and mevcut_lisanslar[0].get("id"):
            guncel_payload = {
                "lisans_anahtari": anahtar_degeri,
                "paket_tipi": paket_tipi,
                "periyot": "Demo",
                "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
                "bitis_tarihi": bitis_dt.strftime("%Y-%m-%d"),
                "maks_kullanici": int(paket_bilgi.get("maks_kullanici", 10)),
                "maks_arac": int(paket_bilgi.get("maks_arac", 3)),
                "durum": "Aktif",
                "notlar": not_metni,
                "guncelleme_tarihi": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            if yerel_lisans_guncelle(str(mevcut_lisanslar[0]["id"]).strip(), guncel_payload):
                return True, f"Demo kurumu ({temiz_id}) ve lisansı ({bitis_dt.strftime('%Y-%m-%d')}) hazırlandı.", temiz_id
            return False, "Yerel demo lisansı güncellenemedi.", temiz_id

        yeni_lisans = {
            "kurum_id": temiz_id,
            "lisans_anahtari": anahtar_degeri,
            "paket_tipi": paket_tipi,
            "periyot": "Demo",
            "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
            "bitis_tarihi": bitis_dt.strftime("%Y-%m-%d"),
            "maks_kullanici": int(paket_bilgi.get("maks_kullanici", 10)),
            "maks_arac": int(paket_bilgi.get("maks_arac", 3)),
            "durum": "Aktif",
            "notlar": not_metni,
        }
        yerel_lisans_kaydet(yeni_lisans)
        return True, f"Demo kurumu ({temiz_id}) ve aktif lisansı ({bitis_dt.strftime('%Y-%m-%d')}) oluşturuldu.", temiz_id

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış.", temiz_id

    try:
        if mevcut_lisanslar and mevcut_lisanslar[0].get("id"):
            lisans_id = urllib.parse.quote(str(mevcut_lisanslar[0]["id"]).strip(), safe="")
            guncel_payload = {
                "lisans_anahtari": anahtar_degeri,
                "paket_tipi": paket_tipi,
                "periyot": "Demo",
                "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
                "bitis_tarihi": bitis_dt.strftime("%Y-%m-%d"),
                "maks_kullanici": int(paket_bilgi.get("maks_kullanici", 10)),
                "maks_arac": int(paket_bilgi.get("maks_arac", 3)),
                "durum": "Aktif",
                "notlar": not_metni,
                "guncelleme_tarihi": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
            resp = requests.patch(
                f"{url}/rest/v1/lisanslar?id=eq.{lisans_id}",
                headers=basliklar,
                json=guncel_payload,
                timeout=10,
            )
            if resp.status_code in (200, 204):
                return True, f"Demo kurumu ({temiz_id}) ve lisansı ({bitis_dt.strftime('%Y-%m-%d')}) hazırlandı.", temiz_id
            return False, f"Demo lisansı güncellenemedi (HTTP {resp.status_code}): {resp.text[:160]}", temiz_id

        yeni_lisans = {
            "kurum_id": temiz_id,
            "lisans_anahtari": anahtar_degeri,
            "paket_tipi": paket_tipi,
            "periyot": "Demo",
            "baslangic_tarihi": bugun.strftime("%Y-%m-%d"),
            "bitis_tarihi": bitis_dt.strftime("%Y-%m-%d"),
            "maks_kullanici": int(paket_bilgi.get("maks_kullanici", 10)),
            "maks_arac": int(paket_bilgi.get("maks_arac", 3)),
            "durum": "Aktif",
            "notlar": not_metni,
        }
        istek_basliklari = dict(basliklar)
        istek_basliklari["Prefer"] = "return=representation"
        resp = requests.post(
            f"{url}/rest/v1/lisanslar",
            headers=istek_basliklari,
            json=yeni_lisans,
            timeout=10,
        )
        if resp.status_code in (200, 201):
            return True, f"Demo kurumu ({temiz_id}) ve aktif lisansı ({bitis_dt.strftime('%Y-%m-%d')}) oluşturuldu.", temiz_id
        return False, f"Demo lisansı oluşturulamadı (HTTP {resp.status_code}): {resp.text[:160]}", temiz_id
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}", temiz_id


def demo_kodu_lisans_senkronize_et(demo_kodu: str) -> Optional[str]:
    """
    Verilen DEMO-XXXXXX kodu `asevi_veritabani` içindeki demo kayıtlarında geçerli ve
    aktif ise ilgili kurumun `kurumlar` ve `lisanslar` satırını otomatik oluşturur ve `kurum_id` döndürür.
    """
    temiz_kod = str(demo_kodu or "").strip().upper()
    if not temiz_kod:
        return None

    veri = None
    if yerel_db_aktif_mi():
        durum, yerel_veri = yerel_ham_oku("saas_demo_yonetimi")
        if durum == "ok" and isinstance(yerel_veri, dict):
            veri = yerel_veri
    else:
        url, basliklar = _supabase_bilgileri_al()
        if not url:
            return None
        try:
            resp = requests.get(
                f"{url}/rest/v1/asevi_veritabani",
                headers=basliklar,
                params={"id": "eq.saas_demo_yonetimi", "select": "veri"},
                timeout=10,
            )
            if resp.status_code != 200:
                return None
            satirlar = resp.json()
            if isinstance(satirlar, list) and satirlar and isinstance(satirlar[0].get("veri"), dict):
                veri = satirlar[0]["veri"]
        except Exception:
            return None

    if not isinstance(veri, dict):
        return None

    try:
        kod_listesi = veri.get("kodlar") if isinstance(veri.get("kodlar"), list) else []
        bugun = datetime.date.today()

        for item in kod_listesi:
            if not isinstance(item, dict):
                continue
            if str(item.get("kod") or "").strip().upper() != temiz_kod:
                continue
            if item.get("aktif") is False or str(item.get("aktif")).lower() == "false":
                return None
            bitis_dt = _tarih_cevir(item.get("bitis"), None)
            if bitis_dt is not None and bitis_dt < bugun:
                return None

            kurum_adi = str(item.get("kurum_adi") or "Demo Kurum").strip()
            eposta = str(item.get("eposta") or "").strip()
            ok, _msg, kurum_id = demo_kurum_ve_lisans_hazirla(
                kurum_adi=kurum_adi,
                yetkili_eposta=eposta,
                bitis_tarihi=bitis_dt or (bugun + datetime.timedelta(days=3)),
                demo_kodu=temiz_kod,
            )
            if ok:
                return kurum_id
    except Exception:
        return None
    return None


def lisans_olustur_ve_kaydet(
    kurum_id: str,
    paket_tipi: str = "Profesyonel",
    periyot: str = "Yillik",
    baslangic_tarihi: Optional[datetime.date] = None,
    notlar: str = "",
    kurum_adi: str = "",
    yetkili_ad_soyad: str = "",
    yetkili_eposta: str = "",
    mail_gonder: bool = True,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    from src.lisans_yonetimi import _yerel_secrets_lisans_dogrula
    _y_ok, _y_msg = _yerel_secrets_lisans_dogrula(kurum_id)
    if _y_ok is not None:
        return _y_ok, _y_msg, {"kurum_id": kurum_id, "durum": "aktif" if _y_ok else "pasif", "paket_adi": "Kurumsal", "offline": True}
    """
    Kurum için imzalı lisans anahtarı üretir, lisanslar tablosuna yazar,
    kurum için ilk yönetici hesabını oluşturur ve istenirse yetkili e-postaya
    lisans + ürün + giriş bilgilerini gönderir.
    """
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

    if yerel_db_aktif_mi():
        yerel_onceki_lisanslari_pasife_cek(temiz_id)
        kaydedilen = yerel_lisans_kaydet(kayit)
    else:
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
            if resp.status_code not in (200, 201):
                return False, f"Lisans kaydı başarısız (HTTP {resp.status_code}): {resp.text[:160]}", None

            donen = resp.json()
            kaydedilen = dict(donen[0]) if isinstance(donen, list) and donen else dict(kayit)
        except Exception as exc:
            return False, f"Bağlantı hatası: {exc}", None

    y_ok, _y_msg, y_bilgi = kurum_ilk_yonetici_olustur(
        kurum_id=temiz_id,
        kurum_adi=kurum_adi or temiz_id,
        yetkili_ad_soyad=yetkili_ad_soyad,
        yetkili_eposta=yetkili_eposta,
        kullanici_adi="admin",
    )
    kaydedilen["_ilk_yonetici"] = y_bilgi if y_ok else {}

    mail_durum_notu = ""
    if mail_gonder and str(yetkili_eposta or "").strip():
        m_ok, m_msg = lisans_ve_urun_bilgilendirme_maili_gonder(
            kurum_id=temiz_id,
            kurum_adi=kurum_adi or temiz_id,
            yetkili_ad_soyad=yetkili_ad_soyad,
            yetkili_eposta=str(yetkili_eposta).strip(),
            lisans_kaydi=kaydedilen,
            yonetici_bilgisi=kaydedilen["_ilk_yonetici"],
            paket_bilgisi=paket_bilgi,
        )
        kaydedilen["_mail_gonderildi"] = bool(m_ok)
        kaydedilen["_mail_mesaji"] = m_msg
        mail_durum_notu = " — Bilgilendirme e-postası gönderildi." if m_ok else f" — E-posta uyarısı: {m_msg}"
    else:
        kaydedilen["_mail_gonderildi"] = False
        kaydedilen["_mail_mesaji"] = "Yetkili e-posta girilmedi."

    return True, f"Lisans üretildi: {yeni_anahtar}{mail_durum_notu}", kaydedilen


def lisans_guncelle(
    lisans_id: str,
    yeni_durum: Optional[str] = None,
    yeni_bitis_tarihi: Optional[datetime.date] = None,
    yeni_paket_tipi: Optional[str] = None,
) -> Tuple[bool, str]:
    from src.lisans_yonetimi import _yerel_secrets_lisans_dogrula
    _y_ok, _y_msg = _yerel_secrets_lisans_dogrula(lisans_id)
    if _y_ok is not None:
        return _y_ok, _y_msg
    """Mevcut bir lisans kaydının durumunu, bitiş tarihini veya paketini günceller."""
    temiz_id = str(lisans_id or "").strip()
    if not temiz_id:
        return False, "Lisans kimliği belirtilmedi."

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

    if yerel_db_aktif_mi():
        if yerel_lisans_guncelle(temiz_id, guncel_alanlar):
            return True, "Lisans kaydı güncellendi."
        return False, "Yerel lisans kaydı güncellenemedi."

    url, basliklar = _supabase_bilgileri_al()
    if not url:
        return False, "Supabase bağlantısı yapılandırılmamış."

    kodlu_id = urllib.parse.quote(temiz_id, safe="")
    try:
        resp = requests.patch(
            f"{url}/rest/v1/lisanslar?id=eq.{kodlu_id}",
            headers=basliklar,
            json=guncel_alanlar,
            timeout=10,
        )
        if resp.status_code in (200, 204):
            return True, "Lisans kaydı güncellendi."
        return False, f"Güncelleme başarısız (HTTP {resp.status_code}): {resp.text[:160]}"
    except Exception as exc:
        return False, f"Bağlantı hatası: {exc}"





