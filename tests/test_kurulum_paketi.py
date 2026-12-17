import io
import json
import zipfile
from src.lisans_ui import (
    _demo_ayar_imzasi_hesapla,
    _demo_paketi_zip_uret,
    _demo_secrets_toml_olustur,
)


def test_demo_zip_installer_resolves_python_and_creates_desktop_shortcut(test_ed25519_keys):
    secrets = _demo_secrets_toml_olustur(
        kurum_id="test-demo",
        kurum_adi="Test Demo Aşevi",
        kurum_il="ERZURUM / AZİZİYE",
        gecerlilik_gun=3,
        demo_kodu="DEMO-TEST01",
    )
    paket = _demo_paketi_zip_uret(
        demo_secrets_metni=secrets,
        kurum_adi="Test Demo Aşevi",
        kurum_kodu="test-demo",
        gecerlilik_gun=3,
        demo_kodu="DEMO-TEST01",
    )
    with zipfile.ZipFile(io.BytesIO(paket)) as arsiv:
        isimler = set(arsiv.namelist())
        assert "Demo_Dosyasi/sefaasevi_Demo.lnk" in isimler
        assert "Demo_Dosyasi/baslatici_ayar.json" in isimler
        assert "Demo_Dosyasi/src/cekirdek_paket.bin" in isimler
        assert not any(
            name.startswith("Demo_Dosyasi/src/")
            and name.endswith((".py", ".pyc"))
            and not name.endswith("__init__.py")
            for name in isimler
        )
        ayar = json.loads(arsiv.read("Demo_Dosyasi/baslatici_ayar.json").decode("utf-8"))
        assert ayar["port"] == 8503
        assert ayar["kisayol_adi"] == "sefaasevi_Demo"


def test_demo_config_signature_uses_public_key_verification(tmp_path, monkeypatch, test_ed25519_keys):
        import src.demo_ortami as demo_ortami

        src_dir = tmp_path / "src"
        src_dir.mkdir()
        monkeypatch.setattr(demo_ortami, "__file__", str(src_dir / "demo_ortami.py"))
        settings = {"demo_modu": True, "kurum_id": "test-demo"}
        settings["imza"] = _demo_ayar_imzasi_hesapla(settings)
        settings_path = tmp_path / "demo_ayar.json"
        settings_path.write_text(json.dumps(settings), encoding="utf-8")

        valid, _, loaded = demo_ortami._yerel_demo_ayar_oku_ve_dogrula()
        assert valid is True
        assert loaded["kurum_id"] == "test-demo"

        settings["kurum_id"] = "tampered-demo"
        settings_path.write_text(json.dumps(settings), encoding="utf-8")
        valid, _, _ = demo_ortami._yerel_demo_ayar_oku_ve_dogrula()
        assert valid is False
