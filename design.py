import hashlib
import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SITE_NAME = "World Now"
FOLDER = Path(__file__).parent
SITE = FOLDER / "site"
SECTIONS = ["Africa", "Middle East", "World", "Sport"]
COLOURS = {"Africa": "#1e7a46", "Middle East": "#a4561b",
           "World": "#1f4e8c", "Sport": "#6b2d8c"}
AFRICA = (r"\b(Africa\w*|Kenya\w*|Somalia\w*|Sudan\w*|Ethiopia\w*|Uganda\w*|Tanzania\w*|"
          r"Rwanda\w*|Congo\w*|Nigeria\w*|Ghana\w*|Gambia\w*|Libya\w*|Egypt\w*|Mali|Morocco)\b")
MIDEAST = (r"\b(Gaza|Israel\w*|Palestin\w*|West Bank|Iran\w*|Iraq\w*|Syria\w*|Yemen\w*|"
           r"Lebanon|Saudi|Qatar|UAE|Hormuz)\b")

CSS = """
*{box-sizing:border-box} body{margin:0;font-family:system-ui,sans-serif;background:#f4f4f4;color:#181818}
a{color:inherit;text-decoration:none} a:hover h2,a:hover h3{text-decoration:underline}
header{background:#06485f;color:#fff;padding:16px} header b{font-size:28px}
nav{background:#fff;border-bottom:3px solid #b00020;padding:10px 16px;display:flex;gap:22px;flex-wrap:wrap;font-weight:600}
main{max-width:1000px;margin:auto;padding:16px}
.block{color:#fff;display:flex;align-items:flex-end;padding:12px;font-weight:700;height:140px}
.hero{display:block;background:#fff;margin-bottom:16px} .hero .block{height:260px;font-size:22px}
.hero h2{font-size:30px;margin:0;padding:14px 14px 4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}
.card,.story{background:#fff} .card h3{margin:0;padding:10px 12px 4px;font-size:18px}
small{display:block;color:#666;padding:4px 12px 12px}
.hero p{margin:0;padding:4px 14px}
.story{max-width:720px;margin:auto;padding:20px} .story h1{line-height:1.25} .story small{padding-left:0}
.tag{background:#b00020;color:#fff;font-size:12px;padding:2px 6px;margin-right:6px}
.button{display:inline-block;background:#06485f;color:#fff;padding:10px 16px}
"""


def section(story):
    if re.search(r"/sports?/", story["link"]):
        return "Sport"
    text = story["title"] + " " + story.get("desc", "")
    if re.search(AFRICA, text):
        return "Africa"
    if re.search(MIDEAST, text):
        return "Middle East"
    return "World"


def slug(name):
    return name.lower().replace(" ", "-") + ".html"


def story_file(story):
    return "story-" + hashlib.sha1(story["link"].encode()).hexdigest()[:10] + ".html"


def meta(story):
    when = story["time"].astimezone().strftime("%d %b, %H:%M")
    age = (datetime.now(timezone.utc) - story["time"]).total_seconds()
    tag = '<span class="tag">BREAKING</span>' if age < 3 * 3600 else ""
    return f"<small>{tag}{html.escape(story['source'])} · {when}</small>"


def block(story):
    name = section(story)
    return f'<div class="block" style="background:{COLOURS[name]}">{name}</div>'


def page(filename, title, body):
    menu = '<a href="index.html">Latest</a>'
    menu += "".join(f'<a href="{slug(s)}">{s}</a>' for s in SECTIONS)
    (SITE / filename).write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>"
        f"<header><b>{SITE_NAME}</b></header><nav>{menu}</nav><main>{body}</main></body></html>",
        encoding="utf-8")


def listing(stories, summaries):
    if not stories:
        return "<p>No stories here yet.</p>"
    first = stories[0]
    intro = summaries.get(first["link"], "")
    intro = f"<p>{html.escape(intro)}</p>" if intro else ""
    out = (f'<a class="hero" href="{story_file(first)}">{block(first)}'
           f'<h2>{html.escape(first["title"])}</h2>{intro}{meta(first)}</a><div class="grid">')
    for story in stories[1:]:
        out += (f'<a class="card" href="{story_file(story)}">{block(story)}'
                f'<h3>{html.escape(story["title"])}</h3>{meta(story)}</a>')
    return out + "</div>"


def build(stories):
    SITE.mkdir(exist_ok=True)
    path = FOLDER / "approvals.json"
    approvals = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    summaries = {s["link"]: s["summary"] for s in stories
                 if s.get("summary") and approvals.get(s["link"])}
    for story in stories:
        text = summaries.get(story["link"], "")
        if text:
            text = f"<p>{html.escape(text)}</p><p><i>AI summary, may contain errors.</i></p>"
        body = (f'<div class="story">{block(story)}<h1>{html.escape(story["title"])}</h1>'
                f'{meta(story)}{text}<p><a class="button" href="{html.escape(story["link"])}">'
                f'Read the full story at {html.escape(story["source"])}</a></p></div>')
        page(story_file(story), story["title"], body)
    page("index.html", SITE_NAME, listing(stories, summaries))
    for name in SECTIONS:
        page(slug(name), f"{name} - {SITE_NAME}",
             listing([s for s in stories if section(s) == name], summaries))