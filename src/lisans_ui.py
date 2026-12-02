# src/lisans_ui.py
import datetime
from typing import Any, Dict, List
import streamlit as st

from src.lisans_db import (
    MODUL_ETIKETLERI,
    demo_kurum_ve_lisans_hazirla,
    kurum_kaydet,
    kurumlar_getir,
    lisans_guncelle,
    lisans_olustur_ve_kaydet,
    lisanslar_getir,
    paket_tanimlarini_getir,
    paket_tanimlarini_kaydet,
)
from src.lisans_yonetimi import (
    PAKET_TANIMLARI,
    kurum_kodu_temizle,
    lisans_durumu_degerlendir,
)
from src.demo_ortami import (
    demo_erisim_kodu_tanimla,
    demo_talepleri_ve_kodlari_getir,
)


def _tl_bicimlendir(tutar: Any) -> str:
    """Sayısal tutarı Türkçe para formatında (***.***,**) gösterir."""
    try:
        sayi = float(tutar or 0)
    except (TypeError, ValueError):
        sayi = 0.0
    negatif = sayi < 0
    sayi = abs(sayi)
    tam, kesir = f"{sayi:,.2f}".split(".")
    tam_tr = tam.replace(",", ".")
    isaret = "-" if negatif else ""
    return f"{isaret}{tam_tr},{kesir} ₺"


def _paket_secenek_listesi(paket_tanimlari: Dict[str, Dict[str, Any]]) -> List[str]:
    oncelik = ["Baslangic", "Profesyonel", "Kurumsal"]
    kalan = [k for k in paket_tanimlari.keys() if k not in oncelik]
    return oncelik + kalan


def super_admin_lisans_paneli_goster() -> None:
    """Ana sistem yöneticisine özel SaaS Kurum, Paket Fiyat/İçerik ve Lisans Yönetim Ekranı."""
    _aktif_kurum_super = str(st.session_state.get("aktif_kurum_id") or "aziziye-asevi").strip().lower()
    if st.session_state.get("aktif_kullanici") != "admin" or _aktif_kurum_super != "aziziye-asevi":
        st.error("🔒 Bu yönetim paneline yalnızca ana sistem sahibi (aziziye-asevi / admin) erişebilir.")
        return

    st.markdown("## 🛡️ SaaS Lisans, Paket ve Müşteri Kurum Yönetimi")
    st.caption(
        "Müşteri kurumları tanımlayın, paket içeriklerini ve ücretlerini düzenleyin, "
        "imzalı lisans anahtarları üretin ve abonelik sürelerini yönetin."
    )

    paket_tanimlari = paket_tanimlarini_getir()
    paket_anahtarlari = _paket_secenek_listesi(paket_tanimlari)
    kurumlar = kurumlar_getir()
    lisanslar = lisanslar_getir()
    bugun = datetime.date.today()

    # Üst Özet Metrikleri
    aktif_lisans_sayisi = 0
    yaklasan_bitis_sayisi = 0
    toplam_yillik_hacim = 0.0

    for kayit in lisanslar:
        deger = lisans_durumu_degerlendir(kayit, bugun=bugun, paket_tanimlari=paket_tanimlari)
        if deger["aktif"]:
            aktif_lisans_sayisi += 1
            if deger["kalan_gun"] <= 15:
                yaklasan_bitis_sayisi += 1
            p_tipi = str(kayit.get("paket_tipi") or "Profesyonel")
            p_bilgi = paket_tanimlari.get(p_tipi) or PAKET_TANIMLARI.get("Profesyonel", {})
            periyot = str(kayit.get("periyot") or "Yillik").lower()
            if periyot.startswith("ay"):
                toplam_yillik_hacim += float(p_bilgi.get("aylik_fiyat_tl", 0)) * 12
            else:
                toplam_yillik_hacim += float(p_bilgi.get("yillik_fiyat_tl", 0))

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Kayıtlı Kurum", len(kurumlar))
    m2.metric("Aktif Lisans", aktif_lisans_sayisi)
    m3.metric("15 Gün İçinde Bitecek", yaklasan_bitis_sayisi)
    m4.metric("Yıllık Tahmini Hacim", _tl_bicimlendir(toplam_yillik_hacim))

    sekme1, sekme2, sekme3, sekme4, sekme5 = st.tabs(
        [
            "➕ Yeni Kurum & Lisans Üret",
            "📋 Lisanslar & Süre Yönetimi",
            "🏢 Kurum Rehberi",
            "💳 Paket & Fiyat Ayarları",
            "📩 Demo Talepleri & Kodları",
        ]
    )

    # ------------------------------------------------------------------
    # SEKME 1: YENİ KURUM VE LİSANS ANAHTARI ÜRETİMİ
    # ------------------------------------------------------------------
    with sekme1:
        st.subheader("Yeni Müşteri Kurumu ve Lisans Anahtarı Oluştur")
        with st.form("yeni_kurum_lisans_formu", clear_on_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                yeni_kurum_adi = st.text_input(
                    "Kurum Adı *",
                    placeholder="Örn: Palandöken Sosyal Yardımlaşma Vakfı",
                )
                yeni_kurum_kodu = st.text_input(
                    "Kurum Kodu (Kısa Ad) *",
                    placeholder="Örn: palandoken-sydv",
                    help="Boş bırakılırsa kurum adından otomatik üretilir.",
                )
                yetkili_ad = st.text_input("Yetkili Ad Soyad", placeholder="Örn: Ahmet Yılmaz")
                yetkili_mail = st.text_input("Yetkili E-Posta", placeholder="Örn: bilgi@kurum.org.tr")
            with col2:
                yetkili_tel = st.text_input("Yetkili Telefon", placeholder="Örn: 0442 000 00 00")
                vergi_no = st.text_input("Vergi / Kurum No", placeholder="Örn: 1234567890")
                secilen_paket = st.selectbox(
                    "Lisans Paketi",
                    options=paket_anahtarlari,
                    format_func=lambda k: (
                        f"{paket_tanimlari[k]['gorunen_ad']} "
                        f"({_tl_bicimlendir(paket_tanimlari[k]['yillik_fiyat_tl'])}/yıl)"
                    ),
                )
                secilen_periyot = st.selectbox(
                    "Abonelik Periyodu",
                    options=["Yillik", "Aylik"],
                    format_func=lambda p: "Yıllık (365 Gün)" if p == "Yillik" else "Aylık (30 Gün)",
                )

            lisans_notu = st.text_input(
                "Lisans Notu / Sözleşme Referansı",
                placeholder="Örn: 2026 Yıllık Havale Ödemesi",
            )
            mail_gonder_secimi = st.checkbox(
                "Lisans, ürün ve ilk yönetici giriş bilgilerini yetkili e-posta adresine gönder",
                value=True,
                key="yeni_kurum_mail_gonder_chk",
            )
            kaydet_btn = st.form_submit_button(
                "🔐 Kurumu Kaydet ve Lisans Anahtarı Üret",
                use_container_width=True,
            )

        if kaydet_btn:
            temiz_kod = kurum_kodu_temizle(yeni_kurum_kodu or yeni_kurum_adi)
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
                        kurum_adi=yeni_kurum_adi.strip(),
                        yetkili_ad_soyad=yetkili_ad.strip(),
                        yetkili_eposta=yetkili_mail.strip(),
                        mail_gonder=bool(mail_gonder_secimi),
                    )
                    if l_ok and uretilen:
                        st.success(f"✅ {k_mesaj} — {l_mesaj}")
                        st.code(uretilen.get("lisans_anahtari", ""), language="text")
                        y_bilgi = uretilen.get("_ilk_yonetici") or {}
                        if y_bilgi.get("kullanici_adi"):
                            st.info(
                                f"👤 **İlk Kurum Yöneticisi:** `{y_bilgi.get('kullanici_adi')}` "
                                f"(Kurum Kodu: `{temiz_kod}`)"
                                + (
                                    f"\n🔑 **Geçici Şifre:** `{y_bilgi.get('gecici_sifre')}` (İlk girişte değiştirilmelidir)"
                                    if y_bilgi.get("gecici_sifre")
                                    else ""
                                )
                            )
                        if mail_gonder_secimi and not uretilen.get("_mail_gonderildi"):
                            st.warning(
                                f"⚠️ E-posta gönderilemedi: {uretilen.get('_mail_mesaji', 'Bilinmeyen hata')}"
                            )
                        st.caption(
                            "Lisans anahtarını ve kurum kodunu kopyalayıp müşteri kuruma iletebilirsiniz."
                        )
                    else:
                        st.error(l_mesaj)

    # ------------------------------------------------------------------
    # SEKME 2: LİSANSLAR VE SÜRE / DURUM / PAKET YÖNETİMİ
    # ------------------------------------------------------------------
    with sekme2:
        st.subheader("Tüm Lisans Kayıtları ve Abonelik İşlemleri")
        if not lisanslar:
            st.info("Henüz kayıtlı lisans bulunmuyor.")
        else:
            tablo_satirlari = []
            for kayit in lisanslar:
                deger = lisans_durumu_degerlendir(
                    kayit,
                    bugun=bugun,
                    paket_tanimlari=paket_tanimlari,
                )
                p_tipi = str(kayit.get("paket_tipi") or "Profesyonel")
                p_bilgi = paket_tanimlari.get(p_tipi) or PAKET_TANIMLARI.get("Profesyonel", {})
                periyot = str(kayit.get("periyot") or "Yillik")
                ucret_str = (
                    _tl_bicimlendir(p_bilgi.get("aylik_fiyat_tl", 0)) + "/ay"
                    if periyot.lower().startswith("ay")
                    else _tl_bicimlendir(p_bilgi.get("yillik_fiyat_tl", 0)) + "/yıl"
                )
                tablo_satirlari.append(
                    {
                        "Kurum Kodu": kayit.get("kurum_id", ""),
                        "Lisans Anahtarı": kayit.get("lisans_anahtari", ""),
                        "Paket": p_bilgi.get("gorunen_ad", p_tipi),
                        "Ücret": ucret_str,
                        "Periyot": periyot,
                        "Başlangıç": kayit.get("baslangic_tarihi", ""),
                        "Bitiş": kayit.get("bitis_tarihi", ""),
                        "Kalan Gün": deger["kalan_gun"],
                        "Durum": "Aktif" if deger["aktif"] else str(kayit.get("durum") or "Pasif"),
                    }
                )
            st.dataframe(tablo_satirlari, use_container_width=True, hide_index=True)

            st.markdown("#### Lisans Süresi Uzat, Paket Değiştir veya Durum Güncelle")
            secenek_map = {
                f"{k.get('kurum_id')} · {k.get('lisans_anahtari')} ({k.get('paket_tipi')})": k
                for k in lisanslar
                if k.get("id")
            }
            if secenek_map:
                secili_etiket = st.selectbox("İşlem Yapılacak Lisans", list(secenek_map.keys()))
                secili_kayit = secenek_map[secili_etiket]
                mevcut_p = str(secili_kayit.get("paket_tipi") or "Profesyonel")
                if mevcut_p not in paket_anahtarlari:
                    mevcut_p = paket_anahtarlari[0]

                c1, c2, c3 = st.columns(3)
                with c1:
                    yeni_durum = st.selectbox(
                        "Yeni Durum",
                        ["Aktif", "Askiya_Alindi", "Iptal"],
                        index=(
                            ["Aktif", "Askiya_Alindi", "Iptal"].index(secili_kayit.get("durum"))
                            if secili_kayit.get("durum") in ["Aktif", "Askiya_Alindi", "Iptal"]
                            else 0
                        ),
                    )
                with c2:
                    yeni_paket = st.selectbox(
                        "Paket Tipi",
                        options=paket_anahtarlari,
                        index=paket_anahtarlari.index(mevcut_p),
                        format_func=lambda k: paket_tanimlari[k]["gorunen_ad"],
                    )
                with c3:
                    try:
                        mevcut_bitis = datetime.date.fromisoformat(
                            str(secili_kayit.get("bitis_tarihi"))[:10]
                        )
                    except Exception:
                        mevcut_bitis = bugun + datetime.timedelta(days=365)
                    yeni_bitis = st.date_input("Yeni Bitiş Tarihi", value=mevcut_bitis)

                if st.button("💾 Lisans Kaydını Güncelle", use_container_width=True):
                    g_ok, g_mesaj = lisans_guncelle(
                        lisans_id=str(secili_kayit.get("id")),
                        yeni_durum=yeni_durum,
                        yeni_bitis_tarihi=yeni_bitis,
                        yeni_paket_tipi=yeni_paket,
                    )
                    if g_ok:
                        st.success(f"✅ {g_mesaj}")
                        st.rerun()
                    else:
                        st.error(g_mesaj)

    # ------------------------------------------------------------------
    # SEKME 3: KURUM REHBERİ
    # ------------------------------------------------------------------
    with sekme3:
        st.subheader("Kayıtlı Müşteri Kurumları")
        st.dataframe(kurumlar, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # SEKME 4: PAKET İÇERİĞİ VE ÜCRET AYARLARI
    # ------------------------------------------------------------------
    with sekme4:
        st.subheader("Paket Ücretleri, Kullanıcı/Araç Limitleri ve Modül Yetkileri")
        st.caption(
            "Burada yaptığınız fiyat, limit ve modül değişiklikleri yeni lisans satışlarına "
            "ve lisans durum değerlendirmelerine anında yansır."
        )

        duzenlenecek_paketler: Dict[str, Dict[str, Any]] = {}
        for p_kod in paket_anahtarlari:
            p_veri = paket_tanimlari[p_kod]
            with st.expander(
                f"📦 {p_veri['gorunen_ad']} ({p_kod}) — "
                f"Aylık {_tl_bicimlendir(p_veri['aylik_fiyat_tl'])} | "
                f"Yıllık {_tl_bicimlendir(p_veri['yillik_fiyat_tl'])}",
                expanded=(p_kod == "Profesyonel"),
            ):
                col_a, col_b = st.columns(2)
                with col_a:
                    g_ad = st.text_input(
                        "Paket Görünen Adı",
                        value=str(p_veri.get("gorunen_ad", p_kod)),
                        key=f"pkg_ad_{p_kod}",
                    )
                    aylik_tl = st.number_input(
                        "Aylık Ücret (TL)",
                        min_value=0.0,
                        step=100.0,
                        value=float(p_veri.get("aylik_fiyat_tl", 0.0)),
                        key=f"pkg_aylik_{p_kod}",
                    )
                    yillik_tl = st.number_input(
                        "Yıllık Ücret (TL)",
                        min_value=0.0,
                        step=500.0,
                        value=float(p_veri.get("yillik_fiyat_tl", 0.0)),
                        key=f"pkg_yillik_{p_kod}",
                    )
                with col_b:
                    maks_kul = st.number_input(
                        "Maksimum Kullanıcı Sayısı",
                        min_value=1,
                        max_value=9999,
                        step=1,
                        value=int(p_veri.get("maks_kullanici", 10)),
                        key=f"pkg_kul_{p_kod}",
                    )
                    maks_arac = st.number_input(
                        "Maksimum Araç Sayısı",
                        min_value=0,
                        max_value=9999,
                        step=1,
                        value=int(p_veri.get("maks_arac", 0)),
                        key=f"pkg_arac_{p_kod}",
                    )

                st.markdown("**Pakete Dahil Modüller**")
                mevcut_moduller = set(p_veri.get("moduller", []))
                secili_moduller: List[str] = []
                m_cols = st.columns(2)
                for idx, (m_kod, m_etiket) in enumerate(MODUL_ETIKETLERI.items()):
                    with m_cols[idx % 2]:
                        if st.checkbox(
                            m_etiket,
                            value=(m_kod in mevcut_moduller),
                            key=f"pkg_mod_{p_kod}_{m_kod}",
                        ):
                            secili_moduller.append(m_kod)

                duzenlenecek_paketler[p_kod] = {
                    "gorunen_ad": g_ad.strip() or p_kod,
                    "aylik_fiyat_tl": float(aylik_tl),
                    "yillik_fiyat_tl": float(yillik_tl),
                    "maks_kullanici": int(maks_kul),
                    "maks_arac": int(maks_arac),
                    "moduller": secili_moduller,
                }

        if st.button("💾 Tüm Paket Ücretlerini ve İçeriklerini Kaydet", use_container_width=True):
            p_ok, p_mesaj = paket_tanimlarini_kaydet(duzenlenecek_paketler)
            if p_ok:
                st.success(f"✅ {p_mesaj}")
                st.rerun()
            else:
                st.error(p_mesaj)

    # ------------------------------------------------------------------
    # SEKME 5: DEMO TALEPLERİ & KODLARI
    # ------------------------------------------------------------------
    with sekme5:
        st.subheader("Gelen Demo Talepleri ve Tanımlı Demo Erişim Kodları")
        st.caption(
            "Giriş ekranından gelen demo taleplerini inceleyin, onayladığınızda otomatik "
            "demo kodu üretip kurum/lisans kaydını hazırlayın ve talep sahibine e-posta ile gönderin."
        )

        demo_verisi = demo_talepleri_ve_kodlari_getir()
        talepler = list(demo_verisi.get("talepler") or [])
        kodlar = list(demo_verisi.get("kodlar") or [])

        if talepler:
            st.markdown("#### Gelen Demo Talepleri")
            st.dataframe(talepler, use_container_width=True, hide_index=True)

            talep_map = {
                f"{t.get('id', '')} · {t.get('kurum_adi', 'Kurum')} · "
                f"{t.get('ad_soyad', 'Yetkili')} ({t.get('eposta', '-')}) "
                f"[{t.get('durum', 'Bekliyor')}]": t
                for t in talepler
            }
            secili_talep_etiket = st.selectbox(
                "Onaylanacak Talep",
                options=list(talep_map.keys()),
                key="demo_talep_sec_box",
            )
            secili_talep = talep_map[secili_talep_etiket]
            gecerlilik_gun = st.number_input(
                "Demo Erişim Kodu Geçerlilik Süresi (Gün)",
                min_value=1,
                max_value=90,
                value=3,
                step=1,
                key="demo_talep_gun_inp",
            )
            if st.button("✅ Talebi Onayla, Demo Kodu Üret ve Mail Gönder", use_container_width=True):
                ok, msg, uretilen_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=str(secili_talep.get("kurum_adi") or ""),
                    yetkili_eposta=str(secili_talep.get("eposta") or ""),
                    gecerlilik_gun=int(gecerlilik_gun),
                    talep_id=str(secili_talep.get("id") or ""),
                )
                if ok:
                    hazir_ok, hazir_msg, hazir_kurum_id = demo_kurum_ve_lisans_hazirla(
                        kurum_adi=str(secili_talep.get("kurum_adi") or ""),
                        yetkili_ad_soyad=str(secili_talep.get("ad_soyad") or ""),
                        yetkili_eposta=str(secili_talep.get("eposta") or ""),
                        gecerlilik_gun=int(gecerlilik_gun),
                        demo_kodu=str(uretilen_kod or ""),
                    )
                    st.success(f"✅ {msg} ({hazir_msg})")
                    if uretilen_kod:
                        st.code(uretilen_kod, language="text")
                    if hazir_ok:
                        st.caption(f"Otomatik hazırlanan Kurum Kodu: `{hazir_kurum_id}`")
                    st.rerun()
                else:
                    st.error(msg)
        else:
            st.info("Henüz kayıtlı demo talebi bulunmuyor.")

        st.markdown("---")
        st.markdown("#### Yeni Demo Erişim Kodu Tanımla ve Gönder")
        with st.form("manuel_demo_kod_formu"):
            mc1, mc2, mc3 = st.columns(3)
            with mc1:
                m_kurum = st.text_input("Kurum Adı *", placeholder="Örn: Palandöken Aşevi")
            with mc2:
                m_eposta = st.text_input("Yetkili E-Posta *", placeholder="Örn: yetkili@kurum.org.tr")
            with mc3:
                m_gun = st.number_input("Geçerlilik Süresi (Gün)", min_value=1, max_value=90, value=3, step=1)
            m_btn = st.form_submit_button("🔑 Demo Kodu Üret ve E-Posta Gönder", use_container_width=True)

        if m_btn:
            if not m_kurum.strip():
                st.warning("Lütfen kurum adını girin.")
            else:
                m_ok, m_msg, m_kod = demo_erisim_kodu_tanimla(
                    kurum_adi=m_kurum.strip(),
                    yetkili_eposta=m_eposta.strip(),
                    gecerlilik_gun=int(m_gun),
                )
                if m_ok:
                    m_hazir_ok, m_hazir_msg, m_kurum_id = demo_kurum_ve_lisans_hazirla(
                        kurum_adi=m_kurum.strip(),
                        yetkili_eposta=m_eposta.strip(),
                        gecerlilik_gun=int(m_gun),
                        demo_kodu=str(m_kod or ""),
                    )
                    st.success(f"✅ {m_msg} ({m_hazir_msg})")
                    if m_kod:
                        st.code(m_kod, language="text")
                    if m_hazir_ok:
                        st.caption(f"Otomatik hazırlanan Kurum Kodu: `{m_kurum_id}`")
                    st.rerun()
                else:
                    st.error(m_msg)

        if kodlar:
            st.markdown("---")
            st.markdown("#### Üretilmiş Demo Erişim Kodları")
            st.dataframe(kodlar, use_container_width=True, hide_index=True)
