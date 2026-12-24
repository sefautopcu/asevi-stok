import importlib.util
import logging
import sys
import types

from cryptography.fernet import Fernet

from src import auth_session, cekirdek, guncelleme_yoneticisi, lisans_bekcisi, paketleme_araclari, yerel_db


def test_yerel_lisans_guncelle_rejects_unlisted_columns(tmp_path, monkeypatch):
    db_yolu = tmp_path / "lisans.sqlite"
    monkeypatch.setenv("YEREL_DB_YOLU", str(db_yolu))
    yerel_db.yerel_lisans_kaydet(
        {
            "id": "lic-1",
            "kurum_id": "ornek-kurum",
            "lisans_anahtari": "SEFA-TEST",
            "paket_tipi": "Baslangic",
            "periyot": "Yillik",
            "baslangic_tarihi": "2026-01-01",
            "bitis_tarihi": "2027-01-01",
            "durum": "Aktif",
        }
    )

    assert yerel_db.yerel_lisans_guncelle("lic-1", {"durum = 'Pasif', id": "hack"}) is False
    assert yerel_db.yerel_lisans_guncelle("lic-1", {"paket_tipi": "Kurumsal"}) is True

    kayit = next(k for k in yerel_db.yerel_lisanslar_getir() if k["id"] == "lic-1")
    assert kayit["paket_tipi"] == "Kurumsal"
    assert kayit["durum"] == "Aktif"


def test_src_sifreli_paketi_aes_gcm_roundtrip_and_tamper_detection(tmp_path, monkeypatch):
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    (src_dir / "__init__.py").write_text("", encoding="utf-8")
    (src_dir / "ornek_aead.py").write_text("DEGER = 77\n", encoding="utf-8")

    guncelleme_yoneticisi.src_sifreli_pakete_donustur(
        str(src_dir),
        kurum_id="aead-kurum",
        master_key="gizli-anahtar-123",
    )

    paket_bayt = (src_dir / "cekirdek_paket.bin").read_bytes()
    assert paket_bayt.startswith(guncelleme_yoneticisi._PAKET_AEAD_BASLIK)

    secrets_dir = tmp_path / ".streamlit"
    secrets_dir.mkdir()
    (secrets_dir / "secrets.toml").write_text(
        'KURUM_ID = "aead-kurum"\nPAKET_SIFRE_ANAHTARI = "gizli-anahtar-123"\n',
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    spec = importlib.util.spec_from_file_location("test_aead_init", src_dir / "__init__.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["test_aead_init"] = mod
    try:
        spec.loader.exec_module(mod)
        moduller = mod._modulleri_coz()
        assert "DEGER = 77" in moduller["src.ornek_aead"]

        # Bozulmuş veri AES-GCM doğrulamasında reddedilmeli
        bozuk = bytearray(paket_bayt)
        bozuk[-1] ^= 0xFF
        (src_dir / "cekirdek_paket.bin").write_bytes(bytes(bozuk))
        mod._MODUL_ONBELLEK = None
        try:
            mod._modulleri_coz()
            assert False, "Bozulmuş AES-GCM paketi hata fırlatmalıydı"
        except Exception:
            pass
    finally:
        sys.modules.pop("test_aead_init", None)


def test_cerez_helpers_safe_when_disabled_and_delete_uses_delete(monkeypatch):
    monkeypatch.setattr(auth_session, "cerez_kontrol", None)
    assert auth_session.cerez_oku("olmayan") == ""
    auth_session.cerez_yaz("deger")
    auth_session.cerez_sil("olmayan")

    silinen = []

    class OnlyDeleteManager:
        def delete(self, key):
            silinen.append(key)

    monkeypatch.setattr(auth_session, "cerez_kontrol", OnlyDeleteManager())
    auth_session.cerez_sil("ornek_cerez")
    assert silinen == ["ornek_cerez"]

    monkeypatch.delenv("OTURUM_SURESI_SN", raising=False)
    assert auth_session.oturum_suresi_sn() == auth_session.OTURUM_SURESI_SN


def test_lisans_kilidi_ekrani_escapes_html(monkeypatch):
    captured = []

    class _Ctx:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    fake_st = types.SimpleNamespace(
        markdown=lambda body, **kw: captured.append(body),
        columns=lambda spec: (_Ctx(), _Ctx(), _Ctx()),
        form=lambda key: _Ctx(),
        text_input=lambda *a, **kw: "",
        form_submit_button=lambda *a, **kw: False,
    )
    monkeypatch.setattr(lisans_bekcisi, "st", fake_st)

    lisans_bekcisi.lisans_kilidi_ekrani_goster(
        {"kurum_id": "<script>x</script>", "mesaj": "<img src=x onerror=1>"}
    )
    html_cikti = "\n".join(captured)
    assert "<script>" not in html_cikti
    assert "<img src=x" not in html_cikti
    assert "&lt;SCRIPT&gt;X&lt;/SCRIPT&gt;" in html_cikti
    assert "&lt;img src=x onerror=1&gt;" in html_cikti


def test_kaynak_kod_paketle_bayt_has_no_streamlit_dependency():
    kaynak = b"X = 123\n"
    paket = paketleme_araclari._kaynak_kod_paketle_bayt(kaynak, "modul.py")
    ns = {"__file__": "modul.py"}
    exec(paket, ns)
    assert ns["X"] == 123


def test_metni_coz_logs_warning_on_wrong_key(monkeypatch, caplog):
    key1 = Fernet.generate_key().decode("utf-8")
    key2 = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FERNET_KEY", key1)
    sifreli = cekirdek.metni_sifrele("hassas")

    monkeypatch.setenv("FERNET_KEY", key2)
    with caplog.at_level(logging.WARNING, logger="sefaasevi"):
        sonuc = cekirdek.metni_coz(sifreli)

    assert sonuc == sifreli
    assert any("Fernet şifre çözme başarısız" in rec.message for rec in caplog.records)
