import smtplib
import ssl
import urllib.parse
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from src.ui_kartlar import (
    bolum_basligi_goster,
    kpi_satiri_goster,
    sayfa_ust_banner_goster,
)


def _tr_para(tutar: float) -> str:
    try:
        val = float(tutar or 0.0)
    except Exception:
        val = 0.0
    s = f"{val:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


def gun_sonu_ozet_verisi_hazirla(st, simdi_tr_str, kurum_adi: str = "AZİZİYE AŞEVİ") -> dict:
    bugun_iso = simdi_tr_str("%Y-%m-%d")
    bugun_gosterim = simdi_tr_str("%d.%m.%Y")
    saat_gosterim = simdi_tr_str("%H:%M")

    # 1. Üretim Verileri
    uretimler = [
        u for u in st.session_state.get("yemek_uretim_arsivi", [])
        if isinstance(u, dict) and str(u.get("tarih", "")).startswith(bugun_iso)
    ]
    toplam_porsiyon = sum(int(u.get("porsiyon") or u.get("kisi_sayisi") or 0) for u in uretimler)
    toplam_uretim_maliyet = sum(float(u.get("toplam_maliyet") or u.get("maliyet") or 0.0) for u in uretimler)
    yemek_isimleri = list(dict.fromkeys(str(u.get("yemek_adi") or "").strip() for u in uretimler if u.get("yemek_adi")))

    # 2. Dağıtım & Sefer Verileri
    aktif_haneler = [
        h for h in st.session_state.get("ihtiyac_sahipleri", [])
        if isinstance(h, dict) and h.get("aktif", True)
    ]
    toplam_birey = sum(int(h.get("birey_sayisi") or 1) for h in aktif_haneler)

    bugun_seferler = [
        s for s in st.session_state.get("arac_seferleri", [])
        if isinstance(s, dict) and str(s.get("tarih", "")).startswith(bugun_iso)
    ]
    tamamlanan_sefer = sum(
        1 for s in bugun_seferler if "tamam" in str(s.get("durum", "")).lower()
    )

    # 3. Bağış & Fatura Girişleri
    bugun_bagislar = [
        b for b in st.session_state.get("bagis_kayitlari", [])
        if isinstance(b, dict) and str(b.get("tarih", "")).startswith(bugun_iso)
    ]
    bugun_bagis_tutar = sum(float(b.get("toplam_deger") or b.get("tutar") or 0.0) for b in bugun_bagislar)

    bugun_faturalar = [
        f for f in st.session_state.get("alis_faturalari", [])
        if isinstance(f, dict) and str(f.get("tarih", "")).startswith(bugun_iso)
    ]
    bugun_fatura_tutar = sum(float(f.get("genel_toplam") or f.get("toplam_tutar") or 0.0) for f in bugun_faturalar)

    # 4. Kritik Stoklar
    stok_listesi = [s for s in st.session_state.get("stok_listesi", []) if isinstance(s, dict)]
    kritik_stoklar = [
        s for s in stok_listesi
        if float(s.get("miktar") or 0.0) <= float(s.get("kritik_seviye") or 0.0)
    ]

    # 5. Gıda Güvenliği (Şahit Numune & Sıcaklık)
    gg_veri = st.session_state.get("gida_guvenligi_veri", {})
    bugun_numuneler = [
        n for n in gg_veri.get("sahit_numuneler", [])
        if isinstance(n, dict) and str(n.get("alim_zamani", "")).startswith(bugun_iso)
    ]
    bugun_sicakliklar = [
        s for s in gg_veri.get("sicaklik_loglari", [])
        if isinstance(s, dict) and str(s.get("tarih_saat", "")).startswith(bugun_iso)
    ]
    limit_disi_sicaklik = sum(1 for s in bugun_sicakliklar if s.get("limit_disi"))

    # Kapanış Kontrol Maddeleri
    kontrol_maddeleri = [
        ("Günlük yemek üretimi sisteme işlendi", len(uretimler) > 0),
        ("72 saatlik şahit numune kaydı alındı", len(bugun_numuneler) > 0),
        ("Soğuk hava / benmari sıcaklık ölçümü yapıldı", len(bugun_sicakliklar) > 0 and limit_disi_sicaklik == 0),
        ("Günlük araç seferleri tamamlandı", len(bugun_seferler) == 0 or tamamlanan_sefer == len(bugun_seferler)),
    ]

    kritik_ozet_satiri = (
        ", ".join(f"{k.get('ad')} ({k.get('miktar')} {k.get('birim', '')})" for k in kritik_stoklar[:5])
        if kritik_stoklar
        else "Yok (Tüm stoklar yeterli)"
    )

    mesaj_metni = (
        f"*{kurum_adi} - GÜN SONU OPERASYON ÖZETİ*\n"
        f"📅 Tarih: {bugun_gosterim} | 🕒 Saat: {saat_gosterim}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🍲 *ÜRETİM & MUTFAK*\n"
        f"• Menü: {', '.join(yemek_isimleri) if yemek_isimleri else 'Bugün üretim kaydı girilmedi'}\n"
        f"• Toplam Üretim: {toplam_porsiyon} Porsiyon\n"
        f"• Üretim Maliyeti: {_tr_para(toplam_uretim_maliyet)}\n\n"
        f"🚚 *DAĞITIM & HANE*\n"
        f"• Aktif Hane / Kişi: {len(aktif_haneler)} Hane ({toplam_birey} Kişi)\n"
        f"• Bugünkü Seferler: {tamamlanan_sefer}/{len(bugun_seferler)} Tamamlandı\n\n"
        f"💰 *GÜNLÜK GİRİŞLER*\n"
        f"• Bağış Girişi: {len(bugun_bagislar)} işlem ({_tr_para(bugun_bagis_tutar)})\n"
        f"• Satın Alma Faturası: {len(bugun_faturalar)} işlem ({_tr_para(bugun_fatura_tutar)})\n\n"
        f"🧪 *GIDA GÜVENLİĞİ & STOK*\n"
        f"• Şahit Numune: {len(bugun_numuneler)} adet alındı\n"
        f"• Dolap Sıcaklık Ölçümü: {len(bugun_sicakliklar)} ölçüm ({limit_disi_sicaklik} limit dışı)\n"
        f"• Kritik Stok Uyarısı ({len(kritik_stoklar)}): {kritik_ozet_satiri}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Raporlayan: {str(st.session_state.get('aktif_kullanici', '')).upper()}"
    )

    return {
        "bugun_gosterim": bugun_gosterim,
        "toplam_porsiyon": toplam_porsiyon,
        "toplam_uretim_maliyet": toplam_uretim_maliyet,
        "aktif_hane": len(aktif_haneler),
        "toplam_birey": toplam_birey,
        "bugun_bagis_tutar": bugun_bagis_tutar,
        "bugun_fatura_tutar": bugun_fatura_tutar,
        "kritik_stok_sayisi": len(kritik_stoklar),
        "kontrol_maddeleri": kontrol_maddeleri,
        "mesaj_metni": mesaj_metni,
    }


def aksam_kapanis_ozeti_sayfasi(
    st,
    simdi_tr_str,
    kurum_adi: str = "AZİZİYE AŞEVİ",
    eposta_gonder_fn=None,
):
    sayfa_ust_banner_goster(
        st,
        "rapor",
        "Gün Sonu Yönetici Kapanış Özeti & WhatsApp / E-Posta Bildirimi",
        "Günlük üretim, dağıtım, bağış ve gıda güvenliği özetini tek tıkla yöneticiye iletin",
        tema="mor",
    )

    ozet = gun_sonu_ozet_verisi_hazirla(st, simdi_tr_str, kurum_adi=kurum_adi)

    kpi_satiri_goster(
        st,
        [
            ("mutfak", "Bugünkü Üretim", f"{ozet['toplam_porsiyon']} Porsiyon", _tr_para(ozet["toplam_uretim_maliyet"]), "#10b981"),
            ("kisi", "Aktif Hane / Kişi", f"{ozet['aktif_hane']} Hane", f"Toplam {ozet['toplam_birey']} ihtiyaç sahibi", "#38bdf8"),
            ("bagis", "Bugünkü Bağış", _tr_para(ozet["bugun_bagis_tutar"]), "Gün içi makbuzlu bağış girişi", "#a855f7"),
            ("uyari", "Kritik Stok Kalemi", ozet["kritik_stok_sayisi"], "Kritik eşik altındaki ürün", "#ef4444" if ozet["kritik_stok_sayisi"] > 0 else "#10b981"),
        ],
    )

    col_sol, col_sag = st.columns([1, 1.35])

    with col_sol:
        bolum_basligi_goster(
            st,
            "liste",
            "Gün Sonu Operasyon Kontrol Listesi",
            "Mutfak ve depo kapanışı öncesi otomatik doğrulama",
            vurgu_renk="#10b981",
        )
        for madde, tamam in ozet["kontrol_maddeleri"]:
            if tamam:
                st.success(f"✅ {madde}")
            else:
                st.warning(f"⏳ {madde}")

        st.markdown("---")
        bolum_basligi_goster(
            st,
            "rapor",
            "Yöneticiye E-Posta ile Gönder",
            "Kayıtlı SMTP ayarları üzerinden gün sonu raporunu iletir",
            vurgu_renk="#a855f7",
        )
        alici_eposta = st.text_input(
            "Yönetici / Vakıf Müdürü E-Posta Adresi",
            placeholder="ornek@kurum.gov.tr",
            key="aksam_ozet_eposta_alici",
        ).strip()
        if st.button("📧 Gün Sonu Özetini E-Posta Gönder", type="primary", key="btn_aksam_eposta_gonder"):
            if not alici_eposta or "@" not in alici_eposta:
                st.error("⚠️ Lütfen geçerli bir yönetici e-posta adresi girin.")
            else:
                konu = f"{kurum_adi} - Gün Sonu Operasyon Özeti ({ozet['bugun_gosterim']})"
                govde_html = (
                    "<div style='background:#040711;color:#f8fafc;padding:20px;border-radius:10px;font-family:Segoe UI,Arial,sans-serif;'>"
                    f"<pre style='white-space:pre-wrap;font-family:inherit;font-size:14px;line-height:1.5;color:#e2e8f0;'>{duzenlenmis_mesaj if 'duzenlenmis_mesaj' in locals() else ozet['mesaj_metni']}</pre>"
                    "</div>"
                )
                if callable(eposta_gonder_fn):
                    sonuc = eposta_gonder_fn(alici_eposta, konu, govde_html)
                    if isinstance(sonuc, tuple):
                        basari, mesaj = sonuc[0], sonuc[1]
                    else:
                        basari, mesaj = bool(sonuc), ""
                else:
                    # Doğrudan st.secrets veya oturum SMTP ayarlarından gönder
                    smtp_cfg = st.secrets.get("smtp", {}) if hasattr(st, "secrets") else {}
                    kurum_ayar = st.session_state.get("kurum_ayarlari", {}) or {}
                    host = smtp_cfg.get("host") or smtp_cfg.get("server") or kurum_ayar.get("smtp_host") or "smtp.gmail.com"
                    port = int(smtp_cfg.get("port") or kurum_ayar.get("smtp_port") or 587)
                    gonderen = (
                        smtp_cfg.get("user")
                        or smtp_cfg.get("email")
                        or smtp_cfg.get("username")
                        or kurum_ayar.get("smtp_email")
                        or ""
                    )
                    sifre = (
                        smtp_cfg.get("password")
                        or smtp_cfg.get("pass")
                        or kurum_ayar.get("smtp_sifre")
                        or ""
                    )
                    if not gonderen or not sifre:
                        basari, mesaj = False, "SMTP gönderici e-posta veya uygulama şifresi (.streamlit/secrets.toml) tanımlı değil."
                    else:
                        try:
                            msg = MIMEMultipart("alternative")
                            msg["Subject"] = konu
                            msg["From"] = f"{kurum_adi} <{gonderen}>"
                            msg["To"] = alici_eposta
                            msg.attach(MIMEText(govde_html, "html", "utf-8"))
                            context = ssl.create_default_context()
                            with smtplib.SMTP(host, port, timeout=15) as server:
                                server.starttls(context=context)
                                server.login(gonderen, sifre)
                                server.sendmail(gonderen, [alici_eposta], msg.as_string())
                            basari, mesaj = True, "Gönderildi"
                        except Exception as exc:
                            basari, mesaj = False, str(exc)

                if basari:
                    st.success(f"✅ Gün sonu özeti **{alici_eposta}** adresine gönderildi.")
                else:
                    st.error(f"❌ Gönderim hatası: {mesaj}")                    

    with col_sag:
        bolum_basligi_goster(
            st,
            "rapor",
            "WhatsApp / SMS Yönetici Bilgilendirme Metni",
            "Sağ üstteki kopyala simgesine basabilir veya doğrudan WhatsApp Web ile açabilirsiniz",
            vurgu_renk="#38bdf8",
        )
        duzenlenmis_mesaj = st.text_area(
            "Gönderilecek Özet Metni (İsterseniz ek not ekleyebilirsiniz)",
            value=ozet["mesaj_metni"],
            height=340,
            key="aksam_ozet_metin_alani",
        )
        st.code(duzenlenmis_mesaj, language="markdown")

        whatsapp_url = f"https://wa.me/?text={urllib.parse.quote(duzenlenmis_mesaj)}"
        st.link_button(
            "📲 WhatsApp Web / Uygulama ile Paylaş",
            url=whatsapp_url,
            type="primary",
        )
