import io
import json
import zipfile

from src.guncelleme_yoneticisi import (
    korumali_guncelleme_uygula,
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
