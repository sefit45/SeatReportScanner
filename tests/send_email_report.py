from pathlib import Path
from datetime import datetime
from email.message import EmailMessage
import smtplib
import base64
import mimetypes
import re
from playwright.sync_api import sync_playwright

SENDER_EMAIL = "sefit45@gmail.com"
APP_PASSWORD = "oirgibrixfqknmav"
TO_EMAIL = "sefit45@gmail.com, Itay@comy.co.il"

REPORT_FILE = Path("seat_report_unified.html")
STANDALONE_REPORT_FILE = Path("seat_report_unified_standalone.html")
REPORT_IMAGE = Path("seat_report_email.png")
SEAT_MAPS_DIR = Path("seat_maps")
COMPARISON_FILE = Path("comparison_summary.txt")


def file_to_data_uri(file_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(file_path)
    if not mime_type:
        mime_type = "image/png"

    encoded = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def create_standalone_html():
    html_content = REPORT_FILE.read_text(encoding="utf-8")

    if SEAT_MAPS_DIR.exists():
        for image_file in SEAT_MAPS_DIR.glob("*.png"):
            data_uri = file_to_data_uri(image_file)

            html_content = html_content.replace(
                f'href="{image_file.as_posix()}"',
                f'href="{data_uri}"'
            )

            html_content = html_content.replace(
                f'href="seat_maps/{image_file.name}"',
                f'href="{data_uri}"'
            )

    STANDALONE_REPORT_FILE.write_text(html_content, encoding="utf-8")


def extract_href(line: str) -> str:
    match = re.search(r"href=['\"]([^'\"]+)['\"]", line)
    return match.group(1) if match else "#"


def strip_html(value: str) -> str:
    value = re.sub(r"<[^>]+>", "", value)
    return value.replace("&nbsp;", " ").strip()


def build_comparison_box():
    if not COMPARISON_FILE.exists():
        return ""

    raw = COMPARISON_FILE.read_text(encoding="utf-8").strip()

    if not raw:
        return ""

    lines = [line.strip() for line in raw.split("<br>") if line.strip()]

    summary = ""
    data_lines = []

    for line in lines:
        clean = strip_html(line)

        if "סיכום שינוי" in clean:
            summary = clean.replace("סיכום שינוי מהדוח הקודם:", "").strip()
        else:
            data_lines.append(line)

    table_rows = ""

    for index, line in enumerate(data_lines, start=1):
        url = extract_href(line)
        clean_line = strip_html(line)

        parts = [p.strip() for p in clean_line.split("|")]

        show_name = parts[0] if len(parts) > 0 else ""
        city = parts[1] if len(parts) > 1 else ""
        status = parts[2] if len(parts) > 2 else clean_line

        if "נמכרו" in status:
            badge_bg = "#dcfce7"
            badge_color = "#166534"
            row_bg = "#f0fdf4"
            emoji = "😊"
        elif "נוספו" in status:
            badge_bg = "#fee2e2"
            badge_color = "#991b1b"
            row_bg = "#fff1f2"
            emoji = "😢"
        else:
            badge_bg = "#fef3c7"
            badge_color = "#92400e"
            row_bg = "#ffffff"
            emoji = "😐"

        table_rows += f"""
        <tr style="font-size:12px; background:{row_bg};">

            <td style="
                padding:4px 5px;
                border-bottom:1px solid #ead7a4;
                text-align:center;
                font-weight:bold;
                width:28px;
                white-space:nowrap;
            ">
                {index}
            </td>

            <td style="
                padding:4px 6px;
                border-bottom:1px solid #ead7a4;
                font-weight:bold;
                white-space:nowrap;
                text-align:right;
            ">
                {show_name}
            </td>

            <td style="
                padding:4px 6px;
                border-bottom:1px solid #ead7a4;
                text-align:center;
                white-space:nowrap;
                width:75px;
            ">
                {city}
            </td>

            <td style="
                padding:4px 6px;
                border-bottom:1px solid #ead7a4;
                text-align:center;
                white-space:nowrap;
            ">
                <span style="
                    background:{badge_bg};
                    color:{badge_color};
                    padding:3px 8px;
                    border-radius:999px;
                    font-weight:bold;
                    font-size:11px;
                    display:inline-block;
                    white-space:nowrap;
                ">
                    {status}
                </span>

                <a href="{url}" target="_blank"
                   style="
                        background:#2563eb;
                        color:white;
                        padding:3px 8px;
                        border-radius:8px;
                        font-weight:bold;
                        text-decoration:none;
                        margin-right:6px;
                        font-size:11px;
                        white-space:nowrap;
                        display:inline-block;
                   ">
                    פתח מופע
                </a>
            </td>

            <td style="
                padding:4px 4px;
                border-bottom:1px solid #ead7a4;
                text-align:center;
                font-size:15px;
                width:28px;
                white-space:nowrap;
            ">
                {emoji}
            </td>

        </tr>
        """

    return f"""
    <div style="
        background:#fff7e6;
        border:1px solid #ffd591;
        border-radius:16px;
        padding:14px;
        margin:14px 0 20px 0;
        direction:rtl;
        text-align:right;
        color:#1f2937;
        font-family:Arial;
    ">
        <div style="font-size:20px; font-weight:bold; margin-bottom:6px;">
            📊 שינוי ביחס לדוח הקודם
        </div>

        <div style="font-size:14px; margin-bottom:10px; color:#374151;">
            {summary}
        </div>

        <table style="
            width:auto;
            min-width:760px;
            max-width:900px;
            margin-right:0;
            margin-left:auto;

            border-collapse:collapse;
            background:white;
            border-radius:12px;
            overflow:hidden;

            table-layout:fixed;
        ">
            <thead>
                <tr style="background:#071633; color:white; font-size:12px;">
                    <th style="padding:5px 5px; text-align:center; width:28px;">#</th>
                    <th style="padding:5px 6px; text-align:right;">מופע</th>
                    <th style="padding:5px 6px; text-align:center; width:75px;">עיר</th>
                    <th style="padding:5px 6px; text-align:center;">סטטוס שינוי</th>
                    <th style="padding:5px 4px; text-align:center; width:28px;"></th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
    </div>
    """


create_standalone_html()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1700, "height": 1200})
    page.goto(REPORT_FILE.resolve().as_uri(), wait_until="networkidle")
    page.screenshot(path=str(REPORT_IMAGE), full_page=True)
    browser.close()


comparison_box = build_comparison_box()

msg = EmailMessage()

msg["Subject"] = f"🎟️ סטטוס מכירות באולמות הקצאת כרטיסים - {datetime.now().strftime('%d/%m/%Y | %H:%M')}"
msg["From"] = SENDER_EMAIL
msg["To"] = TO_EMAIL

msg.set_content("")

html_body = f"""
<html dir="rtl">
<body style="direction:rtl; text-align:right; font-family:Arial; background:#f4f6fb; padding:20px;">
    <h2 style="color:#132a63;">דוח זמינות מושבים</h2>
    <p>מצורף דוח זמינות המושבים המעודכן:</p>

    {comparison_box}

    <img src="cid:report_image" style="width:100%; max-width:1400px; border-radius:16px; border:1px solid #dcdcdc;">
</body>
</html>
"""

msg.add_alternative(html_body, subtype="html")

html_part = msg.get_body(preferencelist=("html",))

with open(REPORT_IMAGE, "rb") as img:
    html_part.add_related(
        img.read(),
        maintype="image",
        subtype="png",
        cid="report_image"
    )

with open(STANDALONE_REPORT_FILE, "rb") as f:
    msg.add_attachment(
        f.read(),
        maintype="text",
        subtype="html",
        filename="seat_report_unified.html"
    )

with open(REPORT_IMAGE, "rb") as f:
    msg.add_attachment(
        f.read(),
        maintype="image",
        subtype="png",
        filename="seat_report.png"
    )

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
    smtp.login(SENDER_EMAIL, APP_PASSWORD)
    smtp.send_message(msg)

print("המייל נשלח בהצלחה")