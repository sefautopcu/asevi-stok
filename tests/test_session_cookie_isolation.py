import streamlit as st

from src import auth_session
from src.yerel_db import yerel_db_aktif_mi


def test_cookie_manager_is_scoped_to_each_streamlit_session(monkeypatch):
    browser_cookies = {
        "first": {auth_session.COOKIE_ADI: "first-session-token"},
        "second": {auth_session.COOKIE_ADI: "second-session-token"},
    }
    created_sessions = []

    class FakeCookieManager:
        def __init__(self, key):
            self.session_id = st.session_state["browser_session"]
            created_sessions.append(self.session_id)

        def get_all(self, key="get_all"):
            return browser_cookies[self.session_id]

    monkeypatch.setattr(auth_session, "_COOKIE_MANAGER_FACTORY", FakeCookieManager)
    monkeypatch.setattr(auth_session, "cerez_kontrol", auth_session._SessionCookieManager())
    monkeypatch.setattr(st, "session_state", {"browser_session": "first"})

    assert auth_session.cerez_kontrol.get(auth_session.COOKIE_ADI) == "first-session-token"

    monkeypatch.setattr(st, "session_state", {"browser_session": "second"})

    assert auth_session.cerez_kontrol.get(auth_session.COOKIE_ADI) == "second-session-token"
    assert created_sessions == ["first", "second"]


def test_cookie_readiness_is_false_until_component_returns_cookie_map(monkeypatch):
    responses = [None, {}, {auth_session.COOKIE_ADI: "restored-session-token"}]

    class FakeCookieManager:
        def __init__(self, key):
            pass

        def cookie_manager(self, **kwargs):
            return responses.pop(0)

    monkeypatch.setattr(auth_session, "_COOKIE_MANAGER_FACTORY", FakeCookieManager)
    monkeypatch.setattr(auth_session, "cerez_kontrol", auth_session._SessionCookieManager())
    monkeypatch.setattr(st, "session_state", {})

    assert auth_session.cerez_kontrol.get(auth_session.COOKIE_ADI) is None
    assert not auth_session.cerez_okuma_hazir()

    assert auth_session.cerez_kontrol.get(auth_session.COOKIE_ADI) is None
    assert auth_session.cerez_okuma_hazir()

    assert auth_session.cerez_kontrol.get(auth_session.COOKIE_ADI) == "restored-session-token"
    assert auth_session.cerez_okuma_hazir()


def test_local_login_session_survives_a_fresh_streamlit_session(tmp_path, monkeypatch):
    kurum_id = "test-local-session"
    monkeypatch.setitem(st.secrets, "KURUM_ID", kurum_id)
    monkeypatch.setitem(st.secrets, "YEREL_VERITABANI_AKTIF", True)
    monkeypatch.setitem(st.secrets, "YEREL_DB_YOLU", str(tmp_path / "customer.sqlite"))
    monkeypatch.setattr(st, "session_state", {})

    assert yerel_db_aktif_mi()
    token, _ = auth_session.oturum_olustur("admin", kurum_id=kurum_id)
    monkeypatch.setattr(st, "session_state", {})

    assert auth_session.oturum_dogrula(token)["kurum_id"] == kurum_id
