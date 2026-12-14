import streamlit as st

from src import kullanici_yonetimi, veri_yonetimi
from src.yerel_db import yerel_ham_oku, yerel_upsert_kayit


def test_customer_stock_data_survives_local_save_and_reload(tmp_path, monkeypatch):
    kurum_id = "test-local-stock"
    monkeypatch.setitem(st.secrets, "YEREL_VERITABANI_AKTIF", True)
    monkeypatch.setitem(st.secrets, "YEREL_DB_YOLU", str(tmp_path / "customer.sqlite"))
    monkeypatch.setattr(
        st,
        "session_state",
        {"demo_modu": False, "kullanici_meta": {"kurum_id": kurum_id}},
    )

    def yerel_oku(kayit_id, varsayilan, kritik=False):
        durum, veri = yerel_ham_oku(f"{kurum_id}__{kayit_id}")
        return veri if durum == "ok" else varsayilan

    def yerel_kaydet(kayit_id, veri, zorla=False):
        return yerel_upsert_kayit(f"{kurum_id}__{kayit_id}", veri)[0]

    monkeypatch.setattr(
        veri_yonetimi,
        "_supabase_baglamini_al",
        lambda: ("", "", None, None, yerel_oku, yerel_kaydet),
    )

    urunler = [{"id": "FAT-001", "urun": "Mercimek", "miktar": 25}]

    assert veri_yonetimi.verileri_kaydet(urunler) is True
    assert veri_yonetimi.verileri_yukle() == urunler


def test_customer_default_users_survive_a_fresh_streamlit_session(tmp_path, monkeypatch):
    kurum_id = "test-local-users"
    monkeypatch.setitem(st.secrets, "KURUM_ID", kurum_id)
    monkeypatch.setitem(st.secrets, "YEREL_VERITABANI_AKTIF", True)
    monkeypatch.setitem(st.secrets, "YEREL_DB_YOLU", str(tmp_path / "customer.sqlite"))
    monkeypatch.setattr(st, "query_params", {})
    monkeypatch.setattr(st, "session_state", {})

    varsayilanlar = {
        "admin": {"sifre": "hash-admin", "tip": "admin"},
        "asci": {"sifre": "hash-asci", "tip": "personel"},
        "yonetim": {"sifre": "hash-yonetim", "tip": "personel"},
    }
    olusturma_sayisi = 0

    def varsayilan_kullanicilari_olustur():
        nonlocal olusturma_sayisi
        olusturma_sayisi += 1
        return {ad: dict(kayit) for ad, kayit in varsayilanlar.items()}

    monkeypatch.setattr(
        kullanici_yonetimi,
        "varsayilan_kullanicilar_olustur",
        varsayilan_kullanicilari_olustur,
    )

    ilk_oturum = kullanici_yonetimi.kullanıcıları_yukle()
    monkeypatch.setattr(st, "session_state", {})
    sonraki_oturum = kullanici_yonetimi.kullanıcıları_yukle()

    assert set(ilk_oturum) == {"admin", "asci", "yonetim"}
    assert sonraki_oturum == ilk_oturum
    assert olusturma_sayisi == 1
    durum, kayit = yerel_ham_oku("kurum_kullanicilari_test-local-users")
    assert durum == "ok"
    assert kayit == ilk_oturum
