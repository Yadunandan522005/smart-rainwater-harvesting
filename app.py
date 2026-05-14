# ==============================
# IMPORTS
# ==============================
from flask import Flask, render_template, request, send_file
import pandas as pd
import sqlite3

# PDF
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

# ==============================
# APP INIT
# ==============================
app = Flask(__name__)

# ==============================
# GLOBAL STORAGE (for PDF)
# ==============================
last_result = {}

# ==============================
# LOAD DATA
# ==============================
data = pd.read_csv("data/rainfall_data.csv")

# ==============================
# HOME PAGE
# ==============================
@app.route("/")
def index():
    return render_template("index.html")

# ==============================
# CALCULATOR
# ==============================
@app.route("/calculator", methods=["GET", "POST"])
def calculator():
    locations = sorted(data["SUBDIVISION"].unique())

    if request.method == "POST":
        roof_area = float(request.form["roof_area"])
        members = int(request.form["members"])
        location = request.form["location"]

        row = data[data["SUBDIVISION"] == location].iloc[0]

        rainfall = sum([
            row["JAN"], row["FEB"], row["MAR"], row["APR"],
            row["MAY"], row["JUN"], row["JUL"], row["AUG"],
            row["SEP"], row["OCT"], row["NOV"], row["DEC"]
        ])

        # ==============================
        # CALCULATIONS
        # ==============================
        runoff_coefficient = 0.8

        water_collected = roof_area * rainfall * runoff_coefficient

        yearly_demand = members * 135 * 365

        coverage = (water_collected / yearly_demand) * 100

        # Tank recommendation
        if coverage > 100:
            tank = 10000
        elif coverage > 50:
            tank = 7000
        else:
            tank = 5000

        method = "Rooftop Rainwater Harvesting"

        savings = water_collected * 0.05
        payback = round(tank / (savings + 1), 2)

        # ==============================
        # SAVE FOR PDF
        # ==============================
        global last_result
        last_result = {
            "location": location,
            "rainfall": round(rainfall, 2),
            "water": round(water_collected, 2),
            "coverage": round(coverage, 2),
            "tank": tank,
            "method": method,
            "savings": round(savings, 2),
            "payback": payback
        }

        return render_template(
            "result.html",
            location=location,
            rainfall=round(rainfall, 2),
            water=round(water_collected, 2),
            coverage=round(coverage, 2),
            tank=tank,
            method=method,
            savings=round(savings, 2),
            payback=payback
        )

    return render_template("calculator.html", locations=locations)

# ==============================
# DASHBOARD
# ==============================
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    locations = sorted(data["SUBDIVISION"].unique())
    location = request.form.get("location", locations[0])

    row = data[data["SUBDIVISION"] == location].iloc[0]

    months = ["JAN","FEB","MAR","APR","MAY","JUN",
              "JUL","AUG","SEP","OCT","NOV","DEC"]

    rainfall_values = [row[m] for m in months]

    return render_template(
        "dashboard.html",
        locations=locations,
        rainfall=rainfall_values,
        months=months,
        selected_location=location
    )

# ==============================
# PDF DOWNLOAD
# ==============================
@app.route("/pdf")
def pdf():
    global last_result

    if not last_result:
        return "Please calculate first before downloading report."

    filename = "rainwater_report.pdf"

    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()

    content = []

    # TITLE
    content.append(Paragraph("Rainwater Harvesting Report", styles['Title']))
    content.append(Spacer(1, 20))

    # ==============================
    # TABLE 1
    # ==============================
    data1 = [
        ["Location", str(last_result["location"])],
        ["Annual Rainfall (mm)", str(last_result["rainfall"])],
        ["Water Collected (liters)", str(last_result["water"])],
        ["Coverage (%)", str(last_result["coverage"])]
    ]

    table1 = Table(data1)
    table1.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightblue),
        ("PADDING", (0,0), (-1,-1), 8)
    ]))

    content.append(Paragraph("1. Water Analysis", styles['Heading2']))
    content.append(Spacer(1, 10))
    content.append(table1)

    content.append(Spacer(1, 20))

    # ==============================
    # TABLE 2
    # ==============================
    data2 = [
        ["Recommended Tank", str(last_result["tank"]) + " Liters"],
        ["Method", last_result["method"]]
    ]

    table2 = Table(data2)
    table2.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("PADDING", (0,0), (-1,-1), 8)
    ]))

    content.append(Paragraph("2. System Recommendation", styles['Heading2']))
    content.append(Spacer(1, 10))
    content.append(table2)

    content.append(Spacer(1, 20))

    # ==============================
    # TABLE 3
    # ==============================
    data3 = [
        ["Savings (₹)", str(last_result["savings"])],
        ["Payback Period", str(last_result["payback"]) + " years"]
    ]

    table3 = Table(data3)
    table3.setStyle(TableStyle([
        ("GRID", (0,0), (-1,-1), 1, colors.black),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgreen),
        ("PADDING", (0,0), (-1,-1), 8)
    ]))

    content.append(Paragraph("3. Financial Analysis", styles['Heading2']))
    content.append(Spacer(1, 10))
    content.append(table3)

    content.append(Spacer(1, 30))

    # CONCLUSION
    content.append(Paragraph(
        "Rainwater harvesting is an efficient method for sustainable water management "
        "and reduces dependency on external water sources.",
        styles['Normal']
    ))

    doc.build(content)

    return send_file(filename, as_attachment=True)

# ==============================
# RUN APP
# ==============================
if __name__ == "__main__":
    app.run(debug=True)