from __future__ import annotations

import datetime
import hashlib
import io
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, quote, urlparse

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.pdks_yonetimi import (
    PDKS_MODLARI,
    _supabase_istemcisi,
    pdks_ayarlarini_getir,
    pdks_ayarlarini_kaydet,
    pdks_cihaz_degisikligi_onayla,
    pdks_cihaz_dogrula_veya_kilitle,
    pdks_kayitlari_filtreli_getir,
    pdks_cihaz_kilidi_sifirla,
    pdks_cihaz_listesi_getir,
    pdks_gunluk_kayitlari_getir,
    pdks_okutma_isle,
    qr_gorsel_bytes_uret,
    qr_token_uret,
    temel_url_getir,
    yerel_ip_bul,
    pdks_aktif_personelleri_getir,
    pdks_kiosk_pin_ile_okutma_isle,
    pdks_pin_onay_kuyrugu_getir,
    pdks_pin_kaydi_onayla_veya_reddet,
    pdks_pin_haritasi_getir,
    pdks_pin_kaydet,
    pdks_puantaj_ozeti_hesapla,
    pdks_ucret_haritasi_getir,
    pdks_ucret_haritasi_kaydet,
    pdks_kart_haritasi_getir,
    pdks_kart_kaydet,
    pdks_kiosk_kart_ile_okutma_isle,
)


def _istemci_ip_al() -> str:
    """Streamlit oturumundan istemci IP adresini almaya çalışır; bulamazsa yerel ağ IP'sini döner."""
    try:
        headers = st.context.headers
        forwarded = headers.get("X-Forwarded-For") or headers.get("x-forwarded-for")
        if forwarded:
            return str(forwarded).split(",")[0].strip()
        real_ip = headers.get("X-Real-Ip") or headers.get("x-real-ip")
        if real_ip:
            return str(real_ip).strip()
    except Exception:
        pass
    return yerel_ip_bul()


def _cihaz_bilgisi_al() -> str:
    """Tarayıcı User-Agent bilgisini okunabilir özet olarak döner."""
    try:
        ua = str(st.context.headers.get("User-Agent", "") or "").strip()
    except Exception:
        ua = ""
    if not ua:
        return "Bilinmeyen Tarayıcı / Cihaz"
    if "iPhone" in ua:
        platform = "iPhone (iOS)"
    elif "iPad" in ua:
        platform = "iPad (iPadOS)"
    elif "Android" in ua:
        platform = "Android Telefon"
    elif "Windows" in ua:
        platform = "Windows Bilgisayar"
    elif "Mac" in ua:
        platform = "Mac Bilgisayar"
    else:
        platform = "Mobil / Web Cihaz"
    return f"{platform} | {ua[:90]}"

def _cihaz_id_bileseni_goster() -> None:
    """Tarayıcı localStorage üzerinde kalıcı benzersiz cihaz kimliği üretir ve URL'ye ekler."""
    components.html(
        """
        <script>
        (function() {
            const key = "asevi_pdks_device_id";
            let did = "";
            try {
                did = window.parent.localStorage.getItem(key) || "";
                if (!did) {
                    const rand = (window.crypto && window.crypto.randomUUID)
                        ? window.crypto.randomUUID().replace(/-/g, "")
                        : (Date.now().toString(36) + Math.random().toString(36).slice(2, 12));
                    did = "dev_" + rand.slice(0, 20);
                    window.parent.localStorage.setItem(key, did);
                }
            } catch (e) {
                return;
            }
            const params = new URLSearchParams(window.parent.location.search);
            if (params.get("pdks_did") !== did) {
                params.set("pdks_did", did);
                window.parent.location.replace(window.parent.location.pathname + "?" + params.toString());
            }
        })();
        </script>
        """,
        height=0,
    )


def _cihaz_imzasi_uret(kullanici_adi: str = "") -> str:
    """Önce kalıcı cihaz kimliğini (localStorage), yoksa tarayıcı başlıklarını kullanır."""
    cihaz_did = str(
        st.query_params.get("pdks_did")
        or st.session_state.get("pdks_device_id")
        or ""
    ).strip()
    if cihaz_did:
        st.session_state["pdks_device_id"] = cihaz_did
        return hashlib.sha256(cihaz_did.encode("utf-8")).hexdigest()[:20]
    try:
        headers = st.context.headers
        ua = str(headers.get("User-Agent", "bilinmeyen-cihaz"))
        lang = str(headers.get("Accept-Language", ""))
    except Exception:
        ua = "bilinmeyen-cihaz"
        lang = ""
    ham = f"{ua}|{lang}".encode("utf-8")
    return hashlib.sha256(ham).hexdigest()[:20]



def _qr_gorselden_metin_coz(goruntu_baytlari: bytes) -> str:
    """Kamera görüntüsünden farklı kırpma ve kontrast varyasyonlarıyla QR metni çözer."""
    if not goruntu_baytlari:
        return ""

    aday_gorseller = []

    try:
        import io
        from PIL import Image, ImageEnhance, ImageOps

        pil_img = Image.open(io.BytesIO(goruntu_baytlari))
        pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")

        w, h = pil_img.size
        # Merkez bölge kırpmaları (ekran kenarlarındaki gürültüyü azaltır)
        kirpmalar = [
            pil_img,
            pil_img.crop((int(w * 0.15), int(h * 0.15), int(w * 0.85), int(h * 0.85))),
            pil_img.crop((int(w * 0.25), int(h * 0.25), int(w * 0.75), int(h * 0.75))),
        ]

        for base in kirpmalar:
            # Çok küçük görselleri büyütmek yoğun QR modüllerinde okunabilirliği artırır
            if max(base.size) < 900:
                olcek = 900 / max(base.size)
                base = base.resize(
                    (max(1, int(base.width * olcek)), max(1, int(base.height * olcek))),
                    Image.Resampling.LANCZOS,
                )
            gri = ImageOps.grayscale(base)
            kontrastli = ImageEnhance.Contrast(gri).enhance(1.8)
            keskin = ImageEnhance.Sharpness(kontrastli).enhance(2.0)
            esik = gri.point(lambda x: 255 if x > 145 else 0)
            aday_gorseller.extend([base, gri, kontrastli, keskin, esik])
    except Exception:
        pass

    # 1) OpenCV QRCodeDetector denemesi
    try:
        import cv2
        import numpy as np

        if aday_gorseller:
            dedektor = cv2.QRCodeDetector()
            for gorsel in aday_gorseller:
                dizi = np.array(gorsel)
                if dizi.ndim == 3:
                    dizi = cv2.cvtColor(dizi, cv2.COLOR_RGB2BGR)
                metin, _, _ = dedektor.detectAndDecode(dizi)
                if metin and metin.strip():
                    return metin.strip()
    except Exception:
        pass

    # 2) Varsa pyzbar ile ek deneme
    try:
        from pyzbar.pyzbar import decode as pyzbar_decode

        for gorsel in aday_gorseller:
            sonuclar = pyzbar_decode(gorsel)
            for s in sonuclar:
                veri = s.data.decode("utf-8", errors="ignore").strip()
                if veri:
                    return veri
    except Exception:
        pass

    return ""

def _qr_metninden_token_ayikla(ham_veri: str) -> tuple[str, str]:
    """QR koddan okunan tam URL veya ham jetondan (token, nokta) bilgisini çıkarır."""
    metin = str(ham_veri or "").strip()
    if not metin:
        return "", ""
    try:
        parsed = urlparse(metin)
        qs = parse_qs(parsed.query)
        tok = (qs.get("pdks_token") or qs.get("token") or [""])[0].strip()
        if tok:
            nokta = (qs.get("pdks_nokta") or ["Ana Giriş"])[0].strip() or "Ana Giriş"
            return tok, nokta
    except Exception:
        pass
    if "pdks_token=" in metin:
        parca = metin.split("pdks_token=", 1)[1].split("&", 1)[0].strip()
        if parca:
            return parca, "Ana Giriş"
    return metin, "Ana Giriş"

def _pdks_kayitlari_pdf_bytes_uret(
    kurum_kodu: str,
    tarih_str: str,
    satirlar: List[Dict[str, Any]],
) -> Optional[bytes]:
    """Günlük PDKS giriş-çıkış kayıtlarını Türkçe karakter destekli PDF (.pdf) olarak üretir."""
    import os

    try:
        from fpdf import FPDF
    except ImportError:
        return None

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    font_adi = "Helvetica"
    for aday_font in (
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.isfile(aday_font):
            pdf.add_font("TrFont", "", aday_font)
            pdf.add_font("TrFont", "B", aday_font)
            font_adi = "TrFont"
            break

    def _tr_guvenli(metin: Any) -> str:
        s = str(metin if metin is not None else "-")
        if font_adi == "TrFont":
            return s
        harita = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
        return s.translate(harita)

    pdf.set_font(font_adi, "B", 14)
    pdf.cell(0, 9, _tr_guvenli(f"QR Kodlu PDKS Günlük Giriş / Çıkış Raporu ({kurum_kodu})"), ln=True)
    pdf.set_font(font_adi, "", 10)
    pdf.cell(
        0,
        7,
        _tr_guvenli(
            f"Rapor Tarihi: {tarih_str}   |   Oluşturulma: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}"
        ),
        ln=True,
    )
    pdf.ln(3)

    basliklar = [
        ("Tarih", 26),
        ("Personel ID", 32),
        ("Ad Soyad", 52),
        ("Giriş", 22),
        ("Çıkış", 22),
        ("Süre (Dk)", 22),
        ("Doğrulama", 42),
        ("Nokta", 35),
    ]

    pdf.set_fill_color(16, 185, 129)
    pdf.set_text_color(4, 17, 12)
    pdf.set_font(font_adi, "B", 9)
    for baslik, genislik in basliklar:
        pdf.cell(genislik, 8, _tr_guvenli(baslik), border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_text_color(20, 20, 20)
    pdf.set_font(font_adi, "", 8.5)
    if not satirlar:
        toplam_genislik = sum(g for _, g in basliklar)
        pdf.cell(
            toplam_genislik,
            9,
            _tr_guvenli("Seçilen tarihte PDKS giriş/çıkış kaydı bulunmamaktadır."),
            border=1,
            align="C",
        )
        pdf.ln()
    else:
        for s in satirlar:
            degerler = [
                (s.get("tarih", tarih_str), 26),
                (s.get("personel_id", "-"), 32),
                (s.get("personel_adi", "-"), 52),
                (s.get("giris_saati", "-"), 22),
                (s.get("cikis_saati", "-"), 22),
                (s.get("toplam_dakika", 0), 22),
                (s.get("dogrulama_tipi", "-"), 42),
                (s.get("okutma_noktasi", "-"), 35),
            ]
            for val, genislik in degerler:
                pdf.cell(genislik, 7.5, _tr_guvenli(val)[:32], border=1, align="C")
            pdf.ln()

    cikti = pdf.output()
    return bytes(cikti) if isinstance(cikti, (bytes, bytearray)) else str(cikti).encode("latin-1")

def _pdks_puantaj_pdf_bytes_uret(
    kurum_kodu: str,
    donem_etiketi: str,
    satirlar: List[Dict[str, Any]],
) -> Optional[bytes]:
    """Otomatik puantaj özetini Türkçe karakter destekli yatay PDF (.pdf) olarak üretir."""
    import os

    try:
        from fpdf import FPDF
    except ImportError:
        return None

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()

    font_adi = "Helvetica"
    for aday_font in (
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.isfile(aday_font):
            pdf.add_font("TrFont", "", aday_font)
            pdf.add_font("TrFont", "B", aday_font)
            font_adi = "TrFont"
            break

    def _tr_guvenli(metin: Any) -> str:
        s = str(metin if metin is not None else "-")
        if font_adi == "TrFont":
            return s
        harita = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
        return s.translate(harita)

    pdf.set_font(font_adi, "B", 14)
    pdf.cell(0, 9, _tr_guvenli(f"PDKS Otomatik Puantaj Özeti Raporu ({kurum_kodu})"), ln=True)
    pdf.set_font(font_adi, "", 10)
    pdf.cell(
        0,
        7,
        _tr_guvenli(
            f"Dönem: {donem_etiketi}   |   Oluşturulma: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')}"
        ),
        ln=True,
    )
    pdf.ln(3)

    basliklar = [
        ("Personel ID", 30),
        ("Ad Soyad", 52),
        ("Gün", 16),
        ("Toplam (Dk)", 24),
        ("Toplam (Saat)", 25),
        ("Fazla (Saat)", 25),
        ("Eksik (Saat)", 25),
        ("Durum", 55),
    ]

    pdf.set_fill_color(16, 185, 129)
    pdf.set_text_color(4, 17, 12)
    pdf.set_font(font_adi, "B", 9)
    for baslik, genislik in basliklar:
        pdf.cell(genislik, 8, _tr_guvenli(baslik), border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_text_color(20, 20, 20)
    pdf.set_font(font_adi, "", 8.5)
    if not satirlar:
        pdf.cell(sum(g for _, g in basliklar), 9, _tr_guvenli("Seçilen dönemde puantaj verisi bulunmuyor."), border=1, align="C")
        pdf.ln()
    else:
        for s in satirlar:
            degerler = [
                (s.get("personel_id", "-"), 30),
                (s.get("personel_adi", "-"), 52),
                (s.get("calisilan_gun", 0), 16),
                (s.get("toplam_dakika", 0), 24),
                (s.get("toplam_saat", 0), 25),
                (s.get("fazla_mesai_saat", 0), 25),
                (s.get("eksik_sure_saat", 0), 25),
                (s.get("durum", "-"), 55),
            ]
            for val, genislik in degerler:
                pdf.cell(genislik, 7.5, _tr_guvenli(val)[:32], border=1, align="C")
            pdf.ln()

    cikti = pdf.output()
    return bytes(cikti) if isinstance(cikti, (bytes, bytearray)) else str(cikti).encode("latin-1")


def _gps_konum_bileseni_goster() -> None:
    """Mobil tarayıcıdan HTML5 Geolocation API ile GPS koordinatını alıp URL'yi yeniler."""
    components.html(
        """
        <div id="gps-durum" style="font-family:sans-serif;font-size:13px;color:#94a3b8;padding:6px 0;">
            📍 Cihaz konumu (GPS) doğrulanıyor...
        </div>
        <script>
        (function() {
            const params = new URLSearchParams(window.parent.location.search);
            if (params.get("pdks_lat") && params.get("pdks_lon")) {
                document.getElementById("gps-durum").innerHTML =
                    "✅ GPS konumu alındı (" + params.get("pdks_lat") + ", " + params.get("pdks_lon") + ")";
                return;
            }
            if (!navigator.geolocation) {
                document.getElementById("gps-durum").innerHTML =
                    "⚠️ Tarayıcınız GPS konum servisini desteklemiyor.";
                return;
            }
            navigator.geolocation.getCurrentPosition(
                function(pos) {
                    const lat = pos.coords.latitude.toFixed(6);
                    const lon = pos.coords.longitude.toFixed(6);
                    params.set("pdks_lat", lat);
                    params.set("pdks_lon", lon);
                    window.parent.location.replace(window.parent.location.pathname + "?" + params.toString());
                },
                function(err) {
                    document.getElementById("gps-durum").innerHTML =
                        "⚠️ Konum bilgisi alınamadı (" + err.message + "). Tarayıcıda site konum izninin Açık olduğundan ve HTTPS bağlantısı kullanıldığından emin olun.";
                },
                { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 }
            );
        })();
        </script>
        """,
        height=44,
    )


def pdks_personel_qr_sayfasi_goster(
    kurum_kodu: str,
    aktif_kullanici_id: str,
    aktif_kullanici_adi: str,
) -> None:
    """Kullanıcı adı ve şifresiyle giriş yapan personelin 'QR ile Giriş/Çıkış Yap' sayfası."""
    st.markdown("## 📲 QR ile Giriş / Çıkış Yap")
    if _supabase_istemcisi() is not None:
        st.caption("☁️ Veritabanı Modu: Supabase Bağlantısı Aktif (`pdks_hareketleri`)")
    else:
        st.caption("💾 Veritabanı Modu: Yerel SQLite (Supabase istemcisi bulunamadı)")

    _cihaz_id_bileseni_goster()
    ayarlar = pdks_ayarlarini_getir(kurum_kodu)
    mod = ayarlar.get("calisma_modu", "online_gps")
    cihaz_imzasi = _cihaz_imzasi_uret(aktif_kullanici_id)
    cihaz_bilgisi = _cihaz_bilgisi_al()
    
    st.info(
        f"**Personel:** {aktif_kullanici_adi} (`{aktif_kullanici_id}`)  |  "
        f"**Kurum:** `{kurum_kodu}`  |  **Mod:** {PDKS_MODLARI.get(mod, mod)}"
    )

    # Cihaz kilidi kontrolü (ilk okutmada kilitler, farklı cihazsa admin onayına düşürür)
    cihaz_ok, cihaz_mesaj, cihaz_durum = pdks_cihaz_dogrula_veya_kilitle(
        kurum_kodu=kurum_kodu,
        kullanici_adi=aktif_kullanici_id,
        personel_adi=aktif_kullanici_adi,
        cihaz_imzasi=cihaz_imzasi,
        cihaz_bilgisi=cihaz_bilgisi,
    )
    if not cihaz_ok:
        st.error(f"🔒 {cihaz_mesaj}")
        st.caption(f"Algılanan Cihaz: `{cihaz_bilgisi}`")
        return

    if cihaz_durum == "yeni_kayit":
        st.success(f"📱 {cihaz_mesaj}")

    if mod == "online_gps":
        _gps_konum_bileseni_goster()

    # URL veya oturum üzerinden gelen QR jetonunu yakala
    gelen_token = str(
        st.query_params.get("pdks_token")
        or st.session_state.get("bekleyen_pdks_token")
        or ""
    ).strip()
    gelen_nokta = str(
        st.query_params.get("pdks_nokta")
        or st.session_state.get("bekleyen_pdks_nokta")
        or "Ana Giriş"
    ).strip() or "Ana Giriş"

    if "pdks_personel_token_in" not in st.session_state and gelen_token:
        st.session_state["pdks_personel_token_in"] = gelen_token

    # Uygulama içi kamera ile QR okutma seçeneği
    with st.expander("📷 Uygulama Kamerası ile Kiosk QR Okut", expanded=not bool(gelen_token)):
        st.caption(
            "Telefonunuzun normal kamerasıyla TV/Tablet üzerindeki QR kodu okutabileceğiniz gibi, "
            "doğrudan aşağıdaki kamera alanından da Kiosk QR kodunun fotoğrafını çekerek okutabilirsiniz."
        )
        kamera_goruntu = st.camera_input("Kiosk Ekranındaki QR Kodu Çerçeveye Alın", key="pdks_kamera_okuyucu")
        if kamera_goruntu is not None:
            cozulen_metin = _qr_gorselden_metin_coz(kamera_goruntu.getvalue())
            if cozulen_metin:
                tok, nokta_okunan = _qr_metninden_token_ayikla(cozulen_metin)
                if tok:
                    gelen_token = tok
                    gelen_nokta = nokta_okunan
                    st.session_state["bekleyen_pdks_token"] = tok
                    st.session_state["bekleyen_pdks_nokta"] = nokta_okunan
                    if st.session_state.get("pdks_personel_token_in") != tok:
                        st.session_state["pdks_personel_token_in"] = tok
                        st.rerun()
                    st.success("✅ QR kod kameradan başarıyla okundu!")
            else:
                st.warning("QR kod net okunamadı. Lütfen Kiosk ekranındaki QR kodu daha yakından ve net çekin veya telefonunuzun kendi kamerasıyla okutun.")

    manuel_token = st.text_input(
        "QR Doğrulama Jetonu",
        value=st.session_state.get("pdks_personel_token_in", gelen_token),
        help="Kiosk ekranındaki QR kodu okuttuğunuzda otomatik dolar.",
        key="pdks_personel_token_in",
    ).strip()    

    enlem_val: Optional[float] = None
    boylam_val: Optional[float] = None
    if mod == "online_gps":
        c_lat, c_lon = st.columns(2)
        ham_lat = str(st.query_params.get("pdks_lat", "")).strip()
        ham_lon = str(st.query_params.get("pdks_lon", "")).strip()
        with c_lat:
            lat_girdi = st.text_input("Enlem (GPS)", value=ham_lat, key="pdks_p_lat_in")
        with c_lon:
            lon_girdi = st.text_input("Boylam (GPS)", value=ham_lon, key="pdks_p_lon_in")
        try:
            if lat_girdi and lon_girdi:
                enlem_val = float(lat_girdi)
                boylam_val = float(lon_girdi)
        except ValueError:
            enlem_val, boylam_val = None, None

    if st.button("✅ Giriş / Çıkış Kaydını Tamamla", type="primary", use_container_width=True, key="pdks_personel_onay_btn"):
        if not manuel_token:
            st.error("Geçerli bir QR doğrulama jetonu bulunamadı. Lütfen TV/Tablet üzerindeki Kiosk QR kodunu okutun.")
            return

        basarili, sonuc_mesaj = pdks_okutma_isle(
            kurum_kodu=kurum_kodu,
            personel_id=aktif_kullanici_id,
            personel_adi=aktif_kullanici_adi,
            token=manuel_token,
            nokta=gelen_nokta,
            enlem=enlem_val,
            boylam=boylam_val,
            istemci_ip=_istemci_ip_al(),
            cihaz_imzasi=cihaz_imzasi,
        )
        if basarili:
            if "(Supabase uyarısı:" in sonuc_mesaj:
                st.warning(sonuc_mesaj)
            else:
                st.success(sonuc_mesaj)
            st.session_state.pop("bekleyen_pdks_token", None)
            st.session_state.pop("bekleyen_pdks_nokta", None)
            if "pdks_token" in st.query_params:
                del st.query_params["pdks_token"]
        else:
            st.error(f"❌ {sonuc_mesaj}")

def _kiosk_okutma_noktalari_yonetimi_goster(
    kurum_kodu: str,
    ayarlar: Dict[str, Any],
    key_prefix: str,
) -> List[str]:
    """Kiosk ekranı için tanımlı okutma noktalarını ekleme ve silme paneli."""
    raw_noktalar = ayarlar.get("okutma_noktalari") or ["Ana Giriş"]
    noktalar: List[str] = []
    for n in raw_noktalar:
        ad = str(n or "").strip()
        if ad and ad not in noktalar:
            noktalar.append(ad)
    if not noktalar:
        noktalar = ["Ana Giriş"]

    with st.expander("📍 Okutma Noktaları Yönetimi (Ekle / Sil)", expanded=False):
        c_ekle_txt, c_ekle_btn = st.columns([3, 1])
        with c_ekle_txt:
            yeni_nokta = st.text_input(
                "Yeni Okutma Noktası Adı",
                placeholder="Örn: Ana Kapı, Mutfak Girişi",
                key=f"{key_prefix}_yeni_nokta_in",
            ).strip()
        with c_ekle_btn:
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
            if st.button("➕ Ekle", key=f"{key_prefix}_nokta_ekle_btn", use_container_width=True):
                if not yeni_nokta:
                    st.warning("Lütfen bir okutma noktası adı girin.")
                elif yeni_nokta in noktalar:
                    st.info("Bu okutma noktası zaten listede mevcut.")
                else:
                    guncel = noktalar + [yeni_nokta]
                    ok_k, msg_k = pdks_ayarlarini_kaydet(
                        kurum_kodu=kurum_kodu,
                        ayarlar={**ayarlar, "okutma_noktalari": guncel},
                    )
                    if ok_k:
                        st.success(f"'{yeni_nokta}' eklendi.")
                        st.rerun()
                    else:
                        st.error(msg_k)

        if len(noktalar) > 1:
            c_sil_sec, c_sil_btn = st.columns([3, 1])
            with c_sil_sec:
                silinecek_nokta = st.selectbox(
                    "Silinecek Okutma Noktası",
                    options=noktalar,
                    key=f"{key_prefix}_nokta_sil_sec",
                )
            with c_sil_btn:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.button("🗑️ Sil", key=f"{key_prefix}_nokta_sil_btn", use_container_width=True):
                    guncel = [n for n in noktalar if n != silinecek_nokta] or ["Ana Giriş"]
                    ok_s, msg_s = pdks_ayarlarini_kaydet(
                        kurum_kodu=kurum_kodu,
                        ayarlar={**ayarlar, "okutma_noktalari": guncel},
                    )
                    if ok_s:
                        st.success(f"'{silinecek_nokta}' silindi.")
                        st.rerun()
                    else:
                        st.error(msg_s)
        else:
            st.caption("En az 1 okutma noktası bulunmalıdır.")

    return noktalar

def _kiosk_cevrimdisi_tampon_bileseni_goster(kurum_kodu: str, nokta: str) -> None:
    """İnternet kesintisinde Kiosk hareketlerini tarayıcı localStorage'ında tutar ve tek tıkla sisteme aktarır."""
    import json

    # URL üzerinden gelen çevrimdışı aktarım paketini işle
    ham_sync = str(st.query_params.get("pdks_off_sync", "") or "").strip()
    if ham_sync:
        try:
            kuyruk_verisi = json.loads(ham_sync)
            if isinstance(kuyruk_verisi, list) and kuyruk_verisi:
                personeller = pdks_aktif_personelleri_getir(kurum_kodu=kurum_kodu)
                ad_map = {str(p.get("id", "")).strip(): str(p.get("ad_soyad", "")).strip() for p in personeller}
                basarili_sayisi = 0
                hatali_mesajlar = []
                for item in kuyruk_verisi:
                    if not isinstance(item, dict):
                        continue
                    pid = str(item.get("personel_id", "")).strip()
                    pin = str(item.get("pin", "")).strip()
                    nkt = str(item.get("nokta") or nokta or "Ana Giriş").strip()
                    pad = ad_map.get(pid, pid)
                    ok_s, msg_s = pdks_kiosk_pin_ile_okutma_isle(
                        kurum_kodu=kurum_kodu,
                        personel_id=pid,
                        personel_adi=pad,
                        girilen_pin=pin,
                        nokta=nkt,
                    )
                    if ok_s:
                        basarili_sayisi += 1
                    else:
                        hatali_mesajlar.append(f"{pid}: {msg_s}")
                if basarili_sayisi:
                    st.success(f"✅ Çevrimdışı tampondan {basarili_sayisi} kayıt yönetici onay kuyruğuna aktarıldı.")
                for h_msg in hatali_mesajlar:
                    st.warning(f"⚠️ Aktarılamadı — {h_msg}")
        except Exception as e:
            st.error(f"Çevrimdışı tampon verisi okunamadı: {e}")
        finally:
            if "pdks_off_sync" in st.query_params:
                del st.query_params["pdks_off_sync"]

    safe_kurum = str(kurum_kodu or "").replace('"', "")
    safe_nokta = str(nokta or "").replace('"', "")
    components.html(
        f"""
        <div id="pdks-offline-kutu" style="font-family:sans-serif;background:rgba(15,23,42,0.88);
             border:1px solid rgba(148,163,184,0.28);border-radius:10px;padding:12px 14px;color:#e2e8f0;font-size:13px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                <span id="pdks-net-durum" style="font-weight:700;color:#34d399;">🟢 Bağlantı Aktif</span>
                <span id="pdks-kuyruk-sayisi" style="color:#94a3b8;">Tamponda: 0 kayıt</span>
            </div>
            <div id="pdks-offline-form" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
                <input id="off-pid" type="text" placeholder="Personel ID (örn: PER-001)"
                       style="padding:6px 8px;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#f8fafc;width:180px;" />
                <input id="off-pin" type="password" maxlength="4" placeholder="4 Haneli PIN"
                       style="padding:6px 8px;border-radius:6px;border:1px solid #334155;background:#0f172a;color:#f8fafc;width:110px;" />
                <button id="off-kaydet-btn" type="button"
                        style="padding:6px 12px;border-radius:6px;border:none;background:#f59e0b;color:#0f172a;font-weight:700;cursor:pointer;">
                    💾 Tampona Kaydet
                </button>
                <button id="off-aktar-btn" type="button"
                        style="padding:6px 12px;border-radius:6px;border:none;background:#10b981;color:#04110c;font-weight:700;cursor:pointer;">
                    🔄 Sisteme Aktar
                </button>
                <button id="off-temizle-btn" type="button"
                        style="padding:6px 10px;border-radius:6px;border:1px solid #475569;background:transparent;color:#cbd5e1;cursor:pointer;">
                    Tamponu Temizle
                </button>
            </div>
            <div id="pdks-offline-mesaj" style="margin-top:6px;color:#fde68a;font-size:12px;"></div>
            <pre id="pdks-offline-liste" style="display:none;margin-top:8px;max-height:110px;overflow:auto;
                 background:#020617;padding:8px;border-radius:6px;font-size:11px;color:#93c5fd;"></pre>
        </div>
        <script>
        (function() {{
            const KEY = "asevi_pdks_offline_queue_{safe_kurum}";
            const durumEl = document.getElementById("pdks-net-durum");
            const sayacEl = document.getElementById("pdks-kuyruk-sayisi");
            const mesajEl = document.getElementById("pdks-offline-mesaj");
            const listeEl = document.getElementById("pdks-offline-liste");

            function kuyrukOku() {{
                try {{
                    return JSON.parse(window.parent.localStorage.getItem(KEY) || "[]");
                }} catch (e) {{
                    return [];
                }}
            }}

            function kuyrukYaz(liste) {{
                try {{
                    window.parent.localStorage.setItem(KEY, JSON.stringify(liste));
                }} catch (e) {{}}
            }}

            function ekraniGuncelle() {{
                const online = navigator.onLine;
                durumEl.textContent = online ? "🟢 Bağlantı Aktif" : "🟠 Çevrimdışı Mod (Tampon Devrede)";
                durumEl.style.color = online ? "#34d399" : "#fbbf24";
                const liste = kuyrukOku();
                sayacEl.textContent = "Tamponda: " + liste.length + " kayıt";
                if (liste.length > 0) {{
                    listeEl.style.display = "block";
                    listeEl.textContent = liste.map((k, i) =>
                        (i + 1) + ". " + k.zaman + " | " + k.personel_id + " | " + k.nokta
                    ).join("\\n");
                }} else {{
                    listeEl.style.display = "none";
                }}
            }}

            document.getElementById("off-kaydet-btn").addEventListener("click", function() {{
                const pid = (document.getElementById("off-pid").value || "").trim();
                const pin = (document.getElementById("off-pin").value || "").trim();
                if (!pid || pin.length !== 4) {{
                    mesajEl.textContent = "Lütfen Personel ID ve 4 haneli PIN girin.";
                    return;
                }}
                const liste = kuyrukOku();
                liste.push({{
                    kurum_kodu: "{safe_kurum}",
                    nokta: "{safe_nokta}",
                    personel_id: pid,
                    pin: pin,
                    zaman: new Date().toISOString().slice(0, 19).replace("T", " ")
                }});
                kuyrukYaz(liste);
                document.getElementById("off-pin").value = "";
                mesajEl.textContent = "✅ Hareket çevrimdışı tampona kaydedildi (" + pid + "). Bağlantı gelince 'Sisteme Aktar' butonuna basın.";
                ekraniGuncelle();
            }});

            document.getElementById("off-aktar-btn").addEventListener("click", function() {{
                if (!navigator.onLine) {{
                    mesajEl.textContent = "⚠️ İnternet bağlantısı yok. Bağlantı geldiğinde tekrar deneyin.";
                    return;
                }}
                const liste = kuyrukOku();
                if (!liste.length) {{
                    mesajEl.textContent = "Aktarılacak bekleyen kayıt bulunmuyor.";
                    return;
                }}
                const params = new URLSearchParams(window.parent.location.search);
                params.set("pdks_off_sync", JSON.stringify(liste));
                kuyrukYaz([]);
                window.parent.location.replace(window.parent.location.pathname + "?" + params.toString());
            }});

            document.getElementById("off-temizle-btn").addEventListener("click", function() {{
                kuyrukYaz([]);
                mesajEl.textContent = "Tampon temizlendi.";
                ekraniGuncelle();
            }});

            window.addEventListener("online", ekraniGuncelle);
            window.addEventListener("offline", ekraniGuncelle);
            ekraniGuncelle();
        }})();
        </script>
        """,
        height=180,
    )


def _kiosk_qr_paneli_render(kurum_kodu: str, nokta: str, yenileme_sn: int) -> None:
    ayarlar = pdks_ayarlarini_getir(kurum_kodu)
    mod = ayarlar.get("calisma_modu", "online_gps")
    temel_url = temel_url_getir(mod)
    token = qr_token_uret(kurum_kodu=kurum_kodu, nokta=nokta, yenileme_saniye=yenileme_sn)
    tam_url = (
        f"{temel_url}/?kurum={quote(kurum_kodu)}"
        f"&pdks_token={quote(token)}&pdks_nokta={quote(nokta)}"
    )

    try:
        from zoneinfo import ZoneInfo

        simdi_ist = datetime.datetime.now(ZoneInfo("Europe/Istanbul"))
    except Exception:
        simdi_ist = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)
    simdi_str = simdi_ist.strftime("%H:%M:%S")
    col_qr, col_bilgi = st.columns([1, 1.3], gap="large")

    with col_qr:
        qr_bytes = qr_gorsel_bytes_uret(tam_url)
        if qr_bytes:
            import base64
            qr_b64 = base64.b64encode(qr_bytes).decode("ascii")
            st.markdown(
                f"""
                <div class="kiosk-qr-card">
                    <img src="data:image/png;base64,{qr_b64}" alt="PDKS QR" style="width:270px;height:270px;border-radius:12px;display:block;margin:0 auto;" />
                    <div class="kiosk-qr-caption">
                        🔄 Son güncelleme: <strong>{simdi_str}</strong> · Her {yenileme_sn} sn'de yenilenir
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.warning("QR görseli için `qrcode[pil]` paketi yüklü değil. Bağlantı adresi aşağıdadır.")

    with col_bilgi:
        st.markdown(
            f"""
            <div class="kiosk-clock-card">
                <span class="kiosk-clock-label">CANLI SAAT</span>
                <span class="kiosk-clock-time">{simdi_str}</span>
            </div>
            <div class="kiosk-info-grid">
                <div class="kiosk-info-item">
                    <div class="kiosk-info-lbl">🏢 Kurum Kodu</div>
                    <div class="kiosk-info-val">{kurum_kodu}</div>
                </div>
                <div class="kiosk-info-item">
                    <div class="kiosk-info-lbl">📍 Okutma Noktası</div>
                    <div class="kiosk-info-val">{nokta}</div>
                </div>
                <div class="kiosk-info-item">
                    <div class="kiosk-info-lbl">⚙️ Çalışma Modu</div>
                    <div class="kiosk-info-val">{PDKS_MODLARI.get(mod, mod)}</div>
                </div>
                <div class="kiosk-info-item">
                    <div class="kiosk-info-lbl">🌐 Erişim Adresi</div>
                    <div class="kiosk-info-val" style="font-size:0.80rem;word-break:break-all;">{temel_url}</div>
                </div>
            </div>
            <div class="kiosk-guide-box">
                📲 <strong>Nasıl Kullanılır?</strong> Personel telefonundan sisteme giriş yapar, bu ekrandaki QR kodu okutarak tek tıkla giriş veya çıkış kaydını tamamlar.
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("🔗 Test / Doğrudan Okutma Bağlantısı"):
            st.code(tam_url, language="text")            
    st.divider()
    with st.expander("🪪 Kartlı Giriş / Çıkış (RFID / NFC Kart Okuyucu)", expanded=True):
        st.caption(
            "Bluetooth veya USB kart okuyucu bağlıyken aşağıdaki kutuya bir kez dokunun. "
            "Personel kartını/anahtarlığını okuttuğunda sistem otomatik Giriş veya Çıkış kaydını oluşturur."
        )
        with st.form(f"kiosk_kart_form_{kurum_kodu}_{nokta}", clear_on_submit=True):
            c_k_in, c_k_btn = st.columns([3, 1.2])
            with c_k_in:
                okunan_kart_uid = st.text_input(
                    "Kart Okutunuz",
                    placeholder="Kartı okuyucuya dokundurun...",
                    label_visibility="collapsed",
                    key=f"kiosk_kart_uid_{kurum_kodu}_{nokta}",
                )
            with c_k_btn:
                kart_gonder = st.form_submit_button(
                    "🪪 Kart İşle",
                    type="primary",
                    use_container_width=True,
                )
            if kart_gonder:
                ok_kart, msg_kart = pdks_kiosk_kart_ile_okutma_isle(
                    kurum_kodu=kurum_kodu,
                    kart_uid=okunan_kart_uid,
                    nokta=nokta,
                )
                if ok_kart:
                    st.success(msg_kart)
                else:
                    st.error(msg_kart)

    with st.expander("🔑 Telefonum Yok / Şarjım Bitti — 4 Haneli PIN ile Giriş/Çıkış", expanded=False):        
        personeller = pdks_aktif_personelleri_getir(kurum_kodu=kurum_kodu)
        if not personeller:
            st.info("PIN ile işlem yapabilmek için aktif personel kaydı bulunamadı.")
        else:
            secenek_etiketleri = [f"{p['ad_soyad']} ({p['id']})" for p in personeller]
            secili_idx = st.selectbox(
                "Personel Seçin",
                options=list(range(len(personeller))),
                format_func=lambda i: secenek_etiketleri[i],
                key=f"kiosk_pin_personel_{kurum_kodu}_{nokta}",
            )
            girilen_pin = st.text_input(
                "4 Haneli Kişisel PIN Kodunuz",
                type="password",
                max_chars=4,
                key=f"kiosk_pin_girdi_{kurum_kodu}_{nokta}",
            )
            st.caption("⚠️ PIN ile yapılan kayıtlar yönetici onayına düşer ve onaylandıktan sonra kesinleşir.")
            if st.button("🔐 PIN ile Giriş / Çıkış Yap (Yönetici Onayına Gönder)", type="primary", key=f"kiosk_pin_btn_{kurum_kodu}_{nokta}"):
                sec_p = personeller[secili_idx]
                ok_pin, msg_pin = pdks_kiosk_pin_ile_okutma_isle(
                    kurum_kodu=kurum_kodu,
                    personel_id=sec_p["id"],
                    personel_adi=sec_p["ad_soyad"],
                    girilen_pin=girilen_pin,
                    nokta=nokta,
                )
                if ok_pin:
                    st.success(msg_pin)
                else:
                    st.error(msg_pin)

    with st.expander("📡 Çevrimdışı Tampon (İnternet Kesintisi Yedek Kuyruğu)", expanded=False):
        st.caption(
            "İnternet kesildiğinde personelin giriş/çıkış hareketi tarayıcı hafızasında güvenle bekletilir. "
            "Bağlantı geri geldiğinde listeden kontrol edip işleyebilirsiniz."
        )
        _kiosk_cevrimdisi_tampon_bileseni_goster(kurum_kodu=kurum_kodu, nokta=nokta)


def pdks_bagimsiz_kiosk_ekrani_goster(varsayilan_kurum: str = "aziziye-asevi") -> None:
    """Bağlantı üzerinden TV/Tablet üzerinde sabitlenen Kiosk QR ekranı."""
    q_kurum = str(st.query_params.get("kurum", "")).strip().lower()
    kurum_kodu = q_kurum or varsayilan_kurum

    st.markdown(
        """
        <style>
        .block-container {
            max-width: 1080px !important;
            padding-top: 2rem !important;
            padding-bottom: 2.5rem !important;
        }
        .kiosk-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
            background: linear-gradient(135deg, rgba(15, 23, 42, 0.92), rgba(30, 41, 59, 0.72));
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 16px;
            padding: 18px 24px;
            margin-bottom: 18px;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
        }
        .kiosk-header-title {
            font-size: 1.55rem;
            font-weight: 800;
            color: #f8fafc;
            letter-spacing: -0.02em;
            margin: 0;
        }
        .kiosk-header-sub {
            font-size: 0.86rem;
            color: #94a3b8;
            margin-top: 4px;
        }
        .kiosk-live-badge {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 6px 13px;
            border-radius: 999px;
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(16, 185, 129, 0.45);
            color: #34d399;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.04em;
        }
        .kiosk-qr-card {
            background: #ffffff;
            border-radius: 20px;
            padding: 20px 18px 14px 18px;
            text-align: center;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.45);
            border: 2px solid rgba(16, 185, 129, 0.35);
            transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        }
        .kiosk-qr-card:hover {
            transform: translateY(-4px);
            border-color: #10b981;
            box-shadow: 0 20px 42px rgba(16, 185, 129, 0.25);
        }
        .kiosk-qr-caption {
            margin-top: 12px;
            font-size: 0.80rem;
            color: #334155;
        }
        .kiosk-clock-card {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.14), rgba(15, 23, 42, 0.90));
            border: 1px solid rgba(16, 185, 129, 0.32);
            border-radius: 14px;
            padding: 14px 20px;
            margin-bottom: 12px;
            transition: transform 0.2s ease, border-color 0.2s ease;
        }
        .kiosk-clock-card:hover {
            transform: translateY(-2px);
            border-color: rgba(16, 185, 129, 0.70);
        }
        .kiosk-clock-label {
            font-size: 0.75rem;
            font-weight: 800;
            letter-spacing: 0.1em;
            color: #34d399;
        }
        .kiosk-clock-time {
            font-size: 2.1rem;
            font-weight: 800;
            font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
            color: #f8fafc;
            letter-spacing: 0.04em;
        }
        .kiosk-info-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin-bottom: 12px;
        }
        .kiosk-info-item {
            background: rgba(15, 23, 42, 0.86);
            border: 1px solid rgba(148, 163, 184, 0.20);
            border-radius: 12px;
            padding: 11px 14px;
            transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease;
        }
        .kiosk-info-item:hover {
            transform: translateY(-2px);
            border-color: rgba(56, 189, 248, 0.55);
            background: rgba(30, 41, 59, 0.92);
        }
        .kiosk-info-lbl {
            font-size: 0.74rem;
            color: #94a3b8;
            font-weight: 600;
            margin-bottom: 3px;
        }
        .kiosk-info-val {
            font-size: 0.90rem;
            color: #f1f5f9;
            font-weight: 700;
        }
        .kiosk-guide-box {
            background: rgba(56, 189, 248, 0.10);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-radius: 12px;
            padding: 11px 14px;
            font-size: 0.84rem;
            color: #e2e8f0;
            line-height: 1.45;
            margin-bottom: 10px;
        }
        div[data-testid="stExpander"] {
            background: rgba(15, 23, 42, 0.78) !important;
            border: 1px solid rgba(148, 163, 184, 0.22) !important;
            border-radius: 12px !important;
            transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
        }
        div[data-testid="stExpander"]:hover {
            border-color: rgba(251, 191, 36, 0.50) !important;
            box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35) !important;
        }
        </style>
        <div class="kiosk-header">
            <div>
                <div class="kiosk-header-title">🖥️ PDKS Kiosk QR Ekranı</div>
                <div class="kiosk-header-sub">Giriş kapısındaki TV, tablet veya bilgisayarda açık bırakılmak için tasarlanmıştır · Sistem verilerine erişim içermez.</div>
            </div>
            <div class="kiosk-live-badge">● CANLI YAYIN</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1.4, 1.4], gap="medium")   
    with c1:
        secilen_kurum = st.text_input("Kurum Kodu", value=kurum_kodu, key="bagimsiz_kiosk_kurum").strip().lower() or varsayilan_kurum

    ayarlar = pdks_ayarlarini_getir(secilen_kurum)
    raw_noktalar = ayarlar.get("okutma_noktalari") or ["Ana Giriş"]
    nokta_listesi: List[str] = []
    for n in raw_noktalar:
        ad = str(n or "").strip()
        if ad and ad not in nokta_listesi:
            nokta_listesi.append(ad)
    if not nokta_listesi:
        nokta_listesi = ["Ana Giriş"]

    with c2:
        nokta = st.selectbox(
            "Okutma Noktası",
            options=nokta_listesi,
            key="bagimsiz_kiosk_nokta_sec",
        )

    yenileme_sn = max(5, min(30, int(ayarlar.get("qr_yenileme_saniye", 10))))

    if hasattr(st, "fragment"):
        @st.fragment(run_every=f"{yenileme_sn}s")
        def _kiosk_canli() -> None:
            _kiosk_qr_paneli_render(kurum_kodu=secilen_kurum, nokta=nokta, yenileme_sn=yenileme_sn)

        _kiosk_canli()
    else:
        _kiosk_qr_paneli_render(kurum_kodu=secilen_kurum, nokta=nokta, yenileme_sn=yenileme_sn)


def pdks_yonetim_paneli_goster(
    kurum_kodu: str = "aziziye-asevi",
    aktif_kullanici_id: str = "",
    aktif_kullanici_adi: str = "",
    personel_listesi: Optional[List[Dict[str, Any]]] = None,
    yonetici_yetkisi: bool = True,
) -> None:
    """Personel & Çalışma Süresi Takibi sayfasının en altında yer alan tam kapsamlı PDKS yönetim paneli."""
    st.markdown("## 🪪 QR Kodlu PDKS (Giriş / Çıkış & Cihaz Yönetimi)")
    if _supabase_istemcisi() is not None:
        st.caption("☁️ Veritabanı Modu: Supabase Bağlantısı Aktif (`pdks_hareketleri`)")
    else:
        hata_detay = str(st.session_state.get("pdks_sb_hata") or "").strip()
        ek_bilgi = f" — {hata_detay}" if hata_detay else ""
        st.caption(f"💾 Veritabanı Modu: Yerel SQLite (Supabase istemcisi bulunamadı{ek_bilgi})")
        
    cihaz_kayitlari = pdks_cihaz_listesi_getir(kurum_kodu)
    bekleyen_sayisi = sum(1 for c in cihaz_kayitlari if c.get("durum") == "cihaz_degisiklik_bekliyor")
    cihaz_sekme_etiketi = (
        f"📱 Cihaz Kilitleri & Onay Talepleri ({bekleyen_sayisi} Bekleyen)"
        if bekleyen_sayisi > 0
        else "📱 Cihaz Kilitleri & Onay Talepleri"
    )

    st.markdown(
        """
        <style>
        /* PDKS panelindeki secondary/primary butonlari kesin olarak kibar ve kompakt yap */
        div[data-testid="stTabs"] div[data-testid="stButton"] > button[kind="secondary"],
        div[data-testid="stTabs"] div[data-testid="stButton"] > button[kind="primary"] {
            min-height: 38px !important;
            height: 38px !important;
            padding: 0 16px !important;
            border-radius: 10px !important;
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            text-align: center !important;
            justify-content: center !important;
            align-items: center !important;
            box-shadow: none !important;
            transition: all 0.18s ease !important;
        }
        div[data-testid="stTabs"] div[data-testid="stButton"] > button[kind="secondary"] p,
        div[data-testid="stTabs"] div[data-testid="stButton"] > button[kind="primary"] p {
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            text-align: center !important;
            white-space: nowrap !important;
            line-height: 1.2 !important;
        }
        div[data-testid="stTabs"] div[data-testid="stButton"] > button[kind="secondary"]:hover {
            transform: translateY(-1px) !important;
            border-color: rgba(56, 189, 248, 0.55) !important;
            background: rgba(30, 41, 59, 0.92) !important;
        }        
        div[data-testid="stTabs"] div[data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(15, 23, 42, 0.65) !important;
            border: 1px solid rgba(148, 163, 184, 0.18) !important;
            border-radius: 12px !important;
            padding: 12px 16px !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    sekme_kiosk, sekme_kayitlar, sekme_cihazlar, sekme_ayar = st.tabs(
        [
            "🖥️ Kiosk QR Ekranı (Canlı)",
            "📋 Günlük Giriş-Çıkış Kayıtları",
            cihaz_sekme_etiketi,
            "⚙️ PDKS Çalışma Modu & Lokasyon Ayarları",
        ]
    )

    ayarlar = pdks_ayarlarini_getir(kurum_kodu)
    yenileme_sn = max(5, min(30, int(ayarlar.get("qr_yenileme_saniye", 10))))

    with sekme_kiosk:
        st.markdown(
            """
            <style>
            .kiosk-qr-card {
                background: #ffffff;
                border-radius: 20px;
                padding: 20px 18px 14px 18px;
                text-align: center;
                box-shadow: 0 14px 34px rgba(0, 0, 0, 0.45);
                border: 2px solid rgba(16, 185, 129, 0.35);
                transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
            }
            .kiosk-qr-card:hover {
                transform: translateY(-4px);
                border-color: #10b981;
                box-shadow: 0 20px 42px rgba(16, 185, 129, 0.25);
            }
            .kiosk-qr-caption {
                margin-top: 12px;
                font-size: 0.80rem;
                color: #334155;
            }
            .kiosk-clock-card {
                display: flex;
                align-items: baseline;
                justify-content: space-between;
                background: linear-gradient(135deg, rgba(16, 185, 129, 0.14), rgba(15, 23, 42, 0.90));
                border: 1px solid rgba(16, 185, 129, 0.32);
                border-radius: 14px;
                padding: 14px 20px;
                margin-bottom: 12px;
                transition: transform 0.2s ease, border-color 0.2s ease;
            }
            .kiosk-clock-card:hover {
                transform: translateY(-2px);
                border-color: rgba(16, 185, 129, 0.70);
            }
            .kiosk-clock-label {
                font-size: 0.75rem;
                font-weight: 800;
                letter-spacing: 0.1em;
                color: #34d399;
            }
            .kiosk-clock-time {
                font-size: 2.1rem;
                font-weight: 800;
                font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
                color: #f8fafc;
                letter-spacing: 0.04em;
            }
            .kiosk-info-grid {
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 10px;
                margin-bottom: 12px;
            }
            .kiosk-info-item {
                background: rgba(15, 23, 42, 0.86);
                border: 1px solid rgba(148, 163, 184, 0.20);
                border-radius: 12px;
                padding: 11px 14px;
                transition: transform 0.2s ease, border-color 0.2s ease, background 0.2s ease;
            }
            .kiosk-info-item:hover {
                transform: translateY(-2px);
                border-color: rgba(56, 189, 248, 0.55);
                background: rgba(30, 41, 59, 0.92);
            }
            .kiosk-info-lbl {
                font-size: 0.74rem;
                color: #94a3b8;
                font-weight: 600;
                margin-bottom: 3px;
            }
            .kiosk-info-val {
                font-size: 0.90rem;
                color: #f1f5f9;
                font-weight: 700;
            }
            .kiosk-guide-box {
                background: rgba(56, 189, 248, 0.10);
                border: 1px solid rgba(56, 189, 248, 0.28);
                border-radius: 12px;
                padding: 11px 14px;
                font-size: 0.84rem;
                color: #e2e8f0;
                line-height: 1.45;
                margin-bottom: 10px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        if yonetici_yetkisi:
            nokta_listesi = _kiosk_okutma_noktalari_yonetimi_goster(
                kurum_kodu=kurum_kodu,
                ayarlar=ayarlar,
                key_prefix="yonetim_kiosk",
            )
        else:
            raw_noktalar = ayarlar.get("okutma_noktalari") or ["Ana Giriş"]
            nokta_listesi = [str(n).strip() for n in raw_noktalar if str(n or "").strip()] or ["Ana Giriş"]
        
        nokta = st.selectbox("Okutma Noktası", options=nokta_listesi, key="pdks_kiosk_nokta_sec")
        kiosk_url = f"{temel_url_getir(ayarlar.get('calisma_modu', 'online_gps'))}/?pdks_kiosk=1&kurum={quote(kurum_kodu)}"        
        st.caption(f"💡 TV/Tablet üzerinde giriş yapmadan tam ekran Kiosk açmak için tarayıcıda şu adresi sabitleyin: `{kiosk_url}`")
        if hasattr(st, "fragment"):
            @st.fragment(run_every=f"{yenileme_sn}s")
            def _canli_qr_fragment() -> None:
                _kiosk_qr_paneli_render(kurum_kodu=kurum_kodu, nokta=nokta, yenileme_sn=yenileme_sn)

            _canli_qr_fragment()
        else:
            _kiosk_qr_paneli_render(kurum_kodu=kurum_kodu, nokta=nokta, yenileme_sn=yenileme_sn)

    with sekme_kayitlar:
        if yonetici_yetkisi:
            bekleyen_pinler = [
                k for k in pdks_pin_onay_kuyrugu_getir(kurum_kodu)
                if str(k.get("onay_durumu", "")).startswith("Onay Bekliyor")
            ]
            if bekleyen_pinler:
                with st.expander(f"⏳ PIN ile Yapılan Onay Bekleyen Hareketler ({len(bekleyen_pinler)})", expanded=True):
                    for idx, pk in enumerate(bekleyen_pinler):
                        c_bilgi, c_onay, c_red = st.columns([3, 1, 1])
                        with c_bilgi:
                            st.markdown(
                                f"**{pk.get('personel_adi')}** (`{pk.get('personel_id')}`) — "
                                f"`{pk.get('tarih')} {pk.get('saat')}` • **{pk.get('islem_tipi')}** • `{pk.get('okutma_noktasi')}`"
                            )
                        with c_onay:
                            if st.button("✅ Onayla", key=f"pin_onayla_{pk.get('talep_id')}_{idx}", type="primary", use_container_width=True):
                                ok_a, msg_a = pdks_pin_kaydi_onayla_veya_reddet(
                                    kurum_kodu=kurum_kodu,
                                    talep_id=str(pk.get("talep_id")),
                                    onaylandi=True,
                                    onaylayan_kullanici=aktif_kullanici_id or "admin",
                                )
                                if ok_a:
                                    st.success(msg_a)
                                    st.rerun()
                                else:
                                    st.error(msg_a)
                        with c_red:
                            if st.button("❌ Reddet", key=f"pin_reddet_{pk.get('talep_id')}_{idx}", use_container_width=True):
                                ok_r, msg_r = pdks_pin_kaydi_onayla_veya_reddet(
                                    kurum_kodu=kurum_kodu,
                                    talep_id=str(pk.get("talep_id")),
                                    onaylandi=False,
                                    onaylayan_kullanici=aktif_kullanici_id or "admin",
                                )
                                if ok_r:
                                    st.warning(msg_r)
                                    st.rerun()
                                else:
                                    st.error(msg_r)
        filtre_tipi = st.radio(
            "Filtre Seçeneği",
            options=["Tek Tarih", "Tarih Aralığı", "Tüm Zamanlar"],
            horizontal=True,
            key="pdks_rapor_filtre_tipi",
        )

        bugun = datetime.date.today()
        if filtre_tipi == "Tek Tarih":
            secilen_tarih = st.date_input(
                "Tarih Seçin",
                value=bugun,
                key="pdks_rapor_tek_tarih",
            )
            bas_iso = secilen_tarih.strftime("%Y-%m-%d")
            bit_iso = bas_iso
            rapor_etiketi = secilen_tarih.strftime("%d.%m.%Y")
            dosya_eki = secilen_tarih.strftime("%Y_%m_%d")
        elif filtre_tipi == "Tarih Aralığı":
            c_t1, c_t2 = st.columns(2)
            with c_t1:
                bas_tarih = st.date_input(
                    "Başlangıç Tarihi",
                    value=bugun.replace(day=1),
                    key="pdks_rapor_bas_tarih",
                )
            with c_t2:
                bit_tarih = st.date_input(
                    "Bitiş Tarihi",
                    value=bugun,
                    key="pdks_rapor_bit_tarih",
                )
            if bas_tarih > bit_tarih:
                bas_tarih, bit_tarih = bit_tarih, bas_tarih
            bas_iso = bas_tarih.strftime("%Y-%m-%d")
            bit_iso = bit_tarih.strftime("%Y-%m-%d")
            rapor_etiketi = f"{bas_tarih.strftime('%d.%m.%Y')} - {bit_tarih.strftime('%d.%m.%Y')}"
            dosya_eki = f"{bas_tarih.strftime('%Y_%m_%d')}_{bit_tarih.strftime('%Y_%m_%d')}"
        else:
            bas_iso = None
            bit_iso = None
            rapor_etiketi = "Tüm Zamanlar"
            dosya_eki = "tum_zamanlar"

        kayitlar = pdks_kayitlari_filtreli_getir(
            kurum_kodu=kurum_kodu,
            baslangic_tarihi=bas_iso,
            bitis_tarihi=bit_iso,
        )

        gosterilecek_kolonlar = [
            "tarih",
            "personel_id",
            "personel_adi",
            "giris_saati",
            "cikis_saati",
            "toplam_dakika",
            "dogrulama_tipi",
            "konum_bilgisi",
            "okutma_noktasi",
        ]

        if not kayitlar:
            st.info(f"Seçilen dönem ({rapor_etiketi}) için henüz PDKS giriş/çıkış kaydı bulunmuyor.")
            df_export = pd.DataFrame(columns=gosterilecek_kolonlar)
        else:
            df = pd.DataFrame(kayitlar)
            mevcut_kolonlar = [k for k in gosterilecek_kolonlar if k in df.columns]
            df_export = df[mevcut_kolonlar]
            st.dataframe(df_export, use_container_width=True, hide_index=True)

        excel_tampon = io.BytesIO()
        with pd.ExcelWriter(excel_tampon, engine="openpyxl") as writer:
            df_export.to_excel(writer, index=False, sheet_name="PDKS_Kayitlari")

        pdf_bytes = _pdks_kayitlari_pdf_bytes_uret(
            kurum_kodu=kurum_kodu,
            tarih_str=rapor_etiketi,
            satirlar=kayitlar or [],
        )

        col_xl, col_pdf = st.columns(2)
        with col_xl:
            st.download_button(
                label="📥 Excel (.xlsx) Olarak Dışa Aktar",
                data=excel_tampon.getvalue(),
                file_name=f"pdks_kayitlari_{dosya_eki}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key="pdks_excel_indir_btn",
            )
        with col_pdf:
            if pdf_bytes:
                st.download_button(
                    label="📄 PDF (.pdf) Olarak Dışa Aktar",
                    data=pdf_bytes,
                    file_name=f"pdks_kayitlari_{dosya_eki}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="pdks_pdf_indir_btn",
                )
            else:
                st.warning("PDF çıktısı için terminalde `pip install fpdf2` çalıştırın.")

        st.divider()
        st.markdown("### 📊 Otomatik Puantaj Özeti")
        c_m1, c_m2, c_m3 = st.columns(3)
        with c_m1:
            gunluk_saat = st.number_input(
                "Günlük Standart Mesai (Saat)",
                min_value=1.0,
                max_value=16.0,
                value=8.0,
                step=0.5,
                key="pdks_puantaj_gunluk_saat",
            )
        with c_m2:
            fazla_carpani = st.number_input(
                "Fazla Mesai Çarpanı",
                min_value=1.0,
                max_value=3.0,
                value=1.5,
                step=0.25,
                key="pdks_puantaj_fazla_carpani",
            )
        with c_m3:
            gv_yuzde = st.number_input(
                "Tahmini Gelir Vergisi (%)",
                min_value=0.0,
                max_value=40.0,
                value=15.0,
                step=1.0,
                key="pdks_puantaj_gv_orani",
            )

        ucret_haritasi = pdks_ucret_haritasi_getir(kurum_kodu)
        if yonetici_yetkisi:
            with st.expander("💰 Personel Bazlı Saatlik Ücret Tanımları (Opsiyonel)", expanded=False):
                aktif_p_ucret = pdks_aktif_personelleri_getir(
                    kurum_kodu=kurum_kodu,
                    session_personeller=personel_listesi,
                )
                if not aktif_p_ucret:
                    st.info("Aktif personel kaydı bulunamadı.")
                else:
                    yeni_ucret_map: Dict[str, Dict[str, float]] = {}
                    for idx, p in enumerate(aktif_p_ucret):
                        pid = str(p["id"]).strip()
                        mevcut_u = ucret_haritasi.get(pid, {})
                        c_u_ad, c_u_val = st.columns([2.2, 1.3])
                        with c_u_ad:
                            st.markdown(f"**{p['ad_soyad']}** (`{pid}`)")
                        with c_u_val:
                            val = st.number_input(
                                "Saatlik Ücret (₺)",
                                min_value=0.0,
                                value=float(mevcut_u.get("saatlik_ucret", 0.0) or 0.0),
                                step=10.0,
                                key=f"pdks_ucret_{kurum_kodu}_{pid}_{idx}",
                            )
                            yeni_ucret_map[pid] = {
                                "saatlik_ucret": val,
                                "fazla_carpani": fazla_carpani,
                            }
                    if st.button("💾 Ücret Tanımlarını Kaydet", key=f"pdks_ucret_kaydet_{kurum_kodu}"):
                        ok_u, msg_u = pdks_ucret_haritasi_kaydet(kurum_kodu, yeni_ucret_map)
                        if ok_u:
                            st.success(msg_u)
                            st.rerun()
                        else:
                            st.error(msg_u)

        puantaj_ozet = pdks_puantaj_ozeti_hesapla(
            kayitlar=kayitlar,
            gunluk_mesai_dakika=int(round(gunluk_saat * 60)),
            ucret_haritasi=ucret_haritasi,
            varsayilan_fazla_carpani=fazla_carpani,
            gelir_vergisi_orani=gv_yuzde / 100.0,
        )
        if puantaj_ozet:
            df_puantaj = pd.DataFrame(puantaj_ozet)
            st.dataframe(df_puantaj, use_container_width=True, hide_index=True)

            puantaj_tampon = io.BytesIO()
            with pd.ExcelWriter(puantaj_tampon, engine="openpyxl") as writer:
                df_puantaj.to_excel(writer, index=False, sheet_name="Puantaj_Ozeti")
            puantaj_pdf_bytes = _pdks_puantaj_pdf_bytes_uret(
                kurum_kodu=kurum_kodu,
                donem_etiketi=rapor_etiketi,
                satirlar=puantaj_ozet,
            )
            c_p_xl, c_p_pdf = st.columns(2)
            with c_p_xl:
                st.download_button(
                    label="📥 Puantaj Özetini Excel (.xlsx) İndir",
                    data=puantaj_tampon.getvalue(),
                    file_name=f"pdks_puantaj_{dosya_eki}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                    key="pdks_puantaj_excel_indir_btn",
                )
            with c_p_pdf:
                if puantaj_pdf_bytes:
                    st.download_button(
                        label="📄 Puantaj Özetini PDF (.pdf) İndir",
                        data=puantaj_pdf_bytes,
                        file_name=f"pdks_puantaj_{dosya_eki}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key="pdks_puantaj_pdf_indir_btn",
                    )
                else:
                    st.warning("PDF çıktısı için terminalde `pip install fpdf2` çalıştırın.")
                    
    with sekme_cihazlar:
        
        if not yonetici_yetkisi:
            st.warning("Cihaz kilitlerini ve değişiklik taleplerini yalnızca kurum yöneticisi yönetebilir.")
        else:
            st.caption(
                "Her personel ilk QR okuttuğunda kendi telefonuna kilitlenir. Farklı bir telefondan giriş yapıp "
                "okutma denerse talep buraya düşer; onayladığınızda yeni cihaz aktif olur."
            )
            if not cihaz_kayitlari:
                st.info("Henüz cihaz kilidi oluşturulmuş personel kaydı bulunmuyor.")
            else:
                for idx, c in enumerate(cihaz_kayitlari):
                    k_ad = str(c.get("kullanici_adi", ""))
                    p_ad = str(c.get("personel_adi") or k_ad)
                    durum = str(c.get("durum", "aktif"))
                    with st.container(border=True):
                        col_info, col_act = st.columns([2.4, 1])
                        with col_info:
                            if durum == "cihaz_degisiklik_bekliyor":
                                st.markdown(f"🟠 **{p_ad}** (`{k_ad}`) — **YENİ CİHAZ ONAYI BEKLİYOR**")
                                st.caption(
                                    f"Mevcut Cihaz: `{c.get('kayitli_cihaz_bilgisi', '-')}` ({c.get('kayit_zamani', '-')})\n\n"
                                    f"Talep Edilen Yeni Cihaz: `{c.get('bekleyen_cihaz_bilgisi', '-')}` ({c.get('talep_zamani', '-')})"
                                )
                            else:
                                st.markdown(f"🟢 **{p_ad}** (`{k_ad}`) — Aktif Cihaz Kilitli")
                                st.caption(
                                    f"Kayıtlı Cihaz: `{c.get('kayitli_cihaz_bilgisi', '-')}`  |  "
                                    f"Kayıt Tarihi: {c.get('kayit_zamani', '-')}"
                                )
                        with col_act:
                            if durum == "cihaz_degisiklik_bekliyor":
                                if st.button("✅ Yeni Cihazı Onayla", key=f"cihaz_onay_{k_ad}_{idx}", type="primary", use_container_width=True):
                                    ok_o, msg_o = pdks_cihaz_degisikligi_onayla(kurum_kodu, k_ad)
                                    if ok_o:
                                        st.success(msg_o)
                                        st.rerun()
                                    else:
                                        st.error(msg_o)
                            if st.button("🔄 Cihaz Kilidini Sıfırla", key=f"cihaz_sifirla_{k_ad}_{idx}", use_container_width=True):
                                ok_s, msg_s = pdks_cihaz_kilidi_sifirla(kurum_kodu, k_ad)
                                if ok_s:
                                    st.success(msg_s)
                                    st.rerun()

    with sekme_ayar:
        if not yonetici_yetkisi:
            st.warning("Bu ayarları yalnızca kurum yöneticisi değiştirebilir.")
            return

        mod_anahtarlari = list(PDKS_MODLARI.keys())
        mevcut_mod = ayarlar.get("calisma_modu", "online_gps")
        mod_indeks = mod_anahtarlari.index(mevcut_mod) if mevcut_mod in mod_anahtarlari else 0

        secilen_mod = st.selectbox(
            "Kurum PDKS Çalışma Modu",
            options=mod_anahtarlari,
            index=mod_indeks,
            format_func=lambda k: PDKS_MODLARI[k],
            key="pdks_ayar_mod_sec",
        )

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            yeni_yenileme = st.number_input(
                "QR Yenileme Süresi (Saniye)",
                min_value=5,
                max_value=30,
                value=int(ayarlar.get("qr_yenileme_saniye", 10)),
                step=1,
                key="pdks_ayar_yenileme",
            )
        with col_b:
            yeni_enlem = st.number_input(
                "Kurum Merkez Enlem (Online GPS Modu)",
                value=float(ayarlar.get("merkez_enlem", 0.0)),
                format="%.6f",
                key="pdks_ayar_enlem",
            )
        with col_c:
            yeni_boylam = st.number_input(
                "Kurum Merkez Boylam (Online GPS Modu)",
                value=float(ayarlar.get("merkez_boylam", 0.0)),
                format="%.6f",
                key="pdks_ayar_boylam",
            )

        col_d, col_e = st.columns(2)
        with col_d:
            yeni_yaricap = st.number_input(
                "İzinli GPS Yarıçapı (Metre)",
                min_value=20,
                max_value=5000,
                value=int(ayarlar.get("izinli_yaricap_metre", 150)),
                step=10,
                key="pdks_ayar_yaricap",
            )
        with col_e:
            yeni_ag_oneki = st.text_input(
                "İzinli Yerel Ağ IP Öneki (Yerel / Kapalı Devre Modu)",
                value=str(ayarlar.get("yerel_ag_oneki", "192.168.")),
                help="Örn: 192.168. veya 10.0.",
                key="pdks_ayar_ag",
            )

        if st.button("💾 PDKS Ayarlarını Kaydet", type="primary"):
            ok, msg = pdks_ayarlarini_kaydet(
                kurum_kodu=kurum_kodu,
                ayarlar={
                    "calisma_modu": secilen_mod,
                    "merkez_enlem": yeni_enlem,
                    "merkez_boylam": yeni_boylam,
                    "izinli_yaricap_metre": yeni_yaricap,
                    "yerel_ag_oneki": yeni_ag_oneki,
                    "qr_yenileme_saniye": yeni_yenileme,
                },
            )
            if ok:
                st.success(msg)
            else:
                st.error(msg)

        st.divider()
        with st.expander("🔑 Personel 4 Haneli PIN Kodları (Görüntüle / Ata / Düzenle)", expanded=True):
            aktif_personeller = pdks_aktif_personelleri_getir(
                kurum_kodu=kurum_kodu,
                session_personeller=personel_listesi,
            )
            pin_haritasi = pdks_pin_haritasi_getir(kurum_kodu=kurum_kodu)

            if not aktif_personeller:
                st.info("PIN tanımlanacak aktif personel kaydı bulunamadı.")
            else:
                st.caption(
                    "Personelin 4 haneli PIN kodunu buradan görebilir veya değiştirebilirsiniz. "
                    "Boş bırakılan personeller ilk PIN denemesinde otomatik 4 haneli kod alır; "
                    "buradan özel 4 haneli PIN atayıp kaydettiğinizde o kod geçerli olur."
                )
                guncel_pinler: Dict[str, str] = {}
                for idx, p in enumerate(aktif_personeller):
                    pid = str(p["id"]).strip()
                    pad = str(p["ad_soyad"]).strip()
                    kayitli_pin = str(pin_haritasi.get(pid) or "").strip()

                    col_p_ad, col_p_pin, col_p_durum = st.columns([2.2, 1.3, 1.5])
                    with col_p_ad:
                        st.markdown(f"**{pad}** (`{pid}`)")
                        if p.get("gorev"):
                            st.caption(p["gorev"])
                    with col_p_pin:
                        yeni_pin = st.text_input(
                            "4 Haneli PIN",
                            value=kayitli_pin,
                            max_chars=4,
                            placeholder="Örn: 1234",
                            label_visibility="collapsed",
                            key=f"admin_pin_in_{kurum_kodu}_{pid}_{idx}",
                        ).strip()
                        guncel_pinler[pid] = yeni_pin
                    with col_p_durum:
                        if kayitli_pin:
                            st.markdown(f"Kayıtlı PIN: **`{kayitli_pin}`**")
                        else:
                            st.caption("Henüz atanmadı (otomatik üretilir)")

                if st.button("💾 Personel PIN Kodlarını Kaydet", type="primary", key=f"admin_pin_kaydet_btn_{kurum_kodu}"):
                    kaydedilecek: Dict[str, str] = {}
                    for pid, p_val in guncel_pinler.items():
                        if p_val:
                            kaydedilecek[pid] = p_val
                        elif pin_haritasi.get(pid):
                            kaydedilecek[pid] = str(pin_haritasi[pid]).strip()

                    ok_p, msg_p = pdks_pin_kaydet(kurum_kodu=kurum_kodu, pin_haritasi=kaydedilecek)
                    if ok_p:
                        st.success(msg_p)
                        st.rerun()
                    else:
                        st.error(msg_p)

        with st.expander("🪪 Personel Kart (RFID / NFC) Tanımlama (Görüntüle / Ata / Sil)", expanded=False):
            aktif_p_kart = pdks_aktif_personelleri_getir(
                kurum_kodu=kurum_kodu,
                session_personeller=personel_listesi,
            )
            kart_haritasi = pdks_kart_haritasi_getir(kurum_kodu=kurum_kodu)

            if not aktif_p_kart:
                st.info("Kart tanımlanacak aktif personel kaydı bulunamadı.")
            else:
                st.caption(
                    "Kartı tanımlamak için ilgili personelin kutusuna tıklayıp boş kartı okuyucuya dokundurun "
                    "(veya kart üzerindeki numarayı elle yazın) ve alttaki **Kart Tanımlarını Kaydet** butonuna basın."
                )
                guncel_kartlar: Dict[str, str] = {}
                for idx, p in enumerate(aktif_p_kart):
                    pid = str(p["id"]).strip()
                    pad = str(p["ad_soyad"]).strip()
                    kayitli_uid = str(kart_haritasi.get(pid) or "").strip()

                    col_k_ad, col_k_uid, col_k_durum = st.columns([2.2, 1.5, 1.3])
                    with col_k_ad:
                        st.markdown(f"**{pad}** (`{pid}`)")
                        if p.get("gorev"):
                            st.caption(p["gorev"])
                    with col_k_uid:
                        yeni_uid = st.text_input(
                            "Kart UID",
                            value=kayitli_uid,
                            placeholder="Kartı okutun veya yazın",
                            label_visibility="collapsed",
                            key=f"admin_kart_in_{kurum_kodu}_{pid}_{idx}",
                        ).strip().upper()
                        guncel_kartlar[pid] = yeni_uid
                    with col_k_durum:
                        if kayitli_uid:
                            st.markdown(f"Kayıtlı: **`{kayitli_uid}`**")
                        else:
                            st.caption("Kart atanmadı")

                if st.button("💾 Personel Kart Tanımlarını Kaydet", type="primary", key=f"admin_kart_kaydet_btn_{kurum_kodu}"):
                    ok_k, msg_k = pdks_kart_kaydet(kurum_kodu=kurum_kodu, kart_haritasi=guncel_kartlar)
                    if ok_k:
                        st.success(msg_k)
                        st.rerun()
                    else:
                        st.error(msg_k)
