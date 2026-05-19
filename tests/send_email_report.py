from pathlib import Path
from datetime import datetime
from email.message import EmailMessage
import smtplib
import base64
import mimetypes
import re
from playwright.sync_api import sync_playwright

# =========================================
# הגדרות מייל
# =========================================

SENDER_EMAIL = "sefit45@gmail.com"

# App Password של Gmail — בלי רווחים
APP_PASSWORD = "oirgibrixfqknmav"

# נמענים
TO_EMAIL = "sefit45@gmail.com,Itay@comy.co.il"

# =========================================
# קבצים
# =========================================

REPORT_FILE = Path("seat_report_unified.html")
STANDALONE_REPORT_FILE = Path("seat_report_unified_standalone.html")
REPORT_IMAGE = Path("seat_report_email.png")
SEAT_MAPS_DIR = Path("seat_maps")


def file_to_data_uri(file_path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(file_path)
    if not mime_type:
        mime_type = "image/png"

    encoded = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def create_standalone_html():
    html = REPORT_FILE.read_text(encoding="utf-8")

    modal_css = """
<style>
#seatMapModalOverlay {
    display: none;
    position: fixed;
    z-index: 999999;
    inset: 0;
    background: rgba(0,0,0,0.82);
    align-items: center;
    justify-content: center;
    padding: 24px;
}
#seatMapModalBox {
    background: #ffffff;
    border-radius: 18px;
    padding: 16px;
    max-width: 96vw;
    max-height: 94vh;
    overflow: auto;
    direction: rtl;
    box-shadow: 0 20px 60px rgba(0,0,0,0.35);
}
#seatMapModalBox img {
    max-width: 100%;
    height: auto;
    display: block;
}
#seatMapCloseBtn {
    position: sticky;
    top: 0;
    float: left;
    background: #ff4d4f;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 8px 16px;
    font-size: 16px;
    cursor: pointer;
    margin-bottom: 10px;
}
</style>
"""

    modal_html = """
<div id="seatMapModalOverlay" onclick="closeSeatMapModal(event)">
    <div id="seatMapModalBox" onclick="event.stopPropagation()">
        <button id="seatMapCloseBtn" onclick="closeSeatMapModal()">סגור</button>
        <img id="seatMapModalImage" src="" alt="מפת מושבים מלאה">
    </div>
</div>

<script>
function openSeatMapModal(src) {
    const overlay = document.getElementById("seatMapModalOverlay");
    const img = document.getElementById("seatMapModalImage");
    img.src = src;
    overlay.style.display = "flex";
}

function closeSeatMapModal(event) {
    const overlay = document.getElementById("seatMapModalOverlay");
    const img = document.getElementById("seatMapModalImage");
    img.src = "";
    overlay.style.display = "none";
}

document.addEventListener("keydown", function(e) {
    if (e.key === "Escape") {
        closeSeatMapModal();
    }
});
</script>
"""

    # מכניס CSS לפני סוף head אם יש, אחרת בתחילת הקובץ
    if "</head>" in html:
        html = html.replace("</head>", modal_css + "\n</head>")
    else:
        html = modal_css + html

    # מכניס modal לפני סוף body אם יש, אחרת בסוף
    if "</body>" in html:
        html = html.replace("</body>", modal_html + "\n</body>")
    else:
        html = html + modal_html

    # מחליף לינקים לתמונות מ-seat_maps לכפתור JS שפותח modal
    if SEAT_MAPS_DIR.exists():
        for image_file in SEAT_MAPS_DIR.glob("*.png"):
            data_uri = file_to_data_uri(image_file)

            escaped_name = re.escape(image_file.name)

            patterns = [
                rf'<a([^>]*?)href=["\']seat_maps/{escaped_name}["\']([^>]*?)>(.*?)</a>',
                rf'<a([^>]*?)href=["\']\.\/seat_maps/{escaped_name}["\']([^>]*?)>(.*?)</a>',
            ]

            for pattern in patterns:
                html = re.sub(
                    pattern,
                    lambda m: (
                        '<a href="#" '
                        f'onclick="openSeatMapModal(\'{data_uri}\'); return false;"'
                        f'{m.group(1)}{m.group(2)}>'
                        f'{m.group(3)}</a>'
                    ),
                    html,
                    flags=re.IGNORECASE | re.DOTALL
                )

            # גיבוי: אם יש עדיין href פשוט
            html = html.replace(
                f'href="seat_maps/{image_file.name}"',
                f'href="#" onclick="openSeatMapModal(\'{data_uri}\'); return false;"'
            )
            html = html.replace(
                f"href='seat_maps/{image_file.name}'",
                f"href=\"#\" onclick=\"openSeatMapModal('{data_uri}'); return false;\""
            )

    STANDALONE_REPORT_FILE.write_text(html, encoding="utf-8")


create_standalone_html()

# =========================================
# צילום הדוח לתוך גוף המייל
# =========================================

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)

    page = browser.new_page(
        viewport={
            "width": 1700,
            "height": 1200
        }
    )

    page.goto(
        REPORT_FILE.resolve().as_uri(),
        wait_until="networkidle"
    )

    page.screenshot(
        path=str(REPORT_IMAGE),
        full_page=True
    )

    browser.close()

# =========================================
# יצירת הודעת מייל
# =========================================

msg = EmailMessage()

msg["Subject"] = f"Seat Report - {datetime.now().strftime('%d/%m/%Y %H:%M')}"
msg["From"] = SENDER_EMAIL
msg["To"] = TO_EMAIL

msg.set_content("""
שלום,

מצורף דוח זמינות המושבים המעודכן.

פתח את קובץ ה-HTML המצורף.
הלינקים של “פתח מפה מלאה” יפתחו את התמונה בתוך הדוח עצמו.

בברכה,
מערכת הסריקה האוטומטית
""")

html_body = """
<html dir="rtl">
<body style="direction:rtl; text-align:right; font-family:Arial; background:#f4f6fb; padding:20px;">
    <h2 style="color:#132a63;">דוח זמינות מושבים</h2>
    <p>מצורף דוח זמינות המושבים המעודכן:</p>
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

# מצרף את הדוח העצמאי עם התמונות מוטמעות בפנים
with open(STANDALONE_REPORT_FILE, "rb") as f:
    msg.add_attachment(
        f.read(),
        maintype="text",
        subtype="html",
        filename="seat_report_unified.html"
    )

# מצרף גם תמונת סיכום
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