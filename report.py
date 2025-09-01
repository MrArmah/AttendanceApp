import csv
import os
import sys
import subprocess
from fpdf import FPDF
from datetime import datetime

def sanitize_filename(text):
    return text.lower().replace(" ", "_").replace("/", "-")

def get_report_folder():
    folder = os.path.join(os.path.expanduser("~"), "Documents", "Echo", "Attendance Reports")
    os.makedirs(folder, exist_ok=True)
    return folder

def open_folder(path):
    if sys.platform.startswith('win'):
        os.startfile(path)
    elif sys.platform.startswith('darwin'):  # macOS
        subprocess.Popen(['open', path])
    else:  # Linux
        subprocess.Popen(['xdg-open', path])

def generate_pdf_report(records, title_suffix="Admin"):
    title = f"Attendance Report for {title_suffix}"
    filename = f"attendance_report_for_{sanitize_filename(title_suffix)}.pdf"
    folder = get_report_folder()
    filepath = os.path.join(folder, filename)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, title, ln=True, align="C")
    pdf.ln(5)

    headers = ["Initials", "Date", "Login Time", "Logout Time"]
    col_widths = [40, 40, 50, 50]
    pdf.set_font("Arial", "B", 12)
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 10, header, border=1, align="C")
    pdf.ln()

    pdf.set_font("Arial", "", 11)
    for row in records:
        for i, cell in enumerate(row):
            pdf.cell(col_widths[i], 10, str(cell), border=1, align="C")
        pdf.ln()

    pdf.output(filepath)
    open_folder(folder)  # Open folder after saving

def generate_csv_report(records, title_suffix="Admin"):
    title = f"Attendance Report for {title_suffix}"
    filename = f"attendance_report_for_{sanitize_filename(title_suffix)}.csv"
    folder = get_report_folder()
    filepath = os.path.join(folder, filename)

    with open(filepath, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Initials", "Date", "Login Time", "Logout Time"])
        for row in records:
            writer.writerow(row)

    open_folder(folder)  # Open folder after saving
