import io
import zipfile

from src.lisans_ui import _demo_paketi_zip_uret


def test_demo_zip_installer_resolves_python_and_creates_desktop_shortcut():
    paket = _demo_paketi_zip_uret(
        demo_secrets_metni='KURUM_ID = "test-demo"\n',
        kurum_adi="Örnek Demo Kurumu",
        kurum_kodu="test-demo",
        gecerlilik_gun=3,
        demo_kodu="DEMO-TEST123",
    )

    with zipfile.ZipFile(io.BytesIO(paket)) as arsiv:
        kurulum = arsiv.read("Demo_Dosyasi/Kurulum.bat").decode("utf-8")
        python_kontrol = arsiv.read("Demo_Dosyasi/PYTHON_SURUM_KONTROL.bat").decode("utf-8")
        baslat = arsiv.read("Demo_Dosyasi/sefaasevi_Demo_ArkaPlan.bat").decode("ascii")

    assert 'call "%~dp0PYTHON_SURUM_KONTROL.bat"' in kurulum
    assert "CreateShortcut" in kurulum
    assert "%PYTHON_EXE%" in kurulum
    assert "Python%BEKLENEN_PY_DIR%\\python.exe" in python_kontrol
    assert "Invoke-WebRequest" in python_kontrol
    assert "Include_pip=1" in python_kontrol
    assert "Python311" not in python_kontrol
    assert 'start "" "https://www.python.org/downloads/"' not in python_kontrol
    assert 'start "" /B "%PYTHONW_EXE%"' in baslat
