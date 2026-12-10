import struct

def pyw_kisayol_lnk_uret(arguman: str = "baslat.py", calisma_dizini: str = ".") -> bytes:
    """C:\\Windows\\pyw.exe dosyasini hedef alan resmi imzali Windows (.lnk) kisayolu uretir."""
    header = (
        struct.pack("<I", 0x4C)
        + b"\x01\x14\x02\x00\x00\x00\x00\x00\xc0\x00\x00\x00\x00\x00\x00F"
        + struct.pack("<I", 0x01 | 0x10 | 0x20 | 0x80)
        + struct.pack("<I", 0x20)
        + struct.pack("<QQQ", 0, 0, 0)
        + struct.pack("<I", 0)
        + struct.pack("<i", 0)
        + struct.pack("<I", 1)
        + struct.pack("<H", 0)
        + struct.pack("<HII", 0, 0, 0)
    )

    item_bilgisayar = (
        struct.pack("<H", 20)
        + b"\x1f\x50\xe0\x4f\xd0\x20\xea\x3a\x69\x10\xa2\xd8\x08\x00\x2b\x30\x30\x9d"
    )
    item_surucu = struct.pack("<H", 25) + b"\x2fC:\\" + (b"\x00" * 20)
    item_windows = (
        struct.pack("<H", 21)
        + b"\x31"
        + struct.pack("<IHHH", 0, 0, 0, 0x10)
        + b"WINDOWS\x00"
    )
    item_pyw = (
        struct.pack("<H", 21)
        + b"\x32"
        + struct.pack("<IHHH", 0, 0, 0, 0x20)
        + b"pyw.exe\x00"
    )
    idlist = item_bilgisayar + item_surucu + item_windows + item_pyw + b"\x00\x00"
    idlist_blok = struct.pack("<H", len(idlist)) + idlist

    def _u16(metin: str) -> bytes:
        return struct.pack("<H", len(metin)) + metin.encode("utf-16le")

    return header + idlist_blok + _u16(calisma_dizini) + _u16(arguman) + b"\x00\x00\x00\x00"


def baslat_py_icerigi() -> str:
    """Musteri bilgisayarinda eksik kutuphaneleri kuran ve uygulamayi acan baslat.py kodu."""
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


def _masaustu_kisayolu_guncelle(kisayol_adi: str) -> None:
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
        sonuc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", req_yolu],
            creationflags=NO_WINDOW,
        )
        return sonuc.returncode == 0

    basarili = [False]
    pencere = tk.Tk()
    pencere.title("sefaasevi - Sistem Haz\\u0131rlan\\u0131yor")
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
        value="\\u0130lk kurulum i\\u00e7in gerekli k\\u00fct\\u00fcphaneler y\\u00fckleniyor, l\\u00fctfen bekleyin..."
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
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
                creationflags=NO_WINDOW,
            )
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


def main() -> None:
    ayar = _ayar_oku()
    port = int(ayar.get("port", 8501))
    kisayol_adi = str(ayar.get("kisayol_adi", "sefaasevi")).strip() or "sefaasevi"

    if not _kutuphaneler_hazir_mi():
        if not _arayuzlu_kurulum_yap():
            return

    _masaustu_kisayolu_guncelle(kisayol_adi)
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
        for _ in range(35):
            if _port_acik_mi(port):
                break
            time.sleep(0.4)

    webbrowser.open(url)


if __name__ == "__main__":
    main()
'''
