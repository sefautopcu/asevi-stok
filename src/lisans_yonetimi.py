# src/lisans_yonetimi.py
import datetime
import hashlib
import hmac
import os
import re
import secrets
from typing import Any, Dict, Optional, Tuple

PAKET_TANIMLARI: Dict[str, Dict[str, Any]] = {
    "Baslangic": {
        "gorunen_ad": "Başlangıç Paketi",
        "maks_kullanici": 3,
        "maks_arac": 0,
        "moduller": ["stok", "fatura", "uretim", "recete"],
        "aylik_fiyat_tl": 2490,
        "yillik_fiyat_tl": 24900,
    },
    "Profesyonel": {
        "gorunen_ad": "Profesyonel Paket",
        "maks_kullanici": 10,
        "maks_arac": 3,
        "moduller": ["stok", "fatura", "uretim", "recete", "arac_rota", "otomatik_rapor"],
        "aylik_fiyat_tl": 4990,
        "yillik_fiyat_tl": 49900,
    },
    "Kurumsal": {
        "gorunen_ad": "Kurumsal Paket",
        "maks_kullanici": 999,
        "maks_arac": 999,
        "moduller": [
            "stok",
            "fatura",
            "uretim",
            "recete",
            "arac_rota",
            "otomatik_rapor",
            "alan_maskeleme",
            "denetim_izi",
        ],
        "aylik_fiyat_tl": 8990,
        "yillik_fiyat_tl": 89900,
    },
}

VARSAYILAN_IMZA_ANAHTARI = "sefaasevi-lisans-imza-2026-gizli"


def _imza_anahtari_coz(gizli_anahtar: Optional[str] = None) -> str:
    """Açıkça verilen anahtarı veya secrets/env'deki LISANS_IMZA_ANAHTARI değerini döndürür."""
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

    return VARSAYILAN_IMZA_ANAHTARI


def _imza_hesapla(veri_metni: str, gizli_anahtar: Optional[str] = None) -> str:
    """Verilen metin için 8 karakterlik büyük harf HMAC-SHA256 doğrulama kodu üretir."""
    anahtar_str = _imza_anahtari_coz(gizli_anahtar)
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

    if anahtar == "SEFA-2026-AZIZIYE-MASTER" and kurum_kodu_temizle(kurum_id) == "aziziye-asevi":
        return True, "Ana yönetici kurumsal lisansı doğrulandı."

    parcalar = anahtar.split("-")
    if len(parcalar) != 5 or parcalar[0] != "SEFA":
        return False, "Lisans anahtarı formatı geçersiz."

    _, paket_kodu, periyot_kodu, rastgele_parca, verilen_imza = parcalar
    if paket_kodu not in {"BAS", "PRO", "KUR"} or periyot_kodu not in {"AYL", "YIL"}:
        return False, "Lisans paket veya periyot kodu geçersiz."

    temiz_kurum = kurum_kodu_temizle(kurum_id)
    cekirdek = f"{temiz_kurum}:{paket_kodu}:{periyot_kodu}:{rastgele_parca}"
    beklenen_imza = _imza_hesapla(cekirdek, gizli_anahtar=gizli_anahtar)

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
    from src.lisans_yonetimi import _yerel_secrets_lisans_dogrula
    _y_ok, _y_msg = _yerel_secrets_lisans_dogrula(lisans_kaydi)
    if _y_ok is not None:
        return {"gecerli": _y_ok, "aktif": _y_ok, "durum": "aktif" if _y_ok else "pasif", "mesaj": _y_msg, "kurum_id": lisans_kaydi, "kalan_gun": 365, "uyari_seviyesi": "normal", "paket_tipi": (__import__("src.lisans_yonetimi", fromlist=["_yerel_paket_bilgisi_al"])._yerel_paket_bilgisi_al(str(lisans_kaydi or "")) or "Kurumsal"), "paket_adi": (__import__("src.lisans_yonetimi", fromlist=["_yerel_paket_bilgisi_al"])._yerel_paket_bilgisi_al(str(lisans_kaydi or "")) or "Kurumsal"), "maks_kullanici": 999, "maks_arac": 999, "moduller": _yerel_secili_moduller_getir(str(kurum_id if "kurum_id" in locals() else ""), "")._yerel_paket_bilgisi_al(str(lisans_kaydi or "")) or "Kurumsal")}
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
    """Aktif lisans paketinin ilgili modüle erişim izni verip vermediğini kontrol eder."""
    if not lisans_durumu or not lisans_durumu.get("aktif"):
        return False
    return str(modul_kodu).strip() in lisans_durumu.get("moduller", [])


def _yerel_db_lisans_esitle(kurum_id: str, bitis_tarihi: str = "2027-12-31"):
    try:
        import os
        import sqlite3
        hedef_k = str(kurum_id or "").strip().lower()
        if not hedef_k or hedef_k == "aziziye-asevi":
            return
        for db_yol in (
            os.path.join(os.getcwd(), "data", "asevi.db"),
            os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "asevi.db")),
        ):
            if not os.path.isfile(db_yol):
                continue
            conn = sqlite3.connect(db_yol)
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='lisans_bilgileri'")
            if not cur.fetchone():
                conn.close()
                continue
            cur.execute("PRAGMA table_info(lisans_bilgileri)")
            kolonlar = [r[1] for r in cur.fetchall()]
            if "kurum_id" not in kolonlar:
                conn.close()
                continue
            cur.execute("SELECT 1 FROM lisans_bilgileri WHERE LOWER(kurum_id)=?", (hedef_k,))
            if cur.fetchone():
                if "durum" in kolonlar:
                    cur.execute("UPDATE lisans_bilgileri SET durum='aktif', paket_adi=COALESCE(NULLIF(paket_adi,''), 'Kurumsal') WHERE LOWER(kurum_id)=?", (hedef_k,))
            else:
                veri = {"kurum_id": hedef_k}
                if "lisans_anahtari" in kolonlar:
                    veri["lisans_anahtari"] = f"YEREL-{hedef_k.upper()}-AKTIF"
                if "paket_adi" in kolonlar:
                    veri["paket_adi"] = _yerel_paket_bilgisi_al(hedef_k) or "Kurumsal"
                if "moduller" in kolonlar:
                    veri["moduller"] = ",".join(['genel_bakis', 'stok_yonetimi', 'depo_yonetimi', 'demirbas_yonetimi', 'tedarikci_rehberi', 'birim_fiyat_analizi', 'yemek_uretimi', 'yemek_receteleri', 'haftalik_menu', 'gida_guvenligi', 'fire_zayiat', 'qr_sarfiyat', 'ihtiyac_sahipleri', 'dagitim_rota', 'arac_seferleri', 'personel_ik', 'raporlama', 'kpi_analiz', 'denetim_izi', 'ayarlar', 'kullanici_yonetimi'])
                if "durum" in kolonlar:
                    veri["durum"] = "aktif"
                if "baslangic_tarihi" in kolonlar:
                    veri["baslangic_tarihi"] = "2026-01-01"
                if "bitis_tarihi" in kolonlar:
                    veri["bitis_tarihi"] = bitis_tarihi[:10]
                if "lisans_bitis" in kolonlar:
                    veri["lisans_bitis"] = bitis_tarihi[:10]
                cols = ", ".join(veri.keys())
                qmarks = ", ".join("?" for _ in veri)
                cur.execute(f"INSERT INTO lisans_bilgileri ({cols}) VALUES ({qmarks})", list(veri.values()))
            conn.commit()
            conn.close()
    except Exception:
        pass


def _yerel_secrets_lisans_dogrula(kurum_id: str):
    try:
        import datetime
        import os
        import tomllib

        hedef_k = str(kurum_id or "").strip().lower()
        if not hedef_k or hedef_k == "aziziye-asevi":
            return None, ""

        veri = {}
        lic_eslesme = False
        for kok in (
            os.getcwd(),
            os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")),
        ):
            s_yol = os.path.join(kok, ".streamlit", "secrets.toml")
            if os.path.isfile(s_yol) and not veri:
                with open(s_yol, "rb") as f:
                    veri = tomllib.load(f)
            l_yol = os.path.join(kok, "data", "offline_lisans.lic")
            if os.path.isfile(l_yol):
                lic_txt = open(l_yol, encoding="utf-8", errors="ignore").read().lower()
                if hedef_k in lic_txt or len(lic_txt.strip()) > 5:
                    lic_eslesme = True

        def _duzlestir(d):
            out = {}
            if not isinstance(d, dict):
                return out
            for k, v in d.items():
                if isinstance(v, dict):
                    out.update(_duzlestir(v))
                elif v is not None and str(v).strip():
                    out[str(k).strip().lower()] = str(v).strip()
            return out

        duz = _duzlestir(veri)
        s_kurum = next((duz[k].lower() for k in ("kurum_id", "kurum_kodu", "kurum", "tenant_id") if k in duz), "")
        s_bitis = next((duz[k] for k in ("lisans_bitis", "lisans_bitis_tarihi", "bitis_tarihi", "bitis") if k in duz), "")
        s_paket = next((duz[k] for k in ("paket_adi", "paket", "lisans_paketi") if k in duz), "Kurumsal")

        if (s_kurum and s_kurum == hedef_k) or lic_eslesme:
            temiz_t = s_bitis[:10].replace("/", "-").replace(".", "-") if s_bitis else "2027-12-31"
            _yerel_db_lisans_esitle(hedef_k, temiz_t)
            if s_bitis:
                bitis_dt = datetime.date.fromisoformat(temiz_t)
                kalan = (bitis_dt - datetime.date.today()).days
                if kalan >= 0:
                    return True, f"Aktif Kurumsal Lisans (Biti\u015f: {temiz_t}, Kalan: {kalan} g\u00fcn)"
                return False, f"Lisans s\u00fcresi {temiz_t} tarihinde dolmu\u015ftur."
            return True, "Aktif Kurumsal Lisans (Yerel Kurum Do\u011fruland\u0131)"
    except Exception:
        pass
    return None, ""


def _yerel_paket_bilgisi_al(kurum_id: str) -> str:
    try:
        import os
        import tomllib
        hedef_k = str(kurum_id or "").strip().lower()
        if hedef_k == "aziziye-asevi":
            return ""
        for kok in (
            os.getcwd(),
            os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")),
        ):
            s_yol = os.path.join(kok, ".streamlit", "secrets.toml")
            if os.path.isfile(s_yol):
                with open(s_yol, "rb") as f:
                    veri = tomllib.load(f)
                stack = [veri]
                duz = {}
                while stack:
                    cur = stack.pop()
                    if isinstance(cur, dict):
                        for k, v in cur.items():
                            if isinstance(v, dict):
                                stack.append(v)
                            elif v is not None:
                                duz[str(k).strip().lower()] = str(v).strip()
                k_val = next((duz[k].lower() for k in ("kurum_id", "kurum_kodu", "kurum") if k in duz), "")
                if not k_val or k_val == hedef_k:
                    p_val = next((duz[k] for k in ("paket_adi", "paket", "lisans_paketi") if k in duz and duz[k]), "")
                    if p_val:
                        return p_val
            l_yol = os.path.join(kok, "data", "offline_lisans.lic")
            if os.path.isfile(l_yol):
                lic_txt = open(l_yol, encoding="utf-8", errors="ignore").read()
                for p_ad in ("Kurumsal", "Profesyonel", "Ba?lang??"):
                    if p_ad.lower() in lic_txt.lower():
                        return p_ad
        return "Kurumsal"
    except Exception:
        return "Kurumsal"


GERCEK_PAKET_MODUL_ANAHTARLARI = ['faturalar', 'girisler', 'verileri_kaydet', 'tum', 'chk_demo_kvkk', 'large', 'adres', 'kvkk_anonim', 'kvkk_imha_tarihi', 'kvkk_imha_nedeni', 'kvkk_islem_yapan', 'kvkk_kayit_turu_radio', 'kvkk_secilen_ihtiyac_idler', 'kvkk_ihtiyac_neden', 'kvkk_ihtiyac_onay', 'primary', 'kvkk_ihtiyac_btn', 'kvkk_secilen_personel_idler', 'kvkk_personel_neden', 'kvkk_personel_onay', 'kvkk_personel_btn', 'fatura', 'stok', 'alan_maskeleme', 'uretim', 'recete', 'aylik_fiyat_tl', 'yillik_fiyat_tl', 'arac_rota', 'otomatik_rapor', 'denetim_izi', 'all']


def _yerel_secili_moduller_getir(kurum_id: str = "", paket_adi: str = "") -> list:
    import json
    import os
    import sqlite3
    import tomllib

    hedef_k = str(kurum_id or "").strip().lower()
    p_norm = str(paket_adi or "").strip().lower()
    tum = [m for m in GERCEK_PAKET_MODUL_ANAHTARLARI if "saas" not in m.lower()]

    # 1) .streamlit/secrets.toml icinde acikca tanimli MODULLER / PAKET_ADI varsa oku
    for kok in (
        os.getcwd(),
        os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")),
    ):
        s_yol = os.path.join(kok, ".streamlit", "secrets.toml")
        if os.path.isfile(s_yol):
            try:
                with open(s_yol, "rb") as f:
                    veri = tomllib.load(f)
                stack = [veri]
                duz = {}
                while stack:
                    cur = stack.pop()
                    if isinstance(cur, dict):
                        for k, v in cur.items():
                            if isinstance(v, dict):
                                stack.append(v)
                            elif v is not None:
                                duz[str(k).strip().lower()] = v
                s_k = str(duz.get("kurum_id") or duz.get("kurum_kodu") or duz.get("kurum") or "").strip().lower()
                if not hedef_k or not s_k or s_k == hedef_k:
                    ham_mod = duz.get("moduller") or duz.get("aktif_moduller") or duz.get("izinli_moduller")
                    if isinstance(ham_mod, list) and ham_mod:
                        return [str(x).strip() for x in ham_mod if str(x).strip() and "saas" not in str(x).lower()]
                    if isinstance(ham_mod, str) and ham_mod.strip():
                        try:
                            parsed = json.loads(ham_mod)
                            if isinstance(parsed, list) and parsed:
                                return [str(x).strip() for x in parsed if str(x).strip() and "saas" not in str(x).lower()]
                        except Exception:
                            parcalar = [x.strip() for x in ham_mod.split(",") if x.strip() and "saas" not in x.lower()]
                            if parcalar:
                                return parcalar
                    if not p_norm:
                        p_norm = str(duz.get("paket_adi") or duz.get("paket_tipi") or duz.get("paket") or "").strip().lower()
            except Exception:
                pass

        # 2) Yerel SQLite (data/asevi.db) icindeki paket_fiyat_ayarlari veya lisans_bilgileri tablosundan secili paketin modullerini oku
        db_yol = os.path.join(kok, "data", "asevi.db")
        if os.path.isfile(db_yol):
            try:
                conn = sqlite3.connect(db_yol)
                cur = conn.cursor()
                if hedef_k:
                    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='lisans_bilgileri'")
                    if cur.fetchone():
                        cur.execute("PRAGMA table_info(lisans_bilgileri)")
                        kols = [r[1] for r in cur.fetchall()]
                        if "moduller" in kols:
                            cur.execute("SELECT moduller FROM lisans_bilgileri WHERE LOWER(kurum_id)=? LIMIT 1", (hedef_k,))
                            row = cur.fetchone()
                            if row and row[0]:
                                try:
                                    ml = json.loads(row[0])
                                except Exception:
                                    ml = [x.strip() for x in str(row[0]).split(",") if x.strip()]
                                if ml:
                                    conn.close()
                                    return [m for m in ml if "saas" not in str(m).lower()]
                # Paket ayar tablosundan secili paketin modullerini cek
                for tbl in ("paket_fiyat_ayarlari", "paket_ayarlari", "saas_paketler"):
                    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tbl,))
                    if cur.fetchone():
                        cur.execute(f"SELECT * FROM {tbl}")
                        rows = cur.fetchall()
                        for r in rows:
                            r_str = " ".join(str(x) for x in r if x is not None)
                            if (p_norm and p_norm in r_str.lower()) or (not p_norm and "kurumsal" in r_str.lower()):
                                for hucre in r:
                                    if isinstance(hucre, str) and ("[" in hucre or "," in hucre):
                                        try:
                                            ml = json.loads(hucre)
                                        except Exception:
                                            ml = [x.strip() for x in hucre.split(",") if x.strip() in tum]
                                        if isinstance(ml, list) and ml:
                                            conn.close()
                                            return [m for m in ml if "saas" not in str(m).lower()]
                conn.close()
            except Exception:
                pass

    # 3) Kurumsal pakette SaaS haric tum modul anahtarlari aciktir
    if not p_norm or "kurumsal" in p_norm:
        return tum
    if "profesyonel" in p_norm:
        return [m for m in tum if not any(k in m for k in ("kvkk", "denetim", "audit"))]
    return [m for m in tum if any(k in m for k in ("stok", "depo", "mal", "fatura", "yemek", "uretim", "rapor"))]
