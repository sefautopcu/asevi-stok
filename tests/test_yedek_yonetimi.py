import sqlite3
from pathlib import Path
from src.yedek_yonetimi import tam_yedek_geri_yukle, tam_yedek_paketi_olustur


def _ornek_sqlite_olustur(yol: Path, deger: str) -> None:
    conn = sqlite3.connect(str(yol))
    try:
        conn.execute("CREATE TABLE test_tablo (id INTEGER PRIMARY KEY, ad TEXT);")
        conn.execute("INSERT INTO test_tablo (ad) VALUES (?);", (deger,))
        conn.commit()
    finally:
        conn.close()


def test_tam_yedek_olustur_ve_geri_yukle(tmp_path: Path):
    kaynak_db = tmp_path / "kaynak.sqlite"
    hedef_db = tmp_path / "hedef.sqlite"
    hedef_key = tmp_path / ".fernet_key"

    _ornek_sqlite_olustur(kaynak_db, "Aziziye Asevi Yedek Veri")
    _ornek_sqlite_olustur(hedef_db, "Eski Veri")

    zip_bytes, dosya_adi, manifest = tam_yedek_paketi_olustur(
        kurum_adi="Aziziye Aşevi",
        sqlite_yolu=kaynak_db,
        fernet_anahtari="ORNEK_TEST_FERNET_ANAHTARI_12345=",
    )

    assert dosya_adi.startswith("sefaasevi_tam_yedek_Aziziye_Asevi_")
    assert manifest["anahtar_dahil"] is True

    ok, mesaj, geri_manifest = tam_yedek_geri_yukle(
        zip_baytlari=zip_bytes,
        hedef_sqlite_yolu=hedef_db,
        hedef_anahtar_yolu=hedef_key,
    )

    assert ok is True
    assert geri_manifest["kurum_adi"] == "Aziziye Aşevi"
    assert hedef_key.read_text(encoding="utf-8") == "ORNEK_TEST_FERNET_ANAHTARI_12345="

    conn = sqlite3.connect(str(hedef_db))
    try:
        satir = conn.execute("SELECT ad FROM test_tablo;").fetchone()
        assert satir[0] == "Aziziye Asevi Yedek Veri"
    finally:
        conn.close()

    bak_dosyalar = list(tmp_path.glob("sefaasevi_geri_yukleme_oncesi_*.sqlite.bak"))
    assert len(bak_dosyalar) == 1


def test_bozuk_zip_geri_yukleme_reddedilir(tmp_path: Path):
    hedef_db = tmp_path / "hedef.sqlite"
    ok, mesaj, _ = tam_yedek_geri_yukle(b"bozuk-veri", hedef_sqlite_yolu=hedef_db)
    assert ok is False
    assert "ZIP" in mesaj
