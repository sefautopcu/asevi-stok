import os
import pytest
from src.lisans_yonetimi import lisans_anahtari_dogrula, lisans_anahtari_uret


def test_ozel_imza_anahtari_ile_uret_ve_dogrula(monkeypatch):
    monkeypatch.setenv("LISANS_IMZA_ANAHTARI", "test-ozel-imza-anahtari-999")
    anahtar = lisans_anahtari_uret("erzurum-asevi", "Profesyonel", "Yillik")

    ok_ozel, _ = lisans_anahtari_dogrula(anahtar, "erzurum-asevi")
    assert ok_ozel is True

    # Farklı anahtar veya farklı kurum ile doğrulanmamalı
    ok_yanlis_kurum, _ = lisans_anahtari_dogrula(anahtar, "baska-kurum")
    assert ok_yanlis_kurum is False

    monkeypatch.setenv("LISANS_IMZA_ANAHTARI", "farkli-anahtar-111")
    ok_farkli_anahtar, _ = lisans_anahtari_dogrula(anahtar, "erzurum-asevi")
    assert ok_farkli_anahtar is False
