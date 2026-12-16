import os
import shutil
import subprocess
import sys
import tempfile
import zipfile


def iscc_yolu_bul() -> str | None:
    adaylar = [
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Inno Setup 6", "ISCC.exe"),
    ]
    for yol in adaylar:
        if yol and os.path.isfile(yol):
            return yol
    return shutil.which("ISCC.exe")


def zip_to_kurulum_exe(zip_yolu: str, cikti_klasoru: str | None = None) -> str:
    iscc = iscc_yolu_bul()
    if not iscc:
        raise FileNotFoundError(
            "Inno Setup (ISCC.exe) bulunamadi. Lutfen once Inno Setup 6 kurun."
        )

    zip_yolu = os.path.abspath(zip_yolu)
    if not os.path.isfile(zip_yolu):
        raise FileNotFoundError(f"ZIP dosyasi bulunamadi: {zip_yolu}")

    if not cikti_klasoru:
        cikti_klasoru = os.path.dirname(zip_yolu)
    os.makedirs(cikti_klasoru, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(zip_yolu, "r") as zf:
            zf.extractall(tmp)

        alt_klasorler = [
            os.path.join(tmp, d)
            for d in os.listdir(tmp)
            if os.path.isdir(os.path.join(tmp, d))
        ]
        kaynak_klasor = alt_klasorler[0] if len(alt_klasorler) == 1 else tmp

        lnk_dosyalari = [
            f for f in os.listdir(kaynak_klasor) if f.lower().endswith(".lnk")
        ]
        uygulama_adi = os.path.splitext(lnk_dosyalari[0])[0] if lnk_dosyalari else "sefaasevi"
        cikti_adi = os.path.splitext(os.path.basename(zip_yolu))[0] + "_Kurulum"

        iss_metni = (
            "[Setup]\n"
            f"AppName={uygulama_adi}\n"
            "AppVersion=2.1.0\n"
            f"DefaultDirName={{localappdata}}\\{uygulama_adi}\n"
            f"DefaultGroupName={uygulama_adi}\n"
            "DisableProgramGroupPage=yes\n"
            f"OutputDir={cikti_klasoru}\n"
            f"OutputBaseFilename={cikti_adi}\n"
            "Compression=lzma2\n"
            "SolidCompression=yes\n"
            "PrivilegesRequired=lowest\n"
            "WizardStyle=modern\n\n"
            "[Languages]\n"
            'Name: "turkish"; MessagesFile: "compiler:Languages\\Turkish.isl"\n\n'
            "[Files]\n"
            f'Source: "{kaynak_klasor}\\*"; DestDir: "{{app}}"; Flags: ignoreversion recursesubdirs createallsubdirs\n\n'
            "[Icons]\n"
            f'Name: "{{userdesktop}}\\{uygulama_adi}"; Filename: "{{win}}\\pyw.exe"; Parameters: """{{app}}\\baslat.py"""; WorkingDir: "{{app}}"\n'
            f'Name: "{{group}}\\{uygulama_adi}"; Filename: "{{win}}\\pyw.exe"; Parameters: """{{app}}\\baslat.py"""; WorkingDir: "{{app}}"\n\n'
            "[Run]\n"
            f'Filename: "{{win}}\\pyw.exe"; Parameters: """{{app}}\\baslat.py"""; WorkingDir: "{{app}}"; Description: "{uygulama_adi} uygulamasini simdi baslat"; Flags: nowait postinstall skipifsilent\n'
        )
        iss_yolu = os.path.join(tmp, "kurulum.iss")
        with open(iss_yolu, "w", encoding="utf-8-sig") as f:
            f.write(iss_metni)

        sonuc = subprocess.run([iscc, iss_yolu], capture_output=True, text=True)
        if sonuc.returncode != 0:
            raise RuntimeError(
                f"Inno Setup derleme hatasi:\n{sonuc.stdout}\n{sonuc.stderr}"
            )

        return os.path.join(cikti_klasoru, f"{cikti_adi}.exe")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanim: python kurulum_exe_uret.py <paket.zip>")
        sys.exit(1)
    uretildi = zip_to_kurulum_exe(sys.argv[1])
    print(f"Basariyla olusturuldu: {uretildi}")
