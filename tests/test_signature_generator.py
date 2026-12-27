import base64
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from signature_generator import (SignatureData, build_html, build_rtf, build_plain_text,
                                 safe_file_name, normalize_web_url, write_signature)
from outlook_installer import install_signature

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "signature.html"

class SignatureTests(unittest.TestCase):
    def test_html_escapes_user_input_and_optional_fields(self):
        data = SignatureData("Alex <script>", "R&D", company="Example & Co.", address="Line 1\nLine 2")
        html = build_html(data, "assets", TEMPLATE)
        self.assertIn("Alex &lt;script&gt;", html)
        self.assertIn("R&amp;D", html)
        self.assertIn("Line 1<br>Line 2", html)
        self.assertNotIn("{{", html)
        self.assertNotIn("LinkedIn", html)
        self.assertNotIn("<img", html)

    def test_links_and_validation(self):
        data = SignatureData("Alex", "Developer", phone="+1 555 0100", email="alex@example.com", website="example.com", linkedin="https://example.com/profile")
        html = build_html(data, "assets", TEMPLATE)
        self.assertIn('href="https://example.com"', html)
        self.assertIn('href="tel:+15550100"', html)
        self.assertIn('href="mailto:alex@example.com"', html)
        self.assertIn("LinkedIn", html)
        for link in ("javascript://alert", "https://user:password@example.com", "https://", "https://bad host"):
            with self.assertRaises(ValueError):
                normalize_web_url(link)
        with self.assertRaises(ValueError):
            SignatureData("", "Developer").validate()
        with self.assertRaises(ValueError):
            SignatureData("Alex", "Developer", email="invalid").validate()

    def test_rtf_preserves_unicode(self):
        data = SignatureData("Çağla", "Developer")
        rtf = build_rtf(build_plain_text(data))
        self.assertIn(r"\u199?", rtf)
        self.assertIn(r"\u287?", rtf)
        self.assertIn(r"\par ", rtf)
        rtf.encode("ascii")

    def test_safe_names(self):
        self.assertEqual(safe_file_name("CON"), "_CON")
        self.assertNotIn("/", safe_file_name("../Name"))
        self.assertFalse(safe_file_name("x. ").endswith("."))

    def test_bundle_and_duplicate_protection(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = SignatureData("Alex", "Engineer")
            first = write_signature(data, root, ROOT)
            second = write_signature(data, root, ROOT)
            self.assertNotEqual(first, second)
            for path in (first, second):
                for extension in (".htm", ".txt", ".rtf"):
                    self.assertTrue(path.with_suffix(extension).is_file())
            self.assertIn("Alex", first.read_text(encoding="utf-8-sig"))

    def test_logo_copy(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "image.png"
            image.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/n0sAAAAASUVORK5CYII="))
            data = SignatureData("Alex", "Engineer", logo=image)
            path = write_signature(data, root / "export", ROOT)
            folder = path.parent / (path.stem + "_files")
            self.assertEqual((folder / "logo.png").read_bytes(), image.read_bytes())
            self.assertIn("logo.png", path.read_text(encoding="utf-8-sig"))
            self.assertTrue((folder / "filelist.xml").is_file())

    def test_installer_delegates_without_registry_touch(self):
        with TemporaryDirectory() as tmp:
            with patch("outlook_installer.get_signatures_folder", return_value=Path(tmp)), patch("outlook_installer.configure_outlook_picture_embedding") as registry:
                name = install_signature(SignatureData("Alex", "Engineer"), ROOT)
                self.assertTrue((Path(tmp) / f"{name}.htm").exists())
                registry.assert_not_called()

if __name__ == "__main__":
    unittest.main()
