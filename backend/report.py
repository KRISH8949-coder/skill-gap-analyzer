import io
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, Spacer, KeepTogether
from reportlab.graphics.shapes import Drawing, Rect, Circle, Line, String, Wedge

BLUE, GREEN, RED, GREY = map(HexColor, ["#4f46e5", "#16a34a", "#dc2626", "#e5e7eb"])

def logo():
    d = Drawing(200, 40)
    d.add(Rect(0, 0, 40, 40, rx=11, ry=11, fillColor=BLUE, strokeColor=None))
    d.add(Circle(18, 22, 9, fillColor=None, strokeColor=white, strokeWidth=3))
    d.add(Line(25, 15, 32, 8, strokeColor=white, strokeWidth=3))
    d.add(String(50, 13, "analyze.it", fontName="Helvetica-Bold", fontSize=20, fillColor=BLUE))
    return d

def charts(r):
    d = Drawing(500, 150)
    d.add(Circle(75, 75, 65, fillColor=GREY, strokeColor=None))
    if r["score"] > 0:
        d.add(Wedge(75, 75, 65, 90 - 3.6 * min(r["score"], 99.99), 90, fillColor=BLUE, strokeColor=None))
    d.add(Circle(75, 75, 45, fillColor=white, strokeColor=None))
    d.add(String(75, 69, f"{r['score']}%", textAnchor="middle", fontName="Helvetica-Bold", fontSize=18))
    total = max(len(r["matched"]) + len(r["missing"]), 1)
    for y, label, n, color in [(95, "Matched", len(r["matched"]), GREEN), (45, "Missing", len(r["missing"]), RED)]:
        d.add(String(180, y + 22, f"{label} skills: {n}", fontSize=11))
        d.add(Rect(180, y, 300, 14, fillColor=GREY, strokeColor=None))
        d.add(Rect(180, y, 300 * n / total, 14, fillColor=color, strokeColor=None))
    return d

def build(r):
    buf, st = io.BytesIO(), getSampleStyleSheet()
    P = lambda t, s="BodyText": Paragraph(escape(str(t)), st[s])
    def table(rows):
        return Table([[P(c) for c in row] for row in rows], colWidths=[250, 250], repeatRows=1,
                     style=[("GRID", (0, 0), (-1, -1), .5, GREY), ("BACKGROUND", (0, 0), (-1, 0), GREY), ("VALIGN", (0, 0), (-1, -1), "TOP")])
    required = sorted(r["matched"] + r["missing"])
    s = [logo(), Spacer(1, 14), P(r.get("name") or "Candidate", "Title"),
         P(f"Resume: {r['file']}  |  Analyzed: {r['date']}"), P("Match score and skill coverage", "Heading2"), charts(r),
         P("Skills required by the job", "Heading2"),
         table([["Skill", "Status"]] + [[k, "Found in resume" if k in r["matched"] else "Missing"] for k in required]) if required else P("No listed skills were detected in the job description."),
         P("Resume health check", "Heading2"), table([["Check", "Result"]] + [[n, "Pass" if ok else "Needs work"] for n, ok in r["checks"]])]
    if r["missing"]:
        s.append(P("Learning roadmap and interview practice", "Heading2"))
        for i, k in enumerate(r["missing"]):
            s.append(KeepTogether([P(f"Week {i+1}: {k}", "Heading3"), P(f"Learn the basics and use {k} in one small project. Practise: What problem does it solve? Where did you use it? What is one trade-off?")]))
    s += [Spacer(1, 16), P("The score is a guide from analyze.it, not an employer's ATS result. Built by Krish.", "Italic")]
    def page(c, doc):
        c.setFont("Helvetica", 8)
        c.drawString(45, 25, "analyze.it  |  © 2026 Krish Chotia. All rights reserved.")
        c.drawRightString(A4[0] - 45, 25, f"Page {doc.page}")
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=45, rightMargin=45, topMargin=40, bottomMargin=45, title="analyze.it report").build(s, onFirstPage=page, onLaterPages=page)
    return buf.getvalue()
