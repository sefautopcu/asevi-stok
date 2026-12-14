import io
import json
import zipfile
from src import guncelleme_yoneticisi
from src.guncelleme_yoneticisi import (
    korumali_guncelleme_uygula,
    surum_yayinla,
    yeni_surum_var_mi,
    yerel_surum_bilgisi_oku,
)


def test_surum_karsilastirma():
    assert yeni_surum_var_mi("2.1.0", "2.2.0") is True
    assert yeni_surum_var_mi("2.1.0", "2.1.0") is False
    assert yeni_surum_var_mi("2.2.0", "2.1.9") is False


def test_korumali_guncelleme_veri_ve_lisansi_korur(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / ".streamlit").mkdir()

    (tmp_path / "src" / "eski_modul.py").write_text("ESKI = 1\n", encoding="utf-8")
    (tmp_path / "app.py").write_text("# eski app\n", encoding="utf-8")
    lisans_dosya = tmp_path / "data" / "offline_lisans.lic"
    lisans_dosya.write_text("MUSTERI_LISANS_IMZALI", encoding="utf-8")
    secrets_dosya = tmp_path / ".streamlit" / "secrets.toml"
    secrets_dosya.write_text('KURUM_ID = "bursa-osmangazi"\n', encoding="utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("asevi-stok-main/app.py", "# yeni app v2.2.0\n")
        zf.writestr("asevi-stok-main/src/yeni_modul.py", "YENI = 2\n")
        zf.writestr(
            "asevi-stok-main/surum.json",
            json.dumps({"surum": "2.2.0", "baslik": "Yeni Ozellikler"}),
        )

    ok, msg = korumali_guncelleme_uygula(
        kok_dizin=str(tmp_path),
        zip_baytlari=buf.getvalue(),
    )
    assert ok is True, msg
    assert (tmp_path / "src" / "yeni_modul.py").is_file()
    assert not (tmp_path / "src" / "eski_modul.py").exists()
    assert (tmp_path / "app.py").read_text(encoding="utf-8") == "# yeni app v2.2.0\n"
    assert lisans_dosya.read_text(encoding="utf-8") == "MUSTERI_LISANS_IMZALI"
    assert secrets_dosya.read_text(encoding="utf-8") == 'KURUM_ID = "bursa-osmangazi"\n'
    assert yerel_surum_bilgisi_oku(str(tmp_path))["surum"] == "2.2.0"

    yedekler = list((tmp_path / "yerel_yedekler").glob("guncelleme_oncesi_*.zip"))
    assert len(yedekler) == 1


def test_update_rejects_zip_path_traversal_without_replacing_files(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "app.py").write_text("# mevcut uygulama\n", encoding="utf-8")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../disari.txt", "zararli")
        zf.writestr("paket/app.py", "# yeni uygulama\n")
        zf.writestr("paket/src/yeni.py", "YENI = True\n")

    ok, _ = korumali_guncelleme_uygula(kok_dizin=str(tmp_path), zip_baytlari=buf.getvalue())

    assert ok is False
    assert (tmp_path / "app.py").read_text(encoding="utf-8") == "# mevcut uygulama\n"
    assert not (tmp_path / "src" / "yeni.py").exists()
    assert not (tmp_path.parent / "disari.txt").exists()


def test_update_publish_failure_is_not_saved_as_local_release(tmp_path, monkeypatch):
    import requests
    from src import lisans_db

    class Response:
        status_code = 200

        def json(self):
            return []

    monkeypatch.setattr(lisans_db, "_supabase_bilgileri_al", lambda: ("https://example.test", {}))
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: type("FailedResponse", (), {"status_code": 500})(),
    )

    ok, message = surum_yayinla(
        yeni_surum="2.3.0",
        baslik="Test",
        notlar="Test release",
        indirme_url="https://example.test/package.zip",
        kok_dizin=str(tmp_path),
    )

    assert ok is False
    assert "HTTP 500" in message
    assert not (tmp_path / "surum.json").exists()


def test_update_publish_records_successful_release(tmp_path, monkeypatch):
    import requests
    from src import lisans_db

    class ReadResponse:
        status_code = 200

        def json(self):
            return []

    class WriteResponse:
        status_code = 201

    monkeypatch.setattr(lisans_db, "_supabase_bilgileri_al", lambda: ("https://example.test", {}))
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: ReadResponse())
    monkeypatch.setattr(requests, "post", lambda *args, **kwargs: WriteResponse())

    ok, _ = surum_yayinla(
        yeni_surum="2.3.0",
        baslik="Yeni sürüm",
        notlar="Test dağıtımı",
        indirme_url="https://example.test/package.zip",
        kok_dizin=str(tmp_path),
    )

    assert ok is True
    assert json.loads((tmp_path / "surum.json").read_text(encoding="utf-8"))["surum"] == "2.3.0"


def test_targeted_update_uses_customer_identity_from_local_secrets(tmp_path, monkeypatch):
    import requests
    from src import lisans_db

    secrets_dir = tmp_path / ".streamlit"
    secrets_dir.mkdir()
    (secrets_dir / "secrets.toml").write_text('KURUM_ID = "tenant-a"\n', encoding="utf-8")

    class Response:
        status_code = 200

        def json(self):
            return [{
                "veri": {
                    "aktif_surum": {
                        "surum": "2.2.0",
                        "hedef_kurumlar": ["tenant-a"],
                        "indirme_url": "https://example.test/package.zip",
                    }
                }
            }]

    monkeypatch.setattr(guncelleme_yoneticisi, "_guncelleme_feed_bilgileri_al", lambda: ("https://feed.test", "anon"))
    monkeypatch.setattr(lisans_db, "_supabase_bilgileri_al", lambda: ("", {}))
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(
        guncelleme_yoneticisi.urllib.request,
        "urlopen",
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("offline")),
    )

    matched = guncelleme_yoneticisi.uzak_surum_kontrol_et(kok_dizin=str(tmp_path))
    unmatched = guncelleme_yoneticisi.uzak_surum_kontrol_et(
        kurum_id="tenant-b",
        kok_dizin=str(tmp_path),
    )

    assert matched["guncelleme_var"] is True
    assert unmatched["guncelleme_var"] is False
