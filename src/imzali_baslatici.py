import struct


def _id_item(govde: bytes) -> bytes:
    return struct.pack("<H", len(govde) + 2) + govde


def powershell_kisayol_lnk_uret(ps1_dosya_adi: str = "kur_ve_baslat.ps1") -> bytes:
    """Microsoft imzali powershell.exe hedefini bulundugu klasorde calistiran gecerli Windows (.lnk) kisayolu."""
    header = (
        struct.pack("<I", 0x4C)
        + b"\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00\x46"
        + struct.pack("<I", 0x01 | 0x10 | 0x20 | 0x80)  # HasLinkTargetIDList | HasWorkingDir | HasArguments | IsUnicode
        + struct.pack("<I", 0x20)
        + struct.pack("<QQQ", 0, 0, 0)
        + struct.pack("<I", 0)
        + struct.pack("<i", 1)
        + struct.pack("<I", 1)
        + struct.pack("<H", 0)
        + struct.pack("<HII", 0, 0, 0)
    )

    def _klasor_item(ad: str) -> bytes:
        b_ad = ad.encode("ascii") + b"\x00"
        if len(b_ad) % 2 != 0:
            b_ad += b"\x00"
        return _id_item(b"\x31\x00\x00\x00\x00\x00\x00\x00\x00\x00\x10\x00" + b_ad)

    def _dosya_item(ad: str) -> bytes:
        b_ad = ad.encode("ascii") + b"\x00"
        if len(b_ad) % 2 != 0:
            b_ad += b"\x00"
        return _id_item(b"\x32\x00\x00\x00\x00\x00\x00\x00\x00\x00\x20\x00" + b_ad)

    idlist = (
        _id_item(b"\x1f\x50\xe0\x4f\xd0\x20\xea\x3a\x69\x10\xa2\xd8\x08\x00\x2b\x30\x30\x9d")
        + _id_item(b"\x2fC:\\" + (b"\x00" * 20))
        + _klasor_item("Windows")
        + _klasor_item("System32")
        + _klasor_item("WindowsPowerShell")
        + _klasor_item("v1.0")
        + _dosya_item("powershell.exe")
        + b"\x00\x00"
    )
    idlist_blok = struct.pack("<H", len(idlist)) + idlist

    calisma_dizini = "."
    wdir_blok = struct.pack("<H", len(calisma_dizini)) + calisma_dizini.encode("utf-16le")
    arguman = f'-NoProfile -ExecutionPolicy Bypass -File "{ps1_dosya_adi}"'
    arg_blok = struct.pack("<H", len(arguman)) + arguman.encode("utf-16le")
    return header + idlist_blok + wdir_blok + arg_blok + b"\x00\x00\x00\x00"


def kur_ve_baslat_ps1_icerigi() -> str:
    """Musteri bilgisayarinda Python yoksa otomatik kuran ve baslat.py calistiran PowerShell betigi."""
    return """$ErrorActionPreference = "SilentlyContinue"
$KokDizin = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $KokDizin

Get-ChildItem -Path $KokDizin -Recurse -File | Unblock-File

function Python-Bul {
    $adaylar = @()
    $cmdPy = Get-Command python -ErrorAction SilentlyContinue
    if ($cmdPy -and $cmdPy.Source -notlike "*WindowsApps*") { $adaylar += $cmdPy.Source }
    $yollar = @(
        "$env:LocalAppData\\Programs\\Python\\Python313\\python.exe",
        "$env:LocalAppData\\Programs\\Python\\Python312\\python.exe",
        "$env:LocalAppData\\Programs\\Python\\Python311\\python.exe",
        "C:\\Program Files\\Python313\\python.exe",
        "C:\\Program Files\\Python312\\python.exe"
    )
    foreach ($y in $yollar) { if (Test-Path $y) { $adaylar += $y } }
    if ($adaylar.Count -gt 0) { return $adaylar[0] }
    return $null
}

$PyExe = Python-Bul
if (-not $PyExe) {
    Write-Host "======================================================" -ForegroundColor Cyan
    Write-Host "  sefaasevi - Ilk Kurulum Hazirlaniyor" -ForegroundColor Green
    Write-Host "  Bilgisayarda Python bulunamadi, otomatik kuruluyor..." -ForegroundColor Yellow
    Write-Host "======================================================" -ForegroundColor Cyan

    if (Get-Command winget -ErrorAction SilentlyContinue) {
        winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
    }
    $PyExe = Python-Bul
    if (-not $PyExe) {
        $tmpSetup = Join-Path $env:TEMP "python-3.12.8-amd64.exe"
        Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe" -OutFile $tmpSetup
        Start-Process -FilePath $tmpSetup -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0" -Wait
        $PyExe = Python-Bul
    }
}

if (-not $PyExe) {
    Write-Host "[HATA] Python otomatik kurulamadi. Internet baglantinizi kontrol edin." -ForegroundColor Red
    Read-Host "Cikmak icin Enter tusuna basin"
    exit 1
}

$PywExe = Join-Path (Split-Path -Parent $PyExe) "pythonw.exe"
if (Test-Path $PywExe) {
    Start-Process -FilePath $PywExe -ArgumentList "`"$KokDizin\\baslat.py`"" -WorkingDirectory $KokDizin
} else {
    Start-Process -FilePath $PyExe -ArgumentList "`"$KokDizin\\baslat.py`"" -WorkingDirectory $KokDizin
}
"""


def baslat_py_icerigi() -> str:
    """Eksik kutuphaneleri arayuzlu pencereyle kuran, kisayolu guncelleyen ve uygulamayi acan baslat.py."""
    return '''import json
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser

KOK_DIZIN = os.path.dirname(os.path.abspath(__file__))
os.chdir(KOK_DIZIN)
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _ayar_oku() -> dict:
    ayar_yolu = os.path.join(KOK_DIZIN, "baslatici_ayar.json")
    if os.path.isfile(ayar_yolu):
        try:
            with open(ayar_yolu, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"port": 8501, "kisayol_adi": "sefaasevi"}


def _port_acik_mi(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


def _kutuphaneler_hazir_mi() -> bool:
    for modul in ("streamlit", "pandas", "openpyxl", "cryptography", "docx"):
        try:
            __import__(modul)
        except ImportError:
            return False
    return True


def _masaustu_kisayolu_olustur(kisayol_adi: str) -> None:
    if os.name != "nt":
        return
    try:
        masaustu = os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")
        if not os.path.isdir(masaustu):
            return
        lnk_yolu = os.path.join(masaustu, f"{kisayol_adi}.lnk")
        baslat_yolu = os.path.join(KOK_DIZIN, "baslat.py")
        ps_komut = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$sc = $ws.CreateShortcut('{lnk_yolu}'); "
            f"$sc.TargetPath = '{sys.executable}'; "
            f"$sc.Arguments = '\\\"{baslat_yolu}\\\"'; "
            f"$sc.WorkingDirectory = '{KOK_DIZIN}'; "
            "$sc.Save()"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_komut],
            creationflags=NO_WINDOW,
            timeout=8,
        )
    except Exception:
        pass


def _arayuzlu_kurulum_yap() -> bool:
    req_yolu = os.path.join(KOK_DIZIN, "requirements.txt")
    if not os.path.isfile(req_yolu):
        return True

    try:
        import tkinter as tk
        from tkinter import ttk
    except Exception:
        sonuc = subprocess.run([sys.executable, "-m", "pip", "install", "-r", req_yolu])
        return sonuc.returncode == 0

    basarili = [False]
    pencere = tk.Tk()
    pencere.title("sefaasevi - Sistem Kuruluyor")
    pencere.geometry("460x185")
    pencere.resizable(False, False)
    pencere.configure(bg="#040711")

    tk.Label(
        pencere,
        text="sefaasevi - Kurumsal A\\u015fevi Y\\u00f6netim Sistemi",
        font=("Segoe UI", 12, "bold"),
        fg="#10b981",
        bg="#040711",
    ).pack(pady=(22, 6))

    durum_var = tk.StringVar(
        value="Gerekli k\\u00fct\\u00fcphaneler y\\u00fckleniyor, l\\u00fctfen bekleyin (yakla\\u015f\\u0131k 1-2 dk)..."
    )
    tk.Label(
        pencere,
        textvariable=durum_var,
        font=("Segoe UI", 9),
        fg="#e2e8f0",
        bg="#040711",
        wraplength=410,
    ).pack(pady=(0, 14))

    bar = ttk.Progressbar(pencere, mode="indeterminate", length=380)
    bar.pack(pady=(0, 14))
    bar.start(12)

    def _islem():
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], creationflags=NO_WINDOW)
            sonuc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", req_yolu],
                capture_output=True,
                text=True,
                creationflags=NO_WINDOW,
            )
            basarili[0] = sonuc.returncode == 0
            if not basarili[0]:
                durum_var.set("Kurulum hatas\\u0131 olu\\u015ftu. \\u0130nternet ba\\u011flant\\u0131n\\u0131z\\u0131 kontrol edin.")
        except Exception as exc:
            durum_var.set(f"Hata: {exc}")
        finally:
            pencere.after(600, pencere.destroy)

    threading.Thread(target=_islem, daemon=True).start()
    pencere.mainloop()
    return basarili[0]


def _eski_pyc_temizle() -> None:
    for kok, _, dosyalar in os.walk(KOK_DIZIN):
        for ad in dosyalar:
            if ad.endswith(".pyc"):
                tam_pyc = os.path.join(kok, ad)
                py_karsilik = tam_pyc[:-1]
                if os.path.isfile(py_karsilik):
                    try:
                        os.remove(tam_pyc)
                    except OSError:
                        pass


def main() -> None:
    _eski_pyc_temizle()
    ayar = _ayar_oku()
    port = int(ayar.get("port", 8501))
    kisayol_adi = str(ayar.get("kisayol_adi", "sefaasevi")).strip() or "sefaasevi"

    if not _kutuphaneler_hazir_mi():
        if not _arayuzlu_kurulum_yap():
            return

    try:
        from src.guncelleme_yoneticisi import korumali_guncelleme_uygula, uzak_surum_kontrol_et
        _g_durum = uzak_surum_kontrol_et(kok_dizin=KOK_DIZIN, zaman_asimi=2.5)
        if _g_durum.get("guncelleme_var") and _g_durum.get("zorunlu"):
            korumali_guncelleme_uygula(
                indirme_url=_g_durum.get("indirme_url", ""),
                yeni_surum_veri=_g_durum,
                kok_dizin=KOK_DIZIN,
            )
    except Exception:
        pass

    _masaustu_kisayolu_olustur(kisayol_adi)
    url = f"http://localhost:{port}"

    if not _port_acik_mi(port):
        subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                os.path.join(KOK_DIZIN, "app.py"),
                "--server.headless",
                "true",
                "--server.port",
                str(port),
                "--browser.gatherUsageStats",
                "false",
            ],
            cwd=KOK_DIZIN,
            creationflags=NO_WINDOW,
        )
        for _ in range(40):
            if _port_acik_mi(port):
                break
            time.sleep(0.4)

    webbrowser.open(url)


if __name__ == "__main__":
    main()
'''
