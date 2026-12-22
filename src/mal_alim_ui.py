import datetime
import difflib
import time
from src.tedarikciler_sql import (
    TEDARIKCI_KATEGORILERI,
    tedarikci_dogrula,
    yeni_tedarikci_id_uret,
)
from src.ui_kartlar import (
    bolum_basligi_goster,
    kpi_satiri_goster,
    sayfa_ust_banner_goster,
)


def mal_alimi_sayfasi(
    st,
    salt_okunur_modu,
    otomatik_yedek_al,
    verileri_kaydet,
    yeni_id_uret,
    tablo_to_excel_bytes,
    tablo_to_html_pdf_bytes,
    ortak_indirme_alani,
    ozel_html_tablo_goster,
    tedarikcileri_kaydet=None,
    simdi_tr_str=None,
):
    if "tedarikciler" not in st.session_state or not isinstance(st.session_state.tedarikciler, list):
        st.session_state.tedarikciler = []

    if salt_okunur_modu:
        st.warning(
            "⚠️ Bu sayfaya yalnızca gözlem amaçlı erişebilirsiniz. Salt okunur (Yönetim/Misafir) modda işlem yapamazsınız."
        )
    else:
        sayfa_ust_banner_goster(
            st,
            "🧾",
            "Yeni Fatura ve Mal Alımı Girişi",
            "Her yeni mal alımı ayrı kayıt olarak depoya işlenir; stok miktarı artar, tedarikçi ve fiyat tarihçesi korunur",
            tema="mavi",
        )

        girisler_liste = st.session_state.get("girisler", []) or []
        toplam_kalem_sayisi = len(girisler_liste)
        toplam_alim_tutari = 0.0
        for _g in girisler_liste:
            try:
                if _g.get("birim_fiyat") is not None:
                    toplam_alim_tutari += float(_g.get("fiyat") or 0)
                else:
                    toplam_alim_tutari += float(_g.get("fiyat") or 0) * float(_g.get("miktar") or 0)
            except (TypeError, ValueError):
                pass
        cesit_sayisi = len({str(_g.get("urun", "")).strip().upper() for _g in girisler_liste if _g.get("urun")})
        aktif_ted_sayisi = sum(
            1 for _t in st.session_state.get("tedarikciler", [])
            if isinstance(_t, dict) and bool(_t.get("aktif", True))
        )

        kpi_satiri_goster(
            st,
            [
                ("🧾", "Toplam Alım Kalemi", toplam_kalem_sayisi, "Sisteme işlenen fatura satırları", "#38bdf8"),
                ("💰", "Toplam Alım Tutarı", f"{toplam_alim_tutari:,.2f} ₺".replace(",", "X").replace(".", ",").replace("X", "."), "Kümülatif mal alım bedeli", "#10b981"),
                ("📦", "Ürün Çeşidi", cesit_sayisi, "Farklı stok kalemi sayısı", "#f59e0b"),
                ("🏢", "Aktif Tedarikçi", aktif_ted_sayisi, "Rehberde seçilebilir firma", "#a855f7"),
            ],
        )

        # Son Eklenen İşlemi Geri Al Butonu ve Bildirimi
        if st.session_state.get("son_eklenen_fatura_id"):
            son_id = st.session_state["son_eklenen_fatura_id"]
            son_fatura = next((g for g in st.session_state.girisler if g.get("id") == son_id), None)
            if son_fatura:
                c_undo1, c_undo2 = st.columns([3, 1])
                with c_undo1:
                    ted_bilgi = f" | Satıcı: {son_fatura.get('tedarikci')}" if son_fatura.get("tedarikci") else ""
                    st.info(
                        f"💡 **Son Eklenen Kayıt:** {son_fatura.get('urun')} "
                        f"({son_fatura.get('miktar')} {son_fatura.get('birim')} - Fatura No: {son_fatura.get('fatura_no')}{ted_bilgi})"
                    )
                with c_undo2:
                    if st.button("↩️ Son Mal Alımını Geri Al", type="secondary", key="btn_undo_fatura_son"):
                        otomatik_yedek_al("Fatura ekleme geri alma: " + str(son_id))
                        st.session_state.girisler = [g for g in st.session_state.girisler if g.get("id") != son_id]
                        verileri_kaydet(st.session_state.girisler)
                        st.session_state.pop("son_eklenen_fatura_id", None)
                        st.success(f"🎉 {son_id} numaralı mal alım kaydı başarıyla geri alındı ve silindi!")
                        time.sleep(1)
                        st.rerun()

        aktif_tedarikciler = [
            t for t in st.session_state.tedarikciler
            if isinstance(t, dict) and bool(t.get("aktif", True)) and t.get("firma_adi")
        ]

        c_toggle1, c_toggle2 = st.columns(2)
        with c_toggle1:
            yeni_tedarikci_secimi = st.checkbox(
                "🏢 Rehberde Olmayan Yeni Satıcı / Tedarikçi Ekle",
                value=(len(aktif_tedarikciler) == 0),
                key="mal_alim_yeni_tedarikci_chk",
            )
        with c_toggle2:
            mevcut_urun_listesi = sorted(
                list(set(g.get("urun", "").strip().upper() for g in st.session_state.girisler if g.get("urun")))
            )
            yeni_urun_secimi = st.checkbox(
                "➕ Listede Olmayan Yepyeni Bir Ürün Ekle",
                value=(len(mevcut_urun_listesi) == 0),
                key="mal_alim_yeni_urun_chk",
            )

        with st.form("fatura_formu"):
            c_t1, c_t2, c_t3 = st.columns(3)
            with c_t1:
                fatura_tarihi_secim = st.date_input("📅 Fatura / Alım Tarihi", value=datetime.date.today())
            with c_t2:
                fatura_saati_secim = st.time_input("⏰ Alım Saati", value=datetime.datetime.now().time())
            with c_t3:
                fatura_no_input = st.text_input(
                    "🧾 Fatura No / Belge No (Örn: FAT-2026-105)"
                ).strip().upper()

            tarih_giris = f"{fatura_tarihi_secim.strftime('%Y-%m-%d')} {fatura_saati_secim.strftime('%H:%M')}"

            # --- SATICI / TEDARİKÇİ SEÇİMİ VEYA HIZLI EKLEME ---
            st.markdown("##### 🏢 Tedarikçi / Satıcı Firma Bilgisi")
            secilen_tedarikci_obj = None
            yeni_ted_firma_adi = ""
            yeni_ted_kategori = "🏪 Genel Gıda"
            yeni_ted_yetkili = ""
            yeni_ted_telefon = ""
            yeni_ted_vergi_no = ""

            if yeni_tedarikci_secimi:
                nt1, nt2 = st.columns(2)
                with nt1:
                    yeni_ted_firma_adi = st.text_input(
                        "🏢 Yeni Satıcı / Firma Ünvanı (İsteğe Bağlı)",
                        placeholder="Örn: Palandöken Gıda Paz. Ltd. Şti.",
                    ).strip()
                    yeni_ted_yetkili = st.text_input("👤 Yetkili Kişi", placeholder="Örn: Mehmet Demir").strip()
                with nt2:
                    yeni_ted_kategori = st.selectbox("🗂️ Tedarik Kategorisi", TEDARIKCI_KATEGORILERI)
                    nt_sub1, nt_sub2 = st.columns(2)
                    with nt_sub1:
                        yeni_ted_telefon = st.text_input("📞 Telefon", placeholder="0532 000 00 00").strip()
                    with nt_sub2:
                        yeni_ted_vergi_no = st.text_input("🧾 Vergi / TC No", placeholder="10 veya 11 hane").strip()
                st.caption("ℹ️ Firma ünvanı girerseniz hem bu faturaya işlenir hem de Tedarikçi Rehberi'ne otomatik kaydedilir.")
            else:
                ted_secenek_map = {
                    f"{t.get('id', '-')} - {t.get('firma_adi')} ({t.get('kategori', '🏪 Genel Gıda')})": t
                    for t in aktif_tedarikciler
                }
                secilen_ted_etiket = st.selectbox(
                    "🏢 Tedarikçi Firma Seçin",
                    list(ted_secenek_map.keys()),
                    index=None,
                    placeholder="Rehberden satıcı seçin (veya yukarıdan yeni satıcı ekleyin)...",
                    key="fatura_tedarikci_selectbox",
                )
                if secilen_ted_etiket:
                    secilen_tedarikci_obj = ted_secenek_map[secilen_ted_etiket]

            st.markdown("##### 📦 Ürün ve Stok Bilgileri")
            if yeni_urun_secimi or not mevcut_urun_listesi:
                urun = st.text_input(
                    "Yeni Ürün Adı (Örn: KIRMIZI MERCİMEK - Büyük Harfle)"
                ).strip().upper()
            else:
                urun = st.selectbox(
                    "Mevcut Ürünlerden Seçin",
                    mevcut_urun_listesi,
                    index=None,
                    placeholder="Ürün Seçiniz...",
                    key="fatura_urun_selectbox",
                )

            kategori = st.selectbox(
                "Kategori",
                [
                    "SEBZE",
                    "MEYVE",
                    "KURU GIDA",
                    "BAHARAT",
                    "SÜT/SÜT ÜRÜNLERİ",
                    "KASAP / ŞARKÜTERİ",
                    "YAĞ",
                ],
            )
            birim = st.selectbox("Birim", ["Kg", "Adet", "Lt"])
            depo = st.selectbox("Depo Yeri", st.session_state.depolar if st.session_state.depolar else ["Merkez Depo"])

            skt_tarihi = st.date_input("📅 Son Tüketim Tarihi (SKT / STT) - Zorunlu", value=None)

            miktar = st.number_input("Toplam Miktar", min_value=0.1, step=1.0)
            fiyat = st.number_input("Birim Fiyat (TL)", min_value=0.01, step=0.1)

            paket_miktari_input = st.number_input(
                "Paket Başına Miktar (Kg/Lt) - Dökme ise 0",
                min_value=0.0,
                value=0.0,
                step=1.0,
                help="Eğer ürün paketli geliyorsa (örn: 2.5 kg un), buraya paket ağırlığını yazın. Dökme ürünler için 0 bırakın.",
            )

            submitted = st.form_submit_button("Depoya Yeni Ürün / Fatura Ekle", type="primary", use_container_width=True)
            if submitted:
                tedarikci_dogrulama_hatasi = ""
                if yeni_tedarikci_secimi and yeni_ted_firma_adi:
                    gecerli_ted, ted_hata = tedarikci_dogrula(
                        yeni_ted_firma_adi,
                        telefon=yeni_ted_telefon,
                        vergi_no=yeni_ted_vergi_no,
                        mevcut_listesi=st.session_state.tedarikciler,
                    )
                    if not gecerli_ted:
                        tedarikci_dogrulama_hatasi = ted_hata

                if not urun:
                    st.error("⚠️ Lütfen listeden bir ürün seçin veya yeni bir ürün adı girin!")
                elif skt_tarihi is None:
                    st.error("⚠️ Lütfen ürünün Son Tüketim Tarihini (SKT/STT) seçin! Bu alan zorunludur.")
                elif tedarikci_dogrulama_hatasi:
                    st.error(f"⚠️ Tedarikçi Bilgisi Hatası: {tedarikci_dogrulama_hatasi}")
                else:
                    urun_temiz = urun.strip().upper()

                    if yeni_urun_secimi and mevcut_urun_listesi:
                        benzerler = difflib.get_close_matches(urun_temiz, mevcut_urun_listesi, n=1, cutoff=0.7)
                        if benzerler:
                            st.warning(f"⚠️ Dikkat! Yazdığınız ürün mevcut '{benzerler[0]}' adına çok benziyor.")

                    tedarikci_adi_kayit = ""
                    tedarikci_id_kayit = ""
                    yeni_firma_eklendi_mi = False

                    if yeni_tedarikci_secimi and yeni_ted_firma_adi:
                        zaman_str = (
                            simdi_tr_str("%Y-%m-%d %H:%M")
                            if callable(simdi_tr_str)
                            else datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                        )
                        yeni_ted_id = yeni_tedarikci_id_uret(st.session_state.tedarikciler)
                        yeni_ted_obj = {
                            "id": yeni_ted_id,
                            "firma_adi": yeni_ted_firma_adi,
                            "yetkili_kisi": yeni_ted_yetkili,
                            "telefon": yeni_ted_telefon,
                            "vergi_no": yeni_ted_vergi_no,
                            "kategori": yeni_ted_kategori,
                            "adres": "",
                            "aktif": True,
                            "notlar": "Mal alımı ekranından eklendi.",
                            "olusturma_tarihi": zaman_str,
                            "guncelleme_tarihi": zaman_str,
                        }
                        st.session_state.tedarikciler.append(yeni_ted_obj)
                        if callable(tedarikcileri_kaydet):
                            tedarikcileri_kaydet(st.session_state.tedarikciler)
                        tedarikci_adi_kayit = yeni_ted_firma_adi
                        tedarikci_id_kayit = yeni_ted_id
                        yeni_firma_eklendi_mi = True
                    elif secilen_tedarikci_obj:
                        tedarikci_adi_kayit = str(secilen_tedarikci_obj.get("firma_adi", "")).strip()
                        tedarikci_id_kayit = str(secilen_tedarikci_obj.get("id", "")).strip()

                    islem_yapan_kisi = st.session_state.aktif_kullanici
                    fatura_no_degeri = fatura_no_input if fatura_no_input else "BELİRTİLMEMİŞ"
                    yeni_kayit_id = yeni_id_uret("FAT-", st.session_state.girisler)

                    yeni_kayit_obj = {
                        "id": yeni_kayit_id,
                        "tarih": tarih_giris,
                        "fatura_no": fatura_no_degeri,
                        "tedarikci": tedarikci_adi_kayit,
                        "tedarikci_id": tedarikci_id_kayit,
                        "urun": urun_temiz,
                        "kategori": kategori,
                        "birim": birim,
                        "miktar": miktar,
                        "kalan": miktar,
                        "birim_fiyat": fiyat,
                        "fiyat": fiyat * miktar,
                        "paket_miktari": paket_miktari_input,
                        "depo": depo,
                        "skt": str(skt_tarihi),
                        "islem_yapan": islem_yapan_kisi,
                    }

                    # --- BİRİM FİYAT ARTIŞ ALARMI (%15 VE ÜZERİ) ---
                    onceki_alimlar = [
                        g for g in st.session_state.girisler
                        if isinstance(g, dict) and str(g.get("urun", "")).strip().upper() == urun_temiz
                    ]
                    fiyat_alarm_mesaji = ""
                    if onceki_alimlar:
                        son_alim = onceki_alimlar[-1]
                        try:
                            if son_alim.get("birim_fiyat") is not None:
                                eski_birim_fiyat = float(son_alim.get("birim_fiyat") or 0)
                            else:
                                eski_mik = float(son_alim.get("miktar") or 0)
                                eski_birim_fiyat = (float(son_alim.get("fiyat") or 0) / eski_mik) if eski_mik > 0 else 0.0
                        except (TypeError, ValueError):
                            eski_birim_fiyat = 0.0

                        if eski_birim_fiyat > 0:
                            artis_yuzde = ((float(fiyat) - eski_birim_fiyat) / eski_birim_fiyat) * 100.0
                            if artis_yuzde >= 15.0:
                                fiyat_alarm_mesaji = (
                                    f"🚨 **Birim Fiyat Artış Alarmı!** **{urun_temiz}** ürününün birim fiyatı "
                                    f"bir önceki alıma göre (**{eski_birim_fiyat:,.2f} ₺** → **{float(fiyat):,.2f} ₺**) "
                                    f"**%{artis_yuzde:.1f}** arttı."
                                )

                    st.session_state.girisler.append(yeni_kayit_obj)
                    st.session_state["son_eklenen_fatura_id"] = yeni_kayit_id
                    verileri_kaydet(st.session_state.girisler)

                    ek_bilgi = (
                        f" Ayrıca <b>{tedarikci_adi_kayit}</b> ({tedarikci_id_kayit}) Tedarikçi Rehberi'ne kaydedildi."
                        if yeni_firma_eklendi_mi
                        else ""
                    )
                    if fiyat_alarm_mesaji:
                        st.warning(fiyat_alarm_mesaji)
                    st.markdown(
                        f"""
                        <div style="background-color: rgba(16, 185, 129, 0.15); border: 1px solid #10b981; color: #10b981; padding: 14px 18px; border-radius: 14px; margin: 16px 0; font-weight: 600; font-size: 15px;">
                        🎉 Başarılı! Yeni mal alımı faturası ve ürün SKT/STT tarihi ile birlikte depoya eklendi.{ek_bilgi}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.balloons()
                    time.sleep(2.5 if fiyat_alarm_mesaji else 1)
                    st.rerun()                    

        # --- KAYIT GÜNCELLEME (DÜZENLEME - TEKİL & TOPLU) BÖLÜMÜ ---
        st.markdown("---")
        with st.expander("✏️ Hatalı / Eksik Kaydı Güncelle (Silmeden Düzelt)"):
            if not st.session_state.girisler:
                st.info("Sistemde güncellenecek kayıt bulunmuyor.")
            else:
                guncelleme_modu = st.radio(
                    "Güncelleme Modu",
                    ["Tekil Kayıt Güncelle", "Toplu Güncelleme (Çoklu Seçim)"],
                    horizontal=True,
                    key="gncl_mod_radio",
                )

                mevcut_kategoriler_ortak = [
                    "SEBZE",
                    "MEYVE",
                    "KURU GIDA",
                    "BAHARAT",
                    "SÜT/SÜT ÜRÜNLERİ",
                    "KASAP / ŞARKÜTERİ",
                    "YAĞ",
                ]
                for _gk in st.session_state.girisler:
                    _kat_val = _gk.get("kategori")
                    if _kat_val and _kat_val not in mevcut_kategoriler_ortak:
                        mevcut_kategoriler_ortak.append(_kat_val)

                depolar_list_ortak = st.session_state.depolar if st.session_state.depolar else ["Merkez Depo"]
                rehber_firma_adlari_ortak = [
                    t.get("firma_adi", "").strip()
                    for t in st.session_state.tedarikciler
                    if isinstance(t, dict) and t.get("firma_adi")
                ]

                if guncelleme_modu == "Tekil Kayıt Güncelle":
                    secenek_id_haritasi = {}
                    secenekler_guncelle = []
                    for g in st.session_state.girisler:
                        g_id = str(g.get("id", "")).strip()
                        etiket = (
                            f"{g_id} - {g.get('urun', '-')} "
                            f"(Fatura: {g.get('fatura_no', '-')}, "
                            f"Giriş: {g.get('miktar', 0)} {g.get('birim', '')}, "
                            f"Kalan: {g.get('kalan', 0)} {g.get('birim', '')})"
                        )
                        secenekler_guncelle.append(etiket)
                        secenek_id_haritasi[etiket] = g_id

                    secilen_kayit_guncelle = st.selectbox(
                        "Güncellenecek Kaydı Seçin",
                        secenekler_guncelle,
                        index=None,
                        placeholder="Düzeltilecek fatura/ürünü seçin...",
                        key="gncl_secim_box",
                    )

                    if secilen_kayit_guncelle:
                        secilen_id_g = secenek_id_haritasi.get(
                            secilen_kayit_guncelle,
                            secilen_kayit_guncelle.split(" - ")[0].strip(),
                        )
                        ilgili_g = next(
                            (g for g in st.session_state.girisler if str(g.get("id", "")).strip() == secilen_id_g),
                            None,
                        )

                        if ilgili_g:
                            eski_miktar_val = float(ilgili_g.get("miktar") or 0.0)
                            eski_kalan_val = float(ilgili_g.get("kalan") or 0.0)
                            st.markdown(
                                f"**Kayıt ID:** `{ilgili_g['id']}` | "
                                f"**İlk Giriş Tarihi:** `{ilgili_g.get('tarih', '-')}` | "
                                f"**Depoya Giren:** `{eski_miktar_val} {ilgili_g.get('birim', '')}` | "
                                f"**Stokta Kalan:** `{eski_kalan_val} {ilgili_g.get('birim', '')}`"
                            )

                            # Her kayıt ID'sine özel key kullanarak ürün değiştiğinde bilgilerin anında gelmesini sağlıyoruz
                            key_ek = str(ilgili_g["id"])

                            c_g1, c_g2, c_g3 = st.columns(3)
                            with c_g1:
                                mevcut_fat_no = str(ilgili_g.get("fatura_no") or "")
                                g_fatura_no = st.text_input(
                                    "Fatura No",
                                    value=mevcut_fat_no,
                                    key=f"g_fat_no_{key_ek}",
                                )
                                g_miktar = st.number_input(
                                    "Toplam Miktar (Fatura Giriş Miktarı)",
                                    min_value=0.1,
                                    value=max(eski_miktar_val, 0.1),
                                    step=1.0,
                                    key=f"g_miktar_{key_ek}",
                                )
                                mevcut_paket_val = float(ilgili_g.get("paket_miktari") or 0.0)
                                g_paket_miktari = st.number_input(
                                    "Paket Başına Miktar (Kg/Lt - Dökme ise 0)",
                                    min_value=0.0,
                                    value=max(mevcut_paket_val, 0.0),
                                    step=1.0,
                                    key=f"g_paket_{key_ek}",
                                )
                            with c_g2:
                                mevcut_kat = ilgili_g.get("kategori")
                                kat_idx = (
                                    mevcut_kategoriler_ortak.index(mevcut_kat)
                                    if mevcut_kat in mevcut_kategoriler_ortak
                                    else 0
                                )
                                g_kategori = st.selectbox(
                                    "Kategori",
                                    mevcut_kategoriler_ortak,
                                    index=kat_idx,
                                    key=f"g_kategori_{key_ek}",
                                )

                                birimler = ["Kg", "Adet", "Lt"]
                                mevcut_brm = ilgili_g.get("birim")
                                brm_idx = birimler.index(mevcut_brm) if mevcut_brm in birimler else 0
                                g_birim = st.selectbox(
                                    "Birim",
                                    birimler,
                                    index=brm_idx,
                                    key=f"g_birim_{key_ek}",
                                )
                            with c_g3:
                                mevcut_birim_fiyat = ilgili_g.get("birim_fiyat")
                                if mevcut_birim_fiyat in (None, ""):
                                    if eski_miktar_val > 0 and ilgili_g.get("fiyat") not in (None, ""):
                                        mevcut_birim_fiyat = float(ilgili_g.get("fiyat") or 0.01) / eski_miktar_val
                                    else:
                                        mevcut_birim_fiyat = float(ilgili_g.get("fiyat") or 0.01)
                                mevcut_birim_fiyat_val = max(float(mevcut_birim_fiyat or 0.01), 0.01)
                                g_fiyat = st.number_input(
                                    "Birim Fiyat (TL)",
                                    min_value=0.01,
                                    value=mevcut_birim_fiyat_val,
                                    step=0.1,
                                    key=f"g_fiyat_{key_ek}",
                                )

                                mevcut_depo = ilgili_g.get("depo")
                                depo_idx = (
                                    depolar_list_ortak.index(mevcut_depo)
                                    if mevcut_depo in depolar_list_ortak
                                    else 0
                                )
                                g_depo = st.selectbox(
                                    "Depo Yeri",
                                    depolar_list_ortak,
                                    index=depo_idx,
                                    key=f"g_depo_{key_ek}",
                                )

                            c_g4, c_g5 = st.columns(2)
                            with c_g4:
                                skt_mevcut = str(ilgili_g.get("skt") or "").strip()
                                try:
                                    skt_dt_obj = (
                                        datetime.datetime.strptime(skt_mevcut[:10], "%Y-%m-%d").date()
                                        if skt_mevcut and skt_mevcut not in ("-", "None")
                                        else None
                                    )
                                except Exception:
                                    skt_dt_obj = None
                                g_skt = st.date_input(
                                    "📅 Son Tüketim Tarihi (SKT / STT)",
                                    value=skt_dt_obj,
                                    key=f"g_skt_{key_ek}",
                                )
                            with c_g5:
                                mevcut_ted_adi = str(ilgili_g.get("tedarikci") or "").strip()
                                ted_secenekleri = ["Belirtilmedi"] + rehber_firma_adlari_ortak
                                if mevcut_ted_adi and mevcut_ted_adi not in ted_secenekleri:
                                    ted_secenekleri.append(mevcut_ted_adi)
                                ted_idx = (
                                    ted_secenekleri.index(mevcut_ted_adi)
                                    if mevcut_ted_adi in ted_secenekleri
                                    else 0
                                )
                                g_tedarikci_sec = st.selectbox(
                                    "🏢 Tedarikçi / Satıcı Firma",
                                    ted_secenekleri,
                                    index=ted_idx,
                                    key=f"g_tedarikci_{key_ek}",
                                )

                            if st.button("Değişiklikleri Kaydet", type="primary", key=f"g_kaydet_btn_{key_ek}"):
                                miktar_degisti = abs(float(g_miktar) - eski_miktar_val) > 1e-6
                                fark = float(g_miktar) - eski_miktar_val
                                yeni_kalan = (eski_kalan_val + fark) if miktar_degisti else eski_kalan_val

                                if yeni_kalan < -1e-6:
                                    st.error(
                                        f"⚠️ Hata: Yeni toplam miktar ({g_miktar}), "
                                        f"şimdiye kadar harcanan miktardan ({eski_miktar_val - eski_kalan_val}) az olamaz!"
                                    )
                                else:
                                    yeni_fat_temiz = g_fatura_no.strip().upper() if g_fatura_no.strip() else "BELİRTİLMEMİŞ"
                                    if yeni_fat_temiz != mevcut_fat_no:
                                        ilgili_g["fatura_no"] = yeni_fat_temiz

                                    if miktar_degisti:
                                        ilgili_g["miktar"] = float(g_miktar)
                                        ilgili_g["kalan"] = round(max(yeni_kalan, 0.0), 4)

                                    fiyat_degisti = abs(float(g_fiyat) - mevcut_birim_fiyat_val) > 1e-6
                                    if fiyat_degisti or miktar_degisti:
                                        ilgili_g["birim_fiyat"] = float(g_fiyat)
                                        ilgili_g["fiyat"] = float(ilgili_g.get("miktar", g_miktar)) * float(g_fiyat)

                                    if g_kategori != mevcut_kat:
                                        ilgili_g["kategori"] = g_kategori

                                    if g_birim != mevcut_brm:
                                        ilgili_g["birim"] = g_birim

                                    if g_depo != mevcut_depo:
                                        ilgili_g["depo"] = g_depo

                                    yeni_skt_str = str(g_skt) if g_skt else ""
                                    eski_skt_norm = str(skt_dt_obj) if skt_dt_obj else ""
                                    if yeni_skt_str != eski_skt_norm:
                                        ilgili_g["skt"] = yeni_skt_str

                                    yeni_ted_norm = "" if g_tedarikci_sec == "Belirtilmedi" else g_tedarikci_sec
                                    if yeni_ted_norm != mevcut_ted_adi:
                                        if g_tedarikci_sec == "Belirtilmedi":
                                            ilgili_g["tedarikci"] = ""
                                            ilgili_g["tedarikci_id"] = ""
                                        else:
                                            ilgili_g["tedarikci"] = g_tedarikci_sec
                                            eslesen_ted = next(
                                                (
                                                    t for t in st.session_state.tedarikciler
                                                    if isinstance(t, dict)
                                                    and str(t.get("firma_adi", "")).strip() == g_tedarikci_sec
                                                ),
                                                None,
                                            )
                                            ilgili_g["tedarikci_id"] = eslesen_ted.get("id", "") if eslesen_ted else ""

                                    if abs(float(g_paket_miktari) - mevcut_paket_val) > 1e-6:
                                        ilgili_g["paket_miktari"] = float(g_paket_miktari)
                                        ilgili_g.pop("paket_durumlari", None)

                                    verileri_kaydet(st.session_state.girisler)
                                    st.success("🎉 Başarılı! Yalnızca değiştirdiğiniz alanlar güncellendi, diğer bilgiler korundu.")
                                    time.sleep(1)
                                    st.rerun()

                else:
                    # --- TOPLU GÜNCELLEME (ÇOKLU SEÇİM) ---
                    st.caption(
                        "Geçmişte tedarikçisi, fatura numarası, kategorisi, deposu veya SKT bilgisi eksik/hatalı girilmiş "
                        "birden fazla kaydı seçip tek seferde güncelleyebilirsiniz. Yalnızca işaretlediğiniz alanlar değiştirilir; "
                        "diğer tüm bilgiler olduğu gibi korunur."
                    )

                    cf1, cf2 = st.columns([2, 1])
                    with cf1:
                        toplu_filtre = st.selectbox(
                            "🔍 Hızlı Kayıt Filtresi",
                            [
                                "Tüm Kayıtlar",
                                "Tedarikçisi Eksik Olanlar",
                                "Fatura No Eksik / Belirtilmemiş Olanlar",
                                "SKT Bilgisi Eksik Olanlar",
                            ],
                            key="toplu_gncl_filtre",
                        )
                    with cf2:
                        st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                        tumunu_sec_chk = st.checkbox(
                            "Filtrelenen tüm kayıtları otomatik seç",
                            value=False,
                            key=f"toplu_gncl_tumunu_sec_{toplu_filtre}",
                        )

                    filtrelenmis_girisler = []
                    for g in st.session_state.girisler:
                        ted_val = str(g.get("tedarikci") or "").strip()
                        fat_val = str(g.get("fatura_no") or "").strip().upper()
                        skt_val = str(g.get("skt") or "").strip()

                        if toplu_filtre == "Tedarikçisi Eksik Olanlar" and ted_val not in ("", "-", "Belirtilmedi"):
                            continue
                        if toplu_filtre == "Fatura No Eksik / Belirtilmemiş Olanlar" and fat_val not in ("", "-", "BELİRTİLMEMİŞ"):
                            continue
                        if toplu_filtre == "SKT Bilgisi Eksik Olanlar" and skt_val not in ("", "-", "None"):
                            continue
                        filtrelenmis_girisler.append(g)

                    if not filtrelenmis_girisler:
                        st.info("Seçilen filtreye uygun kayıt bulunamadı.")
                    else:
                        toplu_secenek_map = {}
                        for g in filtrelenmis_girisler:
                            ted_goster = str(g.get("tedarikci") or "").strip() or "Tedarikçi Yok"
                            fat_goster = str(g.get("fatura_no") or "").strip() or "Fatura Yok"
                            tarih_kisa = str(g.get("tarih") or "-")[:10]
                            etiket = (
                                f"{g['id']} | {tarih_kisa} | {g.get('urun', '-')} "
                                f"(Giriş: {g.get('miktar', 0)} {g.get('birim', '')}, Kalan: {g.get('kalan', 0)} {g.get('birim', '')}) | "
                                f"Fatura: {fat_goster} | Tedarikçi: {ted_goster}"
                            )
                            toplu_secenek_map[etiket] = g["id"]

                        tum_etiketler = list(toplu_secenek_map.keys())
                        secilen_toplu_etiketler = st.multiselect(
                            f"Güncellenecek Kayıtları Seçin ({len(tum_etiketler)} kayıt listelendi)",
                            options=tum_etiketler,
                            default=tum_etiketler if tumunu_sec_chk else [],
                            placeholder="Birden fazla fatura/ürün kaydı seçebilirsiniz...",
                            key=f"toplu_gncl_multiselect_{toplu_filtre}_{tumunu_sec_chk}",
                        )

                        if secilen_toplu_etiketler:
                            secili_imza = "_".join(sorted(toplu_secenek_map[et] for et in secilen_toplu_etiketler))
                            st.info(f"📌 **{len(secilen_toplu_etiketler)} adet** kayıt toplu güncelleme için seçildi.")

                            st.markdown("##### Güncellenecek Alanları İşaretleyin (İşaretlenmeyen Alanlara Dokunulmaz)")
                            t_col1, t_col2 = st.columns(2)

                            with t_col1:
                                upd_tedarikci_aktif = st.checkbox(
                                    "🏢 Tedarikçi / Satıcı Firma Güncelle",
                                    key=f"t_chk_ted_{secili_imza}",
                                )
                                ted_secenekleri_toplu = ["Belirtilmedi"] + rehber_firma_adlari_ortak
                                t_tedarikci_sec = st.selectbox(
                                    "Yeni Tedarikçi / Satıcı Firma",
                                    ted_secenekleri_toplu,
                                    disabled=not upd_tedarikci_aktif,
                                    key=f"t_val_ted_{secili_imza}",
                                )

                                upd_fatura_aktif = st.checkbox(
                                    "🧾 Fatura No / Belge No Güncelle",
                                    key=f"t_chk_fat_{secili_imza}",
                                )
                                t_fatura_no = st.text_input(
                                    "Yeni Fatura No (Örn: FAT-2026-120)",
                                    disabled=not upd_fatura_aktif,
                                    key=f"t_val_fat_{secili_imza}",
                                ).strip().upper()

                                upd_skt_aktif = st.checkbox(
                                    "📅 Son Tüketim Tarihi (SKT) Güncelle",
                                    key=f"t_chk_skt_{secili_imza}",
                                )
                                t_skt = st.date_input(
                                    "Yeni Son Tüketim Tarihi",
                                    value=None,
                                    disabled=not upd_skt_aktif,
                                    key=f"t_val_skt_{secili_imza}",
                                )

                            with t_col2:
                                upd_kategori_aktif = st.checkbox(
                                    "🗂️ Kategori Güncelle",
                                    key=f"t_chk_kat_{secili_imza}",
                                )
                                t_kategori = st.selectbox(
                                    "Yeni Kategori",
                                    mevcut_kategoriler_ortak,
                                    disabled=not upd_kategori_aktif,
                                    key=f"t_val_kat_{secili_imza}",
                                )

                                upd_depo_aktif = st.checkbox(
                                    "🏢 Depo Yeri Güncelle",
                                    key=f"t_chk_depo_{secili_imza}",
                                )
                                t_depo = st.selectbox(
                                    "Yeni Depo Yeri",
                                    depolar_list_ortak,
                                    disabled=not upd_depo_aktif,
                                    key=f"t_val_depo_{secili_imza}",
                                )

                            if st.button(
                                f"✅ Seçili {len(secilen_toplu_etiketler)} Kaydı Toplu Güncelle",
                                type="primary",
                                use_container_width=True,
                                key=f"t_kaydet_btn_{secili_imza}",
                            ):
                                secili_alan_var_mi = any([
                                    upd_tedarikci_aktif,
                                    upd_fatura_aktif,
                                    upd_skt_aktif,
                                    upd_kategori_aktif,
                                    upd_depo_aktif,
                                ])
                                if not secili_alan_var_mi:
                                    st.warning("⚠️ Lütfen güncellenecek en az bir alanı onay kutusundan işaretleyin.")
                                elif upd_skt_aktif and t_skt is None:
                                    st.error("⚠️ SKT güncelleme kutusunu işaretlediniz; lütfen geçerli bir tarih seçin.")
                                else:
                                    secilen_idler_set = {toplu_secenek_map[et] for et in secilen_toplu_etiketler}
                                    otomatik_yedek_al(f"Toplu mal alımı kaydı güncelleme ({len(secilen_idler_set)} kayıt)")

                                    eslesen_ted_id = ""
                                    if upd_tedarikci_aktif and t_tedarikci_sec != "Belirtilmedi":
                                        eslesen_ted_obj = next(
                                            (
                                                t for t in st.session_state.tedarikciler
                                                if isinstance(t, dict) and str(t.get("firma_adi", "")).strip() == t_tedarikci_sec
                                            ),
                                            None,
                                        )
                                        eslesen_ted_id = eslesen_ted_obj.get("id", "") if eslesen_ted_obj else ""

                                    guncellenen_adet = 0
                                    for kayit in st.session_state.girisler:
                                        if kayit.get("id") not in secilen_idler_set:
                                            continue
                                        if upd_tedarikci_aktif:
                                            if t_tedarikci_sec == "Belirtilmedi":
                                                kayit["tedarikci"] = ""
                                                kayit["tedarikci_id"] = ""
                                            else:
                                                kayit["tedarikci"] = t_tedarikci_sec
                                                kayit["tedarikci_id"] = eslesen_ted_id
                                        if upd_fatura_aktif:
                                            kayit["fatura_no"] = t_fatura_no if t_fatura_no else "BELİRTİLMEMİŞ"
                                        if upd_skt_aktif and t_skt is not None:
                                            kayit["skt"] = str(t_skt)
                                        if upd_kategori_aktif:
                                            kayit["kategori"] = t_kategori
                                        if upd_depo_aktif:
                                            kayit["depo"] = t_depo
                                        guncellenen_adet += 1

                                    verileri_kaydet(st.session_state.girisler)
                                    st.success(f"🎉 Başarılı! {guncellenen_adet} adet mal alım kaydında yalnızca seçilen alanlar güncellendi.")
                                    time.sleep(1)
                                    st.rerun()

        # --- FATURA ARŞİVİ TABLOSU ---
        st.markdown("---")
        bolum_basligi_goster(
            st,
            "📋",
            "Kayıtlı Fatura ve Mal Alım Arşivi",
            "Geçmiş alım faturaları, tedarikçi detayları ve paket bazlı stok girişleri",
            vurgu_renk="#38bdf8",
        )

    fatura_tablo_verisi = []
    if st.session_state.girisler:
        for g in reversed(st.session_state.girisler):
            try:
                paket_bilgi = "Dökme (Paketsiz)"
                try:
                    paket_miktari = float(g.get("paket_miktari") or 0)
                    if paket_miktari > 0:
                        durumlar = g.get("paket_durumlari", {})
                        paket_sayisi = int(float(g.get("miktar") or 0) // paket_miktari)
                        ozet_liste = []
                        for i in range(1, paket_sayisi + 1):
                            p_id = f"{g.get('id')}-P{i}"
                            if p_id in durumlar:
                                kalan = durumlar[p_id]
                                if kalan == paket_miktari:
                                    ozet_liste.append(f"P{i}: Tam")
                                elif kalan == 0:
                                    ozet_liste.append(f"P{i}: Bitti")
                                else:
                                    ozet_liste.append(f"P{i}: {kalan} {g.get('birim', '')} kaldı")
                            else:
                                ozet_liste.append(f"P{i}: Tam")
                        paket_bilgi = f"{paket_miktari} {g.get('birim', 'Kg')} | (" + ", ".join(ozet_liste) + ")"
                except Exception:
                    pass

                try:
                    if g.get("birim_fiyat") is not None:
                        birim_fiyat = float(g.get("birim_fiyat") or 0)
                        toplam_tutar = float(g.get("fiyat") or 0)
                    else:
                        birim_fiyat = float(g.get("fiyat") or 0)
                        miktar_degeri = float(g.get("miktar") or 0)
                        toplam_tutar = birim_fiyat * miktar_degeri
                except (ValueError, TypeError):
                    birim_fiyat = 0.0
                    toplam_tutar = 0.0

                fatura_tablo_verisi.append({
                    "Kayıt ID": g.get("id", "-"),
                    "Tarih / Saat": g.get("tarih", "-"),
                    "Fatura No": g.get("fatura_no", "-"),
                    "Tedarikçi / Firma": g.get("tedarikci") or "-",
                    "Ürün Adı": g.get("urun", "-"),
                    "Miktar": f"{g.get('miktar', 0)} {g.get('birim', 'Kg')}",
                    "Paket Yapısı": paket_bilgi,
                    "SKT / STT": g.get("skt", "-"),
                    "Depo": g.get("depo", "-"),
                    "Birim Fiyat": f"{birim_fiyat:,.2f} ₺",
                    "Toplam Tutar": f"{toplam_tutar:,.2f} ₺",
                    "İşlemi Yapan": g.get("islem_yapan", "admin"),
                })
            except Exception:
                pass

    if fatura_tablo_verisi:
        excel_fatura_data = tablo_to_excel_bytes(fatura_tablo_verisi, "Aziziye Aşevi - Fatura Arşivi")
        pdf_fatura_data = tablo_to_html_pdf_bytes("Aziziye Aşevi - Fatura Arşivi", fatura_tablo_verisi)

        col_b_fat, col_indir_fat = st.columns([2, 2])
        with col_indir_fat:
            ortak_indirme_alani(excel_fatura_data, pdf_fatura_data, "fatura_mal_alim_arsivi", "fatura_arsiv_sayfasi")

        ozel_html_tablo_goster(fatura_tablo_verisi)
    else:
        st.info("Sistemde kayıtlı fatura veya mal alımı bulunmuyor.")
