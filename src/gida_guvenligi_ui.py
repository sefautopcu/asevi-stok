import datetime
import zoneinfo
from src.ui_kartlar import (
    bolum_basligi_goster,
    kpi_satiri_goster,
    sayfa_ust_banner_goster,
)

GIDA_GUVENLIGI_KAYIT_ID = "gida_guvenligi_kayitlari"

DOLAP_ESIKLERI = {
    "Soğuk Hava Deposu (+0°C / +4°C)": (0.0, 4.0),
    "Derin Dondurucu (-18°C ve altı)": (-35.0, -18.0),
    "Şahit Numune Dolabı (+0°C / +4°C)": (0.0, 4.0),
    "Sıcak Tutma / Benmari (+65°C ve üzeri)": (65.0, 100.0),
    "Kuru Erzak Deposu (+10°C / +22°C)": (10.0, 22.0),
}


def _simdi_tr() -> datetime.datetime:
    try:
        return datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Istanbul"))
    except Exception:
        return datetime.datetime.now()


def gida_guvenligi_verilerini_yukle(supabase_veri_oku_fn) -> dict:
    veri = supabase_veri_oku_fn(
        GIDA_GUVENLIGI_KAYIT_ID,
        {"sicaklik_loglari": [], "sahit_numuneler": []},
        kritik=False,
    )
    if not isinstance(veri, dict):
        return {"sicaklik_loglari": [], "sahit_numuneler": []}
    veri.setdefault("sicaklik_loglari", [])
    veri.setdefault("sahit_numuneler", [])
    return veri


def gida_guvenligi_verilerini_kaydet(supabase_veri_kaydet_fn, veri: dict) -> None:
    if not isinstance(veri, dict):
        veri = {"sicaklik_loglari": [], "sahit_numuneler": []}
    supabase_veri_kaydet_fn(GIDA_GUVENLIGI_KAYIT_ID, veri)


def _sicaklik_durum_hesapla(dolap_turu: str, derece: float) -> tuple[str, bool]:
    alt, ust = DOLAP_ESIKLERI.get(dolap_turu, (0.0, 4.0))
    if alt <= derece <= ust:
        return "🟢 Normal", False
    return f"🔴 Limit Dışı ({alt:g}°C .. {ust:g}°C)", True


def _sahit_numune_durum_hesapla(numune: dict, simdi: datetime.datetime) -> tuple[str, float]:
    if numune.get("imha_edildi"):
        return "⚪ Süresi Doldu / İmha Edildi", 0.0
    bitis_str = str(numune.get("saklama_bitis") or "")
    try:
        bitis_dt = datetime.datetime.strptime(bitis_str[:16], "%Y-%m-%d %H:%M")
        if simdi.tzinfo is not None:
            bitis_dt = bitis_dt.replace(tzinfo=simdi.tzinfo)
        kalan_saat = (bitis_dt - simdi).total_seconds() / 3600.0
        if kalan_saat <= 0:
            return "🟠 72 Saat Doldu (İmha Bekliyor)", 0.0
        return f"🟢 Saklamada ({kalan_saat:.1f} saat kaldı)", kalan_saat
    except Exception:
        return "🟢 Saklamada", 72.0


def gida_guvenligi_sayfasi(
    st,
    misafir_modu,
    salt_okunur_modu,
    kurum_admin_modu,
    supabase_veri_oku,
    supabase_veri_kaydet,
    otomatik_yedek_al,
    yeni_id_uret,
    simdi_tr_str,
    silme_onay_kutusu,
    tablo_to_excel_bytes,
    tablo_to_html_pdf_bytes,
    ortak_indirme_alani,
    ozel_html_tablo_goster,
    denetim_kaydi_ekle_fn=None,
    denetim_izi_kaydet_fn=None,
):
    if "gida_guvenligi_veri" not in st.session_state:
        st.session_state.gida_guvenligi_veri = gida_guvenligi_verilerini_yukle(
            supabase_veri_oku
        )

    veri = st.session_state.gida_guvenligi_veri
    sicaklik_loglari = veri.setdefault("sicaklik_loglari", [])
    sahit_numuneler = veri.setdefault("sahit_numuneler", [])

    simdi = _simdi_tr()
    bugun_str = simdi.strftime("%Y-%m-%d")

    bugun_olcum_sayisi = sum(
        1 for s in sicaklik_loglari if str(s.get("tarih_saat", "")).startswith(bugun_str)
    )
    limit_disi_sayisi = sum(
        1
        for s in sicaklik_loglari
        if str(s.get("tarih_saat", "")).startswith(bugun_str) and s.get("limit_disi")
    )
    aktif_numune_sayisi = 0
    imha_bekleyen_sayisi = 0
    for n in sahit_numuneler:
        durum_str, kalan_saat = _sahit_numune_durum_hesapla(n, simdi)
        if not n.get("imha_edildi"):
            if kalan_saat > 0:
                aktif_numune_sayisi += 1
            else:
                imha_bekleyen_sayisi += 1

    sayfa_ust_banner_goster(
        st,
        "mutfak",
        "Gıda Güvenliği, Soğuk Zincir & 72 Saat Şahit Numune Defteri",
        "Tarım ve Orman Bakanlığı Gıda Hijyeni Yönetmeliği uyumlu günlük sıcaklık ve şahit numune kayıtları",
        tema="yesil",
    )

    kpi_satiri_goster(
        st,
        [
            (
                "liste",
                "Bugünkü Sıcaklık Ölçümü",
                bugun_olcum_sayisi,
                "Bugün kaydedilen dolap/benmari ölçümü",
                "#38bdf8",
            ),
            (
                "uyari",
                "Bugün Limit Dışı Uyarı",
                limit_disi_sayisi,
                "Eşik değer dışına çıkan kritik ölçümler",
                "#ef4444" if limit_disi_sayisi > 0 else "#10b981",
            ),
            (
                "mutfak",
                "Aktif Şahit Numune",
                aktif_numune_sayisi,
                "72 saatlik yasal saklama süresi devam eden",
                "#10b981",
            ),
            (
                "uyari",
                "72 Saati Dolan Numune",
                imha_bekleyen_sayisi,
                "Süresi dolan ve imha onayı bekleyen numune",
                "#f59e0b" if imha_bekleyen_sayisi > 0 else "#94a3b8",
            ),
        ],
    )

    if limit_disi_sayisi > 0:
        st.error(
            f"🚨 **SOĞUK ZİNCİR / SICAKLIK UYARISI:** Bugün **{limit_disi_sayisi}** adet limit dışı "
            "sıcaklık ölçümü kaydedildi! Lütfen dolap termostatlarını ve ürünleri kontrol edin."
        )
    if imha_bekleyen_sayisi > 0:
        st.warning(
            f"⏳ **72 SAAT SÜRESİ DOLAN NUMUNE:** Saklama süresi tamamlanan **{imha_bekleyen_sayisi}** adet "
            "şahit numune imha onayı bekliyor."
        )

    tab_numune, tab_sicaklik, tab_denetim = st.tabs(
        [
            "🧪 72 Saat Şahit Numune Defteri",
            "🌡️ Soğuk Hava & Sıcaklık Takibi",
            "📋 Resmi Denetim Raporu & Dışa Aktarım",
        ]
    )

    # =====================================================================
    # SEKME 1: 72 SAAT ŞAHİT NUMUNE DEFTERİ
    # =====================================================================
    with tab_numune:
        bolum_basligi_goster(
            st,
            "mutfak",
            "72 Saatlik Şahit Numune Kayıtları (+0°C / +4°C)",
            "Her öğünde üretilen yemeklerden en az 250 g numune alınarak 72 saat saklanmalıdır",
            vurgu_renk="#10b981",
        )

        if not salt_okunur_modu:
            bugun_yemekler = [
                u.get("yemek_adi", "")
                for u in st.session_state.get("yemek_uretim_arsivi", [])
                if isinstance(u, dict)
                and str(u.get("tarih", "")).startswith(bugun_str)
                and u.get("yemek_adi")
            ]
            with st.form("sahit_numune_ekle_formu", clear_on_submit=True):
                st.markdown("**➕ Yeni Şahit Numune Kaydı Oluştur**")
                c1, c2, c3 = st.columns([2, 1, 1])
                with c1:
                    secenek_yemek = st.selectbox(
                        "Bugün Üretilen Yemeklerden Seç (veya aşağıya elle yazın)",
                        ["-- Elle Giriş --"] + list(dict.fromkeys(bugun_yemekler)),
                        key="sn_yemek_sec",
                    )
                    yemek_adi_manuel = st.text_input(
                        "Yemek / Menü Adı *",
                        placeholder="Örn: Kuru Fasulye + Pirinç Pilavı + Ayran",
                    ).strip()
                with c2:
                    gramaj = st.number_input(
                        "Numune Miktarı (g) *", min_value=100, max_value=2000, value=250, step=50
                    )
                    dolap_no = st.text_input(
                        "Saklama Dolabı / Raf *", value="Şahit Numune Dolabı - Raf 1"
                    ).strip()
                with c3:
                    numune_sicaklik = st.number_input(
                        "Dolap Sıcaklığı (°C)", min_value=-10.0, max_value=15.0, value=2.5, step=0.5
                    )
                    sorumlu_kisi = st.text_input(
                        "Numuneyi Alan Sorumlu *",
                        value=str(st.session_state.get("aktif_kullanici", "")).upper(),
                    ).strip()

                aciklama_sn = st.text_input(
                    "Parti / Kavanoz Etiket Notu (Opsiyonel)",
                    placeholder="Örn: Öğle servisi 1. kazan numunesi, mühürlü kap",
                ).strip()

                if st.form_submit_button("🧪 Şahit Numuneyi Kaydet (72 Saat Başlat)", type="primary"):
                    hedef_yemek = (
                        yemek_adi_manuel
                        if yemek_adi_manuel
                        else ("" if secenek_yemek == "-- Elle Giriş --" else secenek_yemek)
                    )
                    if not hedef_yemek:
                        st.error("⚠️ Lütfen numune alınan yemek/menü adını belirtin.")
                    else:
                        simdi_kayit = _simdi_tr()
                        bitis_kayit = simdi_kayit + datetime.timedelta(hours=72)
                        yeni_kayit = {
                            "id": yeni_id_uret("NUM-", sahit_numuneler),
                            "yemek_adi": hedef_yemek,
                            "gramaj": int(gramaj),
                            "dolap_no": dolap_no or "Şahit Numune Dolabı",
                            "dolap_sicaklik": float(numune_sicaklik),
                            "alim_zamani": simdi_kayit.strftime("%Y-%m-%d %H:%M"),
                            "saklama_bitis": bitis_kayit.strftime("%Y-%m-%d %H:%M"),
                            "sorumlu": sorumlu_kisi or st.session_state.get("aktif_kullanici", "admin"),
                            "not": aciklama_sn,
                            "imha_edildi": False,
                            "imha_zamani": "",
                            "imha_eden": "",
                        }
                        sahit_numuneler.insert(0, yeni_kayit)
                        gida_guvenligi_verilerini_kaydet(supabase_veri_kaydet, veri)
                        if callable(denetim_kaydi_ekle_fn) and callable(denetim_izi_kaydet_fn):
                            denetim_kaydi_ekle_fn(
                                st.session_state.setdefault("denetim_izi", []),
                                kullanici=st.session_state.get("aktif_kullanici", "sistem"),
                                islem="Şahit Numune Kaydı",
                                modul="Gıda Güvenliği",
                                detay=f"{yeni_kayit['id']} - {hedef_yemek} ({gramaj}g)",
                            )
                            denetim_izi_kaydet_fn(st.session_state["denetim_izi"])
                        st.success(
                            f"✅ **{hedef_yemek}** için şahit numune kaydedildi. "
                            f"Yasal saklama bitişi: **{yeni_kayit['saklama_bitis']}**"
                        )
                        st.rerun()

            # Süresi dolan veya aktif numune imha onayı
            imha_adaylari = [
                n for n in sahit_numuneler if not n.get("imha_edildi")
            ]
            if imha_adaylari:
                with st.expander("🗑️ Şahit Numune İmha / Kapatma İşlemi"):
                    secenekler_imha = [
                        f"{n['id']} | {n['yemek_adi']} | Alım: {n['alim_zamani']} → Bitiş: {n['saklama_bitis']}"
                        for n in imha_adaylari
                    ]
                    secilen_imha = st.selectbox(
                        "İmha Edilecek Numuneyi Seçin",
                        secenekler_imha,
                        key="sn_imha_sec",
                    )
                    if st.button("✅ Süresi Dolan Numuneyi İmha Edildi Olarak İşaretle", key="sn_imha_btn"):
                        hedef_id = secilen_imha.split(" | ")[0]
                        for n in sahit_numuneler:
                            if n["id"] == hedef_id:
                                n["imha_edildi"] = True
                                n["imha_zamani"] = simdi_tr_str("%Y-%m-%d %H:%M")
                                n["imha_eden"] = st.session_state.get("aktif_kullanici", "admin")
                                break
                        gida_guvenligi_verilerini_kaydet(supabase_veri_kaydet, veri)
                        st.success(f"✅ {hedef_id} numaralı şahit numune imha edildi olarak kapatıldı.")
                        st.rerun()

        numune_tablo = []
        for n in sahit_numuneler:
            durum_metin, _ = _sahit_numune_durum_hesapla(n, simdi)
            numune_tablo.append({
                "Numune No": n.get("id", "-"),
                "Durum": durum_metin,
                "Yemek / Menü Adı": n.get("yemek_adi", "-"),
                "Miktar (g)": f"{n.get('gramaj', 250)} g",
                "Alım Zamanı": n.get("alim_zamani", "-"),
                "72 Saat Bitiş": n.get("saklama_bitis", "-"),
                "Dolap / Sıcaklık": f"{n.get('dolap_no', '-')} ({n.get('dolap_sicaklik', 0)}°C)",
                "Sorumlu": n.get("sorumlu", "-"),
                "İmha Bilgisi": (
                    f"{n.get('imha_zamani')} ({n.get('imha_eden')})"
                    if n.get("imha_edildi")
                    else "-"
                ),
            })

        if numune_tablo:
            ozel_html_tablo_goster(numune_tablo)
        else:
            st.info("Henüz şahit numune kaydı girilmemiş.")

    # =====================================================================
    # SEKME 2: SOĞUK HAVA & SICAKLIK TAKİBİ
    # =====================================================================
    with tab_sicaklik:
        bolum_basligi_goster(
            st,
            "stok",
            "Soğuk Hava Deposu, Derin Dondurucu & Benmari Sıcaklık Defteri",
            "Sabah ve akşam vardiya kontrollerinde dolap ve servis sıcaklıklarını kayıt altına alın",
            vurgu_renk="#38bdf8",
        )

        if not salt_okunur_modu:
            with st.form("sicaklik_olcum_formu", clear_on_submit=True):
                st.markdown("**➕ Yeni Sıcaklık Ölçümü Kaydet**")
                s1, s2, s3 = st.columns([2, 1, 1])
                with s1:
                    dolap_turu = st.selectbox(
                        "Ünite / Dolap Türü *",
                        list(DOLAP_ESIKLERI.keys()),
                        key="sicaklik_dolap_turu",
                    )
                    unite_adi = st.text_input(
                        "Ünite / Dolap Adı *",
                        placeholder="Örn: Et Soğuk Hava Deposu #1 veya Ana Benmari",
                    ).strip()
                with s2:
                    olculen_derece = st.number_input(
                        "Ölçülen Sıcaklık (°C) *",
                        min_value=-40.0,
                        max_value=110.0,
                        value=2.0,
                        step=0.5,
                    )
                    vardiya = st.selectbox(
                        "Kontrol Zamanı / Vardiya",
                        ["Sabah Açılış (08:00)", "Öğle Servis (12:00)", "Akşam Kapanış (17:00)", "Ara Kontrol"],
                    )
                with s3:
                    olcum_yapan = st.text_input(
                        "Ölçümü Yapan *",
                        value=str(st.session_state.get("aktif_kullanici", "")).upper(),
                    ).strip()
                    duzeltici_faaliyet = st.text_input(
                        "Düzeltici Faaliyet / Not",
                        placeholder="Limit dışı ise yapılan müdahale...",
                    ).strip()

                if st.form_submit_button("🌡️ Sıcaklık Ölçümünü Kaydet", type="primary"):
                    durum_etiket, limit_disi = _sicaklik_durum_hesapla(dolap_turu, float(olculen_derece))
                    if limit_disi and not duzeltici_faaliyet:
                        st.error(
                            f"🚨 Ölçülen değer ({olculen_derece}°C) seçilen ünite için **LİMİT DIŞI**! "
                            "Lütfen 'Düzeltici Faaliyet / Not' alanına alınan önlemi yazıp tekrar kaydedin."
                        )
                    else:
                        yeni_olcum = {
                            "id": yeni_id_uret("SIC-", sicaklik_loglari),
                            "tarih_saat": simdi_tr_str("%Y-%m-%d %H:%M"),
                            "vardiya": vardiya,
                            "dolap_turu": dolap_turu,
                            "unite_adi": unite_adi or dolap_turu.split(" (")[0],
                            "derece": float(olculen_derece),
                            "durum": durum_etiket,
                            "limit_disi": limit_disi,
                            "olcum_yapan": olcum_yapan or st.session_state.get("aktif_kullanici", "admin"),
                            "not": duzeltici_faaliyet,
                        }
                        sicaklik_loglari.insert(0, yeni_olcum)
                        gida_guvenligi_verilerini_kaydet(supabase_veri_kaydet, veri)
                        if limit_disi:
                            st.warning(f"⚠️ Limit dışı sıcaklık kaydı işlendi: {yeni_olcum['unite_adi']} ({olculen_derece}°C)")
                        else:
                            st.success(f"✅ Sıcaklık ölçümü kaydedildi: {yeni_olcum['unite_adi']} ({olculen_derece}°C)")
                        st.rerun()

        sicaklik_tablo = [
            {
                "Kayıt No": s.get("id", "-"),
                "Tarih / Saat": s.get("tarih_saat", "-"),
                "Vardiya": s.get("vardiya", "-"),
                "Ünite / Dolap": s.get("unite_adi", "-"),
                "Kategori": s.get("dolap_turu", "-"),
                "Sıcaklık": f"{s.get('derece', 0):g} °C",
                "Durum": s.get("durum", "-"),
                "Kontrol Eden": s.get("olcum_yapan", "-"),
                "Düzeltici Faaliyet / Not": s.get("not") or "-",
            }
            for s in sicaklik_loglari
        ]

        if sicaklik_tablo:
            ozel_html_tablo_goster(sicaklik_tablo)
        else:
            st.info("Henüz sıcaklık ölçüm kaydı bulunmuyor.")

    # =====================================================================
    # SEKME 3: RESMİ DENETİM RAPORU & DIŞA AKTARIM
    # =====================================================================
    with tab_denetim:
        bolum_basligi_goster(
            st,
            "rapor",
            "Tarım ve Orman Bakanlığı Denetim Çıktıları",
            "Şahit numune ve soğuk zincir sıcaklık kayıt defterlerini Excel veya PDF/HTML olarak indirin",
            vurgu_renk="#fbbf24",
        )

        col_r1, col_r2 = st.columns(2)
        with col_r1:
            st.markdown("**🧪 Şahit Numune Kayıt Defteri Dışa Aktarım**")
            sn_export = [
                {
                    "Numune No": n.get("id", "-"),
                    "Yemek / Menü": n.get("yemek_adi", "-"),
                    "Miktar (g)": n.get("gramaj", 250),
                    "Alım Tarih/Saat": n.get("alim_zamani", "-"),
                    "72 Saat Bitiş": n.get("saklama_bitis", "-"),
                    "Dolap / Sıcaklık (°C)": f"{n.get('dolap_no', '-')} ({n.get('dolap_sicaklik', 0)}°C)",
                    "Numune Alan": n.get("sorumlu", "-"),
                    "İmha Durumu": f"İmha Edildi ({n.get('imha_zamani')})" if n.get("imha_edildi") else "Aktif / Bekliyor",
                }
                for n in sahit_numuneler
            ]
            ortak_indirme_alani(
                tablo_to_excel_bytes(sn_export, "72 Saatlik Şahit Numune Kayıt Defteri"),
                tablo_to_html_pdf_bytes("72 Saatlik Şahit Numune Kayıt Defteri", sn_export),
                f"sahit_numune_defteri_{bugun_str}",
                "gg_sahit_numune_export",
            )

        with col_r2:
            st.markdown("**🌡️ Soğuk Zincir & Sıcaklık Kayıt Defteri Dışa Aktarım**")
            sc_export = [
                {
                    "Kayıt No": s.get("id", "-"),
                    "Tarih / Saat": s.get("tarih_saat", "-"),
                    "Vardiya": s.get("vardiya", "-"),
                    "Ünite Adı": s.get("unite_adi", "-"),
                    "Sıcaklık (°C)": s.get("derece", 0),
                    "Durum": s.get("durum", "-"),
                    "Kontrol Eden": s.get("olcum_yapan", "-"),
                    "Düzeltici Faaliyet": s.get("not") or "-",
                }
                for s in sicaklik_loglari
            ]
            ortak_indirme_alani(
                tablo_to_excel_bytes(sc_export, "Soğuk Hava ve Sıcaklık Takip Defteri"),
                tablo_to_html_pdf_bytes("Soğuk Hava ve Sıcaklık Takip Defteri", sc_export),
                f"sicaklik_takip_defteri_{bugun_str}",
                "gg_sicaklik_export",
            )

        if kurum_admin_modu and (sicaklik_loglari or sahit_numuneler):
            st.markdown("---")
            with st.expander("🧹 Hatalı Gıda Güvenliği Kaydı Sil (Admin)"):
                onay_gg = silme_onay_kutusu("onay_gida_guvenligi_sil")
                c_s1, c_s2 = st.columns(2)
                with c_s1:
                    if sahit_numuneler:
                        sec_sn_sil = st.selectbox(
                            "Silinecek Şahit Numune Kaydı",
                            [f"{n['id']} - {n['yemek_adi']} ({n['alim_zamani']})" for n in sahit_numuneler],
                            key="gg_sn_sil_sel",
                        )
                        if st.button("Numune Kaydını Sil", key="gg_sn_sil_btn"):
                            if not onay_gg:
                                st.error("⚠️ Onay kutusunu işaretleyin.")
                            else:
                                sil_id = sec_sn_sil.split(" - ")[0]
                                veri["sahit_numuneler"] = [n for n in sahit_numuneler if n["id"] != sil_id]
                                gida_guvenligi_verilerini_kaydet(supabase_veri_kaydet, veri)
                                st.success("Kayıt silindi.")
                                st.rerun()
                with c_s2:
                    if sicaklik_loglari:
                        sec_sc_sil = st.selectbox(
                            "Silinecek Sıcaklık Ölçüm Kaydı",
                            [f"{s['id']} - {s['unite_adi']} ({s['tarih_saat']})" for s in sicaklik_loglari],
                            key="gg_sc_sil_sel",
                        )
                        if st.button("Sıcaklık Kaydını Sil", key="gg_sc_sil_btn"):
                            if not onay_gg:
                                st.error("⚠️ Onay kutusunu işaretleyin.")
                            else:
                                sil_id = sec_sc_sil.split(" - ")[0]
                                veri["sicaklik_loglari"] = [s for s in sicaklik_loglari if s["id"] != sil_id]
                                gida_guvenligi_verilerini_kaydet(supabase_veri_kaydet, veri)
                                st.success("Kayıt silindi.")
                                st.rerun()
