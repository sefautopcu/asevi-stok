# src/kvkk_imha.py
import datetime
import hashlib
from typing import Any, Dict, List, Tuple
import streamlit as st


def _kisi_anonim_kodu(ham_deger: str, onek: str = "ANON") -> str:
    temiz = str(ham_deger or "").strip()
    if not temiz:
        return f"{onek}-000000"
    ozet = hashlib.sha256(temiz.encode("utf-8")).hexdigest()[:6].upper()
    return f"{onek}-{ozet}"


def ihtiyac_sahibi_anonimlestir(
    kayit: Dict[str, Any],
    neden: str = "KVKK Madde 7 Veri İmha / Anonimleştirme Talebi",
    islem_yapan: str = "admin",
) -> Dict[str, Any]:
    """
    İhtiyaç sahibi kaydındaki kişisel verileri (ad_soyad, tc_hane, telefon, adres, notlar)
    geri döndürülemez biçimde anonimleştirir; istatistiksel dağıtım/hane verilerini korur.
    """
    yeni = dict(kayit)
    referans = str(yeni.get("id") or yeni.get("tc_hane") or yeni.get("ad_soyad") or "")
    anon_kod = _kisi_anonim_kodu(referans, onek="IHT-ANON")

    yeni["ad_soyad"] = f"Anonimleştirilmiş Kayıt ({anon_kod})"
    for tc_alan in ("tc_hane", "tc", "tc_kimlik"):
        if tc_alan in yeni:
            yeni[tc_alan] = "***********"
    for tel_alan in ("telefon", "telefon2", "acil_telefon", "gsm"):
        if tel_alan in yeni:
            yeni[tel_alan] = "*** *** ** **"
    for eposta_alan in ("eposta", "email"):
        if eposta_alan in yeni:
            yeni[eposta_alan] = "***@***.***"
    if "dogum_tarihi" in yeni:
        yeni["dogum_tarihi"] = ""
    if "adres" in yeni:
        yeni["adres"] = "[KVKK Kapsamında Anonimleştirildi]"
    if "mahalle" in yeni and yeni.get("mahalle"):
        yeni["mahalle"] = str(yeni["mahalle"])  # Bölgesel istatistik için mahalle korunur
    for metin_alan in ("notlar", "aciklama", "ek_bilgi"):
        if metin_alan in yeni:
            yeni[metin_alan] = ""
        

    yeni["kvkk_anonim"] = True
    yeni["kvkk_imha_tarihi"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    yeni["kvkk_imha_nedeni"] = str(neden).strip()[:200]
    yeni["kvkk_islem_yapan"] = str(islem_yapan).strip()
    return yeni


def personel_anonimlestir(
    kayit: Dict[str, Any],
    neden: str = "KVKK Saklama Süresi Dolumu / Personel Talebi",
    islem_yapan: str = "admin",
) -> Dict[str, Any]:
    """
    Ayrılmış personel kaydındaki T.C., telefon, adres ve IBAN gibi kişisel verileri anonimleştirir.
    """
    yeni = dict(kayit)
    referans = str(yeni.get("id") or yeni.get("tc") or yeni.get("ad_soyad") or "")
    anon_kod = _kisi_anonim_kodu(referans, onek="PER-ANON")

    yeni["ad_soyad"] = f"Eski Personel ({anon_kod})"
    for tc_alan in ("tc", "tc_kimlik"):
        if tc_alan in yeni:
            yeni[tc_alan] = "***********"
    for tel_alan in ("telefon", "telefon2", "acil_telefon", "gsm"):
        if tel_alan in yeni:
            yeni[tel_alan] = "*** *** ** **"
    for eposta_alan in ("eposta", "email"):
        if eposta_alan in yeni:
            yeni[eposta_alan] = "***@***.***"
    if "dogum_tarihi" in yeni:
        yeni["dogum_tarihi"] = ""
    if "adres" in yeni:
        yeni["adres"] = "[KVKK Kapsamında Anonimleştirildi]"
    if "iban" in yeni:
        yeni["iban"] = "TR**************************"
    for metin_alan in ("notlar", "aciklama"):
        if metin_alan in yeni:
            yeni[metin_alan] = ""        
    yeni["aktif"] = False
    yeni["kvkk_anonim"] = True
    yeni["kvkk_imha_tarihi"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    yeni["kvkk_imha_nedeni"] = str(neden).strip()[:200]
    yeni["kvkk_islem_yapan"] = str(islem_yapan).strip()
    return yeni


def toplu_kvkk_anonimlestir(
    liste: List[Dict[str, Any]],
    secilen_idler: List[str],
    kayit_turu: str = "ihtiyac_sahibi",
    neden: str = "KVKK Periyodik Veri İmha / Anonimleştirme",
    islem_yapan: str = "admin",
) -> Tuple[List[Dict[str, Any]], int, List[str]]:
    """
    Verilen listede ID'si seçilen kayıtları anonimleştirir.
    Dönüş: (guncel_liste, islenen_adet, anonimlestirilen_etiketler)
    """
    hedef_set = {str(x).strip() for x in secilen_idler if str(x).strip()}
    guncel: List[Dict[str, Any]] = []
    sayac = 0
    etiketler: List[str] = []

    for item in liste:
        if not isinstance(item, dict):
            guncel.append(item)
            continue
        item_id = str(item.get("id") or "").strip()
        if item_id and item_id in hedef_set and not item.get("kvkk_anonim"):
            eski_ad = str(item.get("ad_soyad") or item_id)
            if kayit_turu == "personel":
                anon_item = personel_anonimlestir(item, neden=neden, islem_yapan=islem_yapan)
            else:
                anon_item = ihtiyac_sahibi_anonimlestir(item, neden=neden, islem_yapan=islem_yapan)
            guncel.append(anon_item)
            sayac += 1
            etiketler.append(f"{item_id} ({eski_ad[:3]}***)")
        else:
            guncel.append(item)

    return guncel, sayac, etiketler


def kvkk_imha_paneli_goster(
    otomatik_yedek_al_fn=None,
    ihtiyac_kaydet_fn=None,
    personel_kaydet_fn=None,
    denetim_ekle_fn=None,
    denetim_kaydet_fn=None,
) -> None:
    """Kullanıcı Ayarları -> Yedekleme sekmesinde KVKK Veri İmha & Anonimleştirme panelini gösterir."""
    st.markdown("### 🛡️ KVKK Veri İmha ve Anonimleştirme Merkezi")
    st.caption(
        "6698 sayılı KVKK Madde 7 uyarınca; saklama süresi dolan veya silme/anonimleştirme talebinde bulunan "
        "ihtiyaç sahibi ve ayrılmış personel kayıtlarının T.C., telefon ve adres bilgilerini geri döndürülemez biçimde "
        "anonimleştirir, istatistiksel yemek dağıtım sayılarını korur."
    )

    aktif_kul = str(st.session_state.get("aktif_kullanici") or "admin")
    ihtiyac_listesi = st.session_state.get("ihtiyac_sahipleri", [])
    personel_listesi = st.session_state.get("personeller", [])

    anon_ihtiyac_sayisi = sum(1 for x in ihtiyac_listesi if isinstance(x, dict) and x.get("kvkk_anonim"))
    anon_personel_sayisi = sum(1 for x in personel_listesi if isinstance(x, dict) and x.get("kvkk_anonim"))

    c1, c2, c3 = st.columns(3)
    c1.metric("Toplam İhtiyaç Sahibi", len(ihtiyac_listesi))
    c2.metric("Anonimleştirilmiş Hane/Kişi", anon_ihtiyac_sayisi)
    c3.metric("Anonimleştirilmiş Eski Personel", anon_personel_sayisi)

    tur_secimi = st.radio(
        "Anonimleştirilecek Kayıt Türü",
        ["İhtiyaç Sahibi Kayıtları", "Ayrılmış Personel Kayıtları"],
        horizontal=True,
        key="kvkk_kayit_turu_radio",
    )

    if tur_secimi == "İhtiyaç Sahibi Kayıtları":
        adaylar = [
            x for x in ihtiyac_listesi
            if isinstance(x, dict) and x.get("id") and not x.get("kvkk_anonim")
        ]
        if not adaylar:
            st.info("Anonimleştirilecek aktif ihtiyaç sahibi kaydı bulunmuyor.")
            return

        secenek_map = {
            str(x["id"]): f"{x['id']} · {x.get('ad_soyad', 'İsimsiz')} (Hane: {x.get('hane', '-')})"
            for x in adaylar
        }
        secilenler = st.multiselect(
            "Anonimleştirilecek İhtiyaç Sahiplerini Seçin",
            options=list(secenek_map.keys()),
            format_func=lambda k: secenek_map.get(k, k),
            key="kvkk_secilen_ihtiyac_idler",
        )
        neden = st.text_input(
            "KVKK İmha / Anonimleştirme Gerekçesi",
            value="KVKK Madde 7 — İlgili Kişi Başvurusu / Saklama Süresi Dolumu",
            key="kvkk_ihtiyac_neden",
        )
        onay = st.checkbox(
            "⚠️ Seçili kişilerin ad-soyad, T.C., telefon ve adres bilgilerinin kalıcı olarak anonimleştirileceğini onaylıyorum.",
            key="kvkk_ihtiyac_onay",
        )
        if st.button("🔒 Seçili İhtiyaç Sahiplerini Anonimleştir", type="primary", key="kvkk_ihtiyac_btn"):
            if not secilenler:
                st.warning("Lütfen en az bir kayıt seçin.")
            elif not onay:
                st.warning("Lütfen onay kutucuğunu işaretleyin.")
            else:
                if callable(otomatik_yedek_al_fn):
                    otomatik_yedek_al_fn("KVKK İhtiyaç Sahibi Anonimleştirme Öncesi")
                guncel, adet, etiketler = toplu_kvkk_anonimlestir(
                    liste=ihtiyac_listesi,
                    secilen_idler=secilenler,
                    kayit_turu="ihtiyac_sahibi",
                    neden=neden,
                    islem_yapan=aktif_kul,
                )
                st.session_state["ihtiyac_sahipleri"] = guncel
                if callable(ihtiyac_kaydet_fn):
                    ihtiyac_kaydet_fn(guncel)
                if callable(denetim_ekle_fn):
                    denetim_ekle_fn(
                        st.session_state.setdefault("denetim_izi", []),
                        kullanici=aktif_kul,
                        rol="admin",
                        modul="KVKK Veri İmha",
                        islem="Anonimleştirme",
                        detay=f"{adet} ihtiyaç sahibi kaydı KVKK kapsamında anonimleştirildi: {', '.join(etiketler)}",
                    )
                    if callable(denetim_kaydet_fn):
                        denetim_kaydet_fn(st.session_state["denetim_izi"])
                st.success(f"✅ {adet} ihtiyaç sahibi kaydı KVKK uyumlu şekilde anonimleştirildi ve Denetim İzi'ne işlendi.")
                st.rerun()

    else:
        adaylar_p = [
            x for x in personel_listesi
            if isinstance(x, dict) and x.get("id") and not x.get("kvkk_anonim")
        ]
        if not adaylar_p:
            st.info("Anonimleştirilecek personel kaydı bulunmuyor.")
            return

        secenek_map_p = {
            str(x["id"]): f"{x['id']} · {x.get('ad_soyad', 'İsimsiz')} ({x.get('gorev', '-')})"
            for x in adaylar_p
        }
        secilenler_p = st.multiselect(
            "Anonimleştirilecek Personel Kayıtlarını Seçin",
            options=list(secenek_map_p.keys()),
            format_func=lambda k: secenek_map_p.get(k, k),
            key="kvkk_secilen_personel_idler",
        )
        neden_p = st.text_input(
            "KVKK İmha / Anonimleştirme Gerekçesi",
            value="KVKK Madde 7 — İş Akdi Sona Eren Personel Saklama Süresi Dolumu",
            key="kvkk_personel_neden",
        )
        onay_p = st.checkbox(
            "⚠️ Seçili personellerin kimlik, iletişim ve IBAN bilgilerinin kalıcı olarak anonimleştirileceğini onaylıyorum.",
            key="kvkk_personel_onay",
        )
        if st.button("🔒 Seçili Personelleri Anonimleştir", type="primary", key="kvkk_personel_btn"):
            if not secilenler_p:
                st.warning("Lütfen en az bir personel seçin.")
            elif not onay_p:
                st.warning("Lütfen onay kutucuğunu işaretleyin.")
            else:
                if callable(otomatik_yedek_al_fn):
                    otomatik_yedek_al_fn("KVKK Personel Anonimleştirme Öncesi")
                guncel_p, adet_p, etiketler_p = toplu_kvkk_anonimlestir(
                    liste=personel_listesi,
                    secilen_idler=secilenler_p,
                    kayit_turu="personel",
                    neden=neden_p,
                    islem_yapan=aktif_kul,
                )
                st.session_state["personeller"] = guncel_p
                if callable(personel_kaydet_fn):
                    personel_kaydet_fn(guncel_p)
                if callable(denetim_ekle_fn):
                    denetim_ekle_fn(
                        st.session_state.setdefault("denetim_izi", []),
                        kullanici=aktif_kul,
                        rol="admin",
                        modul="KVKK Veri İmha",
                        islem="Anonimleştirme",
                        detay=f"{adet_p} personel kaydı KVKK kapsamında anonimleştirildi: {', '.join(etiketler_p)}",
                    )
                    if callable(denetim_kaydet_fn):
                        denetim_kaydet_fn(st.session_state["denetim_izi"])
                st.success(f"✅ {adet_p} personel kaydı KVKK uyumlu şekilde anonimleştirildi ve Denetim İzi'ne işlendi.")
                st.rerun()
