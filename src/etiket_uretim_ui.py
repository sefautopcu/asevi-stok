import datetime
import html
import hashlib
import zoneinfo
from src.ui_kartlar import (
    bolum_basligi_goster,
    kpi_satiri_goster,
    sayfa_ust_banner_goster,
)

# Standart Code-128B desen tablosu (harici kütüphanesiz saf SVG barkod üretimi)
_CODE128_PATTERNS = [
    "212222", "222122", "222221", "121223", "121322", "131222", "122213", "122312",
    "132212", "221213", "221312", "231212", "112232", "122132", "122231", "113222",
    "123122", "123221", "223211", "221132", "221231", "213212", "223112", "312131",
    "311222", "321122", "321221", "312212", "322112", "322211", "212123", "212321",
    "232121", "111323", "131123", "131321", "112313", "132113", "132311", "211313",
    "231113", "231311", "112133", "112331", "132131", "113123", "113321", "133121",
    "313121", "211331", "231131", "213113", "213311", "213131", "311123", "311321",
    "331121", "312113", "312311", "332111", "314111", "221411", "431111", "111224",
    "111422", "121124", "121421", "141122", "141221", "112214", "112412", "122114",
    "122411", "142112", "142211", "241211", "221114", "413111", "241112", "134111",
    "111242", "121142", "121241", "114212", "124112", "124211", "411212", "421112",
    "421211", "212141", "214121", "412121", "111143", "111341", "131141", "114113",
    "114311", "411113", "411311", "113141", "114131", "311141", "411131", "211412",
    "211214", "211232", "2331112",
]


def _tr_ascii_temizle(metin: str) -> str:
    tr_map = str.maketrans("İIŞĞÜÖÇışğüöç", "IISGUOCisguoc")
    s = str(metin or "").translate(tr_map)
    return "".join(ch if 32 <= ord(ch) <= 126 else "-" for ch in s)


def code128_svg_uret(veri: str, yukseklik: int = 44) -> str:
    temiz = _tr_ascii_temizle(veri).strip() or "SEFAASEVI"
    kodlar = [104]  # Start B
    toplam = 104
    for idx, ch in enumerate(temiz, start=1):
        val = ord(ch) - 32
        if not (0 <= val <= 94):
            val = 13  # '-'
        kodlar.append(val)
        toplam += val * idx
    kodlar.append(toplam % 103)
    kodlar.append(106)  # Stop

    x = 6
    cubuklar = []
    for k in kodlar:
        desen = _CODE128_PATTERNS[k]
        for i, genislik_ch in enumerate(desen):
            w = int(genislik_ch) * 2
            if i % 2 == 0:
                cubuklar.append(
                    f'<rect x="{x}" y="2" width="{w}" height="{yukseklik}" fill="#000000" />'
                )
            x += w
    toplam_genislik = x + 6
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {toplam_genislik} {yukseklik + 4}" '
        f'width="100%" height="{yukseklik + 4}" preserveAspectRatio="xMidYMid meet">'
        f'<rect width="100%" height="100%" fill="#ffffff" />'
        f'{"".join(cubuklar)}</svg>'
    )


def kare_matris_svg_uret(veri: str, boyut: int = 76) -> str:
    """Kayıt kimliği için deterministik yüksek kontrastlı 2D doğrulama matrisi SVG üretir."""
    digest = hashlib.sha256(str(veri or "").encode("utf-8")).digest()
    hucre = 15
    adim = boyut / hucre
    rects = []

    def _finder(ox: int, oy: int):
        for dy in range(5):
            for dx in range(5):
                if dx in (0, 4) or dy in (0, 4) or (1 <= dx <= 3 and 1 <= dy <= 3 and not (dx in (1, 3) and dy in (1, 3))):
                    if dx in (0, 4) or dy in (0, 4) or (dx == 2 and dy == 2):
                        rects.append(
                            f'<rect x="{(ox + dx) * adim:.1f}" y="{(oy + dy) * adim:.1f}" '
                            f'width="{adim:.1f}" height="{adim:.1f}" fill="#000000"/>'
                        )

    _finder(0, 0)
    _finder(hucre - 5, 0)
    _finder(0, hucre - 5)

    bit_idx = 0
    for r in range(hucre):
        for c in range(hucre):
            if (r < 6 and c < 6) or (r < 6 and c >= hucre - 6) or (r >= hucre - 6 and c < 6):
                continue
            byte_val = digest[(bit_idx // 8) % len(digest)]
            bit_val = (byte_val >> (bit_idx % 8)) & 1
            bit_idx += 1
            if bit_val:
                rects.append(
                    f'<rect x="{c * adim:.1f}" y="{r * adim:.1f}" '
                    f'width="{adim:.1f}" height="{adim:.1f}" fill="#000000"/>'
                )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {boyut} {boyut}" '
        f'width="{boyut}" height="{boyut}">'
        f'<rect width="{boyut}" height="{boyut}" fill="#ffffff"/>'
        f'{"".join(rects)}</svg>'
    )


def etiket_yazdirma_html_uret(
    kurum_adi: str,
    etiketler: list[dict],
    duzen: str = "A4 (3x7 = 21 Etiket)",
) -> str:
    sutun_sayisi = 1 if "Termal" in duzen else 3
    kartlar_html = []
    for e in etiketler:
        kod = str(e.get("kod") or "ETK-001")
        baslik = html.escape(str(e.get("baslik") or "-"))
        alt_baslik = html.escape(str(e.get("alt_baslik") or ""))
        detay1 = html.escape(str(e.get("detay1") or ""))
        detay2 = html.escape(str(e.get("detay2") or ""))
        tarih = html.escape(str(e.get("tarih") or ""))
        barkod_svg = code128_svg_uret(kod, yukseklik=38)
        qr_svg = kare_matris_svg_uret(f"{kurum_adi}|{kod}|{baslik}", boyut=64)

        kartlar_html.append(f"""
        <div class="etiket-kart">
            <div class="etiket-ust">
                <span class="kurum">{html.escape(kurum_adi)}</span>
                <span class="tarih">{tarih}</span>
            </div>
            <div class="etiket-govde">
                <div class="etiket-metin">
                    <div class="baslik">{baslik}</div>
                    <div class="alt">{alt_baslik}</div>
                    <div class="detay">{detay1}</div>
                    <div class="detay">{detay2}</div>
                </div>
                <div class="etiket-qr">{qr_svg}</div>
            </div>
            <div class="etiket-barkod">
                {barkod_svg}
                <div class="kod-yazi">{html.escape(kod)}</div>
            </div>
        </div>
        """)

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Barkod ve Etiket Çıktısı - {html.escape(kurum_adi)}</title>
<style>
    @page {{ margin: 8mm; }}
    body {{
        font-family: 'Segoe UI', Arial, sans-serif;
        background: #f8fafc;
        color: #0f172a;
        margin: 0;
        padding: 12px;
    }}
    .yazdir-bar {{
        background: #060a14;
        color: #f8fafc;
        padding: 10px 16px;
        border-radius: 8px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .yazdir-btn {{
        background: #10b981;
        color: #ffffff;
        border: none;
        padding: 8px 18px;
        border-radius: 6px;
        font-weight: 700;
        cursor: pointer;
    }}
    .grid {{
        display: grid;
        grid-template-columns: repeat({sutun_sayisi}, 1fr);
        gap: 8px;
    }}
    .etiket-kart {{
        background: #ffffff;
        border: 1.5px solid #0f172a;
        border-radius: 6px;
        padding: 8px 10px;
        page-break-inside: avoid;
        box-sizing: border-box;
    }}
    .etiket-ust {{
        display: flex;
        justify-content: space-between;
        border-bottom: 1px solid #cbd5e1;
        padding-bottom: 3px;
        margin-bottom: 5px;
        font-size: 10px;
        font-weight: 700;
        color: #334155;
    }}
    .etiket-govde {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 6px;
    }}
    .etiket-metin {{
        flex: 1;
        min-width: 0;
    }}
    .baslik {{
        font-size: 13px;
        font-weight: 800;
        color: #000000;
        margin-bottom: 2px;
    }}
    .alt {{
        font-size: 11px;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 2px;
    }}
    .detay {{
        font-size: 10px;
        color: #334155;
        line-height: 1.25;
    }}
    .etiket-barkod {{
        margin-top: 5px;
        text-align: center;
    }}
    .kod-yazi {{
        font-family: Consolas, monospace;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    @media print {{
        body {{ background: #ffffff; padding: 0; }}
        .yazdir-bar {{ display: none; }}
    }}
</style>
</head>
<body>
    <div class="yazdir-bar">
        <span>Toplam <strong>{len(etiketler)}</strong> adet barkod/QR etiket yazdırmaya hazır ({html.escape(duzen)})</span>
        <button class="yazdir-btn" onclick="window.print()">🖨️ Yazdır / PDF Kaydet</button>
    </div>
    <div class="grid">
        {''.join(kartlar_html)}
    </div>
</body>
</html>"""


def etiket_uretim_sayfasi(
    st,
    simdi_tr_str,
    kurum_unvani: str = "AZİZİYE AŞEVİ",
):
    sayfa_ust_banner_goster(
        st,
        "rapor",
        "Barkod & QR Kodlu Sefer Tası, Dağıtım ve Depo Raf Etiketi Merkezi",
        "Sefer dağıtım kapları, depo stok rafları ve şahit numune kavanozları için A4 veya termal barkod etiketi üretin",
        tema="mavi",
    )

    aktif_haneler = [
        h for h in st.session_state.get("ihtiyac_sahipleri", [])
        if isinstance(h, dict) and h.get("aktif", True)
    ]
    stok_kalemleri = [
        s for s in st.session_state.get("stok_listesi", [])
        if isinstance(s, dict)
    ]
    bugun_uretimler = [
        u for u in st.session_state.get("yemek_uretim_arsivi", [])
        if isinstance(u, dict) and str(u.get("tarih", "")).startswith(simdi_tr_str("%Y-%m-%d"))
    ]

    kpi_satiri_goster(
        st,
        [
            ("kisi", "Aktif Dağıtım Hanesi", len(aktif_haneler), "Sefer tası etiketi basılabilecek hane", "#38bdf8"),
            ("stok", "Depo Stok Kalemi", len(stok_kalemleri), "Raf barkod etiketi basılabilecek ürün", "#10b981"),
            ("mutfak", "Bugünkü Yemek Üretimi", len(bugun_uretimler), "Kazan / numune etiketi basılabilecek üretim", "#f59e0b"),
        ],
    )

    duzen_secimi = st.radio(
        "🖨️ Yazıcı / Kağıt Düzeni Seçin",
        [
            "A4 Yapışkanlı Etiket Sayfası (3 Sütunlu Izgara)",
            "Termal Rulo Etiket Yazıcısı (Tek Sütun - 80mm / 100mm)",
        ],
        horizontal=True,
        key="etiket_kagit_duzeni",
    )

    tab_sefer, tab_depo, tab_ozel = st.tabs(
        [
            "🚚 Sefer Tası & Hane Dağıtım Etiketleri",
            "📦 Depo Raf & Malzeme Barkod Etiketleri",
            "🏷️ Özel Kazan / Şahit Numune Etiketi",
        ]
    )

# =====================================================================
    # SEKME 1: SEFER TASI & HANE DAĞITIM ETİKETLERİ
    # =====================================================================
    with tab_sefer:
        bolum_basligi_goster(
            st,
            "arac",
            "Günlük Sefer Tası & Sıcak Yemek Teslimat Etiketleri",
            "Kayıtlı haneler, geçmiş yemek üretimleri veya manuel hane girişiyle barkodlu teslimat etiketi üretin",
            vurgu_renk="#38bdf8",
        )

        # Bugünkü ve geçmiş üretim arşivindeki benzersiz yemekleri topla
        gecmis_yemekler = list(
            dict.fromkeys(
                str(u.get("yemek_adi", "")).strip()
                for u in st.session_state.get("yemek_uretim_arsivi", [])
                if isinstance(u, dict) and str(u.get("yemek_adi", "")).strip()
            )
        )
        bugun_yemek_listesi = list(
            dict.fromkeys(
                str(u.get("yemek_adi", "")).strip()
                for u in bugun_uretimler
                if str(u.get("yemek_adi", "")).strip()
            )
        )

        st.markdown("**🍲 Etiket Üzerinde Görünecek Menü / Yemek Seçimi**")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            secilen_gecmis_yemekler = st.multiselect(
                "Önceden Girişi Yapılan Yemeklerden Seç (Arşiv)",
                options=gecmis_yemekler,
                default=bugun_yemek_listesi[:3] if bugun_yemek_listesi else [],
                placeholder="Üretim arşivindeki yemeklerden bir veya birden fazla seçin...",
                key="etk_gecmis_yemek_sec",
            )
        with col_m2:
            manuel_yemek_metni = st.text_input(
                "Veya Manuel Yemek / Menü Adı Yazın",
                value="" if secilen_gecmis_yemekler else "Günlük Sıcak Yemek",
                placeholder="Örn: Mercimek Çorbası + Tavuk Sote + Pilav",
                key="etk_gunun_menusu",
            ).strip()

        birlestirilmis_menu_parcalari = list(secilen_gecmis_yemekler)
        if manuel_yemek_metni and manuel_yemek_metni not in birlestirilmis_menu_parcalari:
            birlestirilmis_menu_parcalari.append(manuel_yemek_metni)
        gunun_menusu = ", ".join(birlestirilmis_menu_parcalari) or "Günlük Sıcak Yemek"

        st.markdown("---")
        etiket_listesi = []
        tarih_bugun = simdi_tr_str("%d.%m.%Y")

        # 1) Sistemde Kayıtlı Aktif Hanelerden Seçim
        if aktif_haneler:
            st.markdown("**🏠 Kayıtlı Aktif Hanelerden Etiket Oluştur**")
            tumunu_sec = st.checkbox(
                f"Tüm Aktif Haneleri Seç ({len(aktif_haneler)} hane)",
                value=True,
                key="etk_tum_haneler",
            )
            hane_secenekleri = [
                f"{h.get('id', '-')} | {h.get('ad_soyad', '-')} ({h.get('birey_sayisi', 1)} Kişilik)"
                for h in aktif_haneler
            ]
            secilen_haneler = (
                hane_secenekleri
                if tumunu_sec
                else st.multiselect("Etiket Basılacak Haneleri Seçin", hane_secenekleri)
            )
            secili_idler = {x.split(" | ")[0] for x in secilen_haneler}
            for h in aktif_haneler:
                if str(h.get("id")) in secili_idler:
                    birey = int(h.get("birey_sayisi") or 1)
                    etiket_listesi.append({
                        "kod": str(h.get("id")),
                        "baslik": f"{h.get('ad_soyad', '-')} ({birey} PORSİYON)",
                        "alt_baslik": f"Hane: {h.get('hane') or '-'} | Tel: {h.get('telefon') or '-'}",
                        "detay1": f"Adres: {str(h.get('adres') or '-')[:68]}",
                        "detay2": f"Menü: {gunun_menusu[:58]}",
                        "tarih": tarih_bugun,
                    })
        else:
            st.info(
                "ℹ️ Sistemde kayıtlı aktif ihtiyaç sahibi bulunmuyor; aşağıdan **Manuel Hane / Sefer Tası Etiketi** "
                "ekleyerek veya **Geçmiş Üretim Yemeklerinden** doğrudan etiket basabilirsiniz."
            )

        # 2) Manuel Hane / Sefer Tası / Yemek Etiketi Ekleme Havuzu
        if "etk_manuel_sefer_listesi" not in st.session_state:
            st.session_state.etk_manuel_sefer_listesi = []

        with st.expander(
            f"➕ Manuel Hane / Sefer Tası Etiketi Ekle ({len(st.session_state.etk_manuel_sefer_listesi)} adet eklendi)",
            expanded=not bool(aktif_haneler),
        ):
            with st.form("form_manuel_sefer_etiket", clear_on_submit=True):
                mc1, mc2, mc3 = st.columns([2, 1, 1])
                with mc1:
                    m_ad = st.text_input(
                        "Alıcı Adı Soyadı / Kurum / Birim *",
                        placeholder="Örn: AHMET YILMAZ veya 2 Nolu Dağıtım Aracı",
                    ).strip().upper()
                    m_adres = st.text_input(
                        "Adres / Mahalle / Güzergah",
                        placeholder="Örn: Ilıca Mah. Okul Sok. No:4",
                    ).strip()
                with mc2:
                    m_hane_no = st.text_input(
                        "Hane / Sefer Tası No",
                        placeholder="Örn: HN-104",
                    ).strip()
                    m_tel = st.text_input(
                        "Telefon",
                        placeholder="Örn: 05XX XXX XX XX",
                    ).strip()
                with mc3:
                    m_porsiyon = st.number_input(
                        "Porsiyon / Kişi Sayısı",
                        min_value=1,
                        max_value=500,
                        value=2,
                    )
                    m_adet = st.number_input(
                        "Bu Etiketten Kaç Adet Basılsın?",
                        min_value=1,
                        max_value=50,
                        value=1,
                    )

                if st.form_submit_button("➕ Manuel Etiket Listesine Ekle"):
                    if not m_ad:
                        st.error("⚠️ Lütfen alıcı adı veya birim başlığı girin.")
                    else:
                        sira_baslangic = len(st.session_state.etk_manuel_sefer_listesi) + 1
                        for idx in range(int(m_adet)):
                            kod_eki = f"-{idx + 1}" if int(m_adet) > 1 else ""
                            st.session_state.etk_manuel_sefer_listesi.append({
                                "kod": f"MAN-{simdi_tr_str('%m%d')}-{sira_baslangic + idx:03d}{kod_eki}",
                                "baslik": f"{m_ad} ({int(m_porsiyon)} PORSİYON)",
                                "alt_baslik": f"Hane/Kap: {m_hane_no or '-'} | Tel: {m_tel or '-'}",
                                "detay1": f"Adres: {(m_adres or '-')[:68]}",
                                "detay2": f"Menü: {gunun_menusu[:58]}",
                                "tarih": tarih_bugun,
                            })
                        st.success(f"✅ {m_ad} için {int(m_adet)} adet manuel etiket listeye eklendi.")
                        st.rerun()

            if st.session_state.etk_manuel_sefer_listesi:
                st.caption(
                    f"Listede **{len(st.session_state.etk_manuel_sefer_listesi)}** adet manuel sefer etiketi bekliyor."
                )
                if st.button("🗑️ Manuel Etiket Listesini Temizle", key="btn_manuel_etk_temizle"):
                    st.session_state.etk_manuel_sefer_listesi = []
                    st.rerun()

        # Manuel eklenen etiketlerin menü satırını güncel seçimle senkronize et ve birleştir
        for m_item in st.session_state.etk_manuel_sefer_listesi:
            kopya = dict(m_item)
            kopya["detay2"] = f"Menü: {gunun_menusu[:58]}"
            etiket_listesi.append(kopya)

        if etiket_listesi:
            st.markdown("---")
            html_cikti = etiket_yazdirma_html_uret(
                kurum_unvani, etiket_listesi, duzen=duzen_secimi
            )
            st.download_button(
                label=f"🖨️ Toplam {len(etiket_listesi)} Adet Sefer Tası Etiketini İndir & Yazdır (HTML)",
                data=html_cikti.encode("utf-8"),
                file_name=f"sefer_tasi_etiketleri_{simdi_tr_str('%Y%m%d_%H%M')}.html",
                mime="text/html",
                type="primary",
                key="btn_sefer_etiket_indir",
            )

    # =====================================================================
    # SEKME 2: DEPO RAF & MALZEME BARKOD ETİKETLERİ
    # =====================================================================
    with tab_depo:
        bolum_basligi_goster(
            st,
            "stok",
            "Depo Raf & Stok Kalemi Barkod Etiketleri",
            "Kuru erzak ve soğuk hava deposu raflarına yapıştırılacak barkodlu ürün kimlik kartları",
            vurgu_renk="#10b981",
        )
        if not stok_kalemleri:
            st.info("Sistemde kayıtlı stok kalemi bulunmuyor.")
        else:
            tum_stok_sec = st.checkbox(
                f"Tüm Stok Kalemlerini Seç ({len(stok_kalemleri)} ürün)",
                value=False,
                key="etk_tum_stok",
            )
            stok_secenekleri = [
                f"{s.get('id', '-')} | {s.get('ad', '-')} ({s.get('birim', 'kg')})"
                for s in stok_kalemleri
            ]
            secilen_stoklar = (
                stok_secenekleri
                if tum_stok_sec
                else st.multiselect(
                    "Raf Etiketi Basılacak Ürünleri Seçin",
                    stok_secenekleri,
                    default=stok_secenekleri[:6],
                )
            )

            if secilen_stoklar:
                secili_stok_idler = {x.split(" | ")[0] for x in secilen_stoklar}
                stok_etiketler = []
                tarih_bugun = simdi_tr_str("%d.%m.%Y")
                for s in stok_kalemleri:
                    if str(s.get("id")) in secili_stok_idler:
                        stok_etiketler.append({
                            "kod": str(s.get("id")),
                            "baslik": str(s.get("ad") or "-").upper(),
                            "alt_baslik": f"Kategori: {s.get('kategori') or 'Genel'} | Birim: {s.get('birim') or 'kg'}",
                            "detay1": f"Kritik Eşik: {s.get('kritik_seviye', 0)} {s.get('birim', '')}",
                            "detay2": f"SKT: {s.get('skt') or 'Belirtilmemiş'}",
                            "tarih": tarih_bugun,
                        })

                html_stok_cikti = etiket_yazdirma_html_uret(
                    kurum_unvani, stok_etiketler, duzen=duzen_secimi
                )
                st.download_button(
                    label=f"🖨️ {len(stok_etiketler)} Adet Depo Raf Etiketini İndir & Yazdır (HTML)",
                    data=html_stok_cikti.encode("utf-8"),
                    file_name=f"depo_raf_etiketleri_{simdi_tr_str('%Y%m%d_%H%M')}.html",
                    mime="text/html",
                    type="primary",
                    key="btn_depo_etiket_indir",
                )

    # =====================================================================
    # SEKME 3: ÖZEL KAZAN / ŞAHİT NUMUNE ETİKETİ
    # =====================================================================
    with tab_ozel:
        bolum_basligi_goster(
            st,
            "mutfak",
            "Özel Kazan, Koli veya 72 Saat Şahit Numune Etiketi Oluştur",
            "Anlık ihtiyaçlar için adet belirterek özel barkodlu etiket üretin",
            vurgu_renk="#f59e0b",
        )
        c1, c2 = st.columns(2)
        with c1:
            ozel_kod = st.text_input("Barkod Kodu", value=f"NUM-{simdi_tr_str('%m%d-%H%M')}").strip()
            ozel_baslik = st.text_input("Ana Başlık (Yemek / Koli Adı)", value="ŞAHİT NUMUNE - ÖĞLE MENÜSÜ").strip()
        with c2:
            ozel_alt = st.text_input("Alt Bilgi", value="Saklama: +0°C / +4°C (72 Saat)").strip()
            ozel_adet = st.number_input("Basılacak Etiket Adedi", min_value=1, max_value=60, value=3)

        if ozel_baslik:
            ozel_liste = [
                {
                    "kod": f"{ozel_kod}-{i+1}" if ozel_adet > 1 else ozel_kod,
                    "baslik": ozel_baslik,
                    "alt_baslik": ozel_alt,
                    "detay1": f"Hazırlayan: {str(st.session_state.get('aktif_kullanici', '')).upper()}",
                    "detay2": f"Etiket Sıra: {i+1} / {ozel_adet}",
                    "tarih": simdi_tr_str("%d.%m.%Y %H:%M"),
                }
                for i in range(int(ozel_adet))
            ]
            html_ozel = etiket_yazdirma_html_uret(kurum_unvani, ozel_liste, duzen=duzen_secimi)
            st.download_button(
                label=f"🖨️ {ozel_adet} Adet Özel Etiketi İndir & Yazdır (HTML)",
                data=html_ozel.encode("utf-8"),
                file_name=f"ozel_barkod_etiket_{simdi_tr_str('%Y%m%d_%H%M')}.html",
                mime="text/html",
                type="primary",
                key="btn_ozel_etiket_indir",
            )
