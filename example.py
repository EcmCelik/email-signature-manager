"""Create a fictional demonstration signature without opening Outlook."""
from pathlib import Path
from signature_generator import SignatureData, write_signature

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    sample = SignatureData(
        name="Alex Morgan", title="Software Developer", company="Example Studio",
        email="alex@example.com", phone="+1 202 555 0142", website="example.com",
        address="123 Example Avenue\nSample City",
        tagline="Create. Collaborate. Innovate."
    )
    print(write_signature(sample, ROOT / "examples", ROOT, stem="sample-signature"))
