"""Check the actual Playwright downloads with Poppler, Pillow and ReportLab."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image
from pypdf import PdfReader
from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel

SHOTS = Path(os.environ.get("SHOTS", "ui-results"))
ORIGIN = os.environ.get("FRONTEND_ORIGIN", "http://localhost:3000").rstrip("/")


def inspect(pdf):
    reader = PdfReader(pdf)
    assert len(reader.pages) == 1
    page = reader.pages[0]
    assert 841 < page.mediabox.width < 842 and 595 < page.mediabox.height < 596
    content = page.extract_text()
    for phrase in ("NEXUS", "Academy", "Әсел Сапар", "Anime Animation & Sakuga"):
        assert phrase in content, phrase
    assert re.search(r"\b\d\d [A-Za-z]+ 20\d\d\b", content)
    code, = re.findall(r"(?<![\w-])[A-Za-z0-9_-]{22}(?![\w-])", content)
    url = f"{ORIGIN}/certificates/{code}"
    assert [a.get_object()["/A"]["/URI"] for a in page["/Annots"]] == [url]
    expected = QRCode(None, QRErrorCorrectLevel.M)
    expected.addData(url)
    expected.make()
    n = expected.getModuleCount()
    side = 96 / (n + 8)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "raster"
        subprocess.run(["pdftoppm", "-singlefile", "-r", "216", "-png", pdf, target], check=True)
        with Image.open(target.with_suffix(".png")) as image:
            for r in range(-4, n + 4):
                for c in range(-4, n + 4):
                    x = int(3 * (673 + (4.5 + c) * side))
                    y = int(3 * (595.27559 - 46 - 96 + (4.5 + r) * side))
                    dark = sum(image.getpixel((x, y))[:3]) < 3 * 128
                    want = 0 <= r < n and 0 <= c < n and bool(expected.isDark(r, c))
                    assert dark == want, (r, c)
    print(f"ok {pdf.name} A4 landscape, text, code, URL and {n}x{n} QR with quiet zone")
    return url


for width in (360, 1280):
    first = inspect(SHOTS / f"{width}-from-course.pdf")
    second = inspect(SHOTS / f"{width}-from-profile.pdf")
    assert first == second
    print(f"ok {width} certificate identity matches across downloads")
