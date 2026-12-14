import io
import json
import zipfile
from src.lisans_ui import _demo_paketi_zip_uret, _demo_secrets_toml_olustur


def test_demo_zip_installer_resolves_python_and_creates_desktop_shortcut():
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
