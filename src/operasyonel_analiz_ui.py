# src/operasyonel_analiz_ui.py
from __future__ import annotations

import calendar
import datetime
import re
from html import escape as html_escape
from typing import Any

SAYFA_BASLIGI_OPERASYONEL_ANALIZ = "Operasyonel Analiz ve Uç Değer Raporları"

AY_ADLARI_TR = {
    1: "Ocak",
    2: "Şubat",
    3: "Mart",
    4: "Nisan",
    5: "Mayıs",
    6: "Haziran",
    7: "Temmuz",
    8: "Ağustos",
    9: "Eylül",
    10: "Ekim",
    11: "Kasım",
    12: "Aralık",
}

_TEST_ISIM_DESENI = re.compile(
    r"^(deneme|test|tes|ornek|örnek|sample|dummy|asdf|xxx)(\s*\d*)$",
    re.IGNORECASE,
)

_TUM_TARIH_ALANLARI = (
    "tarih",
    "fatura_tarihi",
    "alim_tarihi",
    "giris_tarihi",
    "uretim_tarihi",
    "eklenme_tarihi",
    "guncelleme_tarihi",
    "created_at",
    "updated_at",
    "baslangic",
)


def _test_kaydi_mi(ad: Any) -> bool:
    temiz = str(ad or "").strip()
    if not temiz:
        return True
    return bool(_TEST_ISIM_DESENI.match(temiz))


def _html_sikistir(html_metin: str) -> str:
    """Streamlit Markdown ayrıştırıcısının 4+ boşluklu satırları kod bloğu sanmasını önler."""
    return " ".join(satir.strip() for satir in html_metin.splitlines() if satir.strip())


def _sayi(deger: Any, varsayilan: float = 0.0) -> float:
    if deger is None or isinstance(deger, bool):
        return varsayilan
    if isinstance(deger, (int, float)):
        return float(deger)
    metin = str(deger).strip().replace("₺", "").replace(" ", "")
    if not metin:
        return varsayilan
    if "," in metin and "." in metin:
        if metin.rfind(",") > metin.rfind("."):
            metin = metin.replace(".", "").replace(",", ".")
        else:
            metin = metin.replace(",", "")
    elif "," in metin:
        metin = metin.replace(",", ".")
    try:
        return float(metin)
    except (TypeError, ValueError):
        return varsayilan


def tr_para_formatla(tutar: Any, maskeli: bool = False) -> str:
    if maskeli:
        return "*** ₺"
    deger = _sayi(tutar, 0.0)
    isaret = "-" if deger < 0 else ""
    mutlak = abs(deger)
    tam, ondalik = f"{mutlak:,.2f}".split(".")
    tam_tr = tam.replace(",", ".")
    return f"{isaret}{tam_tr},{ondalik} ₺"


def tr_kisa_para_formatla(tutar: Any, maskeli: bool = False) -> str:
    if maskeli:
        return "***"
    deger = _sayi(tutar, 0.0)
    mutlak = abs(deger)
    isaret = "-" if deger < 0 else ""
    if mutlak >= 1_000_000:
        return f"{isaret}{tr_sayi_formatla(mutlak / 1_000_000, 1)}M ₺"
    if mutlak >= 10_000:
        return f"{isaret}{tr_sayi_formatla(mutlak / 1_000, 0)}B ₺"
    return tr_para_formatla(deger)


def tr_sayi_formatla(sayi: Any, ondalik_basamak: int = 2) -> str:
    deger = _sayi(sayi, 0.0)
    if ondalik_basamak == 0 or float(deger).is_integer():
        return f"{int(round(deger)):,}".replace(",", ".")
    bicim = f"{deger:,.{ondalik_basamak}f}"
    tam, ondalik = bicim.split(".")
    return f"{tam.replace(',', '.')},{ondalik}"


def _tarih_ayristir(deger: Any) -> datetime.date | None:
    if isinstance(deger, datetime.datetime):
        return deger.date()
    if isinstance(deger, datetime.date):
        return deger
    metin = str(deger or "").strip()
    if not metin:
        return None
    parca = metin[:10]
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.datetime.strptime(parca, fmt).date()
        except ValueError:
            continue
    return None


def _kayit_tarihi_bul(
    kayit: dict[str, Any],
    tarih_alanlari: tuple[str, ...] = _TUM_TARIH_ALANLARI,
) -> datetime.date | None:
    for alan in tarih_alanlari:
        if kayit.get(alan):
            bulunan = _tarih_ayristir(kayit.get(alan))
            if bulunan is not None:
                return bulunan
    for anahtar, deger in kayit.items():
        if "tarih" in str(anahtar).lower() or "date" in str(anahtar).lower():
            bulunan = _tarih_ayristir(deger)
            if bulunan is not None:
                return bulunan
    return None


def kayitlari_tarihe_gore_filtrele(
    kayitlar: list[dict[str, Any]] | None,
    baslangic: datetime.date | None,
    bitis: datetime.date | None,
    tarih_alanlari: tuple[str, ...] = _TUM_TARIH_ALANLARI,
) -> list[dict[str, Any]]:
    if not isinstance(kayitlar, list):
        return []
    if baslangic is None and bitis is None:
        return [k for k in kayitlar if isinstance(k, dict)]

    sonuc: list[dict[str, Any]] = []
    for kayit in kayitlar:
        if not isinstance(kayit, dict):
            continue
        bulunan_tarih = _kayit_tarihi_bul(kayit, tarih_alanlari)
        if bulunan_tarih is None:
            continue
        if baslangic is not None and bulunan_tarih < baslangic:
            continue
        if bitis is not None and bulunan_tarih > bitis:
            continue
        sonuc.append(kayit)
    return sonuc


def _giris_satir_birim_fiyati(g: dict[str, Any]) -> float:
    """guncel_stok_ui.py ile birebir aynı birim fiyat formülü."""
    if g.get("birim_fiyat") is not None:
        return _sayi(g.get("birim_fiyat"), 0.0)
    if g.get("fiyat") is not None:
        return _sayi(g.get("fiyat"), 0.0)
    toplam_tutar = _sayi(g.get("toplam_tutar") or g.get("tutar"), 0.0)
    ilk_miktar = _sayi(g.get("miktar"), 0.0)
    if toplam_tutar > 0 and ilk_miktar > 0:
        return toplam_tutar / ilk_miktar
    return 0.0


def _giris_satir_alim_tutari(g: dict[str, Any]) -> float:
    """mal_alim_ui.py ile birebir aynı satır alım tutarı formülü."""
    if g.get("birim_fiyat") is not None:
        return _sayi(g.get("fiyat"), 0.0)
    if g.get("fiyat") is not None:
        return _sayi(g.get("fiyat"), 0.0) * _sayi(g.get("miktar"), 0.0)
    toplam_tutar = _sayi(g.get("toplam_tutar") if g.get("toplam_tutar") is not None else g.get("tutar"), -1.0)
    if toplam_tutar >= 0:
        return toplam_tutar
    return 0.0


def _birim_donusum_katsayisi(kullanilan_birim: str, fiyat_birimi: str | None = None) -> float:
    kb = str(kullanilan_birim or "kg").strip().lower()
    fb = str(fiyat_birimi or "").strip().lower()
    if fb in ("kg", "lt", "l"):
        return 0.001 if kb in ("gr", "g", "ml") else 1.0
    if fb in ("gr", "g", "ml"):
        return 1000.0 if kb in ("kg", "lt", "l") else 1.0
    if kb in ("gr", "g", "ml"):
        return 0.001
    return 1.0


def _uc_deger_bul(
    ogeler: list[dict[str, Any]],
    deger_anahtari: str,
    etiket_anahtari: str = "ad",
    birim: str = "",
    para_mi: bool = False,
    ondalik: int = 2,
    ek_bilgi_fn=None,
    fiyat_maskeli: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    gecerliler = [
        o for o in ogeler
        if isinstance(o, dict) and o.get(deger_anahtari) is not None
    ]
    if not gecerliler:
        return None, None

    en_yuksek = max(gecerliler, key=lambda x: _sayi(x.get(deger_anahtari)))
    en_dusuk = min(gecerliler, key=lambda x: _sayi(x.get(deger_anahtari)))

    def _paketle(oge: dict[str, Any]) -> dict[str, Any]:
        ham = _sayi(oge.get(deger_anahtari))
        if para_mi:
            formatli = tr_para_formatla(ham, maskeli=fiyat_maskeli)
        else:
            formatli = f"{tr_sayi_formatla(ham, ondalik)} {birim}".strip()
        return {
            "ad": str(oge.get(etiket_anahtari) or "Bilinmeyen"),
            "deger": ham,
            "formatli": formatli,
            "detay": ek_bilgi_fn(oge) if callable(ek_bilgi_fn) else str(oge.get("detay") or ""),
        }

    return _paketle(en_yuksek), _paketle(en_dusuk)


def _yuzde_degisim_hesapla(mevcut: float, onceki: float) -> tuple[float, str, str]:
    if onceki <= 0 and mevcut <= 0:
        return 0.0, "%0,0 (Değişim yok)", "neutral"
    if onceki <= 0 < mevcut:
        return 100.0, "↑ Yeni dönem verisi", "up"
    fark_yuzde = ((mevcut - onceki) / onceki) * 100.0
    if fark_yuzde > 0.05:
        return fark_yuzde, f"↑ %{tr_sayi_formatla(fark_yuzde, 1)}", "up"
    if fark_yuzde < -0.05:
        return fark_yuzde, f"↓ %{tr_sayi_formatla(abs(fark_yuzde), 1)}", "down"
    return 0.0, "%0,0 (Sabit)", "neutral"


# =========================================================================
# 1. REÇETE VE YEMEK UÇ DEĞER HESAPLAMALARI
# =========================================================================
def analiz_recete_uc_degerleri(
    receteler: list[dict[str, Any]] | None,
    son_fiyat_saglayici=None,
    test_kayitlarini_gizle: bool = True,
    uretim_arsivi: list[dict[str, Any]] | None = None,
    fiyat_maskeli: bool = False,
) -> dict[str, Any]:
    ham_liste = [r for r in (receteler or []) if isinstance(r, dict)]
    gizlenen_test_sayisi = 0

    liste: list[dict[str, Any]] = []
    for r in ham_liste:
        ad = str(r.get("yemek_adi") or r.get("ad") or "").strip()
        if test_kayitlarini_gizle and _test_kaydi_mi(ad):
            gizlenen_test_sayisi += 1
            continue
        liste.append(r)

    kaynak_etiketi = "Kayıtlı Reçete"
    if not liste and uretim_arsivi:
        kaynak_etiketi = "Gerçekleşen Üretim Arşivi"
        uretim_gruplari: dict[str, dict[str, Any]] = {}
        for u in uretim_arsivi:
            if not isinstance(u, dict):
                continue
            y_ad = str(u.get("yemek_adi") or u.get("menu") or "").strip()
            if not y_ad or (test_kayitlarini_gizle and _test_kaydi_mi(y_ad)):
                continue
            porsiyon = max(_sayi(u.get("kisi_sayisi") or u.get("porsiyon"), 1.0), 1.0)
            maliyet = _sayi(u.get("toplam_maliyet") or u.get("maliyet"), 0.0)
            if maliyet <= 0:
                maliyet = _sayi(u.get("kisi_basi_maliyet"), 0.0) * porsiyon
            kalori = _sayi(u.get("toplam_kalori"), 0.0)
            if kalori <= 0:
                kalori = _sayi(u.get("kisi_basi_kalori") or u.get("kalori"), 0.0) * porsiyon

            malzemeler = u.get("malzemeler") or u.get("kalemler") or u.get("kullanilan_malzemeler") or []
            if not isinstance(malzemeler, list):
                malzemeler = []
            top_miktar = sum(_sayi(m.get("miktar"), 0.0) for m in malzemeler if isinstance(m, dict))

            grp = uretim_gruplari.setdefault(
                y_ad,
                {
                    "yemek_adi": y_ad,
                    "porsiyon_sayisi": 0.0,
                    "toplam_maliyet": 0.0,
                    "toplam_kalori": 0.0,
                    "toplam_miktar": 0.0,
                    "kalem_sayisi": len(malzemeler),
                    "revizyon_no": 0,
                },
            )
            grp["porsiyon_sayisi"] += porsiyon
            grp["toplam_maliyet"] += maliyet
            grp["toplam_kalori"] += kalori
            grp["toplam_miktar"] += top_miktar
            grp["kalem_sayisi"] = max(grp["kalem_sayisi"], len(malzemeler))
            grp["revizyon_no"] += 1

        for grp in uretim_gruplari.values():
            p = max(grp["porsiyon_sayisi"], 1.0)
            liste.append(
                {
                    "yemek_adi": grp["yemek_adi"],
                    "porsiyon_sayisi": p,
                    "toplam_maliyet": grp["toplam_maliyet"],
                    "toplam_kalori": grp["toplam_kalori"],
                    "kalemler": [],
                    "_kalem_sayisi_override": grp["kalem_sayisi"],
                    "_toplam_miktar_override": grp["toplam_miktar"],
                    "revizyon_no": grp["revizyon_no"],
                }
            )

    if not liste:
        return {
            "tablo": [],
            "rozetli_satirlar": [],
            "seri": [],
            "gizlenen_test_sayisi": gizlenen_test_sayisi,
            "aktif_recete_sayisi": 0,
            "kaynak_etiketi": kaynak_etiketi,
        }

    satirlar: list[dict[str, Any]] = []
    for r in liste:
        ad = str(r.get("yemek_adi") or r.get("ad") or "İsimsiz Reçete").strip()
        kalemler = r.get("kalemler") or r.get("yemek_recete_kalemleri") or r.get("malzemeler") or []
        if not isinstance(kalemler, list):
            kalemler = []
        gecerli_kalemler = [
            k for k in kalemler
            if isinstance(k, dict) and str(k.get("urun_adi") or k.get("urun") or "").strip()
        ]
        porsiyon = max(_sayi(r.get("porsiyon_sayisi") or r.get("porsiyon"), 1.0), 1.0)
        malzeme_cesidi = int(r.get("_kalem_sayisi_override") or len(gecerli_kalemler))

        toplam_miktar = _sayi(r.get("_toplam_miktar_override"), 0.0)
        hesaplanan_maliyet = 0.0
        hesaplanan_kalori = 0.0

        for k in gecerli_kalemler:
            u_ad = str(k.get("urun_adi") or k.get("urun") or "").strip()
            birim = str(k.get("birim") or "kg").strip()
            if "miktar" in k and k.get("miktar") is not None:
                brut_m = _sayi(k.get("miktar"), 0.0)
            else:
                brut_m = _sayi(k.get("porsiyon_basi_miktar"), 0.0) * porsiyon
            toplam_miktar += brut_m

            fire_orani = min(max(_sayi(k.get("fire_orani"), 0.0), 0.0), 99.0)
            net_m = brut_m * (1.0 - fire_orani / 100.0)

            kaynak = str(k.get("kaynak") or "STOK").strip().upper()
            ham_bf = k.get("birim_fiyat") if k.get("birim_fiyat") is not None else k.get("referans_birim_fiyat")
            bf = _sayi(ham_bf, 0.0)
            if bf <= 0.0 and kaynak not in ("BAĞIŞ", "BAGIS", "SIFIR MALİYET", "SIFIR_MALIYET") and callable(son_fiyat_saglayici):
                bf = _sayi(son_fiyat_saglayici(u_ad), 0.0)

            if kaynak not in ("BAĞIŞ", "BAGIS", "SIFIR MALİYET", "SIFIR_MALIYET") and bf > 0.0:
                carpan = _birim_donusum_katsayisi(birim, k.get("fiyat_birimi"))
                hesaplanan_maliyet += brut_m * carpan * bf

            kalori_birim = _sayi(k.get("kalori") if k.get("kalori") is not None else k.get("porsiyon_basi_kalori"), 0.0)
            kalori_miktar = net_m if fire_orani > 0 else brut_m
            hesaplanan_kalori += kalori_miktar * kalori_birim

        kayitli_toplam_maliyet = _sayi(r.get("toplam_maliyet"), 0.0)
        kayitli_porsiyon_maliyet = _sayi(
            r.get("porsiyon_basi_maliyet") if r.get("porsiyon_basi_maliyet") is not None else r.get("porsiyon_maliyeti"),
            0.0,
        )
        if hesaplanan_maliyet > 0:
            toplam_maliyet = hesaplanan_maliyet
        elif kayitli_toplam_maliyet > 0:
            toplam_maliyet = kayitli_toplam_maliyet
        else:
            toplam_maliyet = kayitli_porsiyon_maliyet * porsiyon

        kayitli_toplam_kalori = _sayi(r.get("toplam_kalori"), 0.0)
        kayitli_porsiyon_kalori = _sayi(
            r.get("porsiyon_basi_kalori") if r.get("porsiyon_basi_kalori") is not None else r.get("porsiyon_kalori"),
            0.0,
        )
        if hesaplanan_kalori > 0:
            toplam_kalori = hesaplanan_kalori
        elif kayitli_toplam_kalori > 0:
            toplam_kalori = kayitli_toplam_kalori
        else:
            toplam_kalori = kayitli_porsiyon_kalori * porsiyon

        porsiyon_maliyet = toplam_maliyet / porsiyon
        porsiyon_kalori = toplam_kalori / porsiyon
        porsiyon_miktar = toplam_miktar / porsiyon
        bin_kcal_maliyet = (
            (porsiyon_maliyet / porsiyon_kalori) * 1000.0
            if porsiyon_kalori > 0
            else None
        )
        revizyon_sayisi = int(_sayi(r.get("revizyon_no") or r.get("revizyon_sayisi"), 1))

        satirlar.append(
            {
                "ad": ad,
                "malzeme_cesidi": malzeme_cesidi,
                "porsiyon_miktar": porsiyon_miktar,
                "porsiyon_maliyet": porsiyon_maliyet,
                "porsiyon_kalori": porsiyon_kalori,
                "bin_kcal_maliyet": bin_kcal_maliyet,
                "revizyon_sayisi": revizyon_sayisi,
            }
        )

    cesit_max, cesit_min = _uc_deger_bul(satirlar, "malzeme_cesidi", birim="kalem", ondalik=0)
    miktar_max, miktar_min = _uc_deger_bul(satirlar, "porsiyon_miktar", birim="birim/porsiyon", ondalik=3)
    maliyet_max, maliyet_min = _uc_deger_bul(
        satirlar, "porsiyon_maliyet", para_mi=True, fiyat_maskeli=fiyat_maskeli
    )
    kalori_max, kalori_min = _uc_deger_bul(satirlar, "porsiyon_kalori", birim="kcal", ondalik=1)

    kcal_ekonomi_min, kcal_ekonomi_max = None, None
    kcal_gecerli = [s for s in satirlar if s.get("bin_kcal_maliyet") is not None]
    if kcal_gecerli:
        kcal_ekonomi_max, kcal_ekonomi_min = _uc_deger_bul(
            kcal_gecerli, "bin_kcal_maliyet", para_mi=True, fiyat_maskeli=fiyat_maskeli
        )

    rev_max, rev_min = _uc_deger_bul(satirlar, "revizyon_sayisi", birim="revizyon", ondalik=0)

    sirali = sorted(satirlar, key=lambda x: x["porsiyon_maliyet"], reverse=True)
    toplam_porsiyon_maliyet = sum(s["porsiyon_maliyet"] for s in sirali) or 1.0

    rozetli_satirlar = []
    for idx, s in enumerate(sirali):
        if idx == 0:
            durum, renk = "En Maliyetli", "amber"
        elif idx == len(sirali) - 1 and len(sirali) > 1:
            durum, renk = "En Ekonomik", "green"
        else:
            durum, renk = "Aktif Menü", "blue"
        pay = (s["porsiyon_maliyet"] / toplam_porsiyon_maliyet) * 100.0
        rozetli_satirlar.append(
            {
                "kaynak": s["ad"],
                "durum": durum,
                "renk": renk,
                "adet": f"{s['malzeme_cesidi']} kalem" if s["malzeme_cesidi"] > 0 else "Üretim Kaydı",
                "pay": "***" if fiyat_maskeli else f"%{tr_sayi_formatla(pay, 1)}",
                "tutar": tr_para_formatla(s["porsiyon_maliyet"], maskeli=fiyat_maskeli),
            }
        )

    tablo = [
        {
            "Yemek Adı": s["ad"],
            "Malzeme Çeşidi": s["malzeme_cesidi"],
            "Porsiyon Maliyeti": tr_para_formatla(s["porsiyon_maliyet"], maskeli=fiyat_maskeli),
            "Porsiyon Kalori (kcal)": tr_sayi_formatla(s["porsiyon_kalori"], 1),
            "1.000 kcal Maliyeti": (
                tr_para_formatla(s["bin_kcal_maliyet"], maskeli=fiyat_maskeli)
                if s["bin_kcal_maliyet"] is not None
                else "-"
            ),
            "Revizyon / Kayıt": s["revizyon_sayisi"],
        }
        for s in sirali
    ]

    seri = [{"etiket": s["ad"][:10], "deger": 0.0 if fiyat_maskeli else s["porsiyon_maliyet"]} for s in sirali]

    return {
        "malzeme_cesidi": (cesit_max, cesit_min),
        "malzeme_miktari": (miktar_max, miktar_min),
        "porsiyon_maliyeti": (maliyet_max, maliyet_min),
        "kalori": (kalori_max, kalori_min),
        "bin_kcal_verimlilik": (kcal_ekonomi_min, kcal_ekonomi_max),
        "revizyon": (rev_max, rev_min),
        "rozetli_satirlar": rozetli_satirlar,
        "seri": seri,
        "tablo": tablo,
        "gizlenen_test_sayisi": gizlenen_test_sayisi,
        "aktif_recete_sayisi": len(satirlar),
        "kaynak_etiketi": kaynak_etiketi,
    }


# =========================================================================
# 2. GÜNLÜK ÜRETİM VE TÜKETİM UÇ DEĞER HESAPLAMALARI
# =========================================================================
def analiz_uretim_uc_degerleri(
    uretim_arsivi: list[dict[str, Any]] | None,
    baslangic: datetime.date | None = None,
    bitis: datetime.date | None = None,
    fiyat_maskeli: bool = False,
) -> dict[str, Any]:
    filtreli = kayitlari_tarihe_gore_filtrele(uretim_arsivi, baslangic, bitis)
    if not filtreli:
        return {
            "tablo": [],
            "rozetli_satirlar": [],
            "gunluk_seri": [],
            "genel_porsiyon": 0.0,
            "genel_maliyet": 0.0,
            "genel_kalori": 0.0,
            "ort_kisi_kalori": 0.0,
        }

    yemek_ozet: dict[str, dict[str, Any]] = {}
    gun_ozet: dict[str, dict[str, float]] = {}
    parti_kayitlari: list[dict[str, Any]] = []

    for k in filtreli:
        yemek = str(k.get("yemek_adi") or k.get("menu") or "İsimsiz Yemek").strip()
        porsiyon = _sayi(k.get("kisi_sayisi") or k.get("porsiyon"), 0.0)
        maliyet = _sayi(k.get("toplam_maliyet") or k.get("maliyet"), 0.0)
        if maliyet <= 0 and porsiyon > 0:
            maliyet = _sayi(k.get("kisi_basi_maliyet"), 0.0) * porsiyon
        kalori = _sayi(k.get("toplam_kalori"), 0.0)
        if kalori <= 0 and porsiyon > 0:
            kalori = _sayi(k.get("kisi_basi_kalori") or k.get("kalori"), 0.0) * porsiyon
        tarih_obj = _kayit_tarihi_bul(k)
        tarih_str = tarih_obj.isoformat() if tarih_obj else str(k.get("tarih") or "")[:10]

        grp = yemek_ozet.setdefault(
            yemek,
            {
                "ad": yemek,
                "toplam_porsiyon": 0.0,
                "uretim_sayisi": 0,
                "toplam_maliyet": 0.0,
                "toplam_kalori": 0.0,
            },
        )
        grp["toplam_porsiyon"] += porsiyon
        grp["uretim_sayisi"] += 1
        grp["toplam_maliyet"] += maliyet
        grp["toplam_kalori"] += kalori

        if tarih_str:
            g_grp = gun_ozet.setdefault(tarih_str, {"porsiyon": 0.0, "maliyet": 0.0, "kalori": 0.0})
            g_grp["porsiyon"] += porsiyon
            g_grp["maliyet"] += maliyet
            g_grp["kalori"] += kalori

        parti_kayitlari.append(
            {
                "ad": f"{yemek} ({tarih_str or '-'})",
                "porsiyon": porsiyon,
            }
        )

    yemek_listesi = list(yemek_ozet.values())
    for y in yemek_listesi:
        p = y["toplam_porsiyon"]
        y["birim_maliyet"] = (y["toplam_maliyet"] / p) if p > 0 else 0.0
        y["birim_kalori"] = (y["toplam_kalori"] / p) if p > 0 else 0.0

    gun_listesi = [
        {"ad": t, "porsiyon": v["porsiyon"], "maliyet": v["maliyet"], "kalori": v["kalori"]}
        for t, v in sorted(gun_ozet.items())
    ]

    hacim_max, hacim_min = _uc_deger_bul(yemek_listesi, "toplam_porsiyon", birim="porsiyon", ondalik=0)
    siklik_max, siklik_min = _uc_deger_bul(yemek_listesi, "uretim_sayisi", birim="kez", ondalik=0)
    harcama_max, harcama_min = _uc_deger_bul(
        yemek_listesi, "toplam_maliyet", para_mi=True, fiyat_maskeli=fiyat_maskeli
    )
    birim_maliyet_max, birim_maliyet_min = _uc_deger_bul(
        yemek_listesi, "birim_maliyet", para_mi=True, fiyat_maskeli=fiyat_maskeli
    )
    kalori_max, kalori_min = _uc_deger_bul(yemek_listesi, "toplam_kalori", birim="kcal", ondalik=0)
    gun_max, gun_min = _uc_deger_bul(gun_listesi, "porsiyon", birim="porsiyon", ondalik=0)
    parti_max, parti_min = _uc_deger_bul(parti_kayitlari, "porsiyon", birim="porsiyon", ondalik=0)

    sirali = sorted(yemek_listesi, key=lambda x: x["toplam_porsiyon"], reverse=True)
    genel_porsiyon = sum(y["toplam_porsiyon"] for y in sirali)
    bolen_porsiyon = genel_porsiyon or 1.0
    genel_maliyet = sum(y["toplam_maliyet"] for y in sirali)
    genel_kalori = sum(y["toplam_kalori"] for y in sirali)
    ort_kisi_kalori = (genel_kalori / genel_porsiyon) if genel_porsiyon > 0 else 0.0

    rozetli_satirlar = []
    for idx, y in enumerate(sirali):
        if idx == 0:
            durum, renk = "En Çok Üretilen", "green"
        elif idx == len(sirali) - 1 and len(sirali) > 1:
            durum, renk = "En Az Üretilen", "amber"
        else:
            durum, renk = "Aktif Üretim", "blue"
        pay = (y["toplam_porsiyon"] / bolen_porsiyon) * 100.0
        rozetli_satirlar.append(
            {
                "kaynak": y["ad"],
                "durum": durum,
                "renk": renk,
                "adet": f"{tr_sayi_formatla(y['toplam_porsiyon'], 0)} pors. · {tr_sayi_formatla(y['birim_kalori'], 0)} kcal",
                "pay": f"%{tr_sayi_formatla(pay, 1)}",
                "tutar": tr_para_formatla(y["toplam_maliyet"], maskeli=fiyat_maskeli),
            }
        )

    tablo = [
        {
            "Yemek Adı": y["ad"],
            "Üretim Sıklığı": y["uretim_sayisi"],
            "Toplam Porsiyon": tr_sayi_formatla(y["toplam_porsiyon"], 0),
            "Toplam Maliyet": tr_para_formatla(y["toplam_maliyet"], maskeli=fiyat_maskeli),
            "Ort. Porsiyon Maliyeti": tr_para_formatla(y["birim_maliyet"], maskeli=fiyat_maskeli),
            "Ort. Porsiyon Kalori (kcal)": tr_sayi_formatla(y["birim_kalori"], 1),
            "Toplam Kalori (kcal)": tr_sayi_formatla(y["toplam_kalori"], 0),
        }
        for y in sirali
    ]

    gunluk_seri = [
        {
            "etiket": g["ad"][5:],
            "porsiyon": g["porsiyon"],
            "maliyet": 0.0 if fiyat_maskeli else g["maliyet"],
            "kalori": g["kalori"],
        }
        for g in gun_listesi[-30:]
    ]

    return {
        "uretim_hacmi": (hacim_max, hacim_min),
        "uretim_sikligi": (siklik_max, siklik_min),
        "toplam_harcama": (harcama_max, harcama_min),
        "birim_maliyet": (birim_maliyet_max, birim_maliyet_min),
        "toplam_kalori": (kalori_max, kalori_min),
        "gunluk_zirve": (gun_max, gun_min),
        "parti_olcegi": (parti_max, parti_min),
        "genel_porsiyon": genel_porsiyon,
        "genel_maliyet": genel_maliyet,
        "genel_kalori": genel_kalori,
        "ort_kisi_kalori": ort_kisi_kalori,
        "gunluk_seri": gunluk_seri,
        "rozetli_satirlar": rozetli_satirlar,
        "tablo": tablo,
    }


# =========================================================================
# 3. DEPO, STOK, SKT, DEPO DAĞILIMI VE EN ÇOK TÜKETİLEN MALZEMELER
# =========================================================================
def analiz_depo_stok_uc_degerleri(
    girisler: list[dict[str, Any]] | None,
    kullanim_loglari: list[dict[str, Any]] | None = None,
    baslangic: datetime.date | None = None,
    bitis: datetime.date | None = None,
    bugun: datetime.date | None = None,
    fiyat_maskeli: bool = False,
) -> dict[str, Any]:
    stok_listesi = [g for g in (girisler or []) if isinstance(g, dict)]
    log_filtreli = kayitlari_tarihe_gore_filtrele(kullanim_loglari, baslangic, bitis)
    referans_gun = bugun or datetime.date.today()

    if not stok_listesi and not log_filtreli:
        return {
            "tablo": [],
            "rozetli_satirlar": [],
            "depo_dagilimi_satirlar": [],
            "en_cok_tuketilen_satirlar": [],
            "toplam_deger": 0.0,
            "toplam_alim_tutari": 0.0,
        }

    urun_ozet: dict[str, dict[str, Any]] = {}
    depo_ozet: dict[str, dict[str, Any]] = {}
    skt_kayitlari: list[dict[str, Any]] = []
    kumulatif_alim_tutari = 0.0

    for g in stok_listesi:
        urun = str(g.get("urun") or g.get("urun_adi") or "İsimsiz Ürün").strip()
        depo = str(g.get("depo") or "Genel Depo").strip()
        birim = str(g.get("birim") or "birim").strip()
        kalan = max(_sayi(g.get("kalan") if g.get("kalan") is not None else g.get("miktar"), 0.0), 0.0)

        satir_bf = _giris_satir_birim_fiyati(g)
        parti_degeri = kalan * satir_bf
        kumulatif_alim_tutari += _giris_satir_alim_tutari(g)

        d_grp = depo_ozet.setdefault(
            depo,
            {"ad": depo, "parti_sayisi": 0, "stok_degeri": 0.0, "urunler": set()},
        )
        if kalan > 0:
            d_grp["parti_sayisi"] += 1
            d_grp["stok_degeri"] += parti_degeri
            d_grp["urunler"].add(urun)

        grp = urun_ozet.setdefault(
            urun,
            {
                "ad": urun,
                "birim": birim,
                "kalan_miktar": 0.0,
                "son_birim_fiyat": 0.0,
                "toplam_stok_degeri": 0.0,
                "tuketim_miktari": 0.0,
                "tuketim_tutari": 0.0,
                "fire_miktari": 0.0,
            },
        )
        grp["kalan_miktar"] += kalan
        grp["toplam_stok_degeri"] += parti_degeri
        if satir_bf > 0:
            grp["son_birim_fiyat"] = satir_bf

        skt_tarih = _tarih_ayristir(g.get("skt") or g.get("son_kullanma_tarihi"))
        if skt_tarih is not None and kalan > 0:
            kalan_gun = (skt_tarih - referans_gun).days
            skt_kayitlari.append(
                {
                    "ad": f"{urun} (SKT: {skt_tarih.strftime('%d.%m.%Y')})",
                    "kalan_gun": kalan_gun,
                }
            )

    for lg in log_filtreli:
        urun = str(lg.get("urun") or lg.get("urun_adi") or "").strip()
        if not urun:
            continue
        miktar = abs(_sayi(lg.get("miktar"), 0.0))
        tutar = abs(_sayi(lg.get("tutar") or lg.get("maliyet"), 0.0))
        tur = str(lg.get("tur") or "").strip().casefold()
        grp = urun_ozet.setdefault(
            urun,
            {
                "ad": urun,
                "birim": str(lg.get("birim") or "birim"),
                "kalan_miktar": 0.0,
                "son_birim_fiyat": 0.0,
                "toplam_stok_degeri": 0.0,
                "tuketim_miktari": 0.0,
                "tuketim_tutari": 0.0,
                "fire_miktari": 0.0,
            },
        )
        if "fire" in tur or "zayiat" in tur:
            grp["fire_miktari"] += miktar
        else:
            grp["tuketim_miktari"] += miktar
            grp["tuketim_tutari"] += tutar

    urun_listesi = list(urun_ozet.values())
    fiyatli_urunler = [u for u in urun_listesi if u["son_birim_fiyat"] > 0]
    stoklu_urunler = [u for u in urun_listesi if u["kalan_miktar"] > 0]
    fireli_urunler = [u for u in urun_listesi if u["fire_miktari"] > 0]

    birim_fiyat_max, birim_fiyat_min = _uc_deger_bul(
        fiyatli_urunler, "son_birim_fiyat", para_mi=True, fiyat_maskeli=fiyat_maskeli
    )
    stok_deger_max, stok_deger_min = _uc_deger_bul(
        stoklu_urunler, "toplam_stok_degeri", para_mi=True, fiyat_maskeli=fiyat_maskeli
    )
    miktar_max, miktar_min = _uc_deger_bul(
        stoklu_urunler,
        "kalan_miktar",
        ondalik=2,
        ek_bilgi_fn=lambda u: f"Birim: {u.get('birim', '')}",
    )
    tuketim_max, tuketim_min = _uc_deger_bul(
        urun_listesi,
        "tuketim_miktari",
        ondalik=2,
        ek_bilgi_fn=lambda u: f"Birim: {u.get('birim', '')}",
    )
    skt_en_uzun, skt_en_yakin = _uc_deger_bul(skt_kayitlari, "kalan_gun", birim="gün", ondalik=0)
    fire_max, fire_min = _uc_deger_bul(
        fireli_urunler,
        "fire_miktari",
        ondalik=2,
        ek_bilgi_fn=lambda u: f"Birim: {u.get('birim', '')}",
    )

    sirali = sorted(urun_listesi, key=lambda x: x["toplam_stok_degeri"], reverse=True)
    toplam_depo_degeri = sum(u["toplam_stok_degeri"] for u in sirali)
    bolen = toplam_depo_degeri or 1.0

    # Depo bazlı dağılım satırları
    sirali_depolar = sorted(depo_ozet.values(), key=lambda x: x["stok_degeri"], reverse=True)
    toplam_parti = sum(d["parti_sayisi"] for d in sirali_depolar) or 1
    depo_dagilimi_satirlar = []
    for idx, d in enumerate(sirali_depolar):
        pay = (
            (d["parti_sayisi"] / toplam_parti) * 100.0
            if fiyat_maskeli
            else (d["stok_degeri"] / bolen) * 100.0
        )
        depo_dagilimi_satirlar.append(
            {
                "kaynak": d["ad"],
                "durum": "Ana Depo" if idx == 0 else "Aktif Depo",
                "renk": "green" if idx == 0 else "blue",
                "adet": f"{len(d['urunler'])} çeşit · {d['parti_sayisi']} parti",
                "pay": f"%{tr_sayi_formatla(pay, 1)}",
                "tutar": (
                    f"{d['parti_sayisi']} parti"
                    if fiyat_maskeli
                    else tr_para_formatla(d["stok_degeri"])
                ),
            }
        )

    # En çok tüketilen ilk 10 malzeme satırları
    tuketilenler = sorted(
        [u for u in urun_listesi if u["tuketim_miktari"] > 0],
        key=lambda x: x["tuketim_miktari"],
        reverse=True,
    )[:10]
    toplam_tuketim_miktari = sum(u["tuketim_miktari"] for u in tuketilenler) or 1.0
    en_cok_tuketilen_satirlar = []
    for idx, u in enumerate(tuketilenler):
        pay = (u["tuketim_miktari"] / toplam_tuketim_miktari) * 100.0
        tahmini_tutar = (
            u["tuketim_tutari"]
            if u["tuketim_tutari"] > 0
            else u["tuketim_miktari"] * u["son_birim_fiyat"]
        )
        en_cok_tuketilen_satirlar.append(
            {
                "kaynak": u["ad"],
                "durum": f"#{idx + 1} Tüketim" if idx < 3 else "Yüksek Devir",
                "renk": "amber" if idx == 0 else ("green" if idx < 3 else "blue"),
                "adet": f"{tr_sayi_formatla(u['tuketim_miktari'], 2)} {u['birim']}",
                "pay": f"%{tr_sayi_formatla(pay, 1)}",
                "tutar": tr_para_formatla(tahmini_tutar, maskeli=fiyat_maskeli),
            }
        )

    rozetli_satirlar = []
    for idx, u in enumerate(sirali):
        if idx == 0:
            durum, renk = "En Yüksek Stok Değeri", "green"
        elif u["kalan_miktar"] <= 5:
            durum, renk = "Kritik Seviye", "amber"
        else:
            durum, renk = "Stokta Mevcut", "blue"
        pay = (u["toplam_stok_degeri"] / bolen) * 100.0
        rozetli_satirlar.append(
            {
                "kaynak": u["ad"],
                "durum": durum,
                "renk": renk,
                "adet": f"{tr_sayi_formatla(u['kalan_miktar'], 1)} {u['birim']}",
                "pay": "***" if fiyat_maskeli else f"%{tr_sayi_formatla(pay, 1)}",
                "tutar": tr_para_formatla(u["toplam_stok_degeri"], maskeli=fiyat_maskeli),
            }
        )

    tablo = [
        {
            "Ürün Adı": u["ad"],
            "Birim": u["birim"],
            "Kalan Stok": tr_sayi_formatla(u["kalan_miktar"], 2),
            "Son Birim Fiyat": tr_para_formatla(u["son_birim_fiyat"], maskeli=fiyat_maskeli),
            "Toplam Stok Değeri": tr_para_formatla(u["toplam_stok_degeri"], maskeli=fiyat_maskeli),
            "Dönem Tüketimi": tr_sayi_formatla(u["tuketim_miktari"], 2),
            "Dönem Firesi": tr_sayi_formatla(u["fire_miktari"], 2),
        }
        for u in sirali
    ]

    return {
        "birim_fiyat": (birim_fiyat_max, birim_fiyat_min),
        "stok_degeri": (stok_deger_max, stok_deger_min),
        "fiziksel_miktar": (miktar_max, miktar_min),
        "tuketim_hizi": (tuketim_max, tuketim_min),
        "skt_durumu": (skt_en_yakin, skt_en_uzun),
        "fire_durumu": (fire_max, fire_min),
        "toplam_deger": toplam_depo_degeri,
        "toplam_alim_tutari": kumulatif_alim_tutari,
        "depo_dagilimi_satirlar": depo_dagilimi_satirlar,
        "en_cok_tuketilen_satirlar": en_cok_tuketilen_satirlar,
        "rozetli_satirlar": rozetli_satirlar,
        "tablo": tablo,
    }


# =========================================================================
# 4. DAĞITIM, SEFER VE PERSONEL UÇ DEĞER HESAPLAMALARI
# =========================================================================
def analiz_dagitim_personel_uc_degerleri(
    dagitim_loglari: list[dict[str, Any]] | None = None,
    arac_seferleri: list[dict[str, Any]] | None = None,
    rota_teslimat: list[dict[str, Any]] | None = None,
    personeller: list[dict[str, Any]] | None = None,
    personel_izinleri: list[dict[str, Any]] | None = None,
    baslangic: datetime.date | None = None,
    bitis: datetime.date | None = None,
) -> dict[str, Any]:
    dagitim_f = kayitlari_tarihe_gore_filtrele(dagitim_loglari, baslangic, bitis)
    sefer_f = kayitlari_tarihe_gore_filtrele(arac_seferleri, baslangic, bitis)
    rota_f = kayitlari_tarihe_gore_filtrele(rota_teslimat, baslangic, bitis)
    izin_f = kayitlari_tarihe_gore_filtrele(
        personel_izinleri, baslangic, bitis, tarih_alanlari=("baslangic", "tarih")
    )

    rota_ozet: dict[str, float] = {}
    for r in rota_f:
        bolge = str(r.get("rota") or r.get("rota_adi") or r.get("mahalle") or r.get("adres") or "Genel Rota").strip()
        porsiyon = _sayi(r.get("porsiyon") or r.get("kisi_sayisi"), 1.0)
        rota_ozet[bolge] = rota_ozet.get(bolge, 0.0) + porsiyon
    if not rota_ozet:
        for d in dagitim_f:
            bolge = str(d.get("mahalle") or d.get("rota") or d.get("kisi") or "Genel Dağıtım").strip()
            porsiyon = _sayi(d.get("porsiyon") or d.get("kisi_sayisi"), 1.0)
            rota_ozet[bolge] = rota_ozet.get(bolge, 0.0) + porsiyon

    rota_listesi = [{"ad": k, "porsiyon": v} for k, v in rota_ozet.items()]
    rota_max, rota_min = _uc_deger_bul(rota_listesi, "porsiyon", birim="porsiyon", ondalik=0)

    arac_ozet: dict[str, dict[str, Any]] = {}
    sefer_kap_listesi: list[dict[str, Any]] = []
    for s in sefer_f:
        plaka = str(s.get("plaka") or s.get("arac") or "Tanımsız Araç").strip()
        km = max(_sayi(s.get("bitis_km"), 0.0) - _sayi(s.get("baslangic_km"), 0.0), _sayi(s.get("toplam_km"), 0.0))
        kap = _sayi(s.get("kap_sayisi") or s.get("porsiyon"), 0.0)
        grp = arac_ozet.setdefault(plaka, {"ad": plaka, "sefer": 0, "km": 0.0, "kap": 0.0})
        grp["sefer"] += 1
        grp["km"] += max(km, 0.0)
        grp["kap"] += kap
        if kap > 0:
            sefer_kap_listesi.append({"ad": f"{plaka} ({str(s.get('tarih') or '')[:10]})", "kap": kap})

    arac_listesi = list(arac_ozet.values())
    arac_sefer_max, arac_sefer_min = _uc_deger_bul(arac_listesi, "sefer", birim="sefer", ondalik=0)
    arac_km_max, arac_km_min = _uc_deger_bul(arac_listesi, "km", birim="km", ondalik=1)
    sefer_kap_max, sefer_kap_min = _uc_deger_bul(sefer_kap_listesi, "kap", birim="kap/porsiyon", ondalik=0)

    izin_ozet: dict[str, float] = {}
    for p in personeller or []:
        if isinstance(p, dict) and p.get("ad_soyad"):
            izin_ozet[str(p["ad_soyad"]).strip()] = 0.0
    for iz in izin_f:
        ad = str(iz.get("personel_ad") or iz.get("ad_soyad") or "").strip()
        if not ad:
            continue
        gun = _sayi(iz.get("gun_sayisi") or iz.get("sure"), 1.0)
        izin_ozet[ad] = izin_ozet.get(ad, 0.0) + max(gun, 0.0)

    izin_listesi = [{"ad": k, "izin_gun": v} for k, v in izin_ozet.items()]
    izin_max, izin_min = _uc_deger_bul(izin_listesi, "izin_gun", birim="gün", ondalik=0)

    sirali_rota = sorted(rota_listesi, key=lambda x: x["porsiyon"], reverse=True)
    toplam_dagitim = sum(r["porsiyon"] for r in sirali_rota) or 1.0

    rozetli_satirlar = []
    for idx, r in enumerate(sirali_rota):
        if idx == 0:
            durum, renk = "En Yoğun Rota", "green"
        elif idx == len(sirali_rota) - 1 and len(sirali_rota) > 1:
            durum, renk = "En Sakin Rota", "blue"
        else:
            durum, renk = "Aktif Rota", "blue"
        pay = (r["porsiyon"] / toplam_dagitim) * 100.0
        rozetli_satirlar.append(
            {
                "kaynak": r["ad"],
                "durum": durum,
                "renk": renk,
                "adet": tr_sayi_formatla(r["porsiyon"], 0),
                "pay": f"%{tr_sayi_formatla(pay, 1)}",
                "tutar": f"{tr_sayi_formatla(r['porsiyon'], 0)} kap",
            }
        )

    tablo = [
        {
            "Rota / Bölge": r["ad"],
            "Dağıtılan Porsiyon": tr_sayi_formatla(r["porsiyon"], 0),
        }
        for r in sirali_rota
    ]

    return {
        "rota_yogunlugu": (rota_max, rota_min),
        "arac_sefer": (arac_sefer_max, arac_sefer_min),
        "arac_km": (arac_km_max, arac_km_min),
        "sefer_kap": (sefer_kap_max, sefer_kap_min),
        "personel_izin": (izin_max, izin_min),
        "rozetli_satirlar": rozetli_satirlar,
        "tablo": tablo,
    }


# =========================================================================
# 5. AYLIK VE YILLIK KARŞILAŞTIRMA HESAPLAMALARI (KALORİ DAHİL)
# =========================================================================
def analiz_aylik_yillik_karsilastirma(
    uretim_arsivi: list[dict[str, Any]] | None,
    girisler: list[dict[str, Any]] | None,
    kullanim_loglari: list[dict[str, Any]] | None = None,
    referans_tarih: datetime.date | None = None,
    fiyat_maskeli: bool = False,
) -> dict[str, Any]:
    bugun = referans_tarih or datetime.date.today()
    bu_yil = bugun.year
    gecen_yil = bu_yil - 1

    bu_ay = bugun.month
    if bu_ay == 1:
        gecen_ay, gecen_ay_yil = 12, bu_yil - 1
    else:
        gecen_ay, gecen_ay_yil = bu_ay - 1, bu_yil

    aylik_ozet: dict[tuple[int, int], dict[str, float]] = {}
    yillik_ozet: dict[int, dict[str, float]] = {}

    def _donem_al(yil: int, ay: int) -> tuple[dict[str, float], dict[str, float]]:
        sablon = {
            "porsiyon": 0.0,
            "uretim_maliyet": 0.0,
            "toplam_kalori": 0.0,
            "uretim_gun": 0.0,
            "alim_tutar": 0.0,
            "fire_miktar": 0.0,
        }
        a = aylik_ozet.setdefault((yil, ay), dict(sablon))
        y = yillik_ozet.setdefault(yil, dict(sablon))
        return a, y

    for k in uretim_arsivi or []:
        if not isinstance(k, dict):
            continue
        t = _kayit_tarihi_bul(k) or bugun
        porsiyon = _sayi(k.get("kisi_sayisi") or k.get("porsiyon"), 0.0)
        maliyet = _sayi(k.get("toplam_maliyet") or k.get("maliyet"), 0.0)
        if maliyet <= 0 and porsiyon > 0:
            maliyet = _sayi(k.get("kisi_basi_maliyet"), 0.0) * porsiyon
        kalori = _sayi(k.get("toplam_kalori"), 0.0)
        if kalori <= 0 and porsiyon > 0:
            kalori = _sayi(k.get("kisi_basi_kalori") or k.get("kalori"), 0.0) * porsiyon

        a, y = _donem_al(t.year, t.month)
        a["porsiyon"] += porsiyon
        a["uretim_maliyet"] += maliyet
        a["toplam_kalori"] += kalori
        a["uretim_gun"] += 1.0
        y["porsiyon"] += porsiyon
        y["uretim_maliyet"] += maliyet
        y["toplam_kalori"] += kalori
        y["uretim_gun"] += 1.0

    for g in girisler or []:
        if not isinstance(g, dict):
            continue
        t = _kayit_tarihi_bul(g) or bugun
        tutar = _giris_satir_alim_tutari(g)
        a, y = _donem_al(t.year, t.month)
        a["alim_tutar"] += tutar
        y["alim_tutar"] += tutar

    for lg in kullanim_loglari or []:
        if not isinstance(lg, dict):
            continue
        t = _kayit_tarihi_bul(lg) or bugun
        tur = str(lg.get("tur") or "").casefold()
        if "fire" in tur or "zayiat" in tur:
            miktar = abs(_sayi(lg.get("miktar"), 0.0))
            a, y = _donem_al(t.year, t.month)
            a["fire_miktar"] += miktar
            y["fire_miktar"] += miktar

    bos_veri = {
        "porsiyon": 0.0,
        "uretim_maliyet": 0.0,
        "toplam_kalori": 0.0,
        "uretim_gun": 0.0,
        "alim_tutar": 0.0,
        "fire_miktar": 0.0,
    }
    bu_ay_veri = aylik_ozet.get((bu_yil, bu_ay), dict(bos_veri))
    gecen_ay_veri = aylik_ozet.get((gecen_ay_yil, gecen_ay), dict(bos_veri))
    bu_yil_veri = yillik_ozet.get(bu_yil, dict(bos_veri))
    gecen_yil_veri = yillik_ozet.get(gecen_yil, dict(bos_veri))

    son_12_ay_seri: list[dict[str, Any]] = []
    cur_y, cur_m = bu_yil, bu_ay
    gecici_aylar: list[tuple[int, int]] = []
    for _ in range(12):
        gecici_aylar.append((cur_y, cur_m))
        if cur_m == 1:
            cur_m = 12
            cur_y -= 1
        else:
            cur_m -= 1
    for y_k, m_k in reversed(gecici_aylar):
        v = aylik_ozet.get((y_k, m_k), dict(bos_veri))
        son_12_ay_seri.append(
            {
                "etiket": f"{AY_ADLARI_TR[m_k][:3]} {str(y_k)[2:]}",
                "ay_tam": f"{AY_ADLARI_TR[m_k]} {y_k}",
                "porsiyon": v["porsiyon"],
                "maliyet": 0.0 if fiyat_maskeli else v["uretim_maliyet"],
                "kalori": v["toplam_kalori"],
                "alim": 0.0 if fiyat_maskeli else v["alim_tutar"],
            }
        )

    aylik_tablo: list[dict[str, Any]] = []
    for (y_k, m_k), v in sorted(aylik_ozet.items(), reverse=True):
        ort_porsiyon = (v["uretim_maliyet"] / v["porsiyon"]) if v["porsiyon"] > 0 else 0.0
        ort_kalori = (v["toplam_kalori"] / v["porsiyon"]) if v["porsiyon"] > 0 else 0.0
        aylik_tablo.append(
            {
                "Dönem (Ay/Yıl)": f"{AY_ADLARI_TR[m_k]} {y_k}",
                "Üretim Kaydı": int(v["uretim_gun"]),
                "Toplam Porsiyon": tr_sayi_formatla(v["porsiyon"], 0),
                "Toplam Kalori (kcal)": tr_sayi_formatla(v["toplam_kalori"], 0),
                "Ort. Kişi Kalori": f"{tr_sayi_formatla(ort_kalori, 0)} kcal",
                "Üretim Maliyeti": tr_para_formatla(v["uretim_maliyet"], maskeli=fiyat_maskeli),
                "Ort. Porsiyon Maliyeti": tr_para_formatla(ort_porsiyon, maskeli=fiyat_maskeli),
                "Depo Alım Tutarı": tr_para_formatla(v["alim_tutar"], maskeli=fiyat_maskeli),
                "Fire Miktarı": tr_sayi_formatla(v["fire_miktar"], 1),
            }
        )

    yillik_tablo: list[dict[str, Any]] = []
    for y_k, v in sorted(yillik_ozet.items(), reverse=True):
        ort_porsiyon = (v["uretim_maliyet"] / v["porsiyon"]) if v["porsiyon"] > 0 else 0.0
        ort_kalori = (v["toplam_kalori"] / v["porsiyon"]) if v["porsiyon"] > 0 else 0.0
        yillik_tablo.append(
            {
                "Yıl": str(y_k),
                "Üretim Kaydı": int(v["uretim_gun"]),
                "Toplam Porsiyon": tr_sayi_formatla(v["porsiyon"], 0),
                "Toplam Kalori (kcal)": tr_sayi_formatla(v["toplam_kalori"], 0),
                "Ort. Kişi Kalori": f"{tr_sayi_formatla(ort_kalori, 0)} kcal",
                "Yıllık Üretim Maliyeti": tr_para_formatla(v["uretim_maliyet"], maskeli=fiyat_maskeli),
                "Ort. Porsiyon Maliyeti": tr_para_formatla(ort_porsiyon, maskeli=fiyat_maskeli),
                "Yıllık Depo Alımı": tr_para_formatla(v["alim_tutar"], maskeli=fiyat_maskeli),
                "Yıllık Fire": tr_sayi_formatla(v["fire_miktar"], 1),
            }
        )

    toplam_alim_tum_yillar = sum(v["alim_tutar"] for v in yillik_ozet.values())

    return {
        "bu_ay_etiket": f"{AY_ADLARI_TR[bu_ay]} {bu_yil}",
        "gecen_ay_etiket": f"{AY_ADLARI_TR[gecen_ay]} {gecen_ay_yil}",
        "bu_ay": bu_ay_veri,
        "gecen_ay": gecen_ay_veri,
        "bu_yil_etiket": str(bu_yil),
        "gecen_yil_etiket": str(gecen_yil),
        "bu_yil": bu_yil_veri,
        "gecen_yil": gecen_yil_veri,
        "toplam_alim_tum_yillar": toplam_alim_tum_yillar,
        "son_12_ay_seri": son_12_ay_seri,
        "aylik_tablo": aylik_tablo,
        "yillik_tablo": yillik_tablo,
    }


# =========================================================================
# MODERN NOKTA-MATRİS / SPARKBAR / İLERLEME ÇUBUĞU SVG ÜRETİCİLERİ
# =========================================================================
def _svg_mini_dot_matrix(degerler: list[float], aktif_renk: str = "#f97316", sutun_sayisi: int = 24, satir_sayisi: int = 6) -> str:
    veri = list(degerler[-sutun_sayisi:]) if degerler else [0.0] * sutun_sayisi
    while len(veri) < sutun_sayisi:
        veri.insert(0, 0.0)
    maks = max(veri) if max(veri) > 0 else 1.0

    genislik = sutun_sayisi * 11
    yukseklik = satir_sayisi * 7
    noktalar: list[str] = []
    for c_idx, val in enumerate(veri):
        aktif_adet = int(round((val / maks) * satir_sayisi)) if val > 0 else 0
        for r_idx in range(satir_sayisi):
            y_pos = yukseklik - ((r_idx + 1) * 7) + 1
            x_pos = c_idx * 11 + 1
            renk = aktif_renk if r_idx < aktif_adet else "#1c222d"
            noktalar.append(f'<rect x="{x_pos}" y="{y_pos}" width="3.5" height="3.5" rx="1" fill="{renk}"/>')

    return (
        f'<svg viewBox="0 0 {genislik} {yukseklik}" width="100%" height="44" preserveAspectRatio="none" '
        f'style="display:block;margin-top:10px;">{"".join(noktalar)}</svg>'
    )


def _svg_mini_sparkbars(degerler: list[float], aktif_renk: str = "#3b82f6", sutun_sayisi: int = 32) -> str:
    veri = list(degerler[-sutun_sayisi:]) if degerler else [0.0] * sutun_sayisi
    while len(veri) < sutun_sayisi:
        veri.insert(0, 0.0)
    maks = max(veri) if max(veri) > 0 else 1.0

    genislik = sutun_sayisi * 8
    yukseklik = 44
    cubuklar: list[str] = []
    for idx, val in enumerate(veri):
        oran = (val / maks) if val > 0 else 0.0
        h = max(int(round(oran * 38)), 5)
        y_pos = yukseklik - h
        x_pos = idx * 8 + 2
        renk = aktif_renk if val > 0 else "#1c222d"
        cubuklar.append(f'<rect x="{x_pos}" y="{y_pos}" width="2.4" height="{h}" rx="1.2" fill="{renk}"/>')

    return (
        f'<svg viewBox="0 0 {genislik} {yukseklik}" width="100%" height="44" preserveAspectRatio="none" '
        f'style="display:block;margin-top:10px;">{"".join(cubuklar)}</svg>'
    )


def _svg_ana_dot_matrix_grafik(
    seri: list[dict[str, Any]],
    deger_anahtari: str = "maliyet",
    para_mi: bool = True,
    aktif_renk: str = "#2563eb",
    sutun_sayisi: int = 44,
    satir_sayisi: int = 12,
    fiyat_maskeli: bool = False,
) -> str:
    ham_liste = list(seri[-sutun_sayisi:]) if seri else []
    etiketler = [str(x.get("etiket") or "") for x in ham_liste]
    degerler = [_sayi(x.get(deger_anahtari), 0.0) for x in ham_liste]

    while len(degerler) < sutun_sayisi:
        degerler.insert(0, 0.0)
        etiketler.insert(0, "")

    maks = max(degerler) if (degerler and max(degerler) > 0) else 100.0
    ust_tavan = maks * 1.15

    sol_bosluk = 72
    alt_bosluk = 28
    hucre_w = 15
    hucre_h = 14
    grafik_w = sutun_sayisi * hucre_w
    grafik_h = satir_sayisi * hucre_h
    toplam_w = sol_bosluk + grafik_w + 16
    toplam_h = grafik_h + alt_bosluk + 10

    ogeler: list[str] = []

    for kademe in range(4):
        oran = kademe / 3.0
        y_val = ust_tavan * oran
        y_pos = 10 + grafik_h - (oran * grafik_h)
        etiket_str = (
            tr_kisa_para_formatla(y_val, maskeli=fiyat_maskeli)
            if para_mi
            else tr_sayi_formatla(y_val, 0)
        )
        ogeler.append(
            f'<text x="{sol_bosluk - 10}" y="{y_pos:.1f}" text-anchor="end" '
            f'fill="#64748b" font-size="11" font-family="Plus Jakarta Sans, sans-serif">{html_escape(etiket_str)}</text>'
        )

    for c_idx, val in enumerate(degerler):
        aktif_adet = int(round((val / ust_tavan) * satir_sayisi)) if val > 0 else 0
        if val > 0 and aktif_adet == 0:
            aktif_adet = 1
        for r_idx in range(satir_sayisi):
            x_pos = sol_bosluk + c_idx * hucre_w + 2
            y_pos = 10 + grafik_h - ((r_idx + 1) * hucre_h) + 2
            renk = aktif_renk if r_idx < aktif_adet else "#161b26"
            ogeler.append(
                f'<rect x="{x_pos}" y="{y_pos}" width="9" height="9" rx="2.2" fill="{renk}"/>'
            )

    gecerli_indeksler = [i for i, e in enumerate(etiketler) if e]
    if gecerli_indeksler:
        secilen_i: list[int] = []
        son_cizilen = -999
        for idx in gecerli_indeksler:
            if idx - son_cizilen >= 5:
                secilen_i.append(idx)
                son_cizilen = idx
        son_idx = gecerli_indeksler[-1]
        if son_idx not in secilen_i:
            if secilen_i and (son_idx - secilen_i[-1] < 4):
                secilen_i[-1] = son_idx
            else:
                secilen_i.append(son_idx)
        for idx in secilen_i:
            x_pos = sol_bosluk + idx * hucre_w + 6
            ogeler.append(
                f'<text x="{x_pos}" y="{grafik_h + 28}" text-anchor="middle" '
                f'fill="#64748b" font-size="11" font-family="Plus Jakarta Sans, sans-serif">{html_escape(etiketler[idx])}</text>'
            )

    return (
        f'<svg viewBox="0 0 {toplam_w} {toplam_h}" width="100%" height="230" '
        f'preserveAspectRatio="xMidYMid meet" style="display:block;">{"".join(ogeler)}</svg>'
    )


def _ust_kpi_kartlari_goster(
    st,
    kart1: dict[str, Any],
    kart2: dict[str, Any],
    kart3: dict[str, Any],
) -> None:
    dot_svg = _svg_mini_dot_matrix(kart1.get("seri", []), aktif_renk="#f97316")
    bar_svg = _svg_mini_sparkbars(kart2.get("seri", []), aktif_renk="#3b82f6")
    yuzde = max(0.0, min(100.0, _sayi(kart3.get("yuzde"), 0.0)))

    html_blok = _html_sikistir(
        f"""
        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-bottom:16px;">
            <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;padding:18px 20px;">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                    <div style="display:flex;align-items:center;gap:8px;color:#cbd5e1;font-size:0.86rem;font-weight:600;">
                        <span style="display:inline-flex;width:22px;height:22px;border-radius:6px;background:rgba(249,115,22,0.16);color:#f97316;align-items:center;justify-content:center;font-size:12px;">●</span>
                        <span>{html_escape(str(kart1.get("baslik", "")))}</span>
                    </div>
                    <span style="background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.28);color:#34d399;font-size:0.75rem;font-weight:700;padding:3px 8px;border-radius:8px;">
                        {html_escape(str(kart1.get("rozet", "Aktif")))}
                    </span>
                </div>
                <div style="font-size:1.95rem;font-weight:800;color:#f8fafc;letter-spacing:-0.02em;line-height:1.15;">
                    {html_escape(str(kart1.get("deger", "-")))}
                </div>
                <div style="font-size:0.8rem;color:#64748b;margin-top:4px;">
                    {html_escape(str(kart1.get("alt_metin", "")))}
                </div>
                {dot_svg}
            </div>
            <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;padding:18px 20px;">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                    <div style="display:flex;align-items:center;gap:8px;color:#cbd5e1;font-size:0.86rem;font-weight:600;">
                        <span style="display:inline-flex;width:22px;height:22px;border-radius:6px;background:rgba(59,130,246,0.16);color:#3b82f6;align-items:center;justify-content:center;font-size:12px;">▮</span>
                        <span>{html_escape(str(kart2.get("baslik", "")))}</span>
                    </div>
                    <span style="color:#64748b;font-size:0.85rem;font-weight:700;">•••</span>
                </div>
                <div style="font-size:1.95rem;font-weight:800;color:#f8fafc;letter-spacing:-0.02em;line-height:1.15;">
                    {html_escape(str(kart2.get("deger", "-")))}
                </div>
                <div style="font-size:0.8rem;margin-top:4px;">
                    <span style="color:#34d399;font-weight:700;">{html_escape(str(kart2.get("vurgu", "")))}</span>
                    <span style="color:#64748b;"> {html_escape(str(kart2.get("alt_metin", "")))}</span>
                </div>
                {bar_svg}
            </div>
            <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;padding:18px 20px;display:flex;flex-direction:column;justify-content:space-between;">
                <div>
                    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                        <div style="display:flex;align-items:center;gap:8px;color:#cbd5e1;font-size:0.86rem;font-weight:600;">
                            <span style="display:inline-flex;width:22px;height:22px;border-radius:6px;background:rgba(16,185,129,0.16);color:#10b981;align-items:center;justify-content:center;font-size:12px;">▰</span>
                            <span>{html_escape(str(kart3.get("baslik", "")))}</span>
                        </div>
                        <span style="width:26px;height:26px;border-radius:50%;background:#151b26;border:1px solid #263042;color:#94a3b8;display:inline-flex;align-items:center;justify-content:center;font-size:12px;">↗</span>
                    </div>
                    <div style="font-size:1.95rem;font-weight:800;color:#f8fafc;letter-spacing:-0.02em;line-height:1.15;">
                        {html_escape(str(kart3.get("deger", "-")))}
                    </div>
                    <div style="font-size:0.8rem;color:#64748b;margin-top:4px;">
                        {html_escape(str(kart3.get("alt_metin", "")))}
                    </div>
                </div>
                <div style="margin-top:18px;">
                    <div style="width:100%;height:14px;background:#1a202c;border-radius:6px;overflow:hidden;padding:2px;">
                        <div style="width:{yuzde:.1f}%;height:100%;background:linear-gradient(90deg,#16a34a,#22c55e);border-radius:4px;position:relative;">
                            <span style="position:absolute;left:3px;top:2px;width:6px;height:6px;background:#f8fafc;border-radius:1.5px;"></span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """
    )
    st.markdown(html_blok, unsafe_allow_html=True)


def _donem_karsilastirma_karti_goster(
    st,
    baslik: str,
    sol_donem_etiket: str,
    sol_deger: str,
    sag_donem_etiket: str,
    sag_deger: str,
    degisim_metni: str,
    yon: str = "neutral",
) -> None:
    if yon == "up":
        badge_bg, badge_br, badge_txt = "rgba(16,185,129,0.14)", "rgba(16,185,129,0.32)", "#34d399"
    elif yon == "down":
        badge_bg, badge_br, badge_txt = "rgba(245,158,11,0.14)", "rgba(245,158,11,0.32)", "#fbbf24"
    else:
        badge_bg, badge_br, badge_txt = "rgba(148,163,184,0.12)", "rgba(148,163,184,0.28)", "#94a3b8"

    html_blok = _html_sikistir(
        f"""
        <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;padding:16px 18px;margin-bottom:14px;">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                <span style="font-size:0.78rem;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;color:#94a3b8;">
                    {html_escape(baslik)}
                </span>
                <span style="background:{badge_bg};border:1px solid {badge_br};color:{badge_txt};padding:2px 9px;border-radius:999px;font-size:0.74rem;font-weight:700;">
                    {html_escape(degisim_metni)}
                </span>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
                <div style="background:#111622;border:1px solid rgba(59,130,246,0.32);border-radius:12px;padding:12px 14px;">
                    <div style="font-size:0.74rem;font-weight:600;color:#60a5fa;margin-bottom:4px;">
                        ● {html_escape(sol_donem_etiket)} (Mevcut)
                    </div>
                    <div style="font-size:1.25rem;font-weight:800;color:#f8fafc;">{html_escape(sol_deger)}</div>
                </div>
                <div style="background:#111622;border:1px solid #1e293b;border-radius:12px;padding:12px 14px;">
                    <div style="font-size:0.74rem;font-weight:600;color:#94a3b8;margin-bottom:4px;">
                        ○ {html_escape(sag_donem_etiket)} (Önceki)
                    </div>
                    <div style="font-size:1.25rem;font-weight:800;color:#cbd5e1;">{html_escape(sag_deger)}</div>
                </div>
            </div>
        </div>
        """
    )
    st.markdown(html_blok, unsafe_allow_html=True)


def _ikili_kiyaslama_karti_goster(
    st,
    baslik: str,
    sol_etiket: str,
    sol_veri: dict[str, Any] | None,
    sag_etiket: str,
    sag_veri: dict[str, Any] | None,
) -> None:
    sol_ad = html_escape(sol_veri["ad"]) if sol_veri else "Kayıt bulunamadı"
    sol_deger = html_escape(sol_veri["formatli"]) if sol_veri else "-"
    sol_detay = html_escape(sol_veri.get("detay", "")) if sol_veri else ""

    sag_ad = html_escape(sag_veri["ad"]) if sag_veri else "Kayıt bulunamadı"
    sag_deger = html_escape(sag_veri["formatli"]) if sag_veri else "-"
    sag_detay = html_escape(sag_veri.get("detay", "")) if sag_veri else ""

    sol_detay_html = f'<div style="font-size:0.74rem;color:#64748b;margin-top:3px;">{sol_detay}</div>' if sol_detay else ""
    sag_detay_html = f'<div style="font-size:0.74rem;color:#64748b;margin-top:3px;">{sag_detay}</div>' if sag_detay else ""

    html_blok = _html_sikistir(
        f"""
        <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;padding:16px 18px;margin-bottom:14px;">
            <div style="font-size:0.78rem;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;color:#94a3b8;margin-bottom:12px;">
                {html_escape(baslik)}
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
                <div style="background:#111622;border:1px solid rgba(37,99,235,0.32);border-radius:12px;padding:12px 14px;">
                    <div style="display:flex;align-items:center;gap:6px;font-size:0.75rem;font-weight:600;color:#60a5fa;margin-bottom:6px;">
                        <span style="width:7px;height:7px;border-radius:50%;background:#3b82f6;display:inline-block;"></span>
                        <span>{html_escape(sol_etiket)}</span>
                    </div>
                    <div style="font-size:0.95rem;font-weight:700;color:#f8fafc;word-break:break-word;">{sol_ad}</div>
                    <div style="font-size:1.25rem;font-weight:800;color:#f8fafc;margin-top:6px;">{sol_deger}</div>
                    {sol_detay_html}
                </div>
                <div style="background:#111622;border:1px solid rgba(16,185,129,0.28);border-radius:12px;padding:12px 14px;">
                    <div style="display:flex;align-items:center;gap:6px;font-size:0.75rem;font-weight:600;color:#34d399;margin-bottom:6px;">
                        <span style="width:7px;height:7px;border-radius:50%;background:#10b981;display:inline-block;"></span>
                        <span>{html_escape(sag_etiket)}</span>
                    </div>
                    <div style="font-size:0.95rem;font-weight:700;color:#f8fafc;word-break:break-word;">{sag_ad}</div>
                    <div style="font-size:1.25rem;font-weight:800;color:#f8fafc;margin-top:6px;">{sag_deger}</div>
                    {sag_detay_html}
                </div>
            </div>
        </div>
        """
    )
    st.markdown(html_blok, unsafe_allow_html=True)


def _rozetli_performans_tablosu_goster(
    st,
    baslik: str,
    satirlar: list[dict[str, Any]],
    kolon_basliklari: tuple[str, str, str, str, str] = ("KAYNAK / KALEM", "DURUM", "MİKTAR / ADET", "TOPLAM PAYI", "TUTAR / DEĞER"),
) -> None:
    if not satirlar:
        st.info("Bu kategoride henüz gösterilecek kayıt bulunmuyor.")
        return

    renk_haritasi = {
        "green": ("rgba(16,185,129,0.14)", "rgba(16,185,129,0.32)", "#22c55e", "#4ade80"),
        "blue": ("rgba(59,130,246,0.14)", "rgba(59,130,246,0.32)", "#3b82f6", "#60a5fa"),
        "amber": ("rgba(245,158,11,0.14)", "rgba(245,158,11,0.32)", "#f59e0b", "#fbbf24"),
    }

    satir_html_listesi: list[str] = []
    for s in satirlar:
        bg_c, br_c, dot_c, txt_c = renk_haritasi.get(s.get("renk", "blue"), renk_haritasi["blue"])
        satir_html_listesi.append(
            _html_sikistir(
                f"""
                <tr style="border-top:1px solid #181f2c;">
                    <td style="padding:13px 16px;color:#e2e8f0;font-weight:600;font-size:0.88rem;">
                        <span style="display:inline-flex;align-items:center;gap:10px;">
                            <span style="width:24px;height:24px;border-radius:7px;background:#141a24;border:1px solid #232c3d;color:#94a3b8;display:inline-flex;align-items:center;justify-content:center;font-size:11px;">◈</span>
                            <span>{html_escape(str(s.get("kaynak", "")))}</span>
                        </span>
                    </td>
                    <td style="padding:13px 16px;">
                        <span style="display:inline-flex;align-items:center;gap:6px;background:{bg_c};border:1px solid {br_c};color:{txt_c};padding:3px 10px;border-radius:999px;font-size:0.75rem;font-weight:700;">
                            <span style="width:6px;height:6px;border-radius:50%;background:{dot_c};display:inline-block;"></span>
                            <span>{html_escape(str(s.get("durum", "")))}</span>
                        </span>
                    </td>
                    <td style="padding:13px 16px;text-align:right;color:#cbd5e1;font-variant-numeric:tabular-nums;font-size:0.88rem;">
                        {html_escape(str(s.get("adet", "")))}
                    </td>
                    <td style="padding:13px 16px;text-align:right;color:#94a3b8;font-variant-numeric:tabular-nums;font-size:0.88rem;">
                        {html_escape(str(s.get("pay", "")))}
                    </td>
                    <td style="padding:13px 16px;text-align:right;color:#f8fafc;font-weight:700;font-variant-numeric:tabular-nums;font-size:0.9rem;">
                        {html_escape(str(s.get("tutar", "")))}
                    </td>
                </tr>
                """
            )
        )

    tablo_html = _html_sikistir(
        f"""
        <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;overflow:hidden;margin-top:10px;margin-bottom:16px;">
            <div style="padding:16px 18px;display:flex;align-items:center;justify-content:space-between;">
                <div style="font-size:1.02rem;font-weight:700;color:#f8fafc;">{html_escape(baslik)}</div>
                <div style="font-size:0.76rem;color:#64748b;">Toplam {len(satirlar)} kayıt sıralandı</div>
            </div>
            <div style="overflow-x:auto;">
                <table style="width:100%;border-collapse:collapse;">
                    <thead>
                        <tr style="background:#090c12;border-top:1px solid #181f2c;">
                            <th style="padding:10px 16px;text-align:left;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;color:#64748b;">{html_escape(kolon_basliklari[0])}</th>
                            <th style="padding:10px 16px;text-align:left;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;color:#64748b;">{html_escape(kolon_basliklari[1])}</th>
                            <th style="padding:10px 16px;text-align:right;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;color:#64748b;">{html_escape(kolon_basliklari[2])}</th>
                            <th style="padding:10px 16px;text-align:right;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;color:#64748b;">{html_escape(kolon_basliklari[3])}</th>
                            <th style="padding:10px 16px;text-align:right;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;color:#64748b;">{html_escape(kolon_basliklari[4])}</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join(satir_html_listesi)}
                    </tbody>
                </table>
            </div>
        </div>
        """
    )
    st.markdown(tablo_html, unsafe_allow_html=True)


# =========================================================================
# ANA SAYFA FONKSİYONU
# =========================================================================
def operasyonel_analiz_sayfasi(
    st,
    misafir_modu: bool,
    aktif_k_maskeleri: list[str],
    yemek_receteleri_yukle_fn,
    en_son_fiyat_fn,
    tablo_to_excel_bytes,
    tablo_to_html_pdf_bytes,
    ortak_indirme_alani,
    ozel_html_tablo_goster,
    sayfa_basligi: str = SAYFA_BASLIGI_OPERASYONEL_ANALIZ,
) -> None:
    st.header(f"📊 {sayfa_basligi}")
    st.caption(
        "Reçete, üretim, kalori, depo/stok, dağıtım ve personel modüllerindeki tüm en yüksek / en düşük "
        "operasyonel uç değerleri ve aylık/yıllık karşılaştırmaları tek ekranda inceleyin."
    )

    fiyat_maskeli = "Fiyat" in (aktif_k_maskeleri or [])

    girisler = st.session_state.get("girisler", [])
    if "yemek_receteleri" not in st.session_state:
        st.session_state["yemek_receteleri"] = yemek_receteleri_yukle_fn()
    receteler = st.session_state.get("yemek_receteleri", [])
    uretim_arsivi = st.session_state.get("yemek_uretim_arsivi", [])
    kullanim_loglari = st.session_state.get("kullanim_loglari", [])
    dagitim_loglari = st.session_state.get("dagitim_loglari", [])
    arac_seferleri = st.session_state.get("arac_seferleri", [])
    rota_teslimat = st.session_state.get("rota_teslimat", [])
    personeller = st.session_state.get("personeller", [])
    personel_izinleri = st.session_state.get("personel_izinleri", [])

    bugun = datetime.date.today()
    mevcut_yillar = {bugun.year}
    for kaynak in (girisler, uretim_arsivi, kullanim_loglari, dagitim_loglari, rota_teslimat, arac_seferleri):
        for kayit in kaynak or []:
            if isinstance(kayit, dict):
                t_kayit = _kayit_tarihi_bul(kayit)
                if t_kayit:
                    mevcut_yillar.add(t_kayit.year)

    col_donem, col_bas, col_bit = st.columns([1.4, 1, 1])
    with col_donem:
        donem_secimi = st.selectbox(
            "Analiz Dönemi",
            [
                "Tüm Zamanlar",
                "Belirli Yıl / Ay Seçimi",
                "Bugün",
                "Son 7 Gün",
                "Bu Ay",
                "Son 3 Ay",
                "Özel Tarih Aralığı",
            ],
            key="analiz_donem_secimi",
        )

    baslangic: datetime.date | None = None
    bitis: datetime.date | None = None
    aktif_donem_etiket = donem_secimi

    if donem_secimi == "Bugün":
        baslangic, bitis = bugun, bugun
    elif donem_secimi == "Son 7 Gün":
        baslangic, bitis = bugun - datetime.timedelta(days=7), bugun
    elif donem_secimi == "Bu Ay":
        baslangic, bitis = bugun.replace(day=1), bugun
    elif donem_secimi == "Son 3 Ay":
        baslangic, bitis = bugun - datetime.timedelta(days=90), bugun
    elif donem_secimi == "Belirli Yıl / Ay Seçimi":
        with col_bas:
            secilen_yil = st.selectbox(
                "Yıl",
                sorted(mevcut_yillar, reverse=True),
                key="analiz_secilen_yil",
            )
        with col_bit:
            secilen_ay = st.selectbox(
                "Ay",
                ["Tüm Aylar"] + list(range(1, 13)),
                format_func=lambda x: "Tüm Aylar" if x == "Tüm Aylar" else AY_ADLARI_TR[int(x)],
                key="analiz_secilen_ay",
            )
        if secilen_ay == "Tüm Aylar":
            baslangic = datetime.date(int(secilen_yil), 1, 1)
            bitis = datetime.date(int(secilen_yil), 12, 31)
            aktif_donem_etiket = f"{secilen_yil} Yılı"
        else:
            ay_int = int(secilen_ay)
            son_gun = calendar.monthrange(int(secilen_yil), ay_int)[1]
            baslangic = datetime.date(int(secilen_yil), ay_int, 1)
            bitis = datetime.date(int(secilen_yil), ay_int, son_gun)
            aktif_donem_etiket = f"{AY_ADLARI_TR[ay_int]} {secilen_yil}"
    elif donem_secimi == "Özel Tarih Aralığı":
        with col_bas:
            baslangic = st.date_input("Başlangıç Tarihi", value=bugun.replace(day=1), key="analiz_bas_tarih")
        with col_bit:
            bitis = st.date_input("Bitiş Tarihi", value=bugun, key="analiz_bit_tarih")

    son_fiyat_fn = lambda u: en_son_fiyat_fn(girisler, u)

    test_gizle = st.session_state.get("analiz_recete_test_gizle", True)
    recete_sonuc = analiz_recete_uc_degerleri(
        receteler,
        son_fiyat_saglayici=son_fiyat_fn,
        test_kayitlarini_gizle=test_gizle,
        uretim_arsivi=uretim_arsivi,
        fiyat_maskeli=fiyat_maskeli,
    )
    uretim_sonuc = analiz_uretim_uc_degerleri(
        uretim_arsivi, baslangic, bitis, fiyat_maskeli=fiyat_maskeli
    )
    depo_sonuc = analiz_depo_stok_uc_degerleri(
        girisler, kullanim_loglari, baslangic, bitis, bugun, fiyat_maskeli=fiyat_maskeli
    )
    lojistik_sonuc = analiz_dagitim_personel_uc_degerleri(
        dagitim_loglari, arac_seferleri, rota_teslimat, personeller, personel_izinleri, baslangic, bitis
    )
    donem_karsilastirma = analiz_aylik_yillik_karsilastirma(
        uretim_arsivi, girisler, kullanim_loglari, referans_tarih=bugun, fiyat_maskeli=fiyat_maskeli
    )

    toplam_porsiyon = _sayi(uretim_sonuc.get("genel_porsiyon"), 0.0)
    toplam_uretim_maliyet = _sayi(uretim_sonuc.get("genel_maliyet"), 0.0)
    toplam_kalori = _sayi(uretim_sonuc.get("genel_kalori"), 0.0)
    ort_kisi_kalori = _sayi(uretim_sonuc.get("ort_kisi_kalori"), 0.0)
    toplam_stok_degeri = _sayi(depo_sonuc.get("toplam_deger"), 0.0)
    gunluk_seri = uretim_sonuc.get("gunluk_seri", [])
    butce_kullanim_yuzdesi = (
        min((toplam_uretim_maliyet / (toplam_uretim_maliyet + toplam_stok_degeri)) * 100.0, 100.0)
        if (toplam_uretim_maliyet + toplam_stok_degeri) > 0
        else 0.0
    )

    _ust_kpi_kartlari_goster(
        st,
        kart1={
            "baslik": "Toplam Üretim & Kalori",
            "rozet": f"Ort. {tr_sayi_formatla(ort_kisi_kalori, 0)} kcal",
            "deger": f"{tr_sayi_formatla(toplam_porsiyon, 0)} Pors.",
            "alt_metin": f"{aktif_donem_etiket} · Toplam {tr_sayi_formatla(toplam_kalori, 0)} kcal",
            "seri": [g["porsiyon"] for g in gunluk_seri],
        },
        kart2={
            "baslik": "Dönem Üretim Maliyeti",
            "deger": tr_para_formatla(toplam_uretim_maliyet, maskeli=fiyat_maskeli),
            "vurgu": f"{len(uretim_sonuc.get('tablo', []))} çeşit",
            "alt_metin": "yemek üretim harcaması",
            "seri": [g["maliyet"] for g in gunluk_seri],
        },
        kart3={
            "baslik": "Güncel Depo Stok Değeri",
            "deger": tr_para_formatla(toplam_stok_degeri, maskeli=fiyat_maskeli),
            "alt_metin": f"Tüketim / Stok dengesi: %{tr_sayi_formatla(butce_kullanim_yuzdesi, 0)}",
            "yuzde": butce_kullanim_yuzdesi,
        },
    )

    col_g_baslik, col_g_metrik = st.columns([2.2, 1])
    with col_g_baslik:
        st.markdown("### 📈 Dönemsel İlerleme ve Dağılım Grafiği")
    with col_g_metrik:
        grafik_metrigi = st.selectbox(
            "Grafik Metriği",
            [
                "Günlük Üretim Maliyeti (₺)",
                "Günlük Üretim Porsiyonu",
                "Günlük Üretilen Kalori (kcal)",
                "Son 12 Ay Üretim Maliyeti (₺)",
                "Son 12 Ay Üretim Porsiyonu",
                "Son 12 Ay Toplam Kalori (kcal)",
                "Reçete Porsiyon Maliyetleri (₺)",
            ],
            label_visibility="collapsed",
            key="analiz_ana_grafik_metrik",
        )

    if grafik_metrigi == "Günlük Üretim Maliyeti (₺)":
        ana_svg = _svg_ana_dot_matrix_grafik(
            gunluk_seri, "maliyet", para_mi=True, aktif_renk="#2563eb", fiyat_maskeli=fiyat_maskeli
        )
        g_aciklama = "Günlük Mutfak Üretim Maliyeti (₺)"
    elif grafik_metrigi == "Günlük Üretim Porsiyonu":
        ana_svg = _svg_ana_dot_matrix_grafik(gunluk_seri, "porsiyon", para_mi=False, aktif_renk="#10b981")
        g_aciklama = "Günlük Üretilen Sıcak Yemek (Porsiyon)"
    elif grafik_metrigi == "Günlük Üretilen Kalori (kcal)":
        ana_svg = _svg_ana_dot_matrix_grafik(gunluk_seri, "kalori", para_mi=False, aktif_renk="#f59e0b")
        g_aciklama = "Günlük Üretilen Toplam Enerji (kcal)"
    elif grafik_metrigi == "Son 12 Ay Üretim Maliyeti (₺)":
        ana_svg = _svg_ana_dot_matrix_grafik(
            donem_karsilastirma.get("son_12_ay_seri", []),
            "maliyet",
            para_mi=True,
            aktif_renk="#2563eb",
            sutun_sayisi=24,
            fiyat_maskeli=fiyat_maskeli,
        )
        g_aciklama = "Aylık Mutfak Üretim Maliyeti Trendi (₺)"
    elif grafik_metrigi == "Son 12 Ay Üretim Porsiyonu":
        ana_svg = _svg_ana_dot_matrix_grafik(
            donem_karsilastirma.get("son_12_ay_seri", []), "porsiyon", para_mi=False, aktif_renk="#10b981", sutun_sayisi=24
        )
        g_aciklama = "Aylık Üretilen Sıcak Yemek Trendi (Porsiyon)"
    elif grafik_metrigi == "Son 12 Ay Toplam Kalori (kcal)":
        ana_svg = _svg_ana_dot_matrix_grafik(
            donem_karsilastirma.get("son_12_ay_seri", []), "kalori", para_mi=False, aktif_renk="#f59e0b", sutun_sayisi=24
        )
        g_aciklama = "Aylık Toplam Kalori Üretim Trendi (kcal)"
    else:
        ana_svg = _svg_ana_dot_matrix_grafik(
            recete_sonuc.get("seri", []), "deger", para_mi=True, aktif_renk="#3b82f6", fiyat_maskeli=fiyat_maskeli
        )
        g_aciklama = "Reçete Bazlı Porsiyon Maliyet Dağılımı (₺)"

    grafik_kutu_html = _html_sikistir(
        f"""
        <div style="background:#0c0f16;border:1px solid #1e2533;border-radius:16px;padding:18px 20px;margin-bottom:18px;">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                <div style="font-size:1.05rem;font-weight:700;color:#f8fafc;">İlerleme &amp; Yoğunluk Matrisi</div>
                <div style="display:flex;align-items:center;gap:14px;font-size:0.8rem;color:#cbd5e1;">
                    <span style="display:inline-flex;align-items:center;gap:6px;">
                        <span style="width:11px;height:11px;border-radius:3px;background:#2563eb;display:inline-block;"></span>
                        <span>{html_escape(g_aciklama)}</span>
                    </span>
                    <span style="display:inline-flex;align-items:center;gap:6px;color:#64748b;">
                        <span style="width:11px;height:11px;border-radius:3px;background:#1e2533;display:inline-block;"></span>
                        <span>Kapasite Tavanı</span>
                    </span>
                </div>
            </div>
            {ana_svg}
        </div>
        """
    )
    st.markdown(grafik_kutu_html, unsafe_allow_html=True)

    sekme_recete, sekme_uretim, sekme_depo, sekme_lojistik, sekme_donem = st.tabs(
        [
            "🍲 Reçete & Yemek Analizi",
            "🔥 Günlük Üretim & Kalori",
            "📦 Depo, Stok & Tüketim",
            "🚐 Dağıtım, Sefer & Personel",
            "📅 Aylık & Yıllık Karşılaştırma",
        ]
    )

    with sekme_recete:
        col_r_info, col_r_toggle = st.columns([3, 1.3])
        with col_r_toggle:
            st.checkbox(
                "Test/Deneme Reçetelerini Gizle",
                value=True,
                key="analiz_recete_test_gizle",
            )
        with col_r_info:
            gizlenen = recete_sonuc.get("gizlenen_test_sayisi", 0)
            kaynak = recete_sonuc.get("kaynak_etiketi", "Kayıtlı Reçete")
            bilgi_parcalari = [f"Veri Kaynağı: **{kaynak}**"]
            if gizlenen > 0:
                bilgi_parcalari.append(f"{gizlenen} adet test/deneme kaydı filtrelendi")
            st.caption(" • ".join(bilgi_parcalari))

        c1, c2 = st.columns(2)
        with c1:
            _ikili_kiyaslama_karti_goster(
                st,
                "Malzeme Çeşitliliği (Kalem Sayısı)",
                "En Çok Malzeme Kullanılan Yemek",
                recete_sonuc.get("malzeme_cesidi", (None, None))[0],
                "En Az Malzeme Kullanılan Yemek",
                recete_sonuc.get("malzeme_cesidi", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Birim Porsiyon Maliyeti",
                "En Maliyetli Yemek (Porsiyon)",
                recete_sonuc.get("porsiyon_maliyeti", (None, None))[0],
                "En Maliyetsiz Yemek (Porsiyon)",
                recete_sonuc.get("porsiyon_maliyeti", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Kalori / Fiyat Verimliliği (1.000 kcal Başına)",
                "1.000 kcal Başına En Ekonomik Yemek",
                recete_sonuc.get("bin_kcal_verimlilik", (None, None))[0],
                "1.000 kcal Başına En Maliyetli Yemek",
                recete_sonuc.get("bin_kcal_verimlilik", (None, None))[1],
            )
        with c2:
            _ikili_kiyaslama_karti_goster(
                st,
                "Porsiyon Başına Hammadde Miktarı",
                "En Yüksek Hammadde Kullanımı",
                recete_sonuc.get("malzeme_miktari", (None, None))[0],
                "En Düşük Hammadde Kullanımı",
                recete_sonuc.get("malzeme_miktari", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Porsiyon Kalori Değeri",
                "En Yüksek Kalorili Yemek",
                recete_sonuc.get("kalori", (None, None))[0],
                "En Düşük Kalorili Yemek",
                recete_sonuc.get("kalori", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Reçete Güncelleme / Revizyon Sıklığı",
                "En Çok Revize Edilen Reçete",
                recete_sonuc.get("revizyon", (None, None))[0],
                "En Az Revize Edilen Reçete",
                recete_sonuc.get("revizyon", (None, None))[1],
            )

        _rozetli_performans_tablosu_goster(
            st,
            "Reçete Maliyet ve Malzeme Dağılımı",
            recete_sonuc.get("rozetli_satirlar", []),
            ("YEMEK ADI", "SINIFLANDIRMA", "MALZEME", "MALİYET PAYI", "PORSİYON MALİYETİ"),
        )
        if recete_sonuc.get("tablo"):
            ortak_indirme_alani(
                tablo_to_excel_bytes(recete_sonuc["tablo"], "Reçete Uç Değer Analizi"),
                tablo_to_html_pdf_bytes("Reçete Uç Değer Analizi", recete_sonuc["tablo"]),
                "recete_uc_deger_analizi",
                "analiz_recete_dl",
            )

    with sekme_uretim:
        c1, c2 = st.columns(2)
        with c1:
            _ikili_kiyaslama_karti_goster(
                st,
                "Üretim Hacmi (Toplam Porsiyon)",
                "En Çok Üretilen Yemek",
                uretim_sonuc.get("uretim_hacmi", (None, None))[0],
                "En Az Üretilen Yemek",
                uretim_sonuc.get("uretim_hacmi", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Dönem Toplam Mutfak Harcaması",
                "Toplam Bütçeden En Çok Pay Alan Yemek",
                uretim_sonuc.get("toplam_harcama", (None, None))[0],
                "Toplam Bütçeden En Az Pay Alan Yemek",
                uretim_sonuc.get("toplam_harcama", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Dönem Toplam Enerji / Kalori Üretimi",
                "En Yüksek Kalori Üretilen Yemek",
                uretim_sonuc.get("toplam_kalori", (None, None))[0],
                "En Düşük Kalori Üretilen Yemek",
                uretim_sonuc.get("toplam_kalori", (None, None))[1],
            )
        with c2:
            _ikili_kiyaslama_karti_goster(
                st,
                "Menüde Çıkma Sıklığı",
                "Menüde En Sık Üretilen Yemek",
                uretim_sonuc.get("uretim_sikligi", (None, None))[0],
                "Menüde En Nadir Üretilen Yemek",
                uretim_sonuc.get("uretim_sikligi", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Gerçekleşen Ortalama Porsiyon Maliyeti",
                "Üretimde En Maliyetli Yemek",
                uretim_sonuc.get("birim_maliyet", (None, None))[0],
                "Üretimde En Maliyetsiz Yemek",
                uretim_sonuc.get("birim_maliyet", (None, None))[1],
            )
            _ikili_kiyaslama_karti_goster(
                st,
                "Günlük Üretim Yoğunluğu",
                "En Yoğun Üretim Yapılan Gün",
                uretim_sonuc.get("gunluk_zirve", (None, None))[0],
                "En Sakin Üretim Yapılan Gün",
                uretim_sonuc.get("gunluk_zirve", (None, None))[1],
            )

        _rozetli_performans_tablosu_goster(
            st,
            "Dönemsel Üretim Katkı, Kalori ve Harcama Tablosu",
            uretim_sonuc.get("rozetli_satirlar", []),
            ("YEMEK ADI", "ÜRETİM DURUMU", "PORSİYON & KALORİ", "ÜRETİM PAYI", "TOPLAM HARCAMA"),
        )
        if uretim_sonuc.get("tablo"):
            ortak_indirme_alani(
                tablo_to_excel_bytes(uretim_sonuc["tablo"], "Üretim Uç Değer Analizi"),
                tablo_to_html_pdf_bytes("Üretim Uç Değer Analizi", uretim_sonuc["tablo"]),
                "uretim_uc_deger_analizi",
                "analiz_uretim_dl",
            )

    with sekme_depo:
        if misafir_modu:
            st.warning("Misafir oturumunda depo maliyet ve stok detayları gizlenmiştir.")
        else:
            c1, c2 = st.columns(2)
            with c1:
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Depodaki Ürün Birim Fiyatı",
                    "Depodaki En Maliyetli (Birim Fiyat) Ürün",
                    depo_sonuc.get("birim_fiyat", (None, None))[0],
                    "Depodaki En Maliyetsiz (Birim Fiyat) Ürün",
                    depo_sonuc.get("birim_fiyat", (None, None))[1],
                )
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Fiziksel Stok Miktarı",
                    "Depoda Miktarı En Fazla Olan Ürün",
                    depo_sonuc.get("fiziksel_miktar", (None, None))[0],
                    "Depoda Miktarı En Az Olan Ürün",
                    depo_sonuc.get("fiziksel_miktar", (None, None))[1],
                )
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Son Kullanma Tarihi (SKT) Durumu",
                    "SKT'sine En Az Gün Kalan Ürün",
                    depo_sonuc.get("skt_durumu", (None, None))[0],
                    "Raf Ömrü En Uzun Olan Ürün",
                    depo_sonuc.get("skt_durumu", (None, None))[1],
                )
            with c2:
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Toplam Stok Parasal Değeri",
                    "Stok Değeri En Yüksek Ürün",
                    depo_sonuc.get("stok_degeri", (None, None))[0],
                    "Stok Değeri En Düşük Ürün",
                    depo_sonuc.get("stok_degeri", (None, None))[1],
                )
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Depo Tüketim / Devir Hızı",
                    "Depodan En Hızlı Tüketilen Ürün",
                    depo_sonuc.get("tuketim_hizi", (None, None))[0],
                    "En Yavaş Tüketilen / Hareketsiz Ürün",
                    depo_sonuc.get("tuketim_hizi", (None, None))[1],
                )
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Fire / Zayiat Kayıtları",
                    "En Çok Fire Verilen Ürün",
                    depo_sonuc.get("fire_durumu", (None, None))[0],
                    "En Az Fire Kaydı Olan Ürün",
                    depo_sonuc.get("fire_durumu", (None, None))[1],
                )

            d_col1, d_col2 = st.columns(2)
            with d_col1:
                _rozetli_performans_tablosu_goster(
                    st,
                    "Depo Bazlı Envanter Dağılımı",
                    depo_sonuc.get("depo_dagilimi_satirlar", []),
                    ("DEPO ADI", "SINIF", "ÇEŞİT & PARTİ", "ENVANTER PAYI", "DEPO DEĞERİ"),
                )
            with d_col2:
                _rozetli_performans_tablosu_goster(
                    st,
                    f"En Çok Tüketilen İlk 10 Malzeme ({aktif_donem_etiket})",
                    depo_sonuc.get("en_cok_tuketilen_satirlar", []),
                    ("MALZEME ADI", "DEVİR", "TÜKETİM MİKTARI", "TÜKETİM PAYI", "TAHMİNİ TUTAR"),
                )

            _rozetli_performans_tablosu_goster(
                st,
                "Depo Envanter ve Stok Değer Dağılımı",
                depo_sonuc.get("rozetli_satirlar", []),
                ("ÜRÜN ADI", "STOK DURUMU", "KALAN MİKTAR", "DEĞER PAYI", "STOK TUTARI"),
            )
            if depo_sonuc.get("tablo"):
                ortak_indirme_alani(
                    tablo_to_excel_bytes(depo_sonuc["tablo"], "Depo Uç Değer Analizi"),
                    tablo_to_html_pdf_bytes("Depo Uç Değer Analizi", depo_sonuc["tablo"]),
                    "depo_uc_deger_analizi",
                    "analiz_depo_dl",
                )

    with sekme_lojistik:
        if misafir_modu:
            st.warning("Misafir oturumunda dağıtım ve personel detayları gizlenmiştir.")
        else:
            c1, c2 = st.columns(2)
            with c1:
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Dağıtım Rota / Mahalle Yoğunluğu",
                    "En Çok Yemek Dağıtılan Rota",
                    lojistik_sonuc.get("rota_yogunlugu", (None, None))[0],
                    "En Az Yemek Dağıtılan Rota",
                    lojistik_sonuc.get("rota_yogunlugu", (None, None))[1],
                )
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Araç Kilometre Kullanımı",
                    "En Çok Yol Yapan Araç",
                    lojistik_sonuc.get("arac_km", (None, None))[0],
                    "En Az Yol Yapan Araç",
                    lojistik_sonuc.get("arac_km", (None, None))[1],
                )
            with c2:
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Araç Sefer Sayısı",
                    "En Çok Sefer Yapan Araç",
                    lojistik_sonuc.get("arac_sefer", (None, None))[0],
                    "En Az Sefer Yapan Araç",
                    lojistik_sonuc.get("arac_sefer", (None, None))[1],
                )
                _ikili_kiyaslama_karti_goster(
                    st,
                    "Personel İzin Dağılımı",
                    "En Çok İzin Kullanan Personel",
                    lojistik_sonuc.get("personel_izin", (None, None))[0],
                    "En Az İzin Kullanan Personel",
                    lojistik_sonuc.get("personel_izin", (None, None))[1],
                )

            _rozetli_performans_tablosu_goster(
                st,
                "Rota Bazlı Dağıtım Yoğunluğu",
                lojistik_sonuc.get("rozetli_satirlar", []),
                ("ROTA / MAHALLE", "YOĞUNLUK", "PORSİYON", "DAĞITIM PAYI", "TOPLAM KAP"),
            )
            if lojistik_sonuc.get("tablo"):
                ortak_indirme_alani(
                    tablo_to_excel_bytes(lojistik_sonuc["tablo"], "Rota ve Lojistik Analizi"),
                    tablo_to_html_pdf_bytes("Rota ve Lojistik Analizi", lojistik_sonuc["tablo"]),
                    "lojistik_uc_deger_analizi",
                    "analiz_lojistik_dl",
                )

    with sekme_donem:
        bu_ay = donem_karsilastirma["bu_ay"]
        gecen_ay = donem_karsilastirma["gecen_ay"]
        bu_yil = donem_karsilastirma["bu_yil"]
        gecen_yil = donem_karsilastirma["gecen_yil"]

        st.markdown(
            f"#### 📆 Aylık Karşılaştırma ({donem_karsilastirma['bu_ay_etiket']} vs {donem_karsilastirma['gecen_ay_etiket']})"
        )
        col_a1, col_a2 = st.columns(2)
        with col_a1:
            _, p_metin, p_yon = _yuzde_degisim_hesapla(bu_ay["porsiyon"], gecen_ay["porsiyon"])
            _donem_karsilastirma_karti_goster(
                st,
                "Aylık Üretim Porsiyonu",
                donem_karsilastirma["bu_ay_etiket"],
                f"{tr_sayi_formatla(bu_ay['porsiyon'], 0)} porsiyon",
                donem_karsilastirma["gecen_ay_etiket"],
                f"{tr_sayi_formatla(gecen_ay['porsiyon'], 0)} porsiyon",
                p_metin,
                p_yon,
            )
            _, k_metin, k_yon = _yuzde_degisim_hesapla(bu_ay["toplam_kalori"], gecen_ay["toplam_kalori"])
            _donem_karsilastirma_karti_goster(
                st,
                "Aylık Toplam Kalori Üretimi",
                donem_karsilastirma["bu_ay_etiket"],
                f"{tr_sayi_formatla(bu_ay['toplam_kalori'], 0)} kcal",
                donem_karsilastirma["gecen_ay_etiket"],
                f"{tr_sayi_formatla(gecen_ay['toplam_kalori'], 0)} kcal",
                k_metin,
                k_yon,
            )
            _, a_metin, a_yon = _yuzde_degisim_hesapla(bu_ay["alim_tutar"], gecen_ay["alim_tutar"])
            _donem_karsilastirma_karti_goster(
                st,
                "Aylık Depo Mal Alım Tutarı",
                donem_karsilastirma["bu_ay_etiket"],
                tr_para_formatla(bu_ay["alim_tutar"], maskeli=fiyat_maskeli),
                donem_karsilastirma["gecen_ay_etiket"],
                tr_para_formatla(gecen_ay["alim_tutar"], maskeli=fiyat_maskeli),
                a_metin,
                a_yon,
            )
        with col_a2:
            _, m_metin, m_yon = _yuzde_degisim_hesapla(bu_ay["uretim_maliyet"], gecen_ay["uretim_maliyet"])
            _donem_karsilastirma_karti_goster(
                st,
                "Aylık Mutfak Üretim Maliyeti",
                donem_karsilastirma["bu_ay_etiket"],
                tr_para_formatla(bu_ay["uretim_maliyet"], maskeli=fiyat_maskeli),
                donem_karsilastirma["gecen_ay_etiket"],
                tr_para_formatla(gecen_ay["uretim_maliyet"], maskeli=fiyat_maskeli),
                m_metin,
                m_yon,
            )
            _, f_metin, f_yon = _yuzde_degisim_hesapla(bu_ay["fire_miktar"], gecen_ay["fire_miktar"])
            _donem_karsilastirma_karti_goster(
                st,
                "Aylık Fire / Zayiat Miktarı",
                donem_karsilastirma["bu_ay_etiket"],
                f"{tr_sayi_formatla(bu_ay['fire_miktar'], 1)} birim",
                donem_karsilastirma["gecen_ay_etiket"],
                f"{tr_sayi_formatla(gecen_ay['fire_miktar'], 1)} birim",
                f_metin,
                f_yon,
            )

        st.markdown(
            f"#### 🗓️ Yıllık Karşılaştırma ({donem_karsilastirma['bu_yil_etiket']} vs {donem_karsilastirma['gecen_yil_etiket']})"
        )
        col_y1, col_y2 = st.columns(2)
        with col_y1:
            _, yp_metin, yp_yon = _yuzde_degisim_hesapla(bu_yil["porsiyon"], gecen_yil["porsiyon"])
            _donem_karsilastirma_karti_goster(
                st,
                "Yıllık Toplam Üretim Porsiyonu",
                donem_karsilastirma["bu_yil_etiket"],
                f"{tr_sayi_formatla(bu_yil['porsiyon'], 0)} porsiyon",
                donem_karsilastirma["gecen_yil_etiket"],
                f"{tr_sayi_formatla(gecen_yil['porsiyon'], 0)} porsiyon",
                yp_metin,
                yp_yon,
            )
            _, yk_metin, yk_yon = _yuzde_degisim_hesapla(bu_yil["toplam_kalori"], gecen_yil["toplam_kalori"])
            _donem_karsilastirma_karti_goster(
                st,
                "Yıllık Toplam Kalori Üretimi",
                donem_karsilastirma["bu_yil_etiket"],
                f"{tr_sayi_formatla(bu_yil['toplam_kalori'], 0)} kcal",
                donem_karsilastirma["gecen_yil_etiket"],
                f"{tr_sayi_formatla(gecen_yil['toplam_kalori'], 0)} kcal",
                yk_metin,
                yk_yon,
            )
            _, ya_metin, ya_yon = _yuzde_degisim_hesapla(bu_yil["alim_tutar"], gecen_yil["alim_tutar"])
            _donem_karsilastirma_karti_goster(
                st,
                "Yıllık Depo Mal Alım Tutarı",
                donem_karsilastirma["bu_yil_etiket"],
                tr_para_formatla(bu_yil["alim_tutar"], maskeli=fiyat_maskeli),
                donem_karsilastirma["gecen_yil_etiket"],
                tr_para_formatla(gecen_yil["alim_tutar"], maskeli=fiyat_maskeli),
                ya_metin,
                ya_yon,
            )
        with col_y2:
            _, ym_metin, ym_yon = _yuzde_degisim_hesapla(bu_yil["uretim_maliyet"], gecen_yil["uretim_maliyet"])
            _donem_karsilastirma_karti_goster(
                st,
                "Yıllık Mutfak Üretim Maliyeti",
                donem_karsilastirma["bu_yil_etiket"],
                tr_para_formatla(bu_yil["uretim_maliyet"], maskeli=fiyat_maskeli),
                donem_karsilastirma["gecen_yil_etiket"],
                tr_para_formatla(gecen_yil["uretim_maliyet"], maskeli=fiyat_maskeli),
                ym_metin,
                ym_yon,
            )
            _, yf_metin, yf_yon = _yuzde_degisim_hesapla(bu_yil["fire_miktar"], gecen_yil["fire_miktar"])
            _donem_karsilastirma_karti_goster(
                st,
                "Yıllık Fire / Zayiat Miktarı",
                donem_karsilastirma["bu_yil_etiket"],
                f"{tr_sayi_formatla(bu_yil['fire_miktar'], 1)} birim",
                donem_karsilastirma["gecen_yil_etiket"],
                f"{tr_sayi_formatla(gecen_yil['fire_miktar'], 1)} birim",
                yf_metin,
                yf_yon,
            )

        st.markdown("#### 📋 Yıllık Dönem Özeti Tablosu")
        ozel_html_tablo_goster(donem_karsilastirma.get("yillik_tablo", []))

        st.markdown("#### 📋 Aylık Dönem Özeti Tablosu")
        ozel_html_tablo_goster(donem_karsilastirma.get("aylik_tablo", []))
        if donem_karsilastirma.get("aylik_tablo"):
            ortak_indirme_alani(
                tablo_to_excel_bytes(donem_karsilastirma["aylik_tablo"], "Aylık Dönem Karşılaştırma"),
                tablo_to_html_pdf_bytes("Aylık ve Yıllık Dönem Karşılaştırma", donem_karsilastirma["aylik_tablo"]),
                "aylik_yillik_karsilastirma",
                "analiz_donem_dl",
            )
