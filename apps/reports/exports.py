import csv
import io
from xml.sax.saxutils import escape

from django.http import HttpResponse
from django.utils import timezone
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def safe(value):
    """Stop spreadsheet programs from running text as a formula."""
    text = str(value)
    return "'" + text if isinstance(value, str) and text[:1] in ("=", "+", "-", "@") else text


def attachment(content, content_type, filename):
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def to_csv(name, rows, user=None, start=None, end=None):
    output = io.StringIO()
    if rows:
        writer = csv.writer(output)
        writer.writerow(rows[0].keys())
        writer.writerows([safe(v) for v in row.values()] for row in rows)
    else:
        output.write("No data\n")
    return attachment(output.getvalue(), "text/csv", f"{name}-report.csv")


# The same colours as the web app.
GREEN, DARK, LIGHT, INK, MUTED, RED, LINE, BG = map(colors.HexColor, (
    "#15965d", "#14532d", "#dcfce7", "#172b23", "#5f7268", "#c93d47", "#e5ece7", "#f5f8f6"))
PAGE = landscape(A4)
MARGIN = 36
WIDTH = PAGE[0] - 2 * MARGIN
TITLES = {"portfolio": "Portfolio report", "trading": "Trading report", "wallet": "Wallet statement",
          "pnl": "Profit and loss report", "monthly": "Monthly performance"}
SIGNED = {"realized_pnl", "unrealized_pnl", "total_pnl", "amount"}
TEXT = ParagraphStyle("text", fontName="Helvetica", fontSize=8, leading=10, textColor=INK)
HEADING = ParagraphStyle("heading", parent=TEXT, fontName="Helvetica-Bold", fontSize=12, leading=16,
                         textColor=DARK, spaceAfter=6)


def grouped(value, places=2):
    """Nepali digit grouping: 12,34,567.00"""
    whole, _, part = f"{abs(float(value)):.{places}f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    pairs = []
    while head:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    text = ",".join(pairs + [tail]) + (f".{part}" if part else "")
    return f"-{text}" if float(value) < 0 and float(text.replace(",", "")) else text


def is_number(value):
    return not isinstance(value, (str, bool)) and value is not None


def total(rows, key):
    return sum((float(r[key]) for r in rows), 0.0)


def summary(name, rows):
    """(label, value, colour by sign) for the cards above the table."""
    money = lambda label, value, signed=False: (label, f"Rs {grouped(value)}", value if signed else None)
    count = lambda label, value: (label, grouped(value, 0), None)
    if name == "portfolio":
        return [count("Stocks held", len(rows)), money("Invested", total(rows, "investment")),
                money("Market value", total(rows, "market_value")),
                money("Unrealized profit/loss", total(rows, "unrealized_pnl"), True)]
    if name == "trading":
        return [count("Trades", len(rows)),
                money("Bought", total([r for r in rows if r["side"] == "BUY"], "net_amount")),
                money("Sold", total([r for r in rows if r["side"] == "SELL"], "net_amount")),
                money("Realized profit/loss", total(rows, "realized_pnl"), True)]
    if name == "wallet":  # rows are newest first
        return [count("Entries", len(rows)), money("Closing balance", float(rows[0]["balance_after"])),
                money("Money in", total([r for r in rows if r["amount"] > 0], "amount")),
                money("Money out", -total([r for r in rows if r["amount"] < 0], "amount"))]
    return [money("Realized profit/loss", total(rows, "realized_pnl"), True),
            money("Charges paid", total(rows, "charges")),
            count("Trades" if name == "monthly" else "Stocks",
                  total(rows, "trades") if name == "monthly" else len(rows))]


def cards(items):
    cells = []
    for label, value, sign in items:
        colour = INK if not sign else (GREEN if sign > 0 else RED)
        cells.append([Paragraph(label, ParagraphStyle("l", parent=TEXT, textColor=MUTED)),
                      Paragraph(value, ParagraphStyle("v", parent=TEXT, fontName="Helvetica-Bold",
                                                      fontSize=15, leading=20, textColor=colour))])
    table = Table([cells], colWidths=[WIDTH / len(cells)] * len(cells))
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BG), ("LINEAFTER", (0, 0), (-2, -1), 8, colors.white),
        ("LINEBEFORE", (0, 0), (-1, -1), 3, GREEN), ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return table


def chart(name, rows):
    """Horizontal bars. Gains go right in green, losses go left in red."""
    spec = {"portfolio": ("Value by stock", "symbol", "market_value"),
            "pnl": ("Profit/loss by stock", "symbol", "total_pnl" if rows and "total_pnl" in rows[0] else "realized_pnl"),
            "monthly": ("Realized profit/loss by month", "month", "realized_pnl")}.get(name)
    if not spec:
        return []
    title, key, value = spec
    data = [(str(r[key]), float(r[value])) for r in rows]
    data = sorted(data, key=lambda d: d[0], reverse=True)[:12] if name == "monthly" else \
        sorted(data, key=lambda d: abs(d[1]), reverse=True)[:10]
    largest = max((abs(v) for _, v in data), default=0)
    if not largest:
        return []
    negative = any(v < 0 for _, v in data)
    left, right, row = 90, WIDTH - 90, 18
    zero = (left + right) / 2 if negative else left
    span = right - zero
    drawing = Drawing(WIDTH, row * len(data))
    drawing.add(Line(zero, 0, zero, row * len(data), strokeColor=LINE))
    for i, (label, v) in enumerate(data):
        y = row * (len(data) - 1 - i)
        size = abs(v) / largest * span
        x = zero - size if v < 0 else zero
        drawing.add(Rect(x, y + 4, size, 10, fillColor=RED if v < 0 else GREEN, strokeColor=None))
        drawing.add(String(0, y + 6, label, fontName="Helvetica-Bold", fontSize=8, fillColor=INK))
        drawing.add(String(WIDTH, y + 6, grouped(v), fontName="Helvetica", fontSize=8,
                           fillColor=INK, textAnchor="end"))
    return [Paragraph(title, HEADING), drawing, Spacer(1, 14)]


def data_table(rows):
    keys = list(rows[0])
    numeric = [i for i, k in enumerate(keys) if is_number(rows[0][k])]
    headings = [k.replace("_pnl", " profit/loss").replace("_", " ").capitalize() for k in keys]
    head = ParagraphStyle("head", parent=TEXT, fontName="Helvetica-Bold", textColor=colors.white)
    data = [[Paragraph(h, ParagraphStyle("r", parent=head, alignment=2) if i in numeric else head)
             for i, h in enumerate(headings)]]
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), DARK), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE), ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ] + [("ALIGN", (i, 1), (i, -1), "RIGHT") for i in numeric]
    for r, row in enumerate(rows, start=1):
        line = []
        for c, key in enumerate(keys):
            value = row[key]
            if key == "description":
                line.append(Paragraph(escape(str(value)), TEXT))
                continue
            line.append(grouped(value, 0 if isinstance(value, int) else 2) if is_number(value) else str(value))
            if value in ("BUY", "SELL"):
                style += [("TEXTCOLOR", (c, r), (c, r), GREEN if value == "BUY" else RED),
                          ("FONTNAME", (c, r), (c, r), "Helvetica-Bold")]
            elif key in SIGNED and value:
                style.append(("TEXTCOLOR", (c, r), (c, r), GREEN if value > 0 else RED))
        data.append(line)
    weights = [2.6 if k == "description" else 1.3 if k == "date" else 1 for k in keys]
    table = Table(data, colWidths=[WIDTH * w / sum(weights) for w in weights], repeatRows=1)
    table.setStyle(TableStyle(style))
    return table


def to_pdf(name, rows, user=None, start=None, end=None):
    buffer = io.BytesIO()
    title = TITLES.get(name, f"{name.title()} report")
    period = ""
    if start or end:
        day = lambda value: value.strftime("%d %b %Y")
        period = f"{day(start) if start else 'Beginning'} to {day(end) if end else 'today'}"
    owner = (user.get_full_name() or user.username) if user else ""
    created = timezone.localtime().strftime("%d %b %Y, %I:%M %p")

    def decorate(canvas, doc):
        canvas.saveState()
        width, height = PAGE
        canvas.setFillColor(DARK)
        canvas.rect(0, height - 74, width, 74, fill=1, stroke=0)
        canvas.setFillColor(GREEN)
        canvas.rect(0, height - 79, width, 5, fill=1, stroke=0)
        canvas.setFillColor(LIGHT)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(MARGIN, height - 27, "Virtual NEPSE")
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 22)
        canvas.drawString(MARGIN, height - 56, title)
        canvas.setFont("Helvetica", 9)
        if period:
            canvas.drawRightString(width - MARGIN, height - 66, f"Period: {period}")
        canvas.drawRightString(width - MARGIN, height - 36, f"Prepared for {owner}")
        canvas.drawRightString(width - MARGIN, height - 52, f"{created} (Nepal time)")
        canvas.setStrokeColor(LINE)
        canvas.line(MARGIN, 34, width - MARGIN, 34)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(MARGIN, 22, "Virtual trading for practice only. No real money or shares are involved.")
        canvas.drawRightString(width - MARGIN, 22, f"Page {doc.page}")
        canvas.restoreState()

    if rows:
        story = [cards(summary(name, rows)), Spacer(1, 16), *chart(name, rows),
                 Paragraph("Details", HEADING), data_table(rows)]
    else:
        story = [Paragraph("There is nothing to report for this period.", HEADING)]
    doc = SimpleDocTemplate(buffer, pagesize=PAGE, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=100, bottomMargin=48, title=title, author="Virtual NEPSE")
    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    return attachment(buffer.getvalue(), "application/pdf", f"{name}-report.pdf")
