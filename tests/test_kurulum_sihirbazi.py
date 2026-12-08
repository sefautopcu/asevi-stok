from src.kurulum_sihirbazi import (
    ilk_kurulum_gerekli_mi,
    kurum_kimlik_bilgisi_getir,
    kurum_kimlik_bilgisi_kaydet,
)


def test_kurum_kimlik_kaydet_ve_oku(monkeypatch):
    sahte_depo = {}

    def sahte_oku(anahtar):
        if anahtar in sahte_depo:
            return "ok", sahte_depo[anahtar]
        return "yok", None

    def sahte_upsert(anahtar, veri):
        sahte_depo[anahtar] = veri

    monkeypatch.setattr("src.supabase_db._supabase_ham_oku", sahte_oku)
    monkeypatch.setattr("src.supabase_db._yerel_veya_supa_upsert", sahte_upsert)

    assert ilk_kurulum_gerekli_mi("yeni-kurum", mevcut_veri_var_mi=False) is True
    assert ilk_kurulum_gerekli_mi("mevcut-kurum", mevcut_veri_var_mi=True) is False

    ok, mesaj, kayit = kurum_kimlik_bilgisi_kaydet(
        kurum_id="yeni-kurum",
        kurum_adi="Palandöken Belediyesi Aşevi",
        il_ilce="Palandöken / Erzurum",
        adres="Yunus Emre Mah. No:12",
        telefon="0442 000 00 00",
        eposta="asevi@palandoken.bel.tr",
        vergi_bilgi="Kazımkarabekir VD / 9876543210",
        gunluk_kapasite=1200,
    )

    assert ok is True
    assert kayit["kurum_adi"] == "Palandöken Belediyesi Aşevi"
    assert ilk_kurulum_gerekli_mi("yeni-kurum", mevcut_veri_var_mi=False) is False

    okunan = kurum_kimlik_bilgisi_getir("yeni-kurum")
    assert okunan["eposta"] == "asevi@palandoken.bel.tr"
    assert okunan["gunluk_kapasite"] == 1200


def test_gecersiz_kurum_bilgileri_reddedilir():
    ok_ad, mesaj_ad, _ = kurum_kimlik_bilgisi_kaydet(kurum_id="test", kurum_adi="AB")
    assert ok_ad is False
    assert "3 karakter" in mesaj_ad

    ok_mail, mesaj_mail, _ = kurum_kimlik_bilgisi_kaydet(
        kurum_id="test",
        kurum_adi="Geçerli Kurum Adı",
        eposta="hatali-eposta-adresi",
    )
    assert ok_mail is False
    assert "e-posta" in mesaj_mail
