import ctypes
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser


def mesaj_kutusu(baslik: str, metin: str, ikon: int = 0x40) -> None:
    ctypes.windll.user32.MessageBoxW(0, metin, baslik, ikon)


def kok_dizin_bul() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def ayar_oku(kok: str) -> dict:
    ayar_yolu = os.path.join(kok, "baslatici_ayar.json")
    varsayilan = {"port": 8501, "kisayol_adi": "sefaasevi"}
    if os.path.isfile(ayar_yolu):
        try:
            with open(ayar_yolu, "r", encoding="utf-8") as f:
                veri = json.load(f)
            if isinstance(veri, dict):
                varsayilan.update(veri)
        except Exception:
            pass
    return varsayilan


def python_yollari_bul(kok: str) -> tuple[str | None, str | None]:
    gomulu_py = os.path.join(kok, "python_embed", "python.exe")
    gomulu_pyw = os.path.join(kok, "python_embed", "pythonw.exe")
    if os.path.isfile(gomulu_py):
        return gomulu_py, (gomulu_pyw if os.path.isfile(gomulu_pyw) else gomulu_py)
    py = shutil.which("python")
    pyw = shutil.which("pythonw") or py
    return py, pyw


def port_acik_mi(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0

def yerel_ag_guvenlik_duvari_izni_ver(port: int) -> None:
    """Yerel ağdaki telefonların QR PDKS ekranına erişebilmesi için port izni ekler."""
    try:
        kural_adi = f"sefaasevi_PDKS_{port}"
        kontrol = subprocess.run(
            ["netsh", "advfirewall", "firewall", "show", "rule", f"name={kural_adi}"],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
        if kontrol.returncode != 0:
            subprocess.run(
                [
                    "netsh", "advfirewall", "firewall", "add", "rule",
                    f"name={kural_adi}", "dir=in", "action=allow",
                    "protocol=TCP", f"localport={port}",
                ],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
                check=False,
            )
    except Exception:
        pass


def masaustu_kisayolu_olustur(kok: str, kisayol_adi: str) -> None:
    try:
        hedef_exe = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
        ps_komut = (
            f'$ws = New-Object -ComObject WScript.Shell; '
            f'$sc = $ws.CreateShortcut([Environment]::GetFolderPath("Desktop") + "\\{kisayol_adi}.lnk"); '
            f'$sc.TargetPath = "{hedef_exe}"; '
            f'$sc.WorkingDirectory = "{kok}"; '
            f'$sc.Save()'
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_komut],
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
    except Exception:
        pass


def paketleri_kontrol_et_ve_kur(kok: str, py_exe: str) -> bool:
    kontrol = subprocess.run(
        [py_exe, "-c", "import streamlit, pandas, openpyxl, cryptography"],
        cwd=kok,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if kontrol.returncode == 0:
        return True

    req_yolu = os.path.join(kok, "requirements.txt")
    wheels_yolu = os.path.join(kok, "wheels")
    if os.path.isdir(wheels_yolu):
        cmd = [py_exe, "-m", "pip", "install", "--no-index", f"--find-links={wheels_yolu}"]
        cmd += ["-r", req_yolu] if os.path.isfile(req_yolu) else ["streamlit", "pandas", "openpyxl", "cryptography", "fpdf2", "plotly", "requests"]
    else:
        cmd = [py_exe, "-m", "pip", "install"]
        cmd += ["-r", req_yolu] if os.path.isfile(req_yolu) else ["streamlit", "pandas", "openpyxl", "cryptography", "fpdf2", "plotly", "requests"]

    sonuc = subprocess.run(cmd, cwd=kok)
    return sonuc.returncode == 0


def ana() -> None:
    kok = kok_dizin_bul()
    os.chdir(kok)
    ayar = ayar_oku(kok)
    port = int(ayar.get("port", 8501))
    kisayol_adi = str(ayar.get("kisayol_adi") or "sefaasevi").strip()
    url = f"http://localhost:{port}"

    for klasor in ("C:\\sefaasevi_yerel\\yedekler", "C:\\sefaasevi_demo_yerel\\yedekler", "C:\\sefaasevi_admin_yerel\\yedekler"):
        os.makedirs(klasor, exist_ok=True)

    if port_acik_mi(port):
        webbrowser.open(url)
        return

    py_exe, pyw_exe = python_yollari_bul(kok)
    if not py_exe:
        mesaj_kutusu(
            "sefaasevi - Python Bulunamadı",
            "Bu bilgisayarda Python yüklü değil veya PATH'e eklenmemiş.\n"
            "Lütfen Python 3.11+ kurulumunda 'Add Python to PATH' kutucuğunu işaretleyin.",
            0x10,
        )
        return

    if not paketleri_kontrol_et_ve_kur(kok, py_exe):
        mesaj_kutusu(
            "sefaasevi - Kurulum Hatası",
            "Gerekli kütüphaneler yüklenemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.",
            0x10,
        )
        return

    masaustu_kisayolu_olustur(kok, kisayol_adi)
    yerel_ag_guvenlik_duvari_izni_ver(port)

    subprocess.Popen(
        [
            pyw_exe,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.headless",
            "true",
            "--server.port",
            str(port),
            "--server.address",
            "0.0.0.0",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=kok,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )

    for _ in range(30):
        if port_acik_mi(port):
            break
        time.sleep(0.5)

    webbrowser.open(url)


if __name__ == "__main__":
    ana()
