# src/demo_ortami.py
import datetime
import secrets
import smtplib
from email.mime.text import MIMEText
from typing import Any, Dict, List, Optional, Tuple


def demo_ornek_verileri_olustur(referans_tarih: Optional[datetime.date] = None) -> Dict[str, Any]:
    """
    Potansiyel müşterilerin sistemi tüm modülleriyle dolu ve gerçekçi şekilde
    deneyimlemesi için örnek aşevi/mutfak operasyon verileri üretir.
    """
    bugun = referans_tarih or datetime.date.today()
    bugun_str = bugun.strftime("%Y-%m-%d")
    dun_str = (bugun - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    yakin_skt = (bugun + datetime.timedelta(days=5)).strftime("%Y-%m-%d")
    uzak_skt = (bugun + datetime.timedelta(days=180)).strftime("%Y-%m-%d")

    depolar = ["Ana Kuru Gıda Deposu", "Soğuk Hava Deposu", "Sebze & Meyve Deposu"]

    girisler: List[Dict[str, Any]] = [
        {
            "id": "FAT-DEMO-01",
            "tarih": dun_str,
            "fatura_no": "DM-2026-101",
            "tedarikci": "Anadolu Bakliyat A.Ş.",
            "urun": "Kırmızı Mercimek",
            "kategori": "Bakliyat",
            "depo": "Ana Kuru Gıda Deposu",
            "miktar": 250.0,
            "kalan": 185.0,
            "birim": "kg",
            "birim_fiyat": 42.50,
            "toplam_tutar": 10625.0,
            "skt": uzak_skt,
            "kalori_100g": 352.0,
        },
        {
            "id": "FAT-DEMO-02",
            "tarih": dun_str,
            "fatura_no": "DM-2026-102",
            "tedarikci": "Erzurum Et & Süt Kurumu",
            "urun": "Dana Kuşbaşı",
            "kategori": "Et & Tavuk",
            "depo": "Soğuk Hava Deposu",
            "miktar": 120.0,
            "kalan": 74.0,
            "birim": "kg",
            "birim_fiyat": 485.00,
            "toplam_tutar": 58200.0,
            "skt": yakin_skt,
            "kalori_100g": 215.0,
        },
        {
            "id": "FAT-DEMO-03",
            "tarih": bugun_str,
            "fatura_no": "DM-2026-103",
            "tedarikci": "Trakya Yağ Sanayi",
            "urun": "Ayçiçek Yağı",
            "kategori": "Yağ & Sos",
            "depo": "Ana Kuru Gıda Deposu",
            "miktar": 180.0,
            "kalan": 142.0,
            "birim": "litre",
            "birim_fiyat": 68.00,
            "toplam_tutar": 12240.0,
            "skt": uzak_skt,
            "kalori_100g": 884.0,
        },
        {
            "id": "FAT-DEMO-04",
            "tarih": bugun_str,
            "fatura_no": "DM-2026-104",
            "tedarikci": "Bereket Un & Pirinç",
            "urun": "Baldo Pirinç",
            "kategori": "Bakliyat",
            "depo": "Ana Kuru Gıda Deposu",
            "miktar": 300.0,
            "kalan": 240.0,
            "birim": "kg",
            "birim_fiyat": 54.00,
            "toplam_tutar": 16200.0,
            "skt": uzak_skt,
            "kalori_100g": 360.0,
        },
        {
            "id": "FAT-DEMO-05",
            "tarih": dun_str,
            "fatura_no": "DM-2026-105",
            "tedarikci": "Doğu Tarım Hal",
            "urun": "Patates",
            "kategori": "Sebze",
            "depo": "Sebze & Meyve Deposu",
            "miktar": 200.0,
            "kalan": 18.0,
            "birim": "kg",
            "birim_fiyat": 16.50,
            "toplam_tutar": 3300.0,
            "skt": yakin_skt,
            "kalori_100g": 77.0,
        },
        {
            "id": "FAT-DEMO-06",
            "tarih": dun_str,
            "fatura_no": "DM-2026-106",
            "tedarikci": "Bereket Un & Pirinç",
            "urun": "Domates Salçası",
            "kategori": "Konserve & Salça",
            "depo": "Ana Kuru Gıda Deposu",
            "miktar": 90.0,
            "kalan": 68.0,
            "birim": "kg",
            "birim_fiyat": 64.00,
            "toplam_tutar": 5760.0,
            "skt": uzak_skt,
            "kalori_100g": 82.0,
        },
    ]

    kritik_seviyeler = {
        "Kırmızı Mercimek": 50.0,
        "Dana Kuşbaşı": 40.0,
        "Ayçiçek Yağı": 40.0,
        "Baldo Pirinç": 60.0,
        "Patates": 35.0,
        "Domates Salçası": 20.0,
    }

    yemek_uretim_arsivi = [
        {
            "uretim_id": "URM-DEMO-01",
            "tarih": dun_str,
            "yemek_adi": "Mercimek Çorbası + Etli Patates + Pirinç Pilavı",
            "menu_ogeleri": ["Mercimek Çorbası", "Etli Patates", "Pirinç Pilavı"],
            "kisi_sayisi": 450,
            "toplam_maliyet": 14850.0,
            "kisi_basi_maliyet": 33.00,
            "toplam_kalori": 369000.0,
            "kisi_basi_kalori": 820.0,
            "islem_yapan": "DEMO YÖNETİCİ",
        },
        {
            "uretim_id": "URM-DEMO-02",
            "tarih": bugun_str,
            "yemek_adi": "Ezogelin Çorbası + Orman Kebabı + Şehriyeli Pilav",
            "menu_ogeleri": ["Ezogelin Çorbası", "Orman Kebabı", "Şehriyeli Pilav"],
            "kisi_sayisi": 500,
            "toplam_maliyet": 17250.0,
            "kisi_basi_maliyet": 34.50,
            "toplam_kalori": 425000.0,
            "kisi_basi_kalori": 850.0,
            "islem_yapan": "DEMO YÖNETİCİ",
        },
    ]

    arac_seferleri = [
        {
            "id": "SFR-DEMO-01",
            "tarih": bugun_str,
            "plaka": "25 ASB 104",
            "sofor": "Mehmet Kaya",
            "guzergah": "1. Bölge — Merkez & Gez Mahallesi",
            "cikis_saati": "11:15",
            "donus_saati": "",
            "cikis_km": 48210,
            "donus_km": 0,
            "sefer_turu": "Sıcak Yemek Dağıtımı",
            "tasinan_kap": 180,
            "durum": "Devam Ediyor",
            "muayene_bitis": (bugun + datetime.timedelta(days=140)).strftime("%Y-%m-%d"),
            "sigorta_bitis": (bugun + datetime.timedelta(days=95)).strftime("%Y-%m-%d"),
        },
        {
            "id": "SFR-DEMO-02",
            "tarih": dun_str,
            "plaka": "25 ASB 208",
            "sofor": "Ali Demir",
            "guzergah": "2. Bölge — Dadaşkent & Ilıca Hattı",
            "cikis_saati": "11:00",
            "donus_saati": "13:45",
            "cikis_km": 61400,
            "donus_km": 61442,
            "sefer_turu": "Sıcak Yemek Dağıtımı",
            "tasinan_kap": 220,
            "durum": "Tamamlandı",
            "muayene_bitis": (bugun + datetime.timedelta(days=210)).strftime("%Y-%m-%d"),
            "sigorta_bitis": (bugun + datetime.timedelta(days=180)).strftime("%Y-%m-%d"),
        },
    ]

    rota_teslimat = [
        {
            "id": "RTS-DEMO-01",
            "tarih": bugun_str,
            "mahalle": "Gez Mahallesi",
            "hane_kodu": "HANE-104",
            "alici_ad": "Fatma Y. (Demo Kayıt)",
            "kisi_sayisi": 4,
            "porsiyon": 4,
            "arac_plaka": "25 ASB 104",
            "teslim_durumu": "Teslim Edildi",
            "teslim_saati": "11:42",
        },
        {
            "id": "RTS-DEMO-02",
            "tarih": bugun_str,
            "mahalle": "Şükrüpaşa Mahallesi",
            "hane_kodu": "HANE-209",
            "alici_ad": "Hasan K. (Demo Kayıt)",
            "kisi_sayisi": 3,
            "porsiyon": 3,
            "arac_plaka": "25 ASB 104",
            "teslim_durumu": "Bekliyor",
            "teslim_saati": "",
        },
    ]

    personeller = [
        {
            "id": "PER-DEMO-01",
            "ad_soyad": "Mustafa Öztürk",
            "gorev": "Aşçıbaşı",
            "telefon": "0532 *** ** 11",
            "baslama_tarihi": "2023-03-01",
            "aktif": True,
        },
        {
            "id": "PER-DEMO-02",
            "ad_soyad": "Zeynep Aydın",
            "gorev": "Gıda Mühendisi & Diyetisyen",
            "telefon": "0533 *** ** 22",
            "baslama_tarihi": "2024-01-15",
            "aktif": True,
        },
        {
            "id": "PER-DEMO-03",
            "ad_soyad": "Mehmet Kaya",
            "gorev": "Dağıtım Sürücüsü",
            "telefon": "0535 *** ** 33",
            "baslama_tarihi": "2023-09-10",
            "aktif": True,
        },
    ]

    tedarikciler = [
        {
            "id": "TED-DEMO-01",
            "firma_adi": "Anadolu Bakliyat A.Ş.",
            "yetkili": "Kemal Şahin",
            "telefon": "0442 214 00 11",
            "kategori": "Bakliyat & Kuru Gıda",
            "durum": "Aktif",
        },
        {
            "id": "TED-DEMO-02",
            "firma_adi": "Erzurum Et & Süt Kurumu",
            "yetkili": "Selim Karaca",
            "telefon": "0442 235 00 22",
            "kategori": "Et & Şarküteri",
            "durum": "Aktif",
        },
    ]

    sabah_brifingi_uyarilari = [
        {
            "id": "BRF-DEMO-01",
            "tarih": bugun_str,
            "kategori": "Kritik Stok",
            "baslik": "Patates Stoğu Kritik Seviyenin Altında (18 kg / Eşik: 35 kg)",
            "oncelik": "Yüksek",
            "durum": "Aktif",
        },
        {
            "id": "BRF-DEMO-02",
            "tarih": bugun_str,
            "kategori": "SKT Takibi",
            "baslik": f"Dana Kuşbaşı (74 kg) için SKT Tarihi Yaklaşıyor ({yakin_skt})",
            "oncelik": "Orta",
            "durum": "Aktif",
        },
    ]

    return {
        "depolar": depolar,
        "girisler": girisler,
        "kritik_seviyeler": kritik_seviyeler,
        "yemek_uretim_arsivi": yemek_uretim_arsivi,
        "arac_seferleri": arac_seferleri,
        "rota_teslimat": rota_teslimat,
        "personeller": personeller,
        "tedarikciler": tedarikciler,
        "sabah_brifingi_uyarilari": sabah_brifingi_uyarilari,
        "kullanim_loglari": [],
        "silinen_urun_loglari": [],
        "ihtiyac_sahipleri": [],
        "dagitim_loglari": [],
        "personel_izinleri": [],
        "demirbaslar": [],
        "haftalik_menu": [],
        "denetim_izi": [],
    }

_DEMO_KAYIT_ANAHTARLARI = {
    "depolar": "depolar_listesi",
    "demirbaslar": "demirbaslar_listesi",
}


def demo_oturumunu_yukle(
    session_state: Any,
    sifirla: bool = False,
    zorla_fabrika_ayari: bool = False,
) -> None:
    """
    Demo verilerini yükler. Müşterinin bilgisayarına kaydedilmiş demo işlemleri varsa
    F5 sonrasında bunları korur; yoksa örnek verileri oluşturup yerel diske yedekler.
    """
    if session_state.get("_demo_verileri_yuklendi") and not sifirla:
        return

    kurum = str(session_state.get("aktif_kurum_id") or "demo-kurum").strip().lower()
    paket = demo_ornek_verileri_olustur()
    from src.yerel_db import yerel_ham_oku, yerel_upsert_kayit

    for anahtar, varsayilan_deger in paket.items():
        kayit_anahtari = _DEMO_KAYIT_ANAHTARLARI.get(anahtar, anahtar)
        demo_anahtar = f"demo__{kurum}__{kayit_anahtari}"
        if not zorla_fabrika_ayari:
            durum, kayitli_veri = yerel_ham_oku(demo_anahtar)
            if durum == "hata":
                raise RuntimeError(f"Demo verisi okunamadı: {demo_anahtar} ({kayitli_veri})")
            if durum == "ok" and kayitli_veri is not None:
                session_state[anahtar] = kayitli_veri
                continue
        session_state[anahtar] = varsayilan_deger
        ok, sonuc = yerel_upsert_kayit(demo_anahtar, varsayilan_deger)
        if not ok:
            raise RuntimeError(f"Demo verisi kaydedilemedi: {demo_anahtar} ({sonuc})")
    session_state["_demo_verileri_yuklendi"] = True


def demo_kodu_uret() -> str:
    """Örn: DEMO-A9F3K2 biçiminde benzersiz demo erişim kodu üretir."""
    return f"DEMO-{secrets.token_hex(3).upper()}"


def _yerel_demo_ayar_oku_ve_dogrula() -> Tuple[bool, str, Dict[str, Any]]:
    """
    Demo ZIP paketi içindeki demo_ayar.json dosyasını okur ve HMAC-SHA256 imzasını doğrular.
    Dosyada tarih, kurum veya herhangi bir alan değiştirilmişse müdahale hatası döndürür.
    """
    import hashlib
    import hmac
    import json
    import os
    from src.lisans_yonetimi import VARSAYILAN_IMZA_ANAHTARI

    proje_koku = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    ayar_yolu = os.path.join(proje_koku, "demo_ayar.json")
    if not os.path.isfile(ayar_yolu):
        return True, "", {}

    try:
        with open(ayar_yolu, "r", encoding="utf-8") as f:
            veri = json.load(f)
        if not isinstance(veri, dict):
            return False, "🔒 Güvenlik İhlali: demo_ayar.json dosya yapısı bozulmuş!", {}

        gelen_imza = str(veri.get("imza") or "").strip()
        if not gelen_imza:
            return False, "🔒 Güvenlik İhlali: demo_ayar.json güvenlik imzası eksik veya silinmiş!", {}

        imzasiz = {k: v for k, v in veri.items() if k != "imza"}
        kanonik = json.dumps(imzasiz, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if gelen_imza.startswith("ED25519:"):
            from src.imza_ed25519 import ayar_degerini_al, imza_dogrula

            imza_gecerli = imza_dogrula(
                kanonik.encode("utf-8"),
                gelen_imza,
                acik_anahtar=ayar_degerini_al(
                    "SEFAASEVI_LISANS_DOGRULAMA_ACIK_ANAHTAR"
                ),
            )
        else:
            gizli = VARSAYILAN_IMZA_ANAHTARI
            try:
                import streamlit as st
                gizli = str(
                    st.secrets.get("LISANS_IMZA_ANAHTARI", VARSAYILAN_IMZA_ANAHTARI)
                    or VARSAYILAN_IMZA_ANAHTARI
                ).strip()
            except Exception:
                pass
            beklenen_imza = hmac.new(
                gizli.encode("utf-8"),
                kanonik.encode("utf-8"),
                hashlib.sha256,
            ).hexdigest().upper()
            imza_gecerli = hmac.compare_digest(gelen_imza.upper(), beklenen_imza)

        if not imza_gecerli:
            return (
                False,
                "🔒 Güvenlik İhlali: demo_ayar.json dosyasına yetkisiz müdahale (tarih/içerik değişikliği) tespit edildi!",
                {},
            )
        return True, "", veri
    except Exception:
        return False, "🔒 Güvenlik İhlali: demo_ayar.json dosyası okunamadı veya bozulmuş!", {}


def demo_talepleri_ve_kodlari_getir() -> Dict[str, Any]:
    """Supabase üzerindeki demo kayıtlarını, yoksa imzası doğrulanmış demo_ayar.json kodlarını getirir."""
    varsayilan: Dict[str, Any] = {"talepler": [], "kodlar": []}
    try:
        from src.lisans_db import _supabase_bilgileri_al
        import requests

        url, basliklar = _supabase_bilgileri_al()
        if url:
            resp = requests.get(
                f"{url}/rest/v1/asevi_veritabani?id=eq.saas_demo_yonetimi&select=veri",
                headers=basliklar,
                timeout=10,
            )
            if resp.status_code == 200:
                satirlar = resp.json()
                if isinstance(satirlar, list) and satirlar and isinstance(satirlar[0].get("veri"), dict):
                    veri = satirlar[0]["veri"]
                    return {
                        "talepler": list(veri.get("talepler") or []),
                        "kodlar": list(veri.get("kodlar") or []),
                    }
    except Exception:
        pass

    imza_ok, _hata, ayar_veri = _yerel_demo_ayar_oku_ve_dogrula()
    if imza_ok and ayar_veri:
        kod_sozluk = ayar_veri.get("demo_kodlari") or {}
        if isinstance(kod_sozluk, dict):
            varsayilan["kodlar"] = [dict(v) for v in kod_sozluk.values() if isinstance(v, dict)]
        elif isinstance(kod_sozluk, list):
            varsayilan["kodlar"] = [dict(v) for v in kod_sozluk if isinstance(v, dict)]
    return varsayilan

def demo_talepleri_ve_kodlari_kaydet(veri: Dict[str, Any]) -> Tuple[bool, str]:
    """Güncel demo talepleri ve kod listesini Supabase'e kaydeder."""
    try:
        from src.lisans_db import _supabase_bilgileri_al
        import requests

        url, basliklar = _supabase_bilgileri_al()
        if not url:
            return False, "Veritabanı bağlantısı yapılandırılmamış."
        istek_basliklari = dict(basliklar)
        istek_basliklari["Prefer"] = "resolution=merge-duplicates,return=representation"
        resp = requests.post(
            f"{url}/rest/v1/asevi_veritabani",
            headers=istek_basliklari,
            json={"id": "saas_demo_yonetimi", "veri": veri},
            timeout=10,
        )
        if resp.status_code in (200, 201):
            return True, "Kaydedildi."
        return False, f"Kayıt başarısız (HTTP {resp.status_code})."
    except Exception as exc:
        return False, f"Hata: {exc}"


def _sistem_smtp_bilgilerini_getir() -> Dict[str, Any]:
    """Önce Supabase'deki kayıtlı mail_ayarlari kaydını, yoksa st.secrets ayarlarını okur."""
    try:
        from src.lisans_db import _supabase_bilgileri_al
        import requests

        url, basliklar = _supabase_bilgileri_al()
        if url:
            resp = requests.get(
                f"{url}/rest/v1/asevi_veritabani?id=eq.mail_ayarlari&select=veri",
                headers=basliklar,
                timeout=8,
            )
            if resp.status_code == 200:
                satirlar = resp.json()
                if isinstance(satirlar, list) and satirlar and isinstance(satirlar[0].get("veri"), dict):
                    veri = satirlar[0]["veri"]
                    gonderen = str(veri.get("gonderen_mail") or veri.get("smtp_user") or "").strip()
                    sifre = str(veri.get("uygulama_sifresi") or veri.get("smtp_pass") or "").strip()
                    sunucu = str(veri.get("smtp_sunucu") or veri.get("smtp_host") or "smtp.gmail.com").strip()
                    port = int(veri.get("smtp_port") or 587)
                    if gonderen and sifre:
                        return {"host": sunucu, "port": port, "user": gonderen, "pass": sifre}
    except Exception:
        pass

    try:
        import streamlit as st

        gonderen = str(
            st.secrets.get("MAIL_SENDER")
            or st.secrets.get("SMTP_USER")
            or st.secrets.get("GONDEREN_MAIL")
            or ""
        ).strip()
        sifre = str(
            st.secrets.get("MAIL_PASSWORD")
            or st.secrets.get("SMTP_PASS")
            or st.secrets.get("UYGULAMA_SIFRESI")
            or ""
        ).strip()
        sunucu = str(
            st.secrets.get("MAIL_SERVER")
            or st.secrets.get("SMTP_HOST")
            or "smtp.gmail.com"
        ).strip()
        port = int(str(st.secrets.get("MAIL_PORT") or st.secrets.get("SMTP_PORT") or 587).strip())
        if gonderen and sifre:
            return {"host": sunucu, "port": port, "user": gonderen, "pass": sifre}
    except Exception:
        pass
    
    return {}


def _eposta_gonder(alici_mail: str, konu: str, govde: str) -> Tuple[bool, str]:
    """Sistemin SMTP yapılandırmasını kullanarak e-posta gönderir."""
    smtp_cfg = _sistem_smtp_bilgilerini_getir()
    if not smtp_cfg:
        return False, "SMTP e-posta ayarları tanımlı değil."
    try:
        msg = MIMEText(govde, "plain", "utf-8")
        msg["Subject"] = konu
        msg["From"] = smtp_cfg["user"]
        msg["To"] = alici_mail

        if int(smtp_cfg["port"]) == 465:
            with smtplib.SMTP_SSL(smtp_cfg["host"], 465, timeout=12) as server:
                server.login(smtp_cfg["user"], smtp_cfg["pass"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_cfg["host"], int(smtp_cfg["port"]), timeout=12) as server:
                server.starttls()
                server.login(smtp_cfg["user"], smtp_cfg["pass"])
                server.send_message(msg)
        return True, "E-posta gönderildi."
    except Exception as exc:
        return False, f"E-posta gönderim hatası: {exc}"


def _demo_talep_maili_gonder(talep: Dict[str, Any], hedef_eposta: str = "sefaunaltopcu@gmail.com") -> Tuple[bool, str]:
    """Yöneticiye yeni demo talebi bildirimi gönderir."""
    govde = (
        f"Yeni sefaasevi Demo & Teklif Talebi Alındı:\n\n"
        f"Ad Soyad : {talep.get('ad_soyad')}\n"
        f"Kurum    : {talep.get('kurum_adi')}\n"
        f"E-Posta  : {talep.get('eposta')}\n"
        f"Telefon  : {talep.get('telefon')}\n"
        f"Tarih    : {talep.get('tarih')}\n"
        f"Not      : {talep.get('notlar', '-')}\n\n"
        f"Yönetim panelinizdeki 'SaaS Lisans & Müşteri Yönetim Merkezi -> Demo Talepleri & Kodları' "
        f"sekmesinden tek tıkla onaylayıp süreli demo kodu tanımlayabilirsiniz."
    )
    return _eposta_gonder(
        alici_mail=hedef_eposta,
        konu=f"[sefaasevi] Yeni Demo Talebi: {talep.get('kurum_adi')}",
        govde=govde,
    )


def demo_talebi_olustur(
    ad_soyad: str,
    kurum_adi: str,
    eposta: str,
    telefon: str,
    notlar: str = "",
) -> Tuple[bool, str]:
    """Potansiyel müşterinin demo talebini kaydeder ve yöneticiye mail gönderir."""
    if not str(ad_soyad).strip() or not str(kurum_adi).strip() or not str(eposta).strip():
        return False, "Lütfen Ad Soyad, Kurum Adı ve E-Posta alanlarını doldurun."
    if "@" not in str(eposta):
        return False, "Lütfen geçerli bir e-posta adresi girin."

    mevcut = demo_talepleri_ve_kodlari_getir()
    yeni_talep = {
        "id": f"TLP-{secrets.token_hex(3).upper()}",
        "tarih": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "ad_soyad": str(ad_soyad).strip(),
        "kurum_adi": str(kurum_adi).strip(),
        "eposta": str(eposta).strip(),
        "telefon": str(telefon).strip(),
        "notlar": str(notlar).strip(),
        "durum": "Bekliyor",
        "atanan_kod": "",
    }
    mevcut["talepler"].insert(0, yeni_talep)
    ok, msg = demo_talepleri_ve_kodlari_kaydet(mevcut)
    mail_ok, mail_msg = _demo_talep_maili_gonder(yeni_talep)
    if ok:
        if mail_ok:
            return True, "Demo ve teklif talebiniz alındı ve yöneticiye e-posta ile iletildi."
        return True, f"Demo talebiniz sisteme kaydedildi. (Bilgi: Otomatik e-posta bildirimi iletilemedi: {mail_msg})"
    return False, msg


def demo_erisim_kodu_tanimla(
    kurum_adi: str,
    yetkili_eposta: str,
    gecerlilik_gun: int = 3,
    talep_id: str = "",
    il_ilce: str = "ERZURUM / AZİZİYE",
) -> Tuple[bool, str, str]:
    from src.lisans_yonetimi import _yerel_secrets_lisans_dogrula
    _y_ok, _y_msg = _yerel_secrets_lisans_dogrula(kurum_adi)
    if _y_ok is not None:
        return _y_ok, _y_msg, {"kurum_id": kurum_adi, "durum": "aktif" if _y_ok else "pasif", "paket_adi": "Kurumsal", "offline": True}
    """Yönetici onayıyla belirtilen gün sayısı kadar geçerli demo erişim kodu üretir, kurum/lisansı hazırlar ve müşteriye mail atar."""
    mevcut = demo_talepleri_ve_kodlari_getir()
    kod = demo_kodu_uret()
    bugun = datetime.date.today()
    bitis = bugun + datetime.timedelta(days=max(1, int(gecerlilik_gun)))
    temiz_kurum = str(kurum_adi or "Demo Kurum").strip()
    temiz_eposta = str(yetkili_eposta or "").strip()
    temiz_il_ilce = str(il_ilce or "ERZURUM / AZİZİYE").strip().upper()
    yetkili_ad = ""

    yeni_kod_kaydi = {
        "kod": kod,
        "kurum_adi": temiz_kurum,
        "il_ilce": temiz_il_ilce,
        "eposta": temiz_eposta,
        "baslangic": bugun.strftime("%Y-%m-%d"),
        "bitis": bitis.strftime("%Y-%m-%d"),
        "aktif": True,
    }    
    mevcut["kodlar"].insert(0, yeni_kod_kaydi)

    if talep_id:
        for t in mevcut["talepler"]:
            if t.get("id") == talep_id:
                t["durum"] = "Onaylandı"
                t["atanan_kod"] = kod
                if not temiz_kurum or temiz_kurum == "Demo Kurum":
                    temiz_kurum = str(t.get("kurum_adi") or "Demo Kurum").strip()
                    yeni_kod_kaydi["kurum_adi"] = temiz_kurum
                if not temiz_eposta:
                    temiz_eposta = str(t.get("eposta") or "").strip()
                    yeni_kod_kaydi["eposta"] = temiz_eposta
                yetkili_ad = str(t.get("ad_soyad") or "").strip()

    ok, msg = demo_talepleri_ve_kodlari_kaydet(mevcut)
    if not ok:
        return False, msg, ""

    hazir_kurum_id = ""
    try:
        from src.lisans_db import demo_kurum_ve_lisans_hazirla

        _h_ok, _h_msg, hazir_kurum_id = demo_kurum_ve_lisans_hazirla(
            kurum_adi=temiz_kurum,
            yetkili_ad_soyad=yetkili_ad,
            yetkili_eposta=temiz_eposta,
            bitis_tarihi=bitis,
            gecerlilik_gun=max(1, int(gecerlilik_gun)),
            demo_kodu=kod,
        )
    except Exception:
        hazir_kurum_id = ""

    bilgi_mesaji = f"Demo kodu üretildi ({bitis.strftime('%Y-%m-%d')} tarihine kadar geçerli)."
    if hazir_kurum_id:
        bilgi_mesaji += f" Kurum ve lisans kaydı ({hazir_kurum_id}) otomatik oluşturuldu."

    if temiz_eposta and "@" in temiz_eposta:
        musteri_govde = (
            f"Sayın Yetkili ({temiz_kurum}),\n\n"
            f"sefaasevi Kurumsal Aşevi & Mutfak Yönetim Sistemi demo talebiniz onaylanmıştır.\n\n"
            f"Demo Erişim Kodunuz : {kod}\n"
            + (f"Kurum Kodu          : {hazir_kurum_id}\n" if hazir_kurum_id else "")
            + f"Geçerlilik Süresi   : {bitis.strftime('%Y-%m-%d')} tarihine kadar ({int(gecerlilik_gun)} gün)\n\n"
            f"Nasıl Giriş Yapabilirsiniz?\n"
            f"1. Uygulama giriş ekranında '🔑 Demo Kodu ile Giriş' butonuna tıklayın.\n"
            f"2. Yukarıdaki erişim kodunu girerek '🚀 Canlı Demo Ortamını Başlat' butonuna basın.\n"
            f"3. Tüm modülleri örnek verilerle dolu şekilde serbestçe inceleyebilirsiniz.\n\n"
            f"Sorularınız ve kurumunuza özel fiyat teklifi için bu e-postayı yanıtlayabilirsiniz.\n\n"
            f"Saygılarımızla,\n"
            f"sefaasevi Ekibi\n"
            f"sefaunaltopcu@gmail.com"
        )
        m_ok, m_msg = _eposta_gonder(
            alici_mail=temiz_eposta,
            konu=f"[sefaasevi] Demo Erişim Kodunuz Hazır: {kod}",
            govde=musteri_govde,
        )
        if m_ok:
            bilgi_mesaji += f" Erişim kodu {temiz_eposta} adresine e-posta olarak gönderildi."
        else:
            bilgi_mesaji += f" (E-posta iletilemedi: {m_msg})"

    return True, bilgi_mesaji, kod


def demo_erisim_kodu_dogrula(girilen_kod: str) -> Tuple[bool, str, Dict[str, Any]]:
    """Müşterinin girdiği demo erişim kodunun aktif ve süresi içinde olup olmadığını kontrol eder."""
    temiz_kod = str(girilen_kod or "").strip().upper()
    if not temiz_kod:
        return False, "Lütfen size iletilen demo erişim kodunu girin.", {}

    imza_ok, imza_hata, ayar_veri = _yerel_demo_ayar_oku_ve_dogrula()
    if not imza_ok:
        return False, imza_hata, {}

    mevcut = demo_talepleri_ve_kodlari_getir()
    bugun = datetime.date.today()

    for kayit in mevcut.get("kodlar", []):
        if str(kayit.get("kod") or "").strip().upper() == temiz_kod:
            if not kayit.get("aktif", True):
                return False, "Bu demo erişim kodu yönetici tarafından pasife alınmış.", {}
            ham_bitis = str(kayit.get("bitis") or kayit.get("bitis_tarihi") or "")[:10]
            try:
                bitis_dt = datetime.datetime.strptime(ham_bitis, "%Y-%m-%d").date()
            except Exception:
                bitis_dt = bugun - datetime.timedelta(days=1)
            if bugun > bitis_dt:
                return False, f"Bu demo kodunun süresi ({bitis_dt.strftime('%Y-%m-%d')}) dolmuştur.", {}

            zengin_kayit = dict(kayit)
            if not zengin_kayit.get("il_ilce") and ayar_veri.get("il_ilce"):
                zengin_kayit["il_ilce"] = str(ayar_veri.get("il_ilce")).strip().upper()
            try:
                from src.lisans_db import demo_kurum_ve_lisans_hazirla

                _ok, _msg, kurum_id = demo_kurum_ve_lisans_hazirla(
                    kurum_adi=str(kayit.get("kurum_adi") or "Demo Kurum").strip(),
                    yetkili_eposta=str(kayit.get("eposta") or "").strip(),
                    bitis_tarihi=bitis_dt,
                    demo_kodu=temiz_kod,
                )
                if kurum_id:
                    zengin_kayit["kurum_id"] = kurum_id
            except Exception:
                pass

            kalan = (bitis_dt - bugun).days
            return True, f"Hoş geldiniz ({kayit.get('kurum_adi')}) · Kalan demo süresi: {kalan} gün", zengin_kayit

    # Recover active demo licenses when the separate code registry is missing.
    try:
        from src.lisans_db import kurum_kaydi_getir, lisanslar_getir
        from src.lisans_yonetimi import lisans_durumu_degerlendir

        for lisans in lisanslar_getir():
            if not isinstance(lisans, dict):
                continue
            if str(lisans.get("lisans_anahtari") or "").strip().upper() != temiz_kod:
                continue
            if str(lisans.get("periyot") or "").strip().lower() != "demo":
                continue
            durum = lisans_durumu_degerlendir(lisans, bugun=bugun)
            if not durum.get("aktif"):
                continue

            kurum_id = str(lisans.get("kurum_id") or "").strip()
            if not kurum_id:
                continue
            kurum = kurum_kaydi_getir(kurum_id) or {}
            kurum_adi = str(kurum.get("kurum_adi") or kurum_id).strip()
            bitis = str(lisans.get("bitis_tarihi") or "")[:10]
            kalan = int(durum.get("kalan_gun") or 0)
            return True, f"Hoş geldiniz ({kurum_adi}) · Kalan demo süresi: {kalan} gün", {
                "kod": temiz_kod,
                "kurum_adi": kurum_adi,
                "kurum_id": kurum_id,
                "il_ilce": str(
                    kurum.get("il_ilce") or ayar_veri.get("il_ilce") or "ERZURUM / AZİZİYE"
                ).strip().upper(),
                "bitis": bitis,
                "aktif": True,
            }
    except Exception:
        pass

    # Yerel / paketlenmiş secrets.toml fallback kontrolü
    try:
        import streamlit as st

        sabit_demo_kodu = str(st.secrets.get("DEMO_ERISIM_KODU") or "").strip().upper()
        if sabit_demo_kodu and temiz_kod == sabit_demo_kodu:
            bitis_str = str(st.secrets.get("KURUM_LISANS_BITIS") or "").strip()[:10]
            try:
                bitis_dt = datetime.datetime.strptime(bitis_str, "%Y-%m-%d").date()
            except Exception:
                bitis_dt = bugun + datetime.timedelta(days=3)

            if bugun > bitis_dt:
                return False, f"Bu demo kodunun süresi ({bitis_dt.strftime('%Y-%m-%d')}) dolmuştur.", {}

            kurum_adi = str(st.secrets.get("KURUM_ADI") or "Demo Kurum").strip()
            kurum_id = str(st.secrets.get("KURUM_ID") or "demo-asevi").strip()
            kurum_il = str(
                ayar_veri.get("il_ilce") or st.secrets.get("KURUM_IL") or "ERZURUM / AZİZİYE"
            ).strip().upper()
            kalan = (bitis_dt - bugun).days
            return True, f"Hoş geldiniz ({kurum_adi}) · Kalan demo süresi: {kalan} gün", {
                "kod": temiz_kod,
                "kurum_adi": kurum_adi,
                "kurum_id": kurum_id,
                "il_ilce": kurum_il,
                "bitis": bitis_dt.strftime("%Y-%m-%d"),
                "aktif": True,
            }
    except Exception:
        pass

    return False, "Geçersiz veya tanımlanmamış demo erişim kodu.", {}
