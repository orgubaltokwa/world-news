import html
import re
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

NAME = "Dunia Leo"
YOUTUBE = "https://www.youtube.com/feeds/videos.xml?channel_id="
FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    "UN News": "https://news.un.org/feed/subscribe/en/news/all/rss.xml",
    "Citizen Digital": "https://citizen.digital/feed.xml",
    "NTV Kenya": "https://ntvkenya.co.ke/feed/",
    "KTN News (YouTube)": YOUTUBE + "UCKVsdeoHExltrWMuK0hOWmg",
    "IGR (YouTube)": YOUTUBE + "UC83iGbaOhZR8AWNYYNzSNjg",
}
KENYAN = ("Citizen Digital", "NTV Kenya", "KTN News (YouTube)")
ATOM = "{http://www.w3.org/2005/Atom}"


def read_time(text):
    try:
        when = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        when = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


stories = []
for source, url in FEEDS.items():
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 DuniaLeo/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            feed = ET.fromstring(response.read().strip())
        items = list(feed.iter("item")) or list(feed.iter(ATOM + "entry"))
        count = 0
        for item in items[:8]:
            try:
                title = item.findtext("title") or item.findtext(ATOM + "title")
                link = item.findtext("link")
                if not link:
                    link = item.find(ATOM + "link").get("href")
                date = (item.findtext("pubDate") or item.findtext(ATOM + "published")
                        or item.findtext(ATOM + "updated"))
                when = read_time(date)
                link = link.strip()
                if title and link.startswith("http"):
                    stories.append((when.timestamp(), when, source, title.strip(), link))
                    count += 1
            except Exception:
                continue          # skip one bad story, keep the rest
        print("Loaded", source, count)
    except Exception as error:
        print("Could not load", source, error)

stories.sort(reverse=True)

SECTIONS = {
    "Kenya": ("#9b1c1c", ""),
    "Africa": ("#1e7a46", r"Africa|Kenya|Somalia|Sudan|Ethiopia|Uganda|Tanzania|Rwanda|Congo|Nigeria|Ghana|Gambia|Libya|Egypt"),
    "Middle East": ("#a4561b", r"Gaza|Israel|Palestin|West Bank|Iran|Iraq|Syria|Yemen|Lebanon|Saudi|Qatar|Hormuz"),
    "World": ("#1f4e8c", ""),
    "Sport": ("#6b2d8c", ""),
}


def section(title, link, source):
    if re.search(r"/sports?/", link):
        return "Sport"
    if source in KENYAN or re.search(r"\b(Kenya|Nairobi|Mombasa)", title):
        return "Kenya"
    for name in ("Africa", "Middle East"):
        if re.search(r"\b(" + SECTIONS[name][1] + ")", title):
            return name
    return "World"


def card(story, big=False):
    stamp, when, source, title, link = story
    name = section(title, link, source)
    time_text = when.astimezone().strftime("%d %b, %H:%M")
    size = "card big" if big else "card"
    return (f'<a class="{size}" href="{html.escape(link)}">'
            f'<div class="band" style="background:{SECTIONS[name][0]}">{name}</div>'
            f"<h3>{html.escape(title)}</h3>"
            f"<small>{source} · {time_text}</small></a>")


menu = '<a href="#top">Latest</a>'
content = ""
if stories:
    content += card(stories[0], big=True)
for name in SECTIONS:
    anchor = name.replace(" ", "-")
    menu += f'<a href="#{anchor}">{name}</a>'
    cards = "".join(card(s) for s in stories[1:] if section(s[3], s[4], s[2]) == name)
    content += (f'<h2 id="{anchor}">{name}</h2>'
                f'<div class="grid">{cards or "No other stories right now."}</div>')

page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NAME}</title>
<style>
html {{ scroll-behavior: smooth; }}
body {{ margin: 0; font-family: system-ui, sans-serif; background: #f2f2f2; color: #181818; }}
header {{ background: #06485f; color: white; padding: 18px; }}
header h1 {{ margin: 0; }}
nav {{ position: sticky; top: 0; background: white; border-bottom: 3px solid #b00020;
      padding: 12px 16px; display: flex; flex-wrap: wrap; gap: 20px; }}
nav a {{ color: #181818; text-decoration: none; font-weight: 600; }}
main {{ max-width: 1000px; margin: auto; padding: 16px; }}
h2 {{ border-bottom: 3px solid #06485f; padding-bottom: 4px; scroll-margin-top: 90px; }}
.grid {{ display: grid; gap: 14px; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }}
.card {{ display: block; background: white; color: #181818; text-decoration: none; }}
.band {{ height: 110px; color: white; font-weight: bold; padding: 12px;
        display: flex; align-items: flex-end; box-sizing: border-box; }}
.big .band {{ height: 230px; font-size: 22px; }}
.big h3 {{ font-size: 28px; }}
h3 {{ margin: 0; padding: 12px 12px 6px; }}
small {{ display: block; color: #666; padding: 0 12px 12px; }}
</style>
</head>
<body>
<header id="top"><h1>{NAME}</h1>The World Today</header>
<nav>{menu}</nav>
<main>{content or "No stories loaded. Check your internet."}</main>
</body>
</html>"""

output = Path(__file__).resolve().parent / "index.html"
output.write_text(page, encoding="utf-8")
print("Done:", len(stories), "stories")
webbrowser.open(output.as_uri())