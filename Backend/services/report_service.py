import io, csv
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from Backend import config
from Backend.services import model_loader

NAVY, OCEAN = colors.HexColor("#10243A"), colors.HexColor("#176B87")

def _prov_line():
    try: card = model_loader.load()["card"]
    except Exception: card = None
    return "Dataset mode: synthetic training data. Replace with real source data before relying on these figures." if card and card.get("data_provenance") == "synthetic" else None

def _usd(v, d=2): return "$" + format(v, ",.%df" % d)

def build_csv(r, user_name):
    buf = io.StringIO(); w = csv.writer(buf); i = r["inputs"]; rec = r["recommendation"]
    w.writerow(["FreightX AI prediction report"]); w.writerow(["Prediction ID", r["id"]]); w.writerow(["Created (UTC)", r["created_at"]]); w.writerow(["Prepared for", user_name]); w.writerow([])
    w.writerow(["Result", "Value"])
    for k, v in (("Predicted freight rate (USD per tonne)", r["rate_exact"]), ("Calculation", r.get("calculation")), ("Estimated total (USD)", r["predicted_total_usd"]), ("Likely range low (USD/t)", r["lower_usd_per_tonne"]), ("Likely range high (USD/t)", r["upper_usd_per_tonne"]),
                 ("Transit time (days)", r["transit_days"]), ("Delay risk (%)", r["delay_risk_pct"]), ("Your selection", "%s on a %s" % (i.get("charter_type"), i["vessel_type"])), ("Availability (days to fix a vessel)", r.get("availability_days")), ("Recommended vessel", rec["vessel"]), ("Recommended charter type", rec["charter"]), ("Ranking profile", rec["profile_label"])): w.writerow([k, v])
    w.writerow([]); w.writerow(["Input", "Value"])
    for k, v in i.items(): w.writerow([k, v])
    w.writerow([]); w.writerow(["Vessel", "Charter type", "Cost to you USD/t", "Total USD", "Transit days", "Delay risk %", "Availability days", "Utilisation %", "Feasible"])
    for o in sorted(rec["options"], key=lambda o: (o["score"] is None, o["score"] or 0)): w.writerow([o["vessel"], o["charter"], o["rate"], o["total"], o["transit_days"], o["delay_risk_pct"], o["availability_days"], o["utilisation_pct"], "yes" if o["feasible"] else "no"])
    w.writerow([]); w.writerow(["What moved this estimate", "Impact USD/t", "Dataset"])
    for c in r["explanation"]["contributions"]: w.writerow([c["label"], c["impact"], c["dataset"]])
    w.writerow([]); w.writerow(["Warnings and limitations"])
    for x in r.get("warnings", []): w.writerow([x])
    w.writerow([]); w.writerow(["Market data (observed month)", "Value", "Source"])
    for k, o in r["context"].get("observations", {}).items(): w.writerow([k, o["value"], "%s, observed %s%s" % (o["source"], o["observed_month"], " (stale)" if o["stale_months"] else "")])
    w.writerow([]); w.writerow(["# Data lineage: " + config.LINEAGE])
    p = _prov_line()
    if p: w.writerow(["# " + p])
    return buf.getvalue()

def build_pdf(r, user_name):
    buf = io.BytesIO(); ss = getSampleStyleSheet(); i = r["inputs"]; rec = r["recommendation"]
    H = ParagraphStyle("h", parent=ss["Heading2"], textColor=NAVY, spaceBefore=10, spaceAfter=4)
    B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13)
    HB = ParagraphStyle("hb", parent=B, leading=27, fontSize=10)
    foot = config.LINEAGE; prov = _prov_line()
    def footer(c, d):
        c.saveState(); c.setStrokeColor(colors.HexColor("#cfd9e4")); c.line(18 * mm, 24 * mm, A4[0] - 18 * mm, 24 * mm); c.setFont("Helvetica", 7.2); c.setFillColor(colors.HexColor("#5d7083"))
        y = 20 * mm
        for ln in simpleSplit("Data lineage: " + foot, "Helvetica", 7.2, A4[0] - 36 * mm): c.drawString(18 * mm, y, ln); y -= 9
        if prov: c.drawString(18 * mm, y, prov); y -= 9
        c.drawRightString(A4[0] - 18 * mm, 10 * mm, "FreightX AI  |  Page %d" % d.page); c.restoreState()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=30 * mm, title="FreightX AI prediction " + r["id"])
    def tbl(rows, widths, head=True):
        t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
        st = [("FONTSIZE", (0, 0), (-1, -1), 8.8), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d5dee8")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        if head: st += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        t.setStyle(TableStyle(st)); return t
    S = [Paragraph("FreightX AI prediction report", ParagraphStyle("t", parent=ss["Title"], textColor=NAVY, alignment=0, fontSize=20)),
         Paragraph("Prediction %s &nbsp;|&nbsp; %s &nbsp;|&nbsp; Prepared for %s" % (r["id"], r["created_at"].replace("T", " ").replace("Z", " UTC"), user_name), B), Spacer(1, 8)]
    hero = Table([[Paragraph("<font color='#63C7D9' size=9>Predicted freight rate</font><br/><font color='white' size=22><b>%s</b></font><font color='white' size=10> per tonne</font>" % _usd(r["predicted_rate_usd_per_tonne"]), HB),
                   Paragraph("<font color='#63C7D9' size=9>Estimated total</font><br/><font color='white' size=16><b>%s</b></font><br/><font color='white' size=8>Range %s to %s per tonne</font>" % (_usd(r["predicted_total_usd"], 0), _usd(r["lower_usd_per_tonne"]), _usd(r["upper_usd_per_tonne"])), HB)]], colWidths=[85 * mm, 85 * mm])
    hero.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)])); S += [hero]
    S += [Paragraph("Input summary", H), tbl([["Input", "Value"]] + [[k.replace("_", " ").capitalize(), str(v)] for k, v in i.items()], [70 * mm, 100 * mm])]
    S += [Paragraph("Vessel and charter recommendation", H), Paragraph("Recommended: <b>%s on a %s</b> (%s profile, policy version %d). Your selection: %s on a %s." % (rec["charter"], rec["vessel"], rec["profile_label"], rec["policy_version"], i.get("charter_type"), i["vessel_type"]), B), Spacer(1, 4),
          tbl([["Vessel", "Charter", "$/t", "Total $", "Transit d", "Delay %", "Fix d", "Feasible"]] + [[o["vessel"], o["charter"], "%.2f" % o["rate"], format(int(o["total"]), ","), "%.1f" % o["transit_days"], "%.1f" % o["delay_risk_pct"], "%.1f" % o["availability_days"], "yes" if o["feasible"] else "no"] for o in sorted(rec["options"], key=lambda o: (o["score"] is None, o["score"] or 0))[:9]], [24 * mm, 28 * mm, 18 * mm, 28 * mm, 20 * mm, 18 * mm, 16 * mm, 18 * mm])]
    S += [Paragraph("Warnings and data limitations", H)] + [Paragraph("&bull; " + x, B) for x in (r.get("warnings") or ["None."])[:6]] + [Paragraph("Market data was observed up to: " + ", ".join("%s %s" % (k, o["observed_month"]) for k, o in r["context"].get("observations", {}).items()) + ". This is not live market data.", B)]
    S += [Paragraph("Why this recommendation", H)] + [Paragraph("&bull; " + ln, B) for ln in rec["rationale"][:7]]
    S += [Paragraph("What moved this estimate", H), tbl([["Factor", "Dataset", "Impact ($/t)"]] + [[c["label"], c["dataset"], ("+" if c["impact"] >= 0 else "-") + "%.2f" % abs(c["impact"])] for c in r["explanation"]["contributions"]], [74 * mm, 60 * mm, 36 * mm]),
          Paragraph("Starting from an average of $%.2f per tonne, the factors above add up to the predicted $%.2f per tonne." % (r["explanation"]["base_value"], r["explanation"]["prediction"]), B)]
    doc.build(S, onFirstPage=footer, onLaterPages=footer); return buf.getvalue()
