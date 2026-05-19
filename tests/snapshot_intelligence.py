import json
from pathlib import Path
from datetime import datetime
from bs4 import BeautifulSoup

REPORT_HTML = "seat_report_unified.html"

SNAPSHOT_DIR = Path("snapshots")
SNAPSHOT_DIR.mkdir(exist_ok=True)

LATEST_SNAPSHOT = SNAPSHOT_DIR / "latest_snapshot.json"
COMPARISON_FILE = Path("comparison_summary.txt")


SHOW_URLS = {
    "בן בן ברוך|הרצליה|היכל אמנויות הבמה הרצליה": "https://www.hoh-herzliya.co.il/ticket?smarticket=10837",
    "יובל סמו - מופע בידור|רעננה|יד לבנים רעננה": "https://tickets.raanana.muni.il/%D7%99%D7%95%D7%91%D7%9C_%D7%A1%D7%9E%D7%95_-_%D7%9E%D7%95%D7%A4%D7%A2_%D7%91%D7%99%D7%93%D7%95%D7%A8/?id=28829",
    "אלי יצפאן - מופע בידור חדש|ראשון לציון|היכל התרבות ראשון לציון": "https://htrl.co.il/tickets/?showURL=8978",
    "אלי פיניש - סטנדאפ|כפר סבא|היכל בעיר": "https://www.heichalbair.co.il/%D7%90%D7%9C%D7%99_%D7%A4%D7%99%D7%A0%D7%99%D7%A9_-_%D7%A1%D7%98%D7%A0%D7%93%D7%90%D7%A4/?id=2946",
    "רביטל ויטלזון יעקבס - הכל מטומטם|נתניה|אודיטוריום היכל התרבות נתניה": "https://www.shows.org.il/%D7%A8%D7%91%D7%99%D7%98%D7%9C_%D7%95%D7%99%D7%98%D7%9C%D7%96%D7%95%D7%9F_%D7%99%D7%A2%D7%A7%D7%91%D7%A1_-_%D7%94%D7%9B%D7%9C_%D7%9E%D7%98%D7%95%D7%9E%D7%98%D7%9D_%7C_%D7%A1%D7%98%D7%A0%D7%93%D7%90%D7%A4/?id=19262",
    "מני עוזרי - מופע סטנדאפ|גבעת שמואל|אולם תרבות גבעת שמואל": "https://givshmu.pres.global/order/1705",
    "רביטל ויטלזון יעקבס - הכל מטומטם|כפר סבא|היכל התרבות כפר סבא": "https://ksaba.smarticket.co.il/%D7%A8%D7%91%D7%99%D7%98%D7%9C_%D7%95%D7%99%D7%98%D7%9C%D7%96%D7%95%D7%9F_%D7%99%D7%A2%D7%A7%D7%91%D7%A1_-_%D7%94%D7%9B%D7%9C_%D7%9E%D7%98%D7%95%D7%9E%D7%98%D7%9D_6265/?id=7500",
    "בוא לא נדבר על זה - גיא ויעל|גני תקווה|היכל הבמה גני תקווה": "https://habama.smarticket.co.il/%D7%91%D7%95%D7%90_%D7%9C%D7%90_%D7%A0%D7%93%D7%91%D7%A8_%D7%A2%D7%9C_%D7%96%D7%94-%D7%92%D7%99%D7%90_%D7%95%D7%99%D7%A2%D7%9C/?id=22697",
    "יובל סמו - הצגת בידור|גני תקווה|היכל הבמה גני תקווה": "https://habama.smarticket.co.il/%D7%99%D7%95%D7%91%D7%9C_%D7%A1%D7%9E%D7%95_-_%D7%94%D7%A6%D7%92%D7%AA_%D7%91%D7%99%D7%93%D7%95%D7%A8/?id=22698",
}


def clean_number(value):
    text = str(value).strip()
    digits = "".join(ch for ch in text if ch.isdigit())
    return int(digits) if digits else 0


def create_key(item):
    return f"{item['show_name']}|{item['city']}|{item['hall']}"


html = Path(REPORT_HTML).read_text(encoding="utf-8")
soup = BeautifulSoup(html, "html.parser")

table = soup.find("table")
rows = table.find_all("tr")[1:]

current_data = []

for row in rows:
    cols = row.find_all("td")

    if len(cols) < 10:
        continue

    show_name = cols[0].get_text(strip=True)
    city = cols[1].get_text(strip=True)
    hall = cols[2].get_text(strip=True)

    available = clean_number(cols[3].get_text(strip=True))
    occupied = clean_number(cols[4].get_text(strip=True))
    total = clean_number(cols[6].get_text(strip=True))

    key = f"{show_name}|{city}|{hall}"
    show_url = SHOW_URLS.get(key, "#")

    current_data.append({
        "show_name": show_name,
        "city": city,
        "hall": hall,
        "available": available,
        "occupied": occupied,
        "total": total,
        "url": show_url
    })

print(f"Rows captured: {len(current_data)}")
print("Comparison key: show_name + city + hall")

old_snapshot = []

if LATEST_SNAPSHOT.exists():
    old_snapshot = json.loads(
        LATEST_SNAPSHOT.read_text(encoding="utf-8")
    )

old_map = {
    create_key(x): x for x in old_snapshot
}

comparison_lines = []

summary_sold = 0
summary_released = 0

for item in current_data:
    key = create_key(item)

    show_name = item["show_name"]
    city = item["city"]
    hall = item["hall"]
    url = item["url"]

    current_available = item["available"]
    old_item = old_map.get(key)

    if old_item:
        old_available = old_item["available"]
        diff = current_available - old_available

        if diff < 0:
            sold = abs(diff)
            summary_sold += sold

            status = f"<b style='color:#16a34a;'>נמכרו {sold} כרטיסים מאז הדוח האחרון 😊</b>"

        elif diff > 0:
            summary_released += diff

            status = f"<b style='color:#dc2626;'>נוספו {diff} מושבים פנויים מאז הדוח האחרון 😢</b>"

        else:
            status = "<b>ללא שינוי מאז הדוח האחרון 😐</b>"

    else:
        status = "<b>מופע חדש במעקב 🆕</b>"

    link_html = (
        f"<a href='{url}' target='_blank' "
        f"style='font-weight:bold; color:#2563eb;'>פתח מופע</a>"
        if url != "#"
        else "<span style='color:#9ca3af;'>אין לינק</span>"
    )

    line = (
        f"<b>{show_name}</b> | "
        f"{city} | "
        f"{status} | "
        f"{link_html}"
    )

    comparison_lines.append(line)

summary_line = (
    f"<b>סיכום שינוי מהדוח הקודם:</b> "
    f"נמכרו {summary_sold} כרטיסים | "
    f"נוספו {summary_released} מושבים פנויים"
)

comparison_lines.insert(0, summary_line)

COMPARISON_FILE.write_text(
    "<br>".join(comparison_lines),
    encoding="utf-8"
)

LATEST_SNAPSHOT.write_text(
    json.dumps(current_data, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

history_file = SNAPSHOT_DIR / (
    f"snapshot_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.json"
)

history_file.write_text(
    json.dumps(current_data, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print(f"Latest snapshot saved: {LATEST_SNAPSHOT}")
print(f"History snapshot saved: {history_file}")
print(f"Comparison saved: {COMPARISON_FILE}")