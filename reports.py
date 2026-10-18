from io import BytesIO
from datetime import datetime
import zipfile
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


def _base(title, subtitle):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER, fontSize=20, leading=24, spaceAfter=8))
    styles.add(ParagraphStyle(name="ReportSub", parent=styles["Normal"], alignment=TA_CENTER, fontSize=9, textColor=colors.HexColor("#667085"), spaceAfter=18))
    return buf, doc, styles, [Paragraph(title, styles["ReportTitle"]), Paragraph(subtitle, styles["ReportSub"]), Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["ReportSub"])]


def _table(data, widths=None, small=False):
    t = Table(data, colWidths=widths, repeatRows=1)
    fs = 7 if small else 8
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#eef3f8")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.HexColor("#26364b")),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), fs),
        ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#d9e0e8")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#fafbfd")]),
        ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    return t


def customer_pdf(df, result):
    buf, doc, s, story = _base("Customer Intelligence Report", "K-Means customer behaviour segmentation — AI-Powered Multi-Agent E-Commerce Enterprise")
    story += [Paragraph("Data Source", s["Heading2"]), Paragraph(f"Connected dataset: dataset.csv · {len(df):,} records · {len(df.columns)} fields", s["BodyText"]), Spacer(1, 10)]
    story += [Paragraph("Method", s["Heading2"]), Paragraph("K-Means clustering with standardized numerical inputs. The segmentation uses Customer Demand Index, Order Quantity, Order Value, Product Price, Discount Percentage and Return Probability. Identifiers and categorical fields are excluded.", s["BodyText"]), Spacer(1, 10)]
    rows=[["Cluster","Records","Share %","Demand","Qty","Order Value","Price","Discount","Return Prob."]]
    for c in result["clusters"]:
        z=c["centroid"]; rows.append([c["cluster"],c["size"],c["percentage"],z["Customer_Demand_Index"],z["Order_Quantity"],z["Order_Value"],z["Product_Price"],z["Discount_Percentage"],z["Return_Probability"]])
    story += [Paragraph("Cluster Results", s["Heading2"]), _table(rows, small=True), Spacer(1, 12)]
    story += [Paragraph("Method Note", s["Heading2"]), Paragraph("Cluster numbers are identifiers, not quality rankings. Each segment should be interpreted from its calculated centroid values rather than assigning unsupported labels such as premium or low-value.", s["BodyText"])]
    doc.build(story); buf.seek(0); return buf


def optimization_pdf(df, result, ga_only=False):
    title = "Genetic Algorithm Report" if ga_only else "Optimization Intelligence Report"
    subtitle = "Warehouse allocation optimization — AI-Powered Multi-Agent E-Commerce Enterprise"
    buf, doc, s, story = _base(title, subtitle)
    story += [Paragraph("Data Source", s["Heading2"]), Paragraph(f"Connected dataset: dataset.csv · {len(df):,} records · {len(df.columns)} fields", s["BodyText"]), Spacer(1, 10)]
    ga=result["genetic_algorithm"]
    if not ga_only:
        hc=result["hill_climbing"]
        story += [Paragraph("Hill Climbing", s["Heading2"]), Paragraph(f"Objective: {hc['objective']}", s["BodyText"]), Spacer(1, 4)]
        rows=[["State","Inventory","Utilization","Delivery","Cost","Sustainability","Fitness"]]
        rows += [[x["state"],x["inventory"],f"{x['utilization']}%",f"{x['delivery']} days",f"₹{x['cost']}",x["sustainability"],x["fitness"]] for x in hc["states"]]
        story += [_table(rows, small=True), Spacer(1, 8), Paragraph(f"Method note: {hc['method_note']}", s["BodyText"]), Spacer(1, 12)]
    story += [Paragraph("Genetic Algorithm", s["Heading2"]), Paragraph("Method: population-based optimization. A chromosome contains 12 warehouse allocation slots. Fitness combines delivery speed, logistics cost, sustainability, utilization and inventory adequacy. Selection, single-point crossover and mutation are repeated across generations.", s["BodyText"]), Spacer(1, 8)]
    story += [Paragraph(f"Population: {ga['population_size']} · Generations: {ga['generations']} · Seed: {ga['seed']} · Best fitness: {ga['best_fitness']}", s["BodyText"]), Spacer(1, 8)]
    rows=[["Warehouse","Slots","Share %","Fitness","Delivery","Cost","Sustainability"]]
    rows += [[x["warehouse_id"],x["slots"],x["share_percent"],x["fitness"],f"{x['delivery_time']} d",f"₹{x['logistics_cost']}",x["sustainability"]] for x in ga["allocation"]]
    story += [_table(rows, small=True), Spacer(1, 8), Paragraph(f"Method note: {ga['method_note']}", s["BodyText"])]
    doc.build(story); buf.seek(0); return buf


def dataset_pdf(df):
    buf=BytesIO(); doc=SimpleDocTemplate(buf,pagesize=landscape(A4),rightMargin=22,leftMargin=22,topMargin=24,bottomMargin=24)
    s=getSampleStyleSheet(); story=[Paragraph("Connected Dataset Report",s["Title"]),Paragraph(f"dataset.csv · {len(df):,} records × {len(df.columns)} fields · generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",s["Normal"]),Spacer(1,10)]
    story += [Paragraph("Dataset Connection",s["Heading2"]),Paragraph("This dashboard is connected to dataset.csv and loads it through the Flask data service using UTF-8-SIG handling for the Order_ID header. The preview below shows the first 15 records.",s["BodyText"]),Spacer(1,8)]
    preview=df.head(15).copy().astype(str)
    rows=[list(preview.columns)]+preview.values.tolist()
    widths=[(len(c)*4.2+20) for c in preview.columns]
    total=sum(widths); widths=[w*770/total for w in widths]
    story += [_table(rows,widths=widths,small=True),Spacer(1,10),Paragraph("Column List",s["Heading2"]),Paragraph(", ".join(df.columns),s["BodyText"])]
    doc.build(story);buf.seek(0);return buf


def all_reports_zip(df, customer, optimization):
    out=BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("Customer_Intelligence_Report.pdf",customer_pdf(df,customer).getvalue())
        z.writestr("Optimization_Intelligence_Report.pdf",optimization_pdf(df,optimization).getvalue())
        z.writestr("Genetic_Algorithm_Report.pdf",optimization_pdf(df,optimization,ga_only=True).getvalue())
        z.writestr("Connected_Dataset_Report.pdf",dataset_pdf(df).getvalue())
    out.seek(0);return out
