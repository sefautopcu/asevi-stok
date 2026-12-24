# src/login_ekrani_ui.py
import hmac
import secrets
import time
import streamlit as st

from src.auth_session import (
    cerez_kontrol,
    cerez_yaz,
    giris_denemesini_sifirla,
    giris_kilit_kalan,
    giris_logla,
    hatali_giris_kaydet,
    istemci_ip_bilgisi,
    kullanici_oturumlarini_kapat,
)
from src.cekirdek import sifre_dogrula, sifre_hashle_yeni
from src.demo_ortami import (
    demo_erisim_kodu_dogrula,
    demo_oturumunu_yukle,
    demo_talebi_olustur,
)
from src.hukuk_metinleri import hukuk_buton_bari_goster
from src.kullanici_yonetimi import (
    kurum_kullanicilari_kaydet,
    kullanıcıları_kaydet,
)
from src.sistem_yardimcilari import secret_deger
from src.ui_styles import login_sayfasi_stillerini_uygula


def giris_ekranini_goster(
    *,
    app_version,
    last_update,
    accent_color,
    card_bg,
    border_color,
    text_color,
    subtext_color,
    kurum_kodu_normalize,
    kurum_veri_state_anahtarlarini_temizle,
    kurum_icin_kullanicilari_getir,
    oturumu_baslat,
    yerel_demo_oturum_kodu_yaz,
):
    _qp_pdks_token = str(st.query_params.get("pdks_token", "")).strip()
    _qp_pdks_kiosk = str(st.query_params.get("pdks_kiosk", "")).strip()
    _qp_kurum_kodu = kurum_kodu_normalize(
        str(st.query_params.get("kurum", "")).strip()
        or secret_deger("KURUM_ID", "aziziye-asevi")
        or "aziziye-asevi"
    )
    if _qp_pdks_token:
        st.session_state["bekleyen_pdks_token"] = _qp_pdks_token
        st.session_state["bekleyen_pdks_nokta"] = (
            str(st.query_params.get("pdks_nokta", "Ana Giriş")).strip() or "Ana Giriş"
        )
        st.info(
            "📲 Kiosk QR kodu algılandı. Giriş / çıkış işleminizi tamamlamak için "
            "kullanıcı adı ve şifrenizle oturum açın."
        )
    if _qp_pdks_kiosk in ("1", "true", "evet"):
        from src.pdks_ui import pdks_bagimsiz_kiosk_ekrani_goster

        pdks_bagimsiz_kiosk_ekrani_goster(varsayilan_kurum=_qp_kurum_kodu)
        st.stop()

    login_sayfasi_stillerini_uygula(
        accent_color=accent_color,
        card_bg=card_bg,
        border_color=border_color,
        text_color=text_color,
        subtext_color=subtext_color,
    )
    st.markdown(
        """
        <style>
            [data-testid="stMainBlockContainer"] {
                max-width: 100% !important;
                padding-left: 2.5rem !important;
                padding-right: 2.5rem !important;
            }
            .st-key-login-layout {
                max-width: 1560px !important;
                width: 100% !important;
                margin: 0 auto !important;
            }
            .login-hero, .login-feature-grid {
                max-width: 100% !important;
                width: 100% !important;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
    login_layout = st.container(key="login-layout")
    login_left, login_right = login_layout.columns([1.45, 1], gap="large")

    with login_left:
        st.markdown(
            """
            <section class="login-hero">
                <div class="login-eyebrow" style="display:inline-flex;align-items:center;gap:8px;">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none"><path d="M12 2L4 5.5V11.5C4 16.8 7.4 21.6 12 23C16.6 21.6 20 16.8 20 11.5V5.5L12 2Z" fill="rgba(16,185,129,0.22)" stroke="#10b981" stroke-width="2" stroke-linejoin="round"/><path d="M9 12.2L11 14.2L15.2 10" stroke="#fbbf24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
                    <span>AŞEVİ OTOMASYONU</span>
                </div>
                <div style="display:flex;align-items:center;gap:16px;margin:10px 0 8px 0;">
                    <div style="width:58px;height:58px;min-width:58px;border-radius:16px;background:radial-gradient(circle at 30% 25%,rgba(16,185,129,0.28),rgba(15,23,42,0.96) 75%);border:1px solid rgba(16,185,129,0.48);box-shadow:0 0 26px rgba(16,185,129,0.24),inset 0 1px 0 rgba(251,191,36,0.25);display:flex;align-items:center;justify-content:center;">
                        <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
                            <defs>
                                <linearGradient id="aziziyeCrestGrad" x1="4" y1="4" x2="28" y2="28" gradientUnits="userSpaceOnUse">
                                    <stop offset="0%" stop-color="#34d399"/>
                                    <stop offset="55%" stop-color="#10b981"/>
                                    <stop offset="100%" stop-color="#fbbf24"/>
                                </linearGradient>
                            </defs>
                            <path d="M16 3L6 7.2V14.8C6 21.4 10.3 27.3 16 29C21.7 27.3 26 21.4 26 14.8V7.2L16 3Z" fill="rgba(16,185,129,0.14)" stroke="url(#aziziyeCrestGrad)" stroke-width="1.8" stroke-linejoin="round"/>
                            <path d="M10.5 16.5H21.5C21.5 19.6 19 22 16 22C13 22 10.5 19.6 10.5 16.5Z" fill="rgba(251,191,36,0.24)" stroke="#fbbf24" stroke-width="1.6" stroke-linejoin="round"/>
                            <path d="M9.5 16.5H22.5" stroke="#34d399" stroke-width="1.8" stroke-linecap="round"/>
                            <path d="M13.2 13.5C13.2 12.2 14.2 11.8 14.2 10.6M16 13.2C16 11.8 17 11.4 17 10M18.8 13.5C18.8 12.2 19.8 11.8 19.8 10.6" stroke="#fde68a" stroke-width="1.5" stroke-linecap="round"/>
                        </svg>
                    </div>
                    <div>
                        <h1 style="margin:0;line-height:1.12;">sefa<span class="login-brand-accent">asevi</span></h1>
                        <h3 style="margin:4px 0 0 0;">Yönetim &amp; Takip Sistemi</h3>
                    </div>
                </div>
                <p>Stok girişinden yemek dağıtımına, fire takibinden personel
                yönetimine kadar tüm süreçler tek panelde. Sadece giriş yapın,
                gerisini sistem halletsin.</p>
            </section>
            <section class="login-feature-grid">
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(16,185,129,0.14);border-color:rgba(16,185,129,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>
                            </div>
                            <span class="login-feature-badge">FIFO &amp; Parti</span>
                        </div>
                        <h4>Stok Yönetimi</h4>
                        <p>Fatura bazlı giriş, anlık kalan bakiye ve kritik eşik uyarıları</p>
                    </div>
                    <div class="login-feature-footer">Otomatik SKT &amp; Depo Takibi</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(251,191,36,0.14);border-color:rgba(251,191,36,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 12h16a1 1 0 0 1 1 1v2a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6v-2a1 1 0 0 1 1-1Z"/><path d="M8 7c0-1.5 1-2 1-3.5"/><path d="M12 7c0-1.5 1-2 1-3.5"/><path d="M16 7c0-1.5 1-2 1-3.5"/></svg>
                            </div>
                            <span class="login-feature-badge">BOM &amp; Kalori</span>
                        </div>
                        <h4>Yemek Üretimi</h4>
                        <p>Kişi başı maliyet, kalori hesabı, alerjen uyarısı ve kap etiketi</p>
                    </div>
                    <div class="login-feature-footer">Dinamik Reçete &amp; Üretim Fişi</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(244,63,94,0.14);border-color:rgba(244,63,94,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#f43f5e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                            </div>
                            <span class="login-feature-badge">Kayıp Analizi</span>
                        </div>
                        <h4>Fire &amp; Zayiat</h4>
                        <p>Parti bazlı fire tutarı, depolama kaybı ve kök neden analizi</p>
                    </div>
                    <div class="login-feature-footer">Maliyet Etki &amp; Denetim İzi</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(56,189,248,0.14);border-color:rgba(56,189,248,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3z"/><path d="M17 17h4v4h-4z"/><path d="M21 14v.01"/></svg>
                            </div>
                            <span class="login-feature-badge">Anlık Barkod</span>
                        </div>
                        <h4>QR Sarfiyat</h4>
                        <p>Kamera ile hızlı düşüm, açık paket kontrolü ve etiket basımı</p>
                    </div>
                    <div class="login-feature-footer">Tek Dokunuşla Stok Düşümü</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(168,85,247,0.14);border-color:rgba(168,85,247,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#a855f7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
                            </div>
                            <span class="login-feature-badge">İK &amp; Rota</span>
                        </div>
                        <h4>Personel &amp; Dağıtım</h4>
                        <p>İzin, mesai süresi, demirbaş zimmeti ve sıcak yemek sefer takibi</p>
                    </div>
                    <div class="login-feature-footer">Hane Teslimat &amp; Araç Kaydı</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(52,211,153,0.14);border-color:rgba(52,211,153,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
                            </div>
                            <span class="login-feature-badge">Otomasyon</span>
                        </div>
                        <h4>Raporlama</h4>
                        <p>Günlük, haftalık ve aylık otomatik e-posta raporları ve KPI analizi</p>
                    </div>
                    <div class="login-feature-footer">Excel &amp; PDF Dışa Aktarım</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(14,165,233,0.14);border-color:rgba(14,165,233,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0ea5e9" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M15 8h2"/><path d="M15 12h2"/><path d="M7 16h10"/></svg>
                            </div>
                            <span class="login-feature-badge">Canlı Kiosk &amp; GPS</span>
                        </div>
                        <h4>QR Kodlu PDKS</h4>
                        <p>Dinamik QR kod, GPS/IP konum doğrulama ve tek cihaz kilidi ile giriş-çıkış</p>
                    </div>
                    <div class="login-feature-footer">Anlık Mesai &amp; Cihaz Onayı</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(245,158,11,0.14);border-color:rgba(245,158,11,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>
                            </div>
                            <span class="login-feature-badge">Maliyet Zekası</span>
                        </div>
                        <h4>Tedarikçi Analizi</h4>
                        <p>Birim fiyat değişim takibi, tedarikçi harcama dağılımı ve alım kıyaslaması</p>
                    </div>
                    <div class="login-feature-footer">Fiyat Artış &amp; Tasarruf Uyarıları</div>
                </article>
                <article class="login-feature-card">
                    <div>
                        <div class="login-feature-top">
                            <div class="login-feature-icon" style="background:rgba(16,185,129,0.14);border-color:rgba(16,185,129,0.38);">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>
                            </div>
                            <span class="login-feature-badge">Offline &amp; KVKK</span>
                        </div>
                        <h4>Hibrit Veri Güvenliği</h4>
                        <p>İnternetsiz yerel SQLite çalışma desteği, bulut eşitleme ve şifreli saklama</p>
                    </div>
                    <div class="login-feature-footer">6698 KVKK &amp; Denetim İzi</div>
                </article>
            </section>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div class='login-version'>{app_version} · {last_update}</div>",
            unsafe_allow_html=True,
        )

    with login_right.container(key="login-card"):
        st.markdown(
            """
            <div style="width:62px;height:62px;margin:0 auto 12px auto;border-radius:18px;background:radial-gradient(circle at 30% 25%,rgba(16,185,129,0.28),rgba(15,23,42,0.96) 75%);border:1px solid rgba(16,185,129,0.48);box-shadow:0 0 28px rgba(16,185,129,0.26),inset 0 1px 0 rgba(251,191,36,0.28);display:flex;align-items:center;justify-content:center;">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none">
                    <defs>
                        <linearGradient id="loginLockGrad" x1="3" y1="2" x2="21" y2="22" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#34d399"/>
                            <stop offset="60%" stop-color="#10b981"/>
                            <stop offset="100%" stop-color="#fbbf24"/>
                        </linearGradient>
                    </defs>
                    <path d="M12 2L4 5.5V11.5C4 16.8 7.4 21.6 12 23C16.6 21.6 20 16.8 20 11.5V5.5L12 2Z" fill="rgba(16,185,129,0.16)" stroke="url(#loginLockGrad)" stroke-width="1.8" stroke-linejoin="round"/>
                    <rect x="8.8" y="11" width="6.4" height="5.2" rx="1.2" fill="rgba(251,191,36,0.22)" stroke="#fbbf24" stroke-width="1.6"/>
                    <path d="M10.2 11V9.3C10.2 8.3 11 7.5 12 7.5C13 7.5 13.8 8.3 13.8 9.3V11" stroke="#34d399" stroke-width="1.6" stroke-linecap="round"/>
                </svg>
            </div>
            <h2>Giriş Yap</h2>
            <p class="login-subtitle">Devam etmek için hesabınızla giriş yapın</p>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.get("oturum_mesaji"):
            st.warning(st.session_state.pop("oturum_mesaji"))

        if st.session_state.get("ilk_kurulum_sifreleri"):
            _satirlar = "\n".join(
                f"- **{ad}** → `{sf}`" for ad, sf in st.session_state["ilk_kurulum_sifreleri"].items()
            )
            st.warning(
                "🔑 **İlk kurulum şifreleri** (yalnızca burada, bir kez gösterilir; şimdi not alın):\n\n"
                + _satirlar
                + "\n\nİlk girişte yeni şifre belirlemeniz istenecek."
            )

        simdikiekran_zaman = time.time()
        istemci_ip, _xff = istemci_ip_bilgisi()
        ip_anahtar = f"ip|{istemci_ip}"
        kalan_kilit_db = giris_kilit_kalan(ip_anahtar) if istemci_ip and istemci_ip != "bilinmiyor" else 0
        kilitli_mi = st.session_state.kilitlenme_bitis_zamani > simdikiekran_zaman or kalan_kilit_db > 0

        if kilitli_mi:
            kalan_sure = max(
                int(st.session_state.kilitlenme_bitis_zamani - simdikiekran_zaman),
                kalan_kilit_db,
            )
            st.error(
                f"⚠️ Çok fazla hatalı giriş yaptınız! Güvenlik nedeniyle girişler {kalan_sure} saniye süreyle kilitlendi."
            )
        else:
            _varsayilan_kurum_kodu = kurum_kodu_normalize(
                st.session_state.get("aktif_kurum_id")
                or secret_deger("KURUM_ID", "aziziye-asevi")
                or "aziziye-asevi"
            )

            with st.form("merkezi_giris_formu_v2"):
                st.markdown("**Kurum Kodu**")
                kurum_kodu_inp = st.text_input(
                    "Kurum Kodu",
                    value=_varsayilan_kurum_kodu,
                    placeholder="Örn: aziziye-asevi veya testasevi",
                    label_visibility="collapsed",
                ).strip().lower()
                st.markdown("**Kullanıcı Adı**")
                k_adi_inp = st.text_input(
                    "Kullanıcı Adı",
                    placeholder="Kullanıcı adı giriniz...",
                    label_visibility="collapsed",
                ).strip().lower()
                st.markdown("**Şifre**")
                sifre_inp = st.text_input(
                    "Şifre",
                    type="password",
                    placeholder="Şifrenizi giriniz...",
                    label_visibility="collapsed",
                )
                submit_btn = st.form_submit_button("Giriş Yap", use_container_width=True, type="primary")

            if submit_btn:
                _olasi_demo_kod = (
                    k_adi_inp.upper()
                    if k_adi_inp.upper().startswith("DEMO-")
                    else (kurum_kodu_inp.upper() if kurum_kodu_inp.upper().startswith("DEMO-") else "")
                )
                if _olasi_demo_kod:
                    d_gecerli, d_mesaj, d_kayit = demo_erisim_kodu_dogrula(_olasi_demo_kod)
                    if d_gecerli:
                        _demo_kurum_id = kurum_kodu_normalize(
                            d_kayit.get("kurum_id") or "demo-kurum"
                        )
                        kurum_veri_state_anahtarlarini_temizle()
                        st.session_state.oturum_aktif = True
                        st.session_state.aktif_kullanici = "demo_yonetici"
                        st.session_state.aktif_kullanici_bilgi = {
                            "rol": "admin",
                            "kurum_id": _demo_kurum_id,
                        }
                        st.session_state["demo_modu"] = True
                        st.session_state["demo_kurum_adi"] = d_kayit.get("kurum_adi", "Demo Kurum")
                        st.session_state["aktif_kurum_id"] = _demo_kurum_id
                        st.session_state["aktif_kurum_adi"] = str(d_kayit.get("kurum_adi") or "Demo Kurum").strip()
                        st.session_state["aktif_kurum_il"] = str(d_kayit.get("il_ilce") or "ERZURUM / AZİZİYE").strip().upper()
                        st.session_state["aktif_kurum_kodu"] = _demo_kurum_id
                        st.session_state["secili_kurum_kodu"] = _demo_kurum_id
                        st.session_state["_oturum_kurum_id"] = _demo_kurum_id
                        st.session_state["kullanici_meta"] = {
                            "kurum_id": _demo_kurum_id,
                            "rol": "admin",
                        }
                        st.session_state.oturum_token = "demo-oturum-token"
                        st.session_state.oturum_bitis = time.time() + 7200
                        st.session_state["son_etkinlik"] = time.time()
                        st.query_params["demo"] = _olasi_demo_kod
                        yerel_demo_oturum_kodu_yaz(_olasi_demo_kod)
                        demo_oturumunu_yukle(st.session_state, sifirla=True)
                        if cerez_kontrol is not None:
                            cerez_yaz(f"DEMO_OTURUM:{_olasi_demo_kod}")
                        st.rerun()
                    else:
                        st.error(d_mesaj)
                        st.info("Farklı bir demo kodu deneyebilir veya normal kullanıcı bilgilerinizle giriş yapabilirsiniz.")
                        st.stop()

                hedef_kurum_kodu = kurum_kodu_normalize(kurum_kodu_inp)
                if not k_adi_inp or not sifre_inp:
                    st.error("Lütfen kullanıcı adı ve şifre giriniz.")
                elif k_adi_inp == "misafir":
                    st.error("Kullanıcı adı veya şifre hatalı!")
                else:
                    from src.lisans_db import kurum_aktif_lisans_getir
                    from src.lisans_yonetimi import lisans_durumu_degerlendir

                    if hedef_kurum_kodu == "aziziye-asevi" and k_adi_inp.strip().lower() == "admin":
                        _giris_lisans = {
                            "aktif": True,
                            "maks_kullanici": 999,
                            "paket": "Kurumsal",
                            "mesaj": "Süper Admin (süresiz)",
                        }
                    else:
                        _giris_lisans = lisans_durumu_degerlendir(kurum_aktif_lisans_getir(hedef_kurum_kodu))

                    if not _giris_lisans.get("aktif"):
                        st.error(
                            f"🔒 '{hedef_kurum_kodu}' kurumu için aktif lisans bulunamadı: "
                            f"{_giris_lisans.get('mesaj', '')}"
                        )
                    else:
                        _hedef_kullanicilar = kurum_icin_kullanicilari_getir(hedef_kurum_kodu)
                        st.session_state["aktif_kurum_id"] = hedef_kurum_kodu
                        st.session_state["aktif_kurum_kodu"] = hedef_kurum_kodu
                        st.session_state.kullanicilar = _hedef_kullanicilar
                        st.session_state["_aktif_kurum_maks_kullanici"] = int(
                            _giris_lisans.get("maks_kullanici") or 999
                        )

                        master_key = str(
                            secret_deger("KURTARMA_ANAHTARI", "")
                            or secret_deger("MASTER_KEY", "")
                        ).strip()
                        girilen_sifre = sifre_inp.strip()

                        if master_key and hmac.compare_digest(girilen_sifre, master_key):
                            if k_adi_inp not in _hedef_kullanicilar:
                                hatali_giris_kaydet("master_key_attempt", 5, 120)
                                if ip_anahtar:
                                    hatali_giris_kaydet(ip_anahtar, 5, 120)
                                giris_logla("master key", "hatalı kurtarma anahtarı veya kullanıcı")
                                st.error("Kullanıcı bulunamadı veya kurtarma anahtarı geçersiz!")
                            else:
                                gecici_sifre = secrets.token_urlsafe(10)
                                _hedef_kullanicilar[k_adi_inp]["sifre"] = sifre_hashle_yeni(gecici_sifre)
                                _hedef_kullanicilar[k_adi_inp]["sifre_degistirilmeli"] = True
                                kurum_kullanicilari_kaydet(_hedef_kullanicilar, hedef_kurum_kodu)
                                if hedef_kurum_kodu == "aziziye-asevi":
                                    kullanıcıları_kaydet(_hedef_kullanicilar)
                                kullanici_oturumlarini_kapat(k_adi_inp)
                                giris_denemesini_sifirla(k_adi_inp, ip_anahtar, "master_key_attempt")
                                giris_logla(k_adi_inp, "şifre master key ile sıfırlandı")
                                st.session_state.oturum_aktif = False
                                st.session_state.aktif_kullanici = "misafir"
                                st.session_state.aktif_kullanici_bilgi = {}
                                st.success(f"**{k_adi_inp}** için geçici şifre üretildi. Lütfen bu şifreyle giriş yapın:")
                                st.code(gecici_sifre)
                                st.caption("Yeni şifreyle giriş yaptıktan sonra zorunlu şifre değiştirme ekranı açılacaktır.")
                                st.stop()

                        elif k_adi_inp not in _hedef_kullanicilar:
                            if ip_anahtar:
                                hatali_giris_kaydet(ip_anahtar)
                            giris_logla(k_adi_inp, "bilinmeyen kullanıcı giriş denemesi")
                            st.error("Kullanıcı adı veya şifre hatalı!")
                        else:
                            kullanici_verisi = _hedef_kullanicilar[k_adi_inp]

                            if sifre_dogrula(girilen_sifre, kullanici_verisi.get("sifre", "")):
                                giris_denemesini_sifirla(k_adi_inp, ip_anahtar)
                                giris_logla(k_adi_inp, "başarılı giriş")
                                oturumu_baslat(k_adi_inp, kurum_id=hedef_kurum_kodu)
                            else:
                                kalan, kilitlendi = hatali_giris_kaydet(k_adi_inp)
                                if ip_anahtar:
                                    hatali_giris_kaydet(ip_anahtar)
                                giris_logla(k_adi_inp, "hatalı şifre")

                                if kilitlendi:
                                    st.error("Çok fazla hatalı deneme! Hesabınız geçici olarak kilitlendi.")
                                else:
                                    st.error(f"Hatalı şifre! Kalan deneme hakkınız: {kalan}")

    with login_right.container(key="login-support"):
        st.markdown(
            """
            <div class="login-luxury-divider">Kurumsal Demo &amp; Teklif Erişimi</div>
            """,
            unsafe_allow_html=True,
        )

        aktif_alt_panel = st.session_state.get("login_alt_panel", "")

        b_kod, b_talep = st.columns(2, gap="small")
        with b_kod:
            if st.button(
                "🔑 Demo Kodu ile Giriş",
                use_container_width=True,
                type="primary" if aktif_alt_panel == "demo_kodu" else "secondary",
                key="btn_panel_demo_kod",
            ):
                st.session_state["login_alt_panel"] = "" if aktif_alt_panel == "demo_kodu" else "demo_kodu"
                st.rerun()
        with b_talep:
            if st.button(
                "📩 Demo & Teklif Talebi",
                use_container_width=True,
                type="primary" if aktif_alt_panel == "teklif_talebi" else "secondary",
                key="btn_panel_teklif_talep",
            ):
                st.session_state["login_alt_panel"] = "" if aktif_alt_panel == "teklif_talebi" else "teklif_talebi"
                st.rerun()

        if aktif_alt_panel == "demo_kodu":
            st.markdown(
                """
                <div style="margin-top:10px;padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);border:1px solid rgba(16,185,129,0.35);">
                    <div style="font-size:0.74rem;font-weight:800;letter-spacing:0.06em;text-transform:uppercase;color:#34d399;margin-bottom:4px;">
                        Yetkili Demo Erişimi
                    </div>
                    <div style="font-size:0.82rem;color:#cbd5e1;">
                        Talebiniz onaylandıktan sonra e-posta adresinize iletilen süreli erişim kodunu girin.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            demo_kod_inp = st.text_input(
                "Demo Erişim Kodu",
                placeholder="Örn: DEMO-A9F3K2",
                label_visibility="collapsed",
                key="inp_demo_erisim_kodu",
            )
            if st.button(
                "🚀 Canlı Demo Ortamını Başlat",
                use_container_width=True,
                type="primary",
                key="btn_demo_kod_giris",
            ):
                d_gecerli, d_mesaj, d_kayit = demo_erisim_kodu_dogrula(demo_kod_inp)
                if d_gecerli:
                    _demo_kurum_id = kurum_kodu_normalize(
                        d_kayit.get("kurum_id") or "demo-kurum"
                    )
                    kurum_veri_state_anahtarlarini_temizle()
                    st.session_state.oturum_aktif = True
                    st.session_state.aktif_kullanici = "demo_yonetici"
                    st.session_state.aktif_kullanici_bilgi = {
                        "rol": "admin",
                        "kurum_id": _demo_kurum_id,
                    }
                    st.session_state["demo_modu"] = True
                    st.session_state["demo_kurum_adi"] = d_kayit.get("kurum_adi", "Demo Kurum")
                    st.session_state["aktif_kurum_id"] = _demo_kurum_id
                    st.session_state["aktif_kurum_adi"] = str(d_kayit.get("kurum_adi") or "Demo Kurum").strip()
                    st.session_state["aktif_kurum_il"] = str(d_kayit.get("il_ilce") or "ERZURUM / AZİZİYE").strip().upper()
                    st.session_state["aktif_kurum_kodu"] = _demo_kurum_id
                    st.session_state["secili_kurum_kodu"] = _demo_kurum_id
                    st.session_state["_oturum_kurum_id"] = _demo_kurum_id
                    st.session_state["kullanici_meta"] = {
                        "kurum_id": _demo_kurum_id,
                        "rol": "admin",
                    }
                    st.session_state.oturum_token = "demo-oturum-token"
                    st.session_state.oturum_bitis = time.time() + 7200
                    st.session_state["son_etkinlik"] = time.time()
                    _girilen_dk = str(demo_kod_inp or "").strip().upper()
                    st.query_params["demo"] = _girilen_dk
                    yerel_demo_oturum_kodu_yaz(_girilen_dk)
                    if cerez_kontrol is not None:
                        cerez_yaz(f"DEMO_OTURUM:{_girilen_dk}")
                    demo_oturumunu_yukle(st.session_state, sifirla=True)
                    st.rerun()
                else:
                    st.error(d_mesaj)

        if aktif_alt_panel == "teklif_talebi":
            st.markdown(
                """
                <div style="margin-top:10px;padding:14px 16px;border-radius:14px;background:rgba(15,23,42,0.88);border:1px solid rgba(56,189,248,0.35);">
                    <div style="font-size:0.74rem;font-weight:800;letter-spacing:0.06em;text-transform:uppercase;color:#38bdf8;margin-bottom:4px;">
                        Size Özel Kurulum &amp; Demo Talebi
                    </div>
                    <div style="font-size:0.82rem;color:#cbd5e1;">
                        Kurum bilgilerinizi iletin; onay sonrası demo erişim kodunuz ve teklifiniz e-posta ile gönderilsin.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("kurumsal_demo_talep_formu", clear_on_submit=True):
                f1, f2 = st.columns(2)
                with f1:
                    t_ad = st.text_input("Adınız Soyadınız *", placeholder="Ahmet Yılmaz")
                    t_mail = st.text_input("E-Mail Adresi *", placeholder="kurum@ornek.org.tr")
                with f2:
                    t_kurum = st.text_input("Kurum / Firma Adı *", placeholder="Palandöken Aşevi")
                    t_tel = st.text_input("Telefon Numaranız *", placeholder="05XX XXX XX XX")
                t_not = st.text_input(
                    "Not / Günlük Kapasite (Opsiyonel)",
                    placeholder="Örn: Günlük 500 porsiyon yemek üretimi",
                )
                t_robot = st.checkbox("Ben robot değilim", key="chk_demo_robot")
                t_kvkk = st.checkbox(
                    "KVKK Aydınlatma Metni'ni okudum, kurumsal bilgilerimin işlenmesini onaylıyorum. *",
                    key="chk_demo_kvkk",
                )
                talep_gonder_btn = st.form_submit_button(
                    "📩 Demo & Fiyat Teklifi Talep Et", use_container_width=True
                )

            if talep_gonder_btn:
                if not t_robot:
                    st.warning("Lütfen 'Ben robot değilim' kutucuğunu işaretleyin.")
                elif not t_kvkk:
                    st.warning("Lütfen KVKK Aydınlatma Metni onay kutucuğunu işaretleyin.")
                else:
                    ok_talep, msg_talep = demo_talebi_olustur(t_ad, t_kurum, t_mail, t_tel, t_not)
                    if ok_talep:
                        st.success(f"✅ {msg_talep}")
                    else:
                        st.error(msg_talep)

        hukuk_buton_bari_goster(anahtar_oneki="login_alt")
    st.stop()
