# tests/test_demo_ortami.py
import datetime
from src.demo_ortami import demo_ornek_verileri_olustur, demo_oturumunu_yukle


def test_demo_ornek_verileri_olustur():
    veri = demo_ornek_verileri_olustur(datetime.date(2026, 12, 1))
    assert len(veri["girisler"]) >= 5
    assert len(veri["yemek_uretim_arsivi"]) >= 2
    assert len(veri["arac_seferleri"]) >= 2
    assert len(veri["personeller"]) >= 3
    assert "Patates" in veri["kritik_seviyeler"]


def test_demo_oturumunu_yukle():
    sahte_state = {}
    demo_oturumunu_yukle(sahte_state)
    assert sahte_state["_demo_verileri_yuklendi"] is True
    assert len(sahte_state["girisler"]) >= 5

    # Oturum içi değişiklik sonrası sıfırlama testi
    sahte_state["girisler"] = []
    demo_oturumunu_yukle(sahte_state, sifirla=True)
    assert len(sahte_state["girisler"]) >= 5
