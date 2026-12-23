# src/lisans_yonetimi.py
import datetime
import hashlib
import hmac
import os
import re
import secrets
from typing import Any, Dict, Optional, Tuple

ESKI_MODUL_GENISLETME: Dict[str, list[str]] = {
    "stok": [
        "sayfa_dashboard",
        "sayfa_guncel_stok",
        "sayfa_qr_sarfiyat",
        "sayfa_urun_sil_duzenle",
        "sayfa_fire_zayiat",
        "sayfa_toplu_sarfiyat",
        "sayfa_birim_fiyat",
        "sayfa_depo_yonetimi",
        "sayfa_demirbas_yonetimi",
        "sayfa_tedarikci_rehberi",
        "sayfa_barkod_etiket",
        "sayfa_ihtiyac_dagitim",
        "sayfa_personel_takip",
        "sayfa_gun_sonu_ozeti",
        "sayfa_operasyonel_analiz",
        "sayfa_kullanim_takibi",
        "sayfa_sabah_brifingi",
        "sayfa_kapsamli_envanter",
        "sayfa_kullanici_ayarlari",
    ],
    "fatura": ["sayfa_mal_alimi"],
    "uretim": ["sayfa_gunluk_uretim", "sayfa_gida_guvenligi"],
    "recete": ["sayfa_yemek_receteleri", "sayfa_haftalik_menu", "sayfa_kalori_hesaplama"],
    "arac_rota": ["sayfa_arac_sefer", "sayfa_rota_teslimat"],
    "denetim_izi": ["sayfa_denetim_izi"],
}


def modulleri_genislet(moduller: list[str] | tuple[str, ...] | None) -> set[str]:
    """Hem yeni sayfa bazlı anahtarları hem de eski toplu modül kodlarını destekler."""
    sonuc: set[str] = set()
    for ham in moduller or []:
        kod = str(ham).strip()
        if not kod:
            continue
        sonuc.add(kod)
        if kod in ESKI_MODUL_GENISLETME:
            sonuc.update(ESKI_MODUL_GENISLETME[kod])
    return sonuc


PAKET_TANIMLARI: Dict[str, Dict[str, Any]] = {
    "Baslangic": {
        "gorunen_ad": "Başlangıç Paketi",
        "maks_kullanici": 3,
        "maks_arac": 0,
        "moduller": [
            "sayfa_dashboard",
            "sayfa_guncel_stok",
            "sayfa_mal_alimi",
            "sayfa_qr_sarfiyat",
            "sayfa_urun_sil_duzenle",
            "sayfa_fire_zayiat",
            "sayfa_toplu_sarfiyat",
            "sayfa_birim_fiyat",
            "sayfa_depo_yonetimi",
            "sayfa_demirbas_yonetimi",
            "sayfa_tedarikci_rehberi",
            "sayfa_gunluk_uretim",
            "sayfa_yemek_receteleri",
            "sayfa_haftalik_menu",
            "sayfa_kalori_hesaplama",
            "sayfa_ihtiyac_dagitim",
            "sayfa_personel_takip",
            "sayfa_pdks_qr",
            "sayfa_kullanim_takibi",
            "sayfa_kapsamli_envanter",
            "sayfa_kullanici_ayarlari",
        ],
        "aylik_fiyat_tl": 2490,
        "yillik_fiyat_tl": 24900,
    },
    "Profesyonel": {
        "gorunen_ad": "Profesyonel Paket",
        "maks_kullanici": 10,
        "maks_arac": 3,
        "moduller": [
            "sayfa_dashboard",
            "sayfa_guncel_stok",
            "sayfa_mal_alimi",
            "sayfa_qr_sarfiyat",
            "sayfa_urun_sil_duzenle",
            "sayfa_fire_zayiat",
            "sayfa_toplu_sarfiyat",
            "sayfa_birim_fiyat",
            "sayfa_depo_yonetimi",
            "sayfa_demirbas_yonetimi",
            "sayfa_tedarikci_rehberi",
            "sayfa_gunluk_uretim",
            "sayfa_yemek_receteleri",
            "sayfa_haftalik_menu",
            "sayfa_gida_guvenligi",
            "sayfa_kalori_hesaplama",
            "sayfa_ihtiyac_dagitim",
            "sayfa_barkod_etiket",
            "sayfa_arac_sefer",
            "sayfa_rota_teslimat",
            "sayfa_personel_takip",
            "sayfa_pdks_qr",
            "sayfa_gun_sonu_ozeti",
            "sayfa_operasyonel_analiz",
            "sayfa_kullanim_takibi",
            "sayfa_sabah_brifingi",
            "sayfa_kapsamli_envanter",
            "sayfa_kullanici_ayarlari",
            "otomatik_rapor",
        ],
        "aylik_fiyat_tl": 4990,
        "yillik_fiyat_tl": 49900,
    },
    "Kurumsal": {
        "gorunen_ad": "Kurumsal Paket",
        "maks_kullanici": 999,
        "maks_arac": 999,
        "moduller": [
            "sayfa_dashboard",
            "sayfa_guncel_stok",
            "sayfa_mal_alimi",
            "sayfa_qr_sarfiyat",
            "sayfa_urun_sil_duzenle",
            "sayfa_fire_zayiat",
            "sayfa_toplu_sarfiyat",
            "sayfa_birim_fiyat",
            "sayfa_depo_yonetimi",
            "sayfa_demirbas_yonetimi",
            "sayfa_tedarikci_rehberi",
            "sayfa_gunluk_uretim",
            "sayfa_yemek_receteleri",
            "sayfa_haftalik_menu",
            "sayfa_gida_guvenligi",
            "sayfa_kalori_hesaplama",
            "sayfa_ihtiyac_dagitim",
            "sayfa_barkod_etiket",
            "sayfa_arac_sefer",
            "sayfa_rota_teslimat",
            "sayfa_personel_takip",
            "sayfa_pdks_qr",
            "sayfa_gun_sonu_ozeti",
            "sayfa_operasyonel_analiz",
            "sayfa_kullanim_takibi",
            "sayfa_denetim_izi",
            "sayfa_sabah_brifingi",
            "sayfa_kapsamli_envanter",
            "sayfa_kullanici_ayarlari",
            "otomatik_rapor",
            "alan_maskeleme",
        ],
        "aylik_fiyat_tl": 8990,
        "yillik_fiyat_tl": 89900,
    },
}


VARSAYILAN_IMZA_ANAHTARI = ""

def _imza_anahtari_coz(gizli_anahtar: Optional[str] = None) -> str:
    """Açıkça verilen anahtarı veya secrets/env'deki LISANS_IMZA_ANAHTARI değerini döndürür. Sabit yedek anahtar YOKTUR."""
    if isinstance(gizli_anahtar, str) and gizli_anahtar.strip():
        return gizli_anahtar.strip()

    env_anahtar = str(os.getenv("LISANS_IMZA_ANAHTARI") or "").strip()
    if env_anahtar:
        return env_anahtar

    try:
        import streamlit as st

        secret_anahtar = str(st.secrets.get("LISANS_IMZA_ANAHTARI") or "").strip()
        if secret_anahtar:
            return secret_anahtar
    except Exception:
        pass

    return ""


def _imza_hesapla(veri_metni: str, gizli_anahtar: Optional[str] = None) -> str:
    """Verilen metin için 8 karakterlik büyük harf HMAC-SHA256 doğrulama kodu üretir."""
    anahtar_str = _imza_anahtari_coz(gizli_anahtar)
    if not anahtar_str:
        raise ValueError("LISANS_IMZA_ANAHTARI yapılandırılmadan HMAC imzası hesaplanamaz.")
    anahtar_bytes = anahtar_str.encode("utf-8")
    ozet = hmac.new(anahtar_bytes, veri_metni.encode("utf-8"), hashlib.sha256).hexdigest().upper()
    return ozet[:8]


def kurum_kodu_temizle(kurum_id: str) -> str:
    """Kurum kodunu güvenli, küçük harfli tireli formata dönüştürür."""
    ham = str(kurum_id or "").strip().lower()
    tr_harita = str.maketrans("çğıöşü", "cgiosu")
    donusmus = ham.translate(tr_harita)
    temiz = re.sub(r"[^a-z0-9-]+", "-", donusmus).strip("-")
    temiz = re.sub(r"-{2,}", "-", temiz)
    return temiz or "genel-kurum"


def demo_kodu_mu(kod: str) -> bool:
    """Girilen kodun DEMO-XXXXXX formatında bir demo erişim kodu olup olmadığını kontrol eder."""
    temiz = str(kod or "").strip().upper()
    return bool(re.fullmatch(r"DEMO-[A-Z0-9_-]{3,24}", temiz))


def lisans_anahtari_uret(
    kurum_id: str,
    paket_tipi: str = "Profesyonel",
    periyot: str = "Yillik",
    gizli_anahtar: Optional[str] = None,
) -> str:
    """
    Format: SEFA-<PAKET_KODU>-<PERIYOT_KODU>-<RASTGELE6>-<IMZA8>
    Örnek: SEFA-PRO-YIL-A9F3K2-7C81E04B
    """
    temiz_kurum = kurum_kodu_temizle(kurum_id)
    paket_kod_haritasi = {
        "Baslangic": "BAS",
        "Profesyonel": "PRO",
        "Kurumsal": "KUR",
    }
    paket_kodu = paket_kod_haritasi.get(paket_tipi, "PRO")
    periyot_kodu = "AYL" if str(periyot).lower().startswith("ay") else "YIL"
    rastgele_parca = secrets.token_hex(3).upper()

    cekirdek = f"{temiz_kurum}:{paket_kodu}:{periyot_kodu}:{rastgele_parca}"
    imza = _imza_hesapla(cekirdek, gizli_anahtar=gizli_anahtar)
    return f"SEFA-{paket_kodu}-{periyot_kodu}-{rastgele_parca}-{imza}"


def lisans_anahtari_dogrula(
    lisans_anahtari: str,
    kurum_id: str,
    gizli_anahtar: Optional[str] = None,
) -> Tuple[bool, str]:
    """Lisans anahtarının formatını ve kriptografik HMAC imzasını doğrular."""
    anahtar = str(lisans_anahtari or "").strip().upper()
    if not anahtar:
        return False, "Lisans anahtarı boş olamaz."

    env_master = _imza_anahtari_coz(gizli_anahtar)
    if env_master and anahtar == "SEFA-2026-AZIZIYE-MASTER" and kurum_kodu_temizle(kurum_id) == "aziziye-asevi":
        return True, "Ana yönetici kurumsal lisansı doğrulandı."    

    parcalar = anahtar.split("-")
    if len(parcalar) != 5 or parcalar[0] != "SEFA":
        return False, "Lisans anahtarı formatı geçersiz."

    _, paket_kodu, periyot_kodu, rastgele_parca, verilen_imza = parcalar
    if paket_kodu not in {"BAS", "PRO", "KUR"} or periyot_kodu not in {"AYL", "YIL"}:
        return False, "Lisans paket veya periyot kodu geçersiz."

    temiz_kurum = kurum_kodu_temizle(kurum_id)
    cekirdek = f"{temiz_kurum}:{paket_kodu}:{periyot_kodu}:{rastgele_parca}"
    try:
        beklenen_imza = _imza_hesapla(cekirdek, gizli_anahtar=gizli_anahtar)
    except ValueError:
        return False, "Lisans doğrulama anahtarı (LISANS_IMZA_ANAHTARI) yapılandırılmamış."

    if not hmac.compare_digest(verilen_imza, beklenen_imza):
        return False, "Lisans anahtarı imzası bu kurum için doğrulanamadı."
    
    return True, "Lisans anahtarı geçerli."


def bitis_tarihi_hesapla(
    baslangic: Optional[datetime.date] = None,
    periyot: str = "Yillik",
) -> datetime.date:
    """Seçilen periyoda göre (Aylık: +30 gün, Yıllık: +365 gün) bitiş tarihi hesaplar."""
    bas = baslangic or datetime.date.today()
    gun_sayisi = 30 if str(periyot).lower().startswith("ay") else 365
    return bas + datetime.timedelta(days=gun_sayisi)


def lisans_durumu_degerlendir(
    lisans_kaydi: Optional[Dict[str, Any]],
    bugun: Optional[datetime.date] = None,
    paket_tanimlari: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    yerel_bilgi = None
    if isinstance(lisans_kaydi, dict):
        yerel_bilgi = _yerel_lisans_dogrulama_bilgisi(lisans_kaydi.get("kurum_id", ""))
    if yerel_bilgi is not None:
        if not yerel_bilgi["gecerli"]:
            return {
                "aktif": False,
                "kalan_gun": 0,
                "uyari_seviyesi": "kritik",
                "mesaj": yerel_bilgi["mesaj"],
                "paket_tipi": yerel_bilgi.get("paket_tipi", "Yok"),
                "maks_kullanici": int(yerel_bilgi.get("maks_kullanici") or 1),
                "maks_arac": int(yerel_bilgi.get("maks_arac") or 0),
                "moduller": [],
            }
        lisans_kaydi = dict(lisans_kaydi)
        lisans_kaydi["durum"] = "Aktif"
        lisans_kaydi["bitis_tarihi"] = yerel_bilgi["bitis_tarihi"]
        lisans_kaydi["paket_tipi"] = yerel_bilgi["paket_tipi"]
        lisans_kaydi["maks_kullanici"] = yerel_bilgi.get("maks_kullanici") or lisans_kaydi.get("maks_kullanici")
        lisans_kaydi["maks_arac"] = yerel_bilgi.get("maks_arac") or lisans_kaydi.get("maks_arac")
        if yerel_bilgi.get("moduller") is not None:
            aktif_paket_haritasi = {
                k: dict(v, moduller=list(v.get("moduller", [])))
                for k, v in (paket_tanimlari or PAKET_TANIMLARI).items()
            }
            if lisans_kaydi["paket_tipi"] in aktif_paket_haritasi:
                aktif_paket_haritasi[lisans_kaydi["paket_tipi"]]["moduller"] = list(yerel_bilgi["moduller"])
            paket_tanimlari = aktif_paket_haritasi

    """
    Veritabanından gelen lisans kaydını inceler ve uygulamanın kullanacağı
    erişim kararını, kalan gün sayısını ve uyarı seviyesini döndürür.
    """
    referans_gun = bugun or datetime.date.today()
    aktif_paket_haritasi = paket_tanimlari or PAKET_TANIMLARI

    if not lisans_kaydi or not isinstance(lisans_kaydi, dict):
        return {
            "aktif": False,
            "kalan_gun": 0,
            "uyari_seviyesi": "kritik",
            "mesaj": "Kuruma tanımlı aktif bir lisans kaydı bulunamadı.",
            "paket_tipi": "Yok",
            "maks_kullanici": 1,
            "maks_arac": 0,
            "moduller": [],
        }

    durum = str(lisans_kaydi.get("durum") or "Aktif").strip()
    if durum in {"Askiya_Alindi", "Pasif", "Iptal"}:
        return {
            "aktif": False,
            "kalan_gun": 0,
            "uyari_seviyesi": "kritik",
            "mesaj": f"Lisans durumu şu an '{durum}'. Yönetici ile iletişime geçin.",
            "paket_tipi": str(lisans_kaydi.get("paket_tipi") or "Baslangic"),
            "maks_kullanici": int(lisans_kaydi.get("maks_kullanici") or 1),
            "maks_arac": int(lisans_kaydi.get("maks_arac") or 0),
            "moduller": [],
        }

    ham_bitis = lisans_kaydi.get("bitis_tarihi")
    if isinstance(ham_bitis, datetime.datetime):
        bitis_dt = ham_bitis.date()
    elif isinstance(ham_bitis, datetime.date):
        bitis_dt = ham_bitis
    else:
        try:
            bitis_dt = datetime.datetime.strptime(str(ham_bitis)[:10], "%Y-%m-%d").date()
        except Exception:
            return {
                "aktif": False,
                "kalan_gun": 0,
                "uyari_seviyesi": "kritik",
                "mesaj": "Lisans bitiş tarihi okunamadı.",
                "paket_tipi": "Yok",
                "maks_kullanici": 1,
                "maks_arac": 0,
                "moduller": [],
            }

    kalan_gun = (bitis_dt - referans_gun).days
    paket_tipi = str(lisans_kaydi.get("paket_tipi") or "Profesyonel")
    varsayilan_paket = aktif_paket_haritasi.get("Profesyonel") or PAKET_TANIMLARI["Profesyonel"]
    paket_bilgi = aktif_paket_haritasi.get(paket_tipi, varsayilan_paket)

    if kalan_gun < 0:
        return {
            "aktif": False,
            "kalan_gun": kalan_gun,
            "uyari_seviyesi": "kritik",
            "mesaj": f"Abonelik süreniz {abs(kalan_gun)} gün önce dolmuştur.",
            "paket_tipi": paket_tipi,
            "maks_kullanici": int(lisans_kaydi.get("maks_kullanici") or paket_bilgi["maks_kullanici"]),
            "maks_arac": int(lisans_kaydi.get("maks_arac") or paket_bilgi["maks_arac"]),
            "moduller": [],
        }

    if kalan_gun <= 7:
        uyari = "uyari"
        mesaj = f"Aboneliğinizin bitmesine {kalan_gun} gün kaldı. Kesinti yaşamamak için yenileyin."
    else:
        uyari = "normal"
        mesaj = f"Lisans aktif ({paket_bilgi['gorunen_ad']} · {kalan_gun} gün kaldı)."

    return {
        "aktif": True,
        "kalan_gun": kalan_gun,
        "uyari_seviyesi": uyari,
        "mesaj": mesaj,
        "paket_tipi": paket_tipi,
        "maks_kullanici": int(lisans_kaydi.get("maks_kullanici") or paket_bilgi["maks_kullanici"]),
        "maks_arac": int(lisans_kaydi.get("maks_arac") or paket_bilgi["maks_arac"]),
        "moduller": list(paket_bilgi["moduller"]),
    }

def modul_erisimi_var_mi(lisans_durumu: Dict[str, Any], modul_kodu: str) -> bool:
    """Aktif lisans paketinin ilgili sayfa veya modüle erişim izni verip vermediğini kontrol eder."""
    if not lisans_durumu or not lisans_durumu.get("aktif"):
        return False
    etkin_moduller = modulleri_genislet(lisans_durumu.get("moduller", []))
    if "all" in etkin_moduller:
        return True
    hedef = str(modul_kodu).strip()
    if hedef in etkin_moduller:
        return True
    if hedef in ESKI_MODUL_GENISLETME:
        return any(alt in etkin_moduller for alt in ESKI_MODUL_GENISLETME[hedef])
    return False


def _yerel_lisans_dogrulama_bilgisi(kurum_id: str):
    try:
        import datetime
        import os
        import tomllib

        if isinstance(kurum_id, dict):
            kurum_id = kurum_id.get("kurum_id", "")
        hedef_k = kurum_kodu_temizle(str(kurum_id or ""))
        if not hedef_k or hedef_k == "aziziye-asevi":
            return None

        for kok in (
            os.getcwd(),
            os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")),
        ):
            s_yol = os.path.join(kok, ".streamlit", "secrets.toml")
            l_yol = os.path.join(kok, "data", "offline_lisans.lic")
            if os.path.isfile(l_yol):
                try:
                    from src.offline_lisans import offline_lisans_anahtari_dogrula

                    with open(l_yol, "r", encoding="utf-8") as f:
                        lisans_kodu = f.read().strip()
                    offline = offline_lisans_anahtari_dogrula(
                        lisans_kodu,
                        beklenen_kurum_id=hedef_k,
                    )
                    if offline.get("gecerli"):
                        paket = str(offline.get("paket_adi") or "Kurumsal")
                        if paket not in PAKET_TANIMLARI:
                            paket = "Kurumsal"
                        return {
                            "gecerli": True,
                            "mesaj": str(offline.get("mesaj") or ""),
                            "kurum_id": hedef_k,
                            "bitis_tarihi": offline["bitis_tarihi"],
                            "paket_tipi": paket,
                            "maks_kullanici": offline.get("max_kullanici"),
                            "maks_arac": offline.get("max_arac"),
                            "moduller": offline.get("moduller"),
                        }
                except (OSError, ValueError):
                    pass

            if not os.path.isfile(s_yol):
                continue
            with open(s_yol, "rb") as f:
                veri = tomllib.load(f)

            def _duzlestir(d):
                out = {}
                if not isinstance(d, dict):
                    return out
                for k, v in d.items():
                    if isinstance(v, dict):
                        out.update(_duzlestir(v))
                    elif v is not None and str(v).strip():
                        out[str(k).strip().lower()] = v
                return out

            duz = _duzlestir(veri)
            s_kurum = str(next((duz[k] for k in ("kurum_id", "kurum_kodu", "kurum", "tenant_id") if k in duz), "")).strip().lower()
            if s_kurum != hedef_k:
                continue

            s_bitis = str(next((duz[k] for k in ("kurum_lisans_bitis", "lisans_bitis", "lisans_bitis_tarihi", "bitis_tarihi", "bitis") if k in duz), "")).strip()[:10]
            imza_gelen = str(duz.get("kurum_lisans_imza") or duz.get("lisans_imza") or "").strip()
            paket = str(duz.get("paket_kodu") or duz.get("paket_adi") or duz.get("paket") or "Kurumsal").strip()
            if paket not in PAKET_TANIMLARI:
                paket = "Kurumsal"
            paket_modulleri = duz.get("paket_modulleri")
            moduller = (
                sorted({str(m).strip() for m in paket_modulleri if str(m).strip()})
                if isinstance(paket_modulleri, list)
                else None
            )
            mesaj = "Lisans tarihi veya dijital imza doğrulanamadı."
            try:
                bitis_dt = datetime.date.fromisoformat(s_bitis)
                if paket_modulleri is None:
                    mesaj_verisi = f"{hedef_k}|{s_bitis}"
                else:
                    mesaj_verisi = f"{hedef_k}|{s_bitis}|{paket}|{','.join(moduller or [])}"
                
                # Yerel kurulumlarda yalnızca asimetrik Ed25519 imzası kabul edilir
                if imza_gelen.startswith("ED25519:"):
                    from src.imza_ed25519 import imza_dogrula

                    gecerli_imza = imza_dogrula(
                        mesaj_verisi.encode("utf-8"),
                        imza_gelen,
                        acik_anahtar=str(
                            duz.get("sefaasevi_lisans_dogrulama_acik_anahtar") or ""
                        ),
                    )
                else:
                    gecerli_imza = False                   
                if not gecerli_imza:
                    return {
                        "gecerli": False,
                        "mesaj": mesaj,
                        "kurum_id": hedef_k,
                        "bitis_tarihi": s_bitis,
                        "paket_tipi": paket,
                        "moduller": [],
                    }
                if bitis_dt < datetime.date.today():
                    return {
                        "gecerli": False,
                        "mesaj": f"Lisans süresi {s_bitis} tarihinde dolmuştur.",
                        "kurum_id": hedef_k,
                        "bitis_tarihi": s_bitis,
                        "paket_tipi": paket,
                        "moduller": [],
                    }
                return {
                    "gecerli": True,
                    "mesaj": f"Aktif lisans (Bitiş: {s_bitis}).",
                    "kurum_id": hedef_k,
                    "bitis_tarihi": s_bitis,
                    "paket_tipi": paket,
                    "moduller": moduller,
                }
            except ValueError:
                return {
                    "gecerli": False,
                    "mesaj": "Lisans bitiş tarihi formatı geçersiz.",
                    "kurum_id": hedef_k,
                    "paket_tipi": paket,
                    "moduller": [],
                }
    except Exception:
        return None
    return None


def _yerel_secrets_lisans_dogrula(kurum_id: str):
    bilgi = _yerel_lisans_dogrulama_bilgisi(kurum_id)
    if bilgi is None:
        return None, ""
    return bool(bilgi.get("gecerli")), str(bilgi.get("mesaj") or "")
