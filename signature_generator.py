"""Generate standalone email signatures using portable HTML, text and RTF."""
from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit
import webbrowser


@dataclass(frozen=True)
class SignatureData:
    name: str
    title: str
    secondary_title: str = ""
    company: str = ""
    phone: str = ""
    email: str = ""
    website: str = ""
    address: str = ""
    linkedin: str = ""
    instagram: str = ""
    tagline: str = ""
    logo: Path | None = None

    def validate(self) -> None:
        if not self.name.strip() or not self.title.strip():
            raise ValueError("Full name and job title are required.")
        if self.email and not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", self.email):
            raise ValueError("Enter a valid email address.")
        for value in (self.website, self.linkedin, self.instagram):
            normalize_web_url(value)
        if self.logo:
            logo_extension(self.logo)


def safe_file_name(value: str) -> str:
    """Return a Windows-safe filename component."""
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", value).strip(" .")
    value = value[:110].rstrip(" .") or "Signature"
    if value.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
        value = "_" + value
    return value


def normalize_web_url(value: str) -> str:
    if not value.strip():
        return ""
    value = value.strip()
    if "://" not in value:
        value = "https://" + value
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or any(c.isspace() for c in value):
        raise ValueError("Use a valid HTTP or HTTPS link.")
    return value


def logo_extension(path: Path) -> str:
    if not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
        raise ValueError("Choose an existing logo image under 5 MB.")
    with path.open("rb") as stream:
        header = stream.read(12)
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if header[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    raise ValueError("Logo must be a PNG, JPEG or GIF image.")


def contact_row(label: str, value: str, href: str = "") -> str:
    if not value:
        return ""
    content = escape(value).replace("\n", "<br>")
    if href:
        content = f'<a href="{escape(href, quote=True)}" style="color:#334155;text-decoration:none">{content}</a>'
    return (f'<tr><td valign="top" style="padding:2px 12px 2px 0;color:#64748b;font-size:12px">{escape(label)}</td>'
            f'<td valign="top" style="padding:2px 0;color:#334155;font-size:12px;line-height:18px">{content}</td></tr>')


def build_html(data: SignatureData, asset_folder: str, template_path: Path) -> str:
    data.validate()
    logo = ""
    if data.logo:
        src = escape(f"{asset_folder}/logo{logo_extension(data.logo)}", quote=True)
        logo = (f'<td valign="middle" style="padding:12px 20px 12px 0">'
                f'<img src="{src}" width="120" alt="{escape(data.company, quote=True)}" '
                'style="display:block;width:120px;height:auto;border:0"></td>')
    title = escape(data.title)
    if data.secondary_title:
        title += " | " + escape(data.secondary_title)
    rows = "".join((
        contact_row("Phone", data.phone, "tel:" + re.sub(r"[^\d+]", "", data.phone) if data.phone else ""),
        contact_row("Email", data.email, "mailto:" + data.email if data.email else ""),
        contact_row("Web", data.website, normalize_web_url(data.website)),
        contact_row("Address", data.address),
    ))
    links = []
    for label, value in (("LinkedIn", data.linkedin), ("Instagram", data.instagram)):
        if value:
            links.append(f'<a href="{escape(normalize_web_url(value), quote=True)}" style="color:#087e8b;text-decoration:none;font-size:12px;font-weight:bold">{label}</a>')
    company = f'<p style="margin:0 0 8px;color:#64748b;font-size:12px">{escape(data.company)}</p>' if data.company else ""
    tagline = f'<p style="margin:8px 0 0;color:#64748b;font-size:12px;font-style:italic">{escape(data.tagline)}</p>' if data.tagline else ""
    footer = ('<div style="padding-top:8px;border-top:1px solid #cbd5e1;margin-top:8px">' +
              " &nbsp;|&nbsp; ".join(links) + tagline + "</div>") if links or tagline else ""
    values = {"LOGO": logo, "NAME": escape(data.name), "TITLE": title, "COMPANY": company, "CONTACT": rows, "FOOTER": footer}
    template = template_path.read_text(encoding="utf-8")
    # Single substitution prevents user text from being interpreted as template tokens.
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda m: values[m.group(1)], template)


def build_plain_text(data: SignatureData) -> str:
    return "\n".join(x for x in (data.name, data.title, data.secondary_title, data.company,
                                  data.phone, data.email, data.website, data.address,
                                  data.linkedin, data.instagram, data.tagline) if x)


def build_rtf(plain_text: str) -> str:
    """Preserve international characters with RTF UTF-16 escape sequences."""
    pieces = []
    for char in plain_text.replace("\r\n", "\n").replace("\r", "\n"):
        if char in "\\{}":
            pieces.append("\\" + char)
        elif char == "\n":
            pieces.append(r"\par ")
        elif char == "\t":
            pieces.append(r"\tab ")
        elif 32 <= ord(char) <= 126:
            pieces.append(char)
        else:
            encoded = char.encode("utf-16-le")
            for i in range(0, len(encoded), 2):
                unit = int.from_bytes(encoded[i:i+2], "little", signed=True)
                pieces.append(r"\u" + str(unit) + "?")
    return r"{\rtf1\ansi\uc1\deff0{\fonttbl{\f0 Arial;}}\fs20 " + "".join(pieces) + "}"


def write_signature(data: SignatureData, destination: Path, project_dir: Path,
                    *, stem: str | None = None) -> Path:
    """Write a new bundle without replacing any existing signature."""
    data.validate()
    destination.mkdir(parents=True, exist_ok=True)
    base = safe_file_name(stem or f"Signature - {data.name}")
    candidate = base
    counter = 2
    while any((destination / (candidate + suffix)).exists() for suffix in (".htm", ".txt", ".rtf", "_files")):
        candidate = f"{base} ({counter})"
        counter += 1
    assets = destination / f"{candidate}_files"
    template = project_dir / "templates" / "signature.html"
    html = build_html(data, assets.name, template)
    plain = build_plain_text(data)
    created = []
    try:
        if data.logo:
            assets.mkdir()
            created.append(assets)
            filename = "logo" + logo_extension(data.logo)
            shutil.copyfile(data.logo, assets / filename)
            (assets / "filelist.xml").write_text(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<xml xmlns:o="urn:schemas-microsoft-com:office:office">'
                f'<o:MainFile HRef="../{escape(candidate, quote=True)}.htm"/>'
                f'<o:File HRef="{filename}"/><o:File HRef="filelist.xml"/></xml>',
                encoding="utf-8")
        for ext, content, encoding in ((".htm", html, "utf-8-sig"), (".txt", plain, "utf-8-sig"), (".rtf", build_rtf(plain), "ascii")):
            path = destination / (candidate + ext)
            with path.open("x", encoding=encoding) as handle:
                created.append(path)
                handle.write(content)
    except Exception:
        for path in reversed(created):
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
        raise
    return destination / (candidate + ".htm")


def create_preview(data: SignatureData, project_dir: Path) -> Path:
    root = Path(tempfile.mkdtemp(prefix="email-signature-preview-"))
    path = write_signature(data, root, project_dir)
    webbrowser.open(path.as_uri())
    return path
