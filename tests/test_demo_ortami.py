# tests/test_demo_ortami.py
import datetime
import streamlit as st
from src.demo_ortami import demo_ornek_verileri_olustur, demo_oturumunu_yukle
from src.yerel_db import yerel_db_aktif_mi, yerel_upsert_kayit


def test_demo_ornek_verileri_olustur():
    veri = demo_ornek_verileri_olustur(datetime.date(2026, 12, 1))
    assert len(veri["girisler"]) >= 5
    assert len(veri["yemek_uretim_arsivi"]) >= 2
    assert len(veri["arac_seferleri"]) >= 2
    assert len(veri["personeller"]) >= 3
    assert "Patates" in veri["kritik_seviyeler"]


def test_demo_oturumunu_yukle(tmp_path, monkeypatch):
    monkeypatch.setenv("YEREL_DB_YOLU", str(tmp_path / "demo.sqlite"))
    sahte_state = {"aktif_kurum_id": "test-kurum"}
    demo_oturumunu_yukle(sahte_state)
    assert sahte_state["_demo_verileri_yuklendi"] is True
    assert len(sahte_state["girisler"]) >= 5

    # Oturum içi değişiklik sonrası sıfırlama testi
    sahte_state["girisler"] = []
    demo_oturumunu_yukle(sahte_state, sifirla=True)
    assert len(sahte_state["girisler"]) >= 5


def test_demo_verileri_sqliteye_yazilir_ve_yeniden_okunur(tmp_path, monkeypatch):
    monkeypatch.setitem(st.session_state, "demo_modu", True)
    monkeypatch.setenv("YEREL_DB_YOLU", str(tmp_path / "demo.sqlite"))

    assert yerel_db_aktif_mi()
    ilk_oturum = {"demo_modu": True, "aktif_kurum_id": "demo-kurum"}
    demo_oturumunu_yukle(ilk_oturum, sifirla=True)
    ilk_oturum["tedarikciler"] = [
        {"id": "TED-LOCAL-1", "firma_adi": "Yerel Tedarikçi"}
    ]
    assert yerel_upsert_kayit(
        "demo__demo-kurum__tedarikciler",
        ilk_oturum["tedarikciler"],
    )[0]
    assert yerel_upsert_kayit(
        "demo__demo-kurum__depolar_listesi",
        ["Müşterinin Deposu"],
    )[0]

    yeni_oturum = {"demo_modu": True, "aktif_kurum_id": "demo-kurum"}
    demo_oturumunu_yukle(yeni_oturum, sifirla=True)

    assert yeni_oturum["tedarikciler"] == ilk_oturum["tedarikciler"]
    assert yeni_oturum["depolar"] == ["Müşterinin Deposu"]


def test_demo_modu_supabasee_ozel_sql_yollarini_kullanmaz(monkeypatch):
    import src.veri_yonetimi as veri_yonetimi
    import src.yemek_receteleri_sql as recete_sql

    monkeypatch.setitem(st.session_state, "demo_modu", True)
    monkeypatch.setattr(recete_sql, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(recete_sql, "SUPABASE_KEY", "demo-key")

    assert not veri_yonetimi._sql_kurum_uyumlu_mu()
    assert not recete_sql._rest_supabase_aktif_mi()
