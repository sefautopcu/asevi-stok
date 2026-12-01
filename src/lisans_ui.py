# src/lisans_ui.py
import datetime
import pandas as pd
import streamlit as st

from src.demo_ortami import (
    demo_erisim_kodu_tanimla,
    demo_talepleri_ve_kodlari_getir,
)
from src.lisans_db import (
    MODUL_ETIKETLERI,
    kurum_kaydet,
    kurumlar_getir,
    lisans_guncelle,
    lisans_olustur_ve_kaydet,
    lisanslar_getir,
    paket_tanimlarini_getir,
    paket_tanimlarini_kaydet,
)
from src.lisans_yonetimi import (
    bitis_tarihi_hesapla,
    kurum_kodu_temizle,
    lisans_anahtari_dogrula,
    lisans_durumu_degerlendir,
)
from src.ui_kartlar import (
    bolum_basligi_goster,
    kpi_satiri_goster,
    sayfa_ust_banner_goster,
)


def _tl_bicimlendir(tutar: float) -> str:
    """Türk para birimi formatında (12.450,00 ₺) metin üretir."""
    metin = f"{float(tutar):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{metin} ₺"


def super_admin_lisans_paneli_goster() -> None:
    """Yalnızca Süper Admin (admin) için SaaS müşteri ve lisans yönetim ekranını çizer."""
    sayfa_ust_banner_goster(
        st,
        ikon="kalkan",
        baslik="SaaS Lisans & Müşteri Yönetim Merkezi",
        alt_baslik="Kurumsal müşteri hesaplarını, aylık/yıllık abonelik planlarını ve paket içeriklerini yönetin",
        tema="amber",
    )

    if st.session_state.get("aktif_kullanici") != "admin":
        st.error("🔒 Bu yönetim paneline yalnızca sistem sahibi (admin) erişebilir.")
        return

    paket_tanimlari = paket_tanimlarini_getir()
    kurumlar = kurumlar_getir()
    lisanslar = lisanslar_getir()
    bugun = datetime.date.today()

    aktif_sayisi = 0
    yaklasan_sayisi = 0
    dolmus_sayisi = 0
    tahmini_yillik_ciro = 0.0

    for lis in lisanslar:
        if not isinstance(lis, dict):
            continue
        degerlendirme = lisans_durumu_degerlendir(lis, bugun=bugun, paket_tanimlari=paket_tanimlari)
        paket = str(lis.get("paket_tipi") or "Profesyonel")
        paket_bilgi = paket_tanimlari.get(paket, paket_tanimlari["Profesyonel"])

        if degerlendirme["aktif"]:
            aktif_sayisi += 1
            if degerlendirme["uyari_seviyesi"] == "uyari":
                yaklasan_sayisi += 1
            periyot = str(lis.get("periyot") or "Yillik")
            if periyot.lower().startswith("ay"):
                tahmini_yillik_ciro += float(paket_bilgi["aylik_fiyat_tl"]) * 12
            else:
                tahmini_yillik_ciro += float(paket_bilgi["yillik_fiyat_tl"])
        else:
            dolmus_sayisi += 1

    kpi_satiri_goster(
        st,
        [
            ("tedarikci", "Kayıtlı Kurum", f"{len(kurumlar)} Kurum", "Sistemdeki toplam müşteri", "#38bdf8"),
            ("kalkan", "Aktif Lisans", f"{aktif_sayisi} Aktif", f"{dolmus_sayisi} pasif / süresi dolmuş", "#10b981"),
            ("uyari", "Yenileme Yaklaşan", f"{yaklasan_sayisi} Abonelik", "7 gün içinde bitecek planlar", "#f59e0b"),
            ("para", "Yıllık Abonelik Hacmi", _tl_bicimlendir(tahmini_yillik_ciro), "Aktif lisansların yıllık karşılığı", "#a855f7"),
        ],
    )

    sekme_liste, sekme_yeni, sekme_uzat, sekme_paketler, sekme_demo, sekme_dogrula = st.tabs(
        [
            "📋 Müşteri & Lisans Listesi",
            "➕ Yeni Kurum & Lisans Üret",
            "⏳ Süre Uzat / Paket & Durum Güncelle",
            "💳 Paket İçerikleri & Ücret Yönetimi",
            "🎯 Demo Talepleri & Kodları",
            "🔍 Lisans Anahtarı Doğrula",
        ]
    )

    # --- SEKME 1: MÜŞTERİ & LİSANS LİSTESİ ---
    with sekme_liste:
        bolum_basligi_goster(
            st,
            ikon="liste",
            baslik="Aktif ve Geçmiş Abonelik Kayıtları",
            alt_aciklama="Tüm kurumların paket tipleri, bitiş tarihleri ve kalan gün durumları",
            vurgu_renk="#38bdf8",
        )

        kurum_ad_haritasi = {
            str(k.get("kurum_id")): str(k.get("kurum_adi") or k.get("kurum_id"))
            for k in kurumlar
            if isinstance(k, dict)
        }

        if not lisanslar:
            st.info("Henüz kayıtlı bir lisans bulunmuyor.")
        else:
            tablo_satirlari = []
            for lis in lisanslar:
                if not isinstance(lis, dict):
                    continue
                k_id = str(lis.get("kurum_id") or "")
                deger = lisans_durumu_degerlendir(lis, bugun=bugun, paket_tanimlari=paket_tanimlari)
                kalan = deger["kalan_gun"]
                durum_rozet = (
                    f"🟢 Aktif ({kalan} gün)"
                    if deger["aktif"] and kalan > 7
                    else (f"🟡 Yaklaşıyor ({kalan} gün)" if deger["aktif"] else f"🔴 Pasif / Doldu ({kalan} gün)")
                )
                tablo_satirlari.append(
                    {
                        "Kurum Kodu": k_id,
                        "Kurum Adı": kurum_ad_haritasi.get(k_id, k_id),
                        "Lisans Anahtarı": str(lis.get("lisans_anahtari") or ""),
                        "Paket": str(lis.get("paket_tipi") or ""),
                        "Periyot": str(lis.get("periyot") or ""),
                        "Bitiş Tarihi": str(lis.get("bitis_tarihi") or "")[:10],
                        "Kullanıcı Limiti": int(lis.get("maks_kullanici") or 0),
                        "Araç Limiti": int(lis.get("maks_arac") or 0),
                        "Durum": durum_rozet,
                    }
                )
            st.dataframe(pd.DataFrame(tablo_satirlari), use_container_width=True, hide_index=True)

        with st.expander("💳 Güncel Paket Fiyatlandırma ve Modül Kapsam Tablosu", expanded=False):
            paket_tablo = []
            for p_kod, p_detay in paket_tanimlari.items():
                paket_tablo.append(
                    {
                        "Paket Kodu": p_kod,
                        "Paket Adı": p_detay["gorunen_ad"],
                        "Aylık Ücret": _tl_bicimlendir(p_detay["aylik_fiyat_tl"]),
                        "Yıllık Ücret": _tl_bicimlendir(p_detay["yillik_fiyat_tl"]),
                        "Maks. Kullanıcı": p_detay["maks_kullanici"],
                        "Maks. Araç": p_detay["maks_arac"],
                        "Açık Modüller": ", ".join(p_detay["moduller"]),
                    }
                )
            st.dataframe(pd.DataFrame(paket_tablo), use_container_width=True, hide_index=True)

    # --- SEKME 2: YENİ KURUM & LİSANS ÜRET ---
    with sekme_yeni:
        bolum_basligi_goster(
            st,
            ikon="kullanici_ekle",
            baslik="Yeni Müşteri Kurumu ve Lisans Anahtarı Oluştur",
            alt_aciklama="Kurum kaydını açın ve HMAC-SHA256 imzalı lisans anahtarını anında üretin",
            vurgu_renk="#10b981",
        )

        with st.form("yeni_kurum_lisans_formu", clear_on_submit=False):
            c1, c2 = st.columns(2)
            with c1:
                yeni_kurum_adi = st.text_input("Kurum / Vakıf / Belediye Adı *", placeholder="Örn: Yakutiye Aşevi")
                onerilen_kod = kurum_kodu_temizle(yeni_kurum_adi) if yeni_kurum_adi else ""
                yeni_kurum_kodu = st.text_input(
                    "Benzersiz Kurum Kodu (kurum_id) *",
                    value=onerilen_kod,
                    placeholder="Örn: yakutiye-asevi",
                )
                yetkili_ad = st.text_input("Yetkili Adı Soyadı", placeholder="Örn: Ahmet Yılmaz")
                yetkili_tel = st.text_input("Yetkili Telefon", placeholder="05XX XXX XX XX")
            with c2:
                yetkili_mail = st.text_input("Yetkili E-Posta", placeholder="kurum@ornek.org.tr")
                vergi_no = st.text_input("Vergi / Kurum Sicil No", placeholder="Opsiyonel")
                secilen_paket = st.selectbox(
                    "Abonelik Paketi *",
                    options=list(paket_tanimlari.keys()),
                    index=1,
                    format_func=lambda k: f"{paket_tanimlari[k]['gorunen_ad']} ({_tl_bicimlendir(paket_tanimlari[k]['aylik_fiyat_tl'])}/ay)",
                )
                secilen_periyot = st.radio(
                    "Faturalandırma Periyodu *",
                    options=["Aylik", "Yillik"],
                    index=1,
                    horizontal=True,
                )

            lisans_notu = st.text_input("Lisans Notu / Sözleşme Referansı", placeholder="Örn: 2026 Yıllık Havale Ödemesi")
            kaydet_btn = st.form_submit_button("🔐 Kurumu Kaydet ve Lisans Anahtarı Üret", use_container_width=True)

        if kaydet_btn:
            temiz_kod = kurum_kodu_temizle(yeni_kurum_kodu)
            if not yeni_kurum_adi.strip():
                st.warning("Lütfen kurum adını girin.")
            else:
                k_ok, k_mesaj = kurum_kaydet(
                    kurum_id=temiz_kod,
                    kurum_adi=yeni_kurum_adi,
                    yetkili_ad_soyad=yetkili_ad,
                    yetkili_eposta=yetkili_mail,
                    yetkili_telefon=yetkili_tel,
                    vergi_no=vergi_no,
                )
                if not k_ok:
                    st.error(k_mesaj)
                else:
                    l_ok, l_mesaj, uretilen = lisans_olustur_ve_kaydet(
                        kurum_id=temiz_kod,
                        paket_tipi=secilen_paket,
                        periyot=secilen_periyot,
                        notlar=lisans_notu,
                    )
                    if l_ok and uretilen:
                        st.success(f"✅ {k_mesaj} — {l_mesaj}")
                        st.code(uretilen.get("lisans_anahtari", ""), language="text")
                        st.caption("Yukarıdaki lisans anahtarını kopyalayıp müşteri kuruma iletebilirsiniz.")
                    else:
                        st.error(l_mesaj)

    # --- SEKME 3: SÜRE UZAT / PAKET & DURUM GÜNCELLE ---
    with sekme_uzat:
        bolum_basligi_goster(
            st,
            ikon="takvim",
            baslik="Abonelik Süresi Uzatma ve Paket Yönetimi",
            alt_aciklama="Ödeme yenilemesi yapan kurumlara +30 gün veya +365 gün ekleyin ya da lisansı askıya alın",
            vurgu_renk="#f59e0b",
        )

        if not lisanslar:
            st.info("Güncellenecek lisans kaydı bulunamadı.")
        else:
            secenek_haritasi = {
                str(l.get("id")): f"{l.get('kurum_id')} | {l.get('lisans_anahtari')} ({l.get('paket_tipi')} · Bitiş: {str(l.get('bitis_tarihi'))[:10]})"
                for l in lisanslar
                if isinstance(l, dict) and l.get("id")
            }
            secilen_lisans_id = st.selectbox(
                "İşlem Yapılacak Lisans Kaydını Seçin",
                options=list(secenek_haritasi.keys()),
                format_func=lambda lid: secenek_haritasi.get(lid, lid),
            )
            secili_kayit = next((l for l in lisanslar if str(l.get("id")) == str(secilen_lisans_id)), None)

            if secili_kayit:
                mevcut_bitis_str = str(secili_kayit.get("bitis_tarihi") or bugun.strftime("%Y-%m-%d"))[:10]
                try:
                    mevcut_bitis_dt = datetime.datetime.strptime(mevcut_bitis_str, "%Y-%m-%d").date()
                except Exception:
                    mevcut_bitis_dt = bugun
                baz_tarih = max(bugun, mevcut_bitis_dt)

                b1, b2, b3 = st.columns(3)
                with b1:
                    if st.button("➕ +30 Gün Uzat (Aylık)", key="lis_uzat_30", use_container_width=True):
                        yeni_dt = bitis_tarihi_hesapla(baz_tarih, "Aylik")
                        ok, msg = lisans_guncelle(secilen_lisans_id, yeni_durum="Aktif", yeni_bitis_tarihi=yeni_dt)
                        if ok:
                            st.success(f"✅ {msg} Yeni bitiş: {yeni_dt.strftime('%Y-%m-%d')}")
                            st.rerun()
                        else:
                            st.error(msg)
                with b2:
                    if st.button("➕ +365 Gün Uzat (Yıllık)", key="lis_uzat_365", use_container_width=True):
                        yeni_dt = bitis_tarihi_hesapla(baz_tarih, "Yillik")
                        ok, msg = lisans_guncelle(secilen_lisans_id, yeni_durum="Aktif", yeni_bitis_tarihi=yeni_dt)
                        if ok:
                            st.success(f"✅ {msg} Yeni bitiş: {yeni_dt.strftime('%Y-%m-%d')}")
                            st.rerun()
                        else:
                            st.error(msg)
                with b3:
                    mevcut_durum = str(secili_kayit.get("durum") or "Aktif")
                    hedef_durum = "Askiya_Alindi" if mevcut_durum == "Aktif" else "Aktif"
                    buton_etiket = "⏸️ Lisansı Askıya Al" if mevcut_durum == "Aktif" else "▶️ Lisansı Aktifleştir"
                    if st.button(buton_etiket, key="lis_durum_degistir", use_container_width=True):
                        ok, msg = lisans_guncelle(secilen_lisans_id, yeni_durum=hedef_durum)
                        if ok:
                            st.success(f"✅ {msg} Yeni durum: {hedef_durum}")
                            st.rerun()
                        else:
                            st.error(msg)

    # --- SEKME 4: PAKET İÇERİKLERİ & ÜCRET YÖNETİMİ ---
    with sekme_paketler:
        bolum_basligi_goster(
            st,
            ikon="para",
            baslik="Abonelik Paket İçerikleri ve Fiyatlandırma Ayarları",
            alt_aciklama="Her paketin aylık/yıllık ücretini, kullanıcı/araç kapasitesini ve açık modüllerini özelleştirin",
            vurgu_renk="#10b981",
        )

        with st.form("saas_paket_duzenleme_formu"):
            guncellenen_paketler = {}
            for p_kod in ("Baslangic", "Profesyonel", "Kurumsal"):
                mevcut_p = paket_tanimlari[p_kod]
                st.markdown(f"#### 📦 {p_kod} Paketi")
                pk1, pk2, pk3 = st.columns(3)
                with pk1:
                    gorunen_ad = st.text_input(
                        "Paket Görünen Adı",
                        value=str(mevcut_p.get("gorunen_ad", p_kod)),
                        key=f"pk_ad_{p_kod}",
                    )
                    maks_kul = st.number_input(
                        "Maksimum Kullanıcı Limiti",
                        min_value=1,
                        max_value=9999,
                        value=int(mevcut_p.get("maks_kullanici", 3)),
                        step=1,
                        key=f"pk_kul_{p_kod}",
                    )
                with pk2:
                    aylik_tl = st.number_input(
                        "Aylık Ücret (₺)",
                        min_value=0.0,
                        max_value=500000.0,
                        value=float(mevcut_p.get("aylik_fiyat_tl", 2490)),
                        step=100.0,
                        key=f"pk_ay_{p_kod}",
                    )
                    maks_arac = st.number_input(
                        "Maksimum Araç Limiti",
                        min_value=0,
                        max_value=9999,
                        value=int(mevcut_p.get("maks_arac", 0)),
                        step=1,
                        key=f"pk_arac_{p_kod}",
                    )
                with pk3:
                    yillik_tl = st.number_input(
                        "Yıllık Ücret (₺)",
                        min_value=0.0,
                        max_value=5000000.0,
                        value=float(mevcut_p.get("yillik_fiyat_tl", 24900)),
                        step=500.0,
                        key=f"pk_yil_{p_kod}",
                    )

                secili_moduller = st.multiselect(
                    f"{gorunen_ad} Kapsamındaki Modüller",
                    options=list(MODUL_ETIKETLERI.keys()),
                    default=[m for m in mevcut_p.get("moduller", []) if m in MODUL_ETIKETLERI],
                    format_func=lambda m_kod: f"{m_kod} — {MODUL_ETIKETLERI.get(m_kod, m_kod)}",
                    key=f"pk_mod_{p_kod}",
                )
                guncellenen_paketler[p_kod] = {
                    "gorunen_ad": gorunen_ad.strip() or p_kod,
                    "aylik_fiyat_tl": float(aylik_tl),
                    "yillik_fiyat_tl": float(yillik_tl),
                    "maks_kullanici": int(maks_kul),
                    "maks_arac": int(maks_arac),
                    "moduller": secili_moduller,
                }
                st.markdown("---")

            paket_kaydet_btn = st.form_submit_button("💾 Paket İçeriklerini ve Ücretleri Kaydet", use_container_width=True)

        if paket_kaydet_btn:
            p_ok, p_mesaj = paket_tanimlarini_kaydet(guncellenen_paketler)
            if p_ok:
                for k_anahtar in list(st.session_state.keys()):
                    if str(k_anahtar).startswith("_kurum_lisans_durumu_"):
                        st.session_state.pop(k_anahtar, None)
                st.success(f"✅ {p_mesaj}")
                st.rerun()
            else:
                st.error(f"❌ {p_mesaj}")

    # --- SEKME 5: DEMO TALEPLERİ & KODLARI ---
    with sekme_demo:
        bolum_basligi_goster(
            st,
            ikon="kalkan",
            baslik="Demo Talepleri ve Süreli Demo Erişim Kodları",
            alt_aciklama="Mail/form ile gelen demo taleplerini onaylayın veya yeni kuruma süreli demo kodu üretin",
            vurgu_renk="#10b981",
        )
        demo_veri = demo_talepleri_ve_kodlari_getir()

        with st.form("manuel_demo_kod_formu"):
            dc1, dc2, dc3 = st.columns([2, 2, 1])
            with dc1:
                d_kurum = st.text_input("Kurum / Firma Adı *", placeholder="Örn: Palandöken Aşevi")
            with dc2:
                d_mail = st.text_input("Yetkili E-Posta", placeholder="yetkili@kurum.org.tr")
            with dc3:
                d_gun = st.number_input("Süre (Gün)", min_value=1, max_value=30, value=3, step=1)
            if st.form_submit_button("🎟️ Özel Demo Erişim Kodu Üret", use_container_width=True):
                if not d_kurum.strip():
                    st.warning("Lütfen kurum adını girin.")
                else:
                    d_ok, d_msg, yeni_dkod = demo_erisim_kodu_tanimla(d_kurum, d_mail, int(d_gun))
                    if d_ok:
                        st.success(f"✅ {d_msg}")
                        st.code(yeni_dkod, language="text")
                    else:
                        st.error(d_msg)

        st.markdown("#### 📩 Gelen Demo & Teklif Talepleri")
        if st.session_state.get("son_onaylanan_demo_mesaj"):
            st.success(st.session_state.pop("son_onaylanan_demo_mesaj"))
        talepler = demo_veri.get("talepler", [])
        if not talepler:
            st.info("Henüz bekleyen bir demo talebi bulunmuyor.")
        else:
            for t in talepler:
                with st.container(border=True):
                    tc1, tc2 = st.columns([3.5, 1.5])
                    with tc1:
                        st.markdown(
                            f"**{t.get('kurum_adi')}** — {t.get('ad_soyad')} (`{t.get('eposta')}` · {t.get('telefon')})\n\n"
                            f"📅 {t.get('tarih')} | Durum: **{t.get('durum')}** "
                            + (f"| Atanan Kod: `{t.get('atanan_kod')}`" if t.get("atanan_kod") else "")
                        )
                    with tc2:
                        if t.get("durum") == "Bekliyor":
                            if st.button("✅ 3 Günlük Kod Üret", key=f"onay_{t.get('id')}", use_container_width=True):
                                ok_t, msg_t, kod_t = demo_erisim_kodu_tanimla(
                                    t.get("kurum_adi", ""),
                                    t.get("eposta", ""),
                                    gecerlilik_gun=3,
                                    talep_id=t.get("id", ""),
                                )
                                if ok_t:
                                    st.session_state["son_onaylanan_demo_mesaj"] = f"✅ {msg_t} | Kod: {kod_t}"
                                    st.rerun()
                                else:
                                    st.error(msg_t)
                                    
        st.markdown("#### 🔑 Tanımlı Demo Erişim Kodları")
        kodlar = demo_veri.get("kodlar", [])
        if kodlar:
            st.dataframe(pd.DataFrame(kodlar), use_container_width=True, hide_index=True)

    # --- SEKME 6: LİSANS ANAHTARI DOĞRULA ---
    with sekme_dogrula:
        bolum_basligi_goster(
            st,
            ikon="kalkan",
            baslik="Kriptografik Lisans İmza Doğrulayıcı",
            alt_aciklama="Bir lisans anahtarının ilgili kurum kodu için geçerli olup olmadığını test edin",
            vurgu_renk="#a855f7",
        )
        d1, d2 = st.columns(2)
        with d1:
            test_kurum = st.text_input("Kurum Kodu", placeholder="Örn: yakutiye-asevi", key="dogrula_kurum_inp")
        with d2:
            test_anahtar = st.text_input("Lisans Anahtarı", placeholder="SEFA-PRO-YIL-XXXXXX-XXXXXXXX", key="dogrula_key_inp")
        if st.button("🔍 İmzayı Doğrula", key="lisans_imza_test_btn"):
            gecerli, sonuc_mesaji = lisans_anahtari_dogrula(test_anahtar, test_kurum)
            if gecerli:
                st.success(f"✅ {sonuc_mesaji}")
            else:
                st.error(f"❌ {sonuc_mesaji}")
