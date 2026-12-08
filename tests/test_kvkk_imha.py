# tests/test_kvkk_imha.py
from src.kvkk_imha import (
    ihtiyac_sahibi_anonimlestir,
    personel_anonimlestir,
    toplu_kvkk_anonimlestir,
)


def test_ihtiyac_sahibi_anonimlestirme_kişisel_verileri_siler_istatistigi_korur():
    kayit = {
        "id": "IHT-101",
        "ad_soyad": "Mehmet Demir",
        "tc_hane": "12345678901",
        "telefon": "0532 111 22 33",
        "adres": "Aziziye Mah. No:12",
        "mahalle": "Dadaşkent",
        "hane": 4,
    }
    sonuc = ihtiyac_sahibi_anonimlestir(kayit, neden="Talep üzerine", islem_yapan="admin")
    assert "Mehmet Demir" not in sonuc["ad_soyad"]
    assert sonuc["tc_hane"] == "***********"
    assert sonuc["telefon"] == "*** *** ** **"
    assert sonuc["mahalle"] == "Dadaşkent"
    assert sonuc["hane"] == 4
    assert sonuc["kvkk_anonim"] is True


def test_toplu_kvkk_anonimlestir_sadece_secilenleri_islemeli():
    liste = [
        {"id": "PER-1", "ad_soyad": "Ali Veli", "tc": "11111111111", "iban": "TR123456", "aktif": True},
        {"id": "PER-2", "ad_soyad": "Ayşe Yılmaz", "tc": "22222222222", "iban": "TR654321", "aktif": True},
    ]
    guncel, adet, etiketler = toplu_kvkk_anonimlestir(
        liste=liste,
        secilen_idler=["PER-1"],
        kayit_turu="personel",
    )
    assert adet == 1
    assert len(etiketler) == 1
    assert guncel[0]["kvkk_anonim"] is True
    assert guncel[0]["tc"] == "***********"
    assert guncel[0]["aktif"] is False
    assert guncel[1]["ad_soyad"] == "Ayşe Yılmaz"
