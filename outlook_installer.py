"""Local signature installation for Windows classic Outlook."""
import os
import sys
from pathlib import Path
from signature_generator import SignatureData, write_signature


def get_signatures_folder() -> Path:
    if sys.platform != "win32":
        raise RuntimeError("Direct installation is available only on Windows with classic Outlook.")
    appdata = os.environ.get("APPDATA")
    if not appdata:
        raise RuntimeError("Windows APPDATA directory is not available.")
    return Path(appdata) / "Microsoft" / "Signatures"


def configure_outlook_picture_embedding() -> None:
    """Optional, explicitly requested Office 16.0 registry setting."""
    if sys.platform != "win32":
        raise RuntimeError("This setting is available only on Windows.")
    import winreg
    key = r"Software\Microsoft\Office\16.0\Outlook\Options\Mail"
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
        winreg.SetValueEx(handle, "Send Pictures With Document", 0, winreg.REG_DWORD, 1)


def install_signature(data: SignatureData, project_dir: Path) -> str:
    """Create a new signature bundle; never change the registry implicitly."""
    return write_signature(data, get_signatures_folder(), project_dir).stem
