# src/lisans_ui.py
import datetime
import secrets
from typing import Any, Dict, List
import streamlit as st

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
    PAKET_TANIMLARI,
    kurum_kodu_temizle,
    lisans_durumu_degerlendir,
)

try:
    from src.demo_ortami import (
        demo_talepleri_getir as _demo_talepleri_getir,
        demo_kodu_olustur_ve_gonder as _demo_kodu_olustur_ve_gonder,
    )
except Exception:
    _demo_talepleri_getir = None
    _demo_kodu_olustur_ve_gonder = None

try:
    from src.supabase_db import (
        _supabase_ham_oku as _supa_ham_oku_demo,
        _atomik_dict_guncelle as _supa_atomik_demo,
    )
except Exception:
    _supa_ham_oku_demo = None
    _supa_atomik_demo = None

try:
    from src.sistem_yardimcilari import _smtp_gonder_senkron as _smtp_gonder_demo
except Exception:
    _smtp_gonder_demo = None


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


def _demo_taleplerini_yukle() -> List[Dict[str, Any]]:
    if callable(_demo_talepleri_getir):
        try:
            res = _demo_talepleri_getir()
            if isinstance(res, list):
                return res
        except Exception:
            pass
    if callable(_supa_ham_oku_demo):
        try:
            durum, veri = _supa_ham_oku_demo("demo_talepleri")
            if durum == "ok" and isinstance(veri, list):
                return veri
            if durum == "ok" and isinstance(veri, dict):
                return list(veri.values())
        except Exception:
            pass
    return list(st.session_state.get("_demo_talepleri_yerel", []))


def _demo_kodu_uret_ve_mail_gonder(
    talep: Dict[str, Any],
    gecerlilik_gun: int = 14,
) -> tuple[bool, str, str]:
    """Talep için demo erişim kodu üretir, kaydeder ve bilgilendirme e-postası gönderir."""
    if callable(_demo_kodu_olustur_ve_gonder):
        try:
            sonuc = _demo_kodu_olustur_ve_gonder(talep, gecerlilik_gun=gecerlilik_gun)
            if isinstance(sonuc, tuple) and len(sonuc) >= 3:
                return bool(sonuc[0]), str(sonuc[1]), str(sonuc[2])
            if isinstance(sonuc, tuple) and len(sonuc) == 2:
                return bool(sonuc[0]), str(sonuc[1]), ""
        except Exception as exc:
            return False, f"Demo kodu üretilemedi: {exc}", ""

    kod = f"DEMO-{secrets.token_hex(3).upper()}"
    bitis_tarihi = (
        datetime.date.today() + datetime.timedelta(days=max(1, int(gecerlilik_gun)))
    ).isoformat()
    eposta = str(talep.get("eposta") or talep.get("e_posta") or talep.get("mail") or "").strip()
    kurum_adi = str(talep.get("kurum_adi") or talep.get("kurum") or "Kurum").strip()
    ad_soyad = str(talep.get("ad_soyad") or talep.get("ad") or "Yetkili").strip()

    if callable(_supa_atomik_demo):
        try:
            def _ekle_kod(kod_map: Dict[str, Any]) -> Dict[str, Any]:
                guncel = dict(kod_map) if isinstance(kod_map, dict) else {}
                guncel[kod] = {
                    "kod": kod,
                    "kurum_adi": kurum_adi,
                    "ad_soyad": ad_soyad,
                    "eposta": eposta,
                    "bitis_tarihi": bitis_tarihi,
                    "aktif": True,
                    "olusturma_tarihi": datetime.date.today().isoformat(),
                }
                return guncel

            _supa_atomik_demo("demo_erisim_kodlari", _ekle_kod)
        except Exception:
            pass

    mail_durumu = "SMTP ayarlı değil; kod üretildi."
    if eposta and callable(_smtp_gonder_demo):
        konu = f"sefaasevi Canlı Demo Erişim Kodunuz ({kod})"
        icerik = (
            f"Sayın {ad_soyad},\n\n"
            f"{kurum_adi} için demo erişim talebiniz onaylanmıştır.\n"
            f"Demo Erişim Kodunuz: {kod}\n"
            f"Geçerlilik Tarihi: {bitis_tarihi}\n\n"
            f"Giriş ekranındaki 'Demo Kodu ile Giriş' alanından bu kodu kullanarak canlı demo ortamını başlatabilirsiniz.\n"
        )
        try:
            g_ok, g_msg = _smtp_gonder_demo(eposta, konu, icerik)
            mail_durumu = "E-posta gönderildi." if g_ok else f"E-posta gönderilemedi ({g_msg})."
        except Exception as exc:
            mail_durumu = f"E-posta gönderilemedi ({exc})."

    return True, f"Demo kodu üretildi ({kod}). {mail_durumu}", kod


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
            "📩 Demo Talepleri & Kod Onayı",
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
    # SEKME 5: DEMO TALEPLERİ & OTOMATİK KOD / MAİL ONAYI
    # ------------------------------------------------------------------
    with sekme5:
        st.subheader("Gelen Demo Talepleri, Otomatik Demo Kodu ve E-Posta Gönderimi")
        st.caption(
            "Giriş ekranından iletilen demo taleplerini inceleyin, onayladığınızda otomatik "
            "demo erişim kodu üretin ve talep sahibine e-posta ile gönderin."
        )

        demo_talepleri = _demo_taleplerini_yukle()
        if demo_talepleri:
            st.dataframe(demo_talepleri, use_container_width=True, hide_index=True)

            talep_secenekleri = {
                f"{t.get('kurum_adi') or t.get('kurum') or 'Kurum'} · "
                f"{t.get('ad_soyad') or t.get('ad') or 'Yetkili'} "
                f"({t.get('eposta') or t.get('e_posta') or t.get('mail') or '-'})": t
                for t in demo_talepleri
            }
            secili_talep_etiket = st.selectbox(
                "Onaylanacak Demo Talebi",
                options=list(talep_secenekleri.keys()),
                key="demo_onay_talep_sec",
            )
            secili_talep = talep_secenekleri[secili_talep_etiket]
            demo_gecerlilik_gun = st.number_input(
                "Demo Kodu Geçerlilik Süresi (Gün)",
                min_value=1,
                max_value=90,
                value=14,
                step=1,
                key="demo_kodu_gun_inp",
            )
            if st.button("✅ Talebi Onayla, Demo Kodu Üret ve Mail Gönder", use_container_width=True):
                d_ok, d_msg, d_kod = _demo_kodu_uret_ve_mail_gonder(
                    secili_talep,
                    gecerlilik_gun=int(demo_gecerlilik_gun),
                )
                if d_ok:
                    st.success(f"✅ {d_msg}")
                    if d_kod:
                        st.code(d_kod, language="text")
                else:
                    st.error(d_msg)
        else:
            st.info("Henüz kayıtlı demo talebi bulunmuyor. İsterseniz aşağıdan doğrudan demo kodu üretip e-posta gönderebilirsiniz.")

        st.markdown("---")
        st.markdown("#### Hızlı Demo Kodu Üret ve E-Posta Gönder")
        with st.form("hizli_demo_kod_mail_formu"):
            hd1, hd2 = st.columns(2)
            with hd1:
                h_kurum = st.text_input("Kurum Adı *", placeholder="Örn: Palandöken Aşevi")
                h_ad = st.text_input("Yetkili Ad Soyad *", placeholder="Örn: Ahmet Yılmaz")
            with hd2:
                h_mail = st.text_input("Yetkili E-Posta *", placeholder="Örn: yetkili@kurum.org.tr")
                h_gun = st.number_input("Geçerlilik Süresi (Gün)", min_value=1, max_value=90, value=14, step=1)
            h_gonder = st.form_submit_button("📨 Demo Kodu Üret ve Mail Gönder", use_container_width=True)

        if h_gonder:
            if not h_kurum.strip() or not h_mail.strip():
                st.warning("Lütfen kurum adını ve yetkili e-posta adresini girin.")
            else:
                h_ok, h_msg, h_kod = _demo_kodu_uret_ve_mail_gonder(
                    {
                        "kurum_adi": h_kurum.strip(),
                        "ad_soyad": h_ad.strip() or "Yetkili",
                        "eposta": h_mail.strip(),
                    },
                    gecerlilik_gun=int(h_gun),
                )
                if h_ok:
                    st.success(f"✅ {h_msg}")
                    if h_kod:
                        st.code(h_kod, language="text")
                else:
                    st.error(h_msg)
