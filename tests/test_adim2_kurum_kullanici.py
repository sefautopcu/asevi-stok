import urllib.parse
import src.kullanici_yonetimi as ky
import src.lisans_bekcisi as lb
import src.lisans_db as ldb
from src.lisans_yonetimi import lisans_anahtari_uret


def test_kurum_kullanici_anahtari_tutarliligi():
    assert ky._kurum_kullanici_kayit_anahtari("aziziye-asevi") == "kullanici_yetkileri"
    assert ky._kurum_kullanici_kayit_anahtari("erzurum-asevi") == "kurum_kullanicilari_erzurum-asevi"


def test_kullanicilari_yukle_kurum_anahtarini_kullanir(monkeypatch):
    okunan_anahtarlar = []

    def fake_ham_oku(anahtar):
        okunan_anahtarlar.append(anahtar)
        return "ok", {"admin": {"sifre": "s1$test", "tip": "admin"}}

    monkeypatch.setattr(ky.st, "session_state", {"aktif_kurum_id": "palandoken-sydv"})
    monkeypatch.setattr("src.supabase_db.SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr("src.supabase_db.SUPABASE_KEY", "test-key")
    monkeypatch.setattr("src.supabase_db._supabase_ham_oku", fake_ham_oku)

    sonuc = ky.kullanıcıları_yukle()
    assert okunan_anahtarlar == ["kurum_kullanicilari_palandoken-sydv"]
    assert "admin" in sonuc


def test_lisans_guncelle_id_url_kodlama(monkeypatch):
    istek_url = {}

    class DummyResp:
        status_code = 200
        text = ""

    def fake_patch(url, **kwargs):
        istek_url["url"] = url
        return DummyResp()

    monkeypatch.setattr(ldb, "_supabase_bilgileri_al", lambda: ("https://example.supabase.co", {"apikey": "k"}))
    monkeypatch.setattr(ldb.requests, "patch", fake_patch)

    ok, _ = ldb.lisans_guncelle("lic-001&durum=Aktif", yeni_durum="Pasif")
    assert ok is True
    assert "id=eq.lic-001%26durum%3DAktif" in istek_url["url"]


def test_aktivasyon_onceki_aktif_lisansi_pasife_ceker(monkeypatch):
    cagrilan_patch_url = []

    class DummyResp:
        def __init__(self, status_code):
            self.status_code = status_code

    def fake_patch(url, **kwargs):
        cagrilan_patch_url.append((url, kwargs.get("json")))
        return DummyResp(200)

    def fake_post(url, **kwargs):
        return DummyResp(201)

    anahtar = lisans_anahtari_uret("erzurum-asevi", "Profesyonel", "Yillik")
    monkeypatch.setattr(lb.st, "session_state", {})
    monkeypatch.setattr(lb, "_supabase_bilgileri_al", lambda: ("https://example.supabase.co", {"apikey": "k"}))
    monkeypatch.setattr(lb, "paket_tanimlarini_getir", lambda: {})
    monkeypatch.setattr(lb.requests, "patch", fake_patch)
    monkeypatch.setattr(lb.requests, "post", fake_post)

    ok, _ = lb.lisans_anahtari_ile_aktive_et("erzurum-asevi", anahtar)
    assert ok is True
    assert len(cagrilan_patch_url) == 1
    assert "durum=eq.Aktif" in cagrilan_patch_url[0][0]
    assert cagrilan_patch_url[0][1]["durum"] == "Pasif"
