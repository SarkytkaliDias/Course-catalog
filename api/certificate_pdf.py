"""A vector landscape certificate rendered from a fixed PostgreSQL snapshot."""
from io import BytesIO
from math import cos, pi, sin
from pathlib import Path
from threading import Lock

from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

FONTS = Path(__file__).with_name("fonts")
for style in ("Regular", "SemiBold"):
    pdfmetrics.registerFont(TTFont(style, str(FONTS / f"Inter-{style}.ttf")))
INK = "#191930"
SOFT = "#565E77"
VIOLET = "#573AD5"
GOLD = "#AB7937"
LOCK = Lock()


def qr(canvas, url, x, y, side):
    """Print an exact binary matrix with a four-module quiet zone."""
    matrix = QRCode(None, QRErrorCorrectLevel.M)
    matrix.addData(url)
    matrix.make()
    size = matrix.getModuleCount()
    unit = side / (size + 8)
    canvas.setFillColorRGB(1, 1, 1)
    canvas.rect(x, y, side, side, stroke=0, fill=1)
    canvas.setFillColor(HexColor(INK))
    path = canvas.beginPath()
    for row in range(size):
        start = None
        for col in range(size + 1):
            if col < size and matrix.isDark(row, col):
                if start is None:
                    start = col
            elif start is not None:
                path.rect(x + (4 + start)*unit, y + (3 + size - row)*unit,
                          (col-start)*unit, unit)
                start = None
    canvas.drawPath(path, stroke=0, fill=1)
    canvas.linkURL(url, (x, y, x+side, y+side), relative=0, thickness=0)


def logo(c, x, y):
    c.saveState()
    c.translate(x, y)
    c.scale(0.88, -0.88)
    for color, points in [
        (VIOLET, [(0, 30), (0, 4), (7, 4), (20, 19), (20, 4), (27, 4),
                  (27, 30), (20, 30), (7, 15), (7, 30)]),
        ("#9A83FA", [(27, 4), (34, 0), (34, 26), (27, 30)]),
        ("#9A83FA", [(0, 4), (7, 0), (14, 0), (7, 4)])]:
        path = c.beginPath()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        path.close()
        c.setFillColor(HexColor(color))
        c.drawPath(path, stroke=0, fill=1)
    c.restoreState()


def seal(c):
    c.saveState()
    c.translate(711, 475)
    c.setLineWidth(0.65)
    c.setStrokeColor(HexColor("#C49B5D"))
    for i in range(72):
        a = pi*i/36
        r = (54 if i % 2 else 59)
        c.line(45*cos(a), 45*sin(a), r*cos(a), r*sin(a))
    c.circle(0, 0, 41, stroke=1)
    c.setFillColor(HexColor("#F3EDFF"))
    c.circle(0, 0, 36, stroke=0, fill=1)
    c.setFillColor(HexColor(VIOLET))
    c.circle(0, 0, 25, stroke=0, fill=1)
    c.setLineWidth(3.5)
    c.setLineCap(1)
    c.setStrokeColor(HexColor("#FFFFFF"))
    c.line(-11, 0, -3, -8)
    c.line(-3, -8, 12, 9)
    c.restoreState()


def certificate_pdf(student, course, issued, code, origin):
    with LOCK:
        return render(student, course, issued, code, origin)


def render(student, course, issued, code, origin):
    stream = BytesIO()
    w, h = landscape(A4)
    c = Canvas(stream, pagesize=(w, h), pageCompression=1)
    c.setTitle("NEXUS Academy | Certificate of Completion")
    c.setAuthor("NEXUS Academy")

    def label(x, y, text, size=12, color=INK, font="Regular"):
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        c.drawString(x, y, text)

    def fit(value, y, max_size, color):
        value = " ".join(value.split())
        width = pdfmetrics.stringWidth(value, "SemiBold", 1) or 1
        if 665 / width >= min(max_size, 19):
            label(76, y, value, min(max_size, 665/width), color, "SemiBold")
            return
        spaces = [i for i, ch in enumerate(value) if ch == " " and 0.35 < i/len(value) < 0.65]
        at = min(spaces, key=lambda i: abs(i-len(value)/2)) if spaces else len(value)//2
        lines = [value[:at].strip(), value[at:].strip()]
        size = min(22, 665/max(pdfmetrics.stringWidth(line, "SemiBold", 1) for line in lines))
        for i, line in enumerate(lines):
            label(76, y+12-i*(size+5), line, size, color, "SemiBold")

    c.setFillColor(HexColor("#FCFBFF"))
    c.rect(0, 0, w, h, stroke=0, fill=1)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setStrokeColor(HexColor("#E4DFF1"))
    c.rect(24, 24, w-48, h-48, stroke=1, fill=1)
    c.setFillColor(HexColor(VIOLET))
    c.rect(24, 24, 7, h-48, stroke=0, fill=1)
    logo(c, 76, 523)
    label(114, 502, "NEXUS", 17, INK, "SemiBold")
    label(176, 502, "Academy", 17, SOFT)
    seal(c)
    label(76, 427, "Certificate of Completion", 38, INK, "SemiBold")
    c.setFillColor(HexColor("#C49B5D"))
    c.rect(77, 401, 53, 2, stroke=0, fill=1)
    label(76, 355, "This certificate is awarded to", 15, SOFT)
    fit(student, 300, 39, VIOLET)
    label(76, 244, "for successfully completing all published lessons in", 15, SOFT)
    fit(course, 200, 25, INK)
    c.setStrokeColor(HexColor("#DDDDE9"))
    c.line(76, 151, w-76, 151)
    label(76, 109, "DATE ISSUED", 9, GOLD, "SemiBold")
    label(76, 83, issued.strftime("%d %B %Y"), 14, INK, "SemiBold")
    label(268, 109, "CERTIFICATE CODE", 9, GOLD, "SemiBold")
    label(268, 83, code, 13, INK, "SemiBold")
    label(550, 101, "Verify online", 13, VIOLET, "SemiBold")
    label(550, 82, "Scan or select the QR", 10, SOFT)
    qr(c, f"{origin}/certificates/{code}", 673, 46, 96)
    c.showPage()
    c.save()
    return stream.getvalue()
