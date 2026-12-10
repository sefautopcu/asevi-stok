# tests/test_demo_ortami.py
import datetime
import streamlit as st
import pytest
from src.demo_ortami import (
    demo_erisim_kodu_dogrula,
    demo_ornek_verileri_olustur,
    demo_oturumunu_yukle,
)
from src.yerel_db import yerel_db_aktif_mi, yerel_upsert_kayit


def test_demo_code_validates_against_active_demo_license_when_registry_is_missing(monkeypatch):
    from src import demo_ortami, lisans_db

    bugun = datetime.date.today()
    monkeypatch.setattr(demo_ortami, "_yerel_demo_ayar_oku_ve_dogrula", lambda: (True, "", {}))
    monkeypatch.setattr(demo_ortami, "demo_talepleri_ve_kodlari_getir", lambda: {"talepler": [], "kodlar": []})
    monkeypatch.setattr(
        lisans_db,
        "lisanslar_getir",
        lambda: [
            {
                "kurum_id": "test-demo-kurumu",
                "lisans_anahtari": "DEMO-TEST123",
                "periyot": "Demo",
                "durum": "Aktif",
                "bitis_tarihi": (bugun + datetime.timedelta(days=3)).strftime("%Y-%m-%d"),
            }
        ],
    )
    monkeypatch.setattr(
        lisans_db,
        "kurum_kaydi_getir",
        lambda kurum_id: {"kurum_id": kurum_id, "kurum_adi": "Örnek Test Kurumu"},
    )

    ok, _, kayit = demo_erisim_kodu_dogrula("demo-test123")

    assert ok
    assert kayit["kurum_id"] == "test-demo-kurumu"
    assert kayit["kurum_adi"] == "Örnek Test Kurumu"


@pytest.mark.parametrize(
    ("status", "expiry_days"),
    [("Pasif", 3), ("Aktif", -1)],
)
def test_demo_code_does_not_validate_against_inactive_or_expired_license(
    monkeypatch, status, expiry_days
):
    from src import demo_ortami, lisans_db

    bugun = datetime.date.today()
    monkeypatch.setattr(demo_ortami, "_yerel_demo_ayar_oku_ve_dogrula", lambda: (True, "", {}))
    monkeypatch.setattr(demo_ortami, "demo_talepleri_ve_kodlari_getir", lambda: {"talepler": [], "kodlar": []})
    monkeypatch.setattr(
        lisans_db,
        "lisanslar_getir",
        lambda: [
            {
                "kurum_id": "test-demo-kurumu",
                "lisans_anahtari": "DEMO-TEST123",
                "periyot": "Demo",
                "durum": status,
                "bitis_tarihi": (bugun + datetime.timedelta(days=expiry_days)).strftime("%Y-%m-%d"),
            }
        ],
    )
    monkeypatch.setattr(lisans_db, "kurum_kaydi_getir", lambda _kurum_id: None)

    ok, _, _ = demo_erisim_kodu_dogrula("DEMO-TEST123")

    assert not ok


def test_demo_code_does_not_validate_against_non_demo_license(monkeypatch):
    from src import demo_ortami, lisans_db

    bugun = datetime.date.today()
    monkeypatch.setattr(demo_ortami, "_yerel_demo_ayar_oku_ve_dogrula", lambda: (True, "", {}))
    monkeypatch.setattr(demo_ortami, "demo_talepleri_ve_kodlari_getir", lambda: {"talepler": [], "kodlar": []})
    monkeypatch.setattr(
        lisans_db,
        "lisanslar_getir",
        lambda: [
            {
                "kurum_id": "test-demo-kurumu",
                "lisans_anahtari": "DEMO-TEST123",
                "periyot": "Yillik",
                "durum": "Aktif",
                "bitis_tarihi": (bugun + datetime.timedelta(days=365)).strftime("%Y-%m-%d"),
            }
        ],
    )

    ok, _, _ = demo_erisim_kodu_dogrula("DEMO-TEST123")

    assert not ok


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
