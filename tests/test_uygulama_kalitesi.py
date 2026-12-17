import ast
from pathlib import Path

from src.besin_hesaplama import urun_kalori_hesapla


ROOT = Path(__file__).resolve().parents[1]


def test_short_calorie_tokens_do_not_match_inside_other_words():
    assert urun_kalori_hesapla("PAKET", 1, "Adet") == 100
    assert urun_kalori_hesapla("ET", 1, "Adet") == 250


def test_dashboard_weather_is_cached_and_reports_are_manual():
    runtime = (ROOT / "src" / "app_runtime.py").read_text(encoding="utf-8")
    dashboard = (ROOT / "src" / "dashboard_ui.py").read_text(encoding="utf-8")

    assert "@streamlit_lib.cache_data(ttl=1800, show_spinner=False)" in dashboard
    assert "_hava_durumu_verisini_getir(hava_url)" in dashboard
    assert "gunluk_rapor_maili_gonder(" not in runtime


def test_streamlit_entrypoint_reruns_runtime_instead_of_using_cached_import():
    entrypoint = (ROOT / "app.py").read_text(encoding="utf-8")

    assert len(entrypoint.encode("utf-8")) < 40_000
    assert 'runpy.run_module("src.app_runtime", run_name="__main__")' in entrypoint


def test_nonessential_data_loads_are_deferred_until_login():
    runtime = (ROOT / "src" / "app_runtime.py").read_text(encoding="utf-8")

    auth_loads = 'if st.session_state.oturum_aktif:\n    if "arayuz_sayfa_ayarlari" not in st.session_state:'
    assert auth_loads in runtime
    assert runtime.index(auth_loads) < runtime.index("gecerli_menuler = [")


def test_guest_menu_uses_empty_page_settings_before_login():
    runtime = (ROOT / "src" / "app_runtime.py").read_text(encoding="utf-8")

    assert '_arayuz_sayfa_ayarlari = st.session_state.get(' in runtime
    assert '{"sayfalar": {}, "ozel_sayfalar": []}' in runtime
    assert 'for sayfa in _arayuz_sayfa_ayarlari["ozel_sayfalar"]' in runtime


def test_reload_retries_cookie_read_before_showing_login():
    runtime = (ROOT / "src" / "app_runtime.py").read_text(encoding="utf-8")
    auth = (ROOT / "src" / "auth_session.py").read_text(encoding="utf-8")

    cookie_read = runtime.index("aday_token = cerez_oku()")
    wait_for_cookie = runtime.index("and not _oturum_cerezi_hazir", cookie_read)
    rerun = runtime.index("time.sleep(0.25)", wait_for_cookie)
    login_screen = runtime.index("# ANA UYGULAMA İÇERİĞİ / GİRİŞ EKRANI")

    assert cookie_read < wait_for_cookie < rerun < login_screen
    assert "default=None" in auth
    assert "def cerez_okuma_hazir(" in auth
    assert "class _SessionCookieManager:" in auth
    assert 'st.session_state.get("_aziziye_cookie_manager")' in auth


def test_login_cookie_is_written_in_the_top_level_authenticated_run():
    runtime = (ROOT / "src" / "app_runtime.py").read_text(encoding="utf-8")
    login_start = runtime[runtime.index("def oturumu_baslat"):runtime.index("def sifre_degistir")]
    cookie_flush = runtime.index('_bekleyen_cerez = st.session_state.pop("_bekleyen_cerez_token", "")')
    main_ui = runtime.index("def _ana_arayuzu_ciz")

    assert 'st.session_state["_bekleyen_cerez_token"] = token' in login_start
    assert "cerez_yaz(token)" not in login_start
    assert cookie_flush < main_ui
    assert "_bekleyen_cerez == st.session_state.get(\"oturum_token\")" in runtime[cookie_flush:main_ui]


def test_demo_creation_shows_result_without_forcing_license_page_to_top():
    license_ui = (ROOT / "src" / "lisans_ui.py").read_text(encoding="utf-8")
    manual_demo = license_ui[license_ui.index("        if m_btn:"):license_ui.index("        if kodlar:")]

    assert "st.success(" in manual_demo
    assert "st.code(m_kod" in manual_demo
    assert "st.rerun()" not in manual_demo


def test_demirbas_loader_and_saver_names_are_consistent():
    # 1. app_runtime.py içinde TANIMLANMAMIŞ olmalı (çünkü taşındı)
    runtime_path = ROOT / "src" / "app_runtime.py"
    runtime = runtime_path.read_text(encoding="utf-8")
    
    # Sadece fonksiyon tanımlarını (def ...) arayarak import satırlarını görmezden geliyoruz
    assert "def demirbasları_yukle" not in runtime
    assert "def demirbasları_kaydet" not in runtime

    # 2. veri_yonetimi.py içinde TANIMLANMIŞ olmalı (yeni evi)
    veri_path = ROOT / "src" / "veri_yonetimi.py"
    veri_kaynak = veri_path.read_text(encoding="utf-8")
    tree = ast.parse(veri_kaynak)
    tanimli_fonksiyonlar = {
        node.name for node in tree.body if isinstance(node, ast.FunctionDef)
    }

    assert "demirbasları_yukle" in tanimli_fonksiyonlar
    assert "demirbasları_kaydet" in tanimli_fonksiyonlar


def test_user_management_receives_password_change_dependency():
    runtime = (ROOT / "src" / "app_runtime.py").read_text(encoding="utf-8")
    user_ui = (ROOT / "src" / "kullanici_yonetim_ui.py").read_text(encoding="utf-8")

    assert "kullanici_yonetim_sekmesini_goster(" in runtime
    assert "sifre_degistir," in runtime
    assert "def kullanici_yonetim_sekmesini_goster(" in user_ui
    assert "sifre_degistir)" in user_ui
    assert '_lisans_alan_maskeleme_aktif' in runtime
    assert '_lisans_alan_maskeleme_aktif' in user_ui
    assert "sifre_degistir(secilen_k_adi" in user_ui
