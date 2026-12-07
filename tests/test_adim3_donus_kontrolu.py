import src.yedek_utils as yu


def test_yedek_geri_yukle_basarisiz_kayitta_hata_dondurur():
    temizlendi = {"flag": False}
    paket = {"veri": {"girisler": [{"urun": "Pirinç", "kalan": 10}], "depolar_listesi": ["Ana Depo"]}}

    def fake_kaydet(key, value):
        return key != "depolar_listesi"

    def fake_temizle():
        temizlendi["flag"] = True

    ok, mesaj = yu.yedek_geri_yukle(
        paket=paket,
        supabase_url="https://example.supabase.co",
        supabase_key="test-key",
        izinli_anahtarlar={"girisler", "depolar_listesi"},
        otomatik_yedek_al=lambda _not: True,
        veri_kaydet=fake_kaydet,
        bellekteki_veriyi_temizle=fake_temizle,
    )
    assert ok is False
    assert "depolar_listesi" in mesaj
    assert temizlendi["flag"] is False


def test_yedek_geri_yukle_tum_bolumler_basarili():
    temizlendi = {"flag": False}
    paket = {"veri": {"girisler": [{"urun": "Pirinç", "kalan": 10}]}}

    ok, mesaj = yu.yedek_geri_yukle(
        paket=paket,
        supabase_url="https://example.supabase.co",
        supabase_key="test-key",
        izinli_anahtarlar={"girisler"},
        otomatik_yedek_al=lambda _not: True,
        veri_kaydet=lambda _k, _v: True,
        bellekteki_veriyi_temizle=lambda: temizlendi.update({"flag": True}),
    )
    assert ok is True
    assert "1 bölüm geri yüklendi." in mesaj
    assert temizlendi["flag"] is True
