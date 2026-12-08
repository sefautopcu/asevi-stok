import difflib
import re
import unicodedata


def _metin_normalize(metin: str) -> str:
    s = str(metin or "").strip()
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", s)
    tr_map = str.maketrans("İIŞĞÜÖÇışğüöç", "iisguocisguoc")
    s = s.translate(tr_map).lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _adres_normalize(adres: str) -> str:
    s = _metin_normalize(adres)
    if not s:
        return ""
    kisaltmalar = {
        r"\bmah\b": "mahallesi",
        r"\bsok\b": "sokak",
        r"\bsk\b": "sokak",
        r"\bcad\b": "caddesi",
        r"\bcd\b": "caddesi",
        r"\bapt\b": "apartmani",
        r"\bno\b": "",
        r"\bd\b": "daire",
        r"\bkat\b": "k",
    }
    for desen, karsilik in kisaltmalar.items():
        s = re.sub(desen, karsilik, s)
    return re.sub(r"\s+", " ", s).strip()


def _telefon_normalize(tel: str) -> str:
    rakamlar = re.sub(r"\D", "", str(tel or ""))
    if len(rakamlar) >= 10:
        return rakamlar[-10:]
    return rakamlar


def tc_kimlik_dogrula(tc_str: str) -> tuple[bool, str]:
    """11 haneli T.C. Kimlik Numarası algoritmasını doğrular. Boşsa geçerli sayar."""
    temiz = re.sub(r"\D", "", str(tc_str or ""))
    if not temiz:
        return True, ""
    if len(temiz) != 11:
        return False, "T.C. Kimlik No 11 haneli olmalıdır."
    if temiz[0] == "0":
        return False, "T.C. Kimlik No 0 ile başlayamaz."
    haneler = [int(c) for c in temiz]
    tek_toplam = sum(haneler[0:9:2])
    cift_toplam = sum(haneler[1:8:2])
    h10 = ((tek_toplam * 7) - cift_toplam) % 10
    h11 = sum(haneler[:10]) % 10
    if haneler[9] != h10 or haneler[10] != h11:
        return False, "T.C. Kimlik No matematiksel doğrulamadan geçemedi (hatalı rakam)."
    return True, temiz


def aday_kayit_capraz_kontrol(
    mevcut_liste: list[dict],
    tc_hane: str = "",
    hane: str = "",
    ad_soyad: str = "",
    telefon: str = "",
    adres: str = "",
    haric_id: str = "",
) -> list[dict]:
    """
    Yeni veya güncellenen bir ihtiyaç sahibi kaydını mevcut kayıtlarla çapraz kontrol eder.
    Dönüş: [{"seviye": "KRİTİK"|"UYARI", "neden": ..., "kayit_id": ..., "ad_soyad": ..., "detay": ..., "durum": ...}]
    """
    uyarilar: list[dict] = []
    if not isinstance(mevcut_liste, list):
        return uyarilar

    yeni_tc = re.sub(r"\D", "", str(tc_hane or ""))
    yeni_hane = _metin_normalize(hane)
    yeni_ad = _metin_normalize(ad_soyad)
    yeni_tel = _telefon_normalize(telefon)
    yeni_adres = _adres_normalize(adres)

    for k in mevcut_liste:
        if not isinstance(k, dict):
            continue
        kid = str(k.get("id") or "")
        if haric_id and kid == haric_id:
            continue

        k_ad_ham = str(k.get("ad_soyad") or "-")
        k_durum = "Aktif" if k.get("aktif", True) else "Pasif"
        k_tc = re.sub(r"\D", "", str(k.get("tc_hane") or ""))
        k_hane = _metin_normalize(k.get("hane") or k.get("tc_hane") or "")
        k_tel = _telefon_normalize(k.get("telefon") or "")
        k_adres = _adres_normalize(k.get("adres") or "")
        k_ad = _metin_normalize(k_ad_ham)

        eslesme_nedenleri = []
        seviye = "UYARI"

        if yeni_tc and len(yeni_tc) == 11 and k_tc and yeni_tc == k_tc:
            eslesme_nedenleri.append(f"Aynı T.C. Kimlik No ({yeni_tc[:3]}*****{yeni_tc[-3:]})")
            seviye = "KRİTİK"

        if yeni_hane and k_hane and yeni_hane == k_hane:
            eslesme_nedenleri.append(f"Aynı Hane No ({k.get('hane') or k.get('tc_hane')})")
            seviye = "KRİTİK"

        if yeni_tel and len(yeni_tel) >= 10 and k_tel and yeni_tel == k_tel:
            eslesme_nedenleri.append(f"Aynı Telefon Numarası ({k.get('telefon')})")
            seviye = "KRİTİK"

        if yeni_adres and len(yeni_adres) >= 10 and k_adres and len(k_adres) >= 10:
            adres_oran = difflib.SequenceMatcher(None, yeni_adres, k_adres).ratio()
            if adres_oran >= 0.80:
                eslesme_nedenleri.append(
                    f"Aynı/Çok Benzer Adres (%{int(adres_oran * 100)} eşleşme: {k.get('adres', '')})"
                )
                if adres_oran >= 0.90:
                    seviye = "KRİTİK"

        if yeni_ad and len(yeni_ad) >= 5 and k_ad and len(k_ad) >= 5:
            ad_oran = difflib.SequenceMatcher(None, yeni_ad, k_ad).ratio()
            if ad_oran >= 0.86:
                eslesme_nedenleri.append(
                    f"Aynı/Benzer Ad-Soyad (%{int(ad_oran * 100)} eşleşme: {k_ad_ham})"
                )
                if ad_oran >= 0.95:
                    seviye = "KRİTİK"

        if eslesme_nedenleri:
            uyarilar.append({
                "seviye": seviye,
                "neden": " + ".join(eslesme_nedenleri),
                "kayit_id": kid,
                "ad_soyad": k_ad_ham,
                "durum": k_durum,
                "detay": f"Adres: {k.get('adres') or '-'} | Tel: {k.get('telefon') or '-'} | Birey: {k.get('birey_sayisi', 1)}",
            })

    uyarilar.sort(key=lambda x: 0 if x["seviye"] == "KRİTİK" else 1)
    return uyarilar


def tum_listede_mukerrer_tara(mevcut_liste: list[dict]) -> list[dict]:
    """Kayıtlı tüm ihtiyaç sahipleri arasındaki olası mükerrer/aynı hane çiftlerini raporlar."""
    bulgular: list[dict] = []
    gorulen_ciftler: set[tuple[str, str]] = set()
    n = len(mevcut_liste or [])

    for i in range(n):
        k1 = mevcut_liste[i]
        if not isinstance(k1, dict):
            continue
        id1 = str(k1.get("id") or f"idx_{i}")
        kalanlar = mevcut_liste[i + 1 :]
        eslesmeler = aday_kayit_capraz_kontrol(
            kalanlar,
            tc_hane=str(k1.get("tc_hane") or ""),
            hane=str(k1.get("hane") or ""),
            ad_soyad=str(k1.get("ad_soyad") or ""),
            telefon=str(k1.get("telefon") or ""),
            adres=str(k1.get("adres") or ""),
            haric_id=id1,
        )
        for m in eslesmeler:
            id2 = m["kayit_id"]
            anahtar = tuple(sorted((id1, id2)))
            if anahtar in gorulen_ciftler:
                continue
            gorulen_ciftler.add(anahtar)
            bulgular.append({
                "Risk": f"🔴 {m['seviye']}" if m["seviye"] == "KRİTİK" else f"🟠 {m['seviye']}",
                "1. Kayıt": f"{id1} - {k1.get('ad_soyad', '-')} ({'Aktif' if k1.get('aktif', True) else 'Pasif'})",
                "2. Kayıt": f"{id2} - {m['ad_soyad']} ({m['durum']})",
                "Çakışma Nedeni": m["neden"],
                "2. Kayıt Detayı": m["detay"],
            })

    return bulgular
