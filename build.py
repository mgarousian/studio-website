#!/usr/bin/env python3
"""
سازنده‌ی سایت استاتیک — بدون هیچ وابستگی؛ فقط پایتون ۳.

    python3 build.py

فایل‌های Markdown داخل content/ را می‌خواند و سایت آماده را در public/ می‌سازد.
"""
import html
import os
import re
import shutil
import sys

PREVIEW = "--preview" in sys.argv  # فقط برای پیش‌نمایش داخل Claude

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
OUT = os.path.join(ROOT, "public")
SITE_NAME = "استودیو گروسیان"

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
          "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


# ---------- خواندن فایل‌ها ----------

def read_md(path):
    """front matter ساده (key: value) + متن Markdown."""
    text = open(path, encoding="utf-8").read()
    meta, body = {}, text
    if text.startswith("---"):
        _, head, body = text.split("---", 2)
        for line in head.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    meta["slug"] = os.path.splitext(os.path.basename(path))[0]
    meta["body"] = body.strip()
    return meta


def load(folder):
    d = os.path.join(CONTENT, folder)
    return [read_md(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".md")]


def fa(s):
    return str(s).translate(FA_DIGITS)


def fa_date(iso):
    """1397-11-28  ←  ۲۸ بهمن ۱۳۹۷"""
    try:
        y, m, d = iso.split("-")
        return f"{fa(int(d))} {MONTHS[int(m) - 1]} {fa(y)}"
    except Exception:
        return fa(iso)


# ---------- تبدیل Markdown به HTML (زیرمجموعه‌ی ساده) ----------

def inline(s):
    s = html.escape(s, quote=True)
    s = re.sub(r"\\([*_#\[\]])", r"\1", s)
    # تصویر لینک‌دار: [![alt](img)](href)
    s = re.sub(r"\[!\[([^\]]*)\]\(([^)\s]+)\)\]\(([^)\s]+)\)",
               r'<a href="\3"><img src="\2" alt="\1" loading="lazy"></a>', s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" loading="lazy">', s)
    # لینک (پرانتز داخل آدرس را هم تحمل می‌کند)
    s = re.sub(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*\s*(.+?)\s*\*\*", r"<strong>\1</strong>", s)
    return s


IMG_LINE = re.compile(r"^(\[!\[[^\]]*\]\([^)]+\)\]\([^)]+\)|!\[[^\]]*\]\([^)]+\))$")


def markdown(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out, para, lst = [], [], None  # lst = ("ul"|"ol", [items])

    def flush():
        nonlocal para, lst
        if para:
            out.append("<p>" + "<br>".join(inline(l) for l in para) + "</p>")
            para = []
        if lst:
            tag, items = lst
            out.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
            lst = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        m = re.match(r"^(#{1,6})\s*(.*)$", line)
        if m:
            flush()
            if m.group(2):
                level = max(2, min(len(m.group(1)), 4))
                out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            continue
        if line in ("---", "***"):
            flush()
            out.append("<hr>")
            continue
        if IMG_LINE.match(line):
            flush()
            out.append(f"<figure>{inline(line)}</figure>")
            continue
        m = re.match(r"^[-*]\s+(.*)$", line) or re.match(r"^\d+\.\s+(.*)$", line)
        if m:
            tag = "ol" if line[0].isdigit() else "ul"
            if para:
                flush()
            if not lst or lst[0] != tag:
                flush()
                lst = (tag, [])
            lst[1].append(m.group(1))
            continue
        if lst:
            flush()
        para.append(line)
    flush()
    return "\n".join(out)


# ---------- قالب ----------

PREVIEW_HEAD = """
<meta name="claude:search" content="سایت استاتیک و مینیمال استودیو گروسیان با پس‌زمینه‌ی سفید، فارسی و راست‌به‌چپ. یک صفحه‌ی اصلی، فهرست پروژه‌ها و وبلاگ با نوشته‌هایی که از فایل‌های Markdown ساخته شده‌اند. شبیه یک پورتفولیو و بلاگ شخصی ساده.">"""
PREVIEW_TAIL = """
<script>{for(const i of document.images){const h=()=>{const f=i.closest('figure');(f||i).remove()};i.addEventListener('error',h);if(i.complete&&!i.naturalWidth)h()}}</script>"""

def page(title, body, root, active=""):
    def nav(href, label, key):
        cls = ' class="active"' if key == active else ""
        return f'<a href="{root}{href}"{cls}>{label}</a>'

    # آدرس‌های محلی که با / شروع می‌شوند (مثل /media/...) نسبی می‌شوند تا سایت از هر مسیری باز شود
    body = re.sub(r'(src|href)="/(?!/)', lambda m: f'{m.group(1)}="{root}', body)
    full_title = SITE_NAME if title == SITE_NAME else f"{title} — {SITE_NAME}"
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(full_title)}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/vazirmatn@33.0.3/Vazirmatn-font-face.css">
<link rel="stylesheet" href="{root}style.css">{PREVIEW_HEAD if PREVIEW else ""}
</head>
<body>
<header class="site">
  <a class="brand" href="{root}index.html">{SITE_NAME}</a>
  <nav>{nav("projects/index.html", "پروژه‌ها", "projects")}{nav("blog/index.html", "وبلاگ", "blog")}</nav>
</header>
<main>
{body}
</main>
<footer class="site">{SITE_NAME} · از ۱۳۹۴</footer>{PREVIEW_TAIL if PREVIEW else ""}
</body>
</html>
"""


def write(rel, content):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def entry_header(item, meta_line=""):
    h = f'<h1>{html.escape(item["title"])}</h1>'
    if item.get("subtitle"):
        h += f'<p class="subtitle">{html.escape(item["subtitle"])}</p>'
    if meta_line:
        h += f'<p class="meta">{meta_line}</p>'
    if item.get("cover"):
        h += f'<figure class="cover"><img src="{html.escape(item["cover"])}" alt=""></figure>'
    return f"<header class=\"entry\">{h}</header>"


# ---------- ساخت صفحات ----------

def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copy(os.path.join(ROOT, "style.css"), os.path.join(OUT, "style.css"))
    static = os.path.join(ROOT, "static")
    if os.path.isdir(static):  # تصاویر و فایل‌های دیگر
        shutil.copytree(static, OUT, dirs_exist_ok=True)

    # صفحه‌ی اصلی
    home = read_md(os.path.join(CONTENT, "index.md"))
    write("index.html", page(SITE_NAME, f'<section class="intro">{markdown(home["body"])}</section>', "", "home"))

    # پروژه‌ها
    projects = sorted(load("projects"), key=lambda p: -int(p.get("order", 0) or 0))
    for p in projects:
        body = entry_header(p) + f'<article class="prose">{markdown(p["body"])}</article>'
        if p.get("website"):
            body += f'<p class="visit"><a href="{html.escape(p["website"])}">مشاهده‌ی وب‌سایت ↖</a></p>'
        body += '<p class="back"><a href="index.html">→ همه‌ی پروژه‌ها</a></p>'
        write(f"projects/{p['slug']}.html", page(p["title"], body, "../", "projects"))

    def plist(items):
        rows = "".join(
            f'<li><a href="{p["slug"]}.html">{html.escape(p["title"])}</a>'
            f'<span>{html.escape(p.get("subtitle", ""))}</span></li>' for p in items)
        return f'<ul class="list">{rows}</ul>'

    featured = [p for p in projects if p.get("featured") == "true"]
    others = [p for p in projects if p.get("featured") != "true"]
    body = "<h1>پروژه‌ها</h1>"
    if featured:
        body += "<h2>آخرین پروژه‌های مهم</h2>" + plist(featured)
    body += "<h2>پروژه‌های پیشین</h2>" + plist(others)
    write("projects/index.html", page("پروژه‌ها", body, "../", "projects"))

    # وبلاگ
    posts = sorted(load("blog"), key=lambda p: p.get("date", ""), reverse=True)
    for p in posts:
        meta = " · ".join(html.escape(x) for x in [fa_date(p.get("date", "")), p.get("author", ""), p.get("category", "")] if x)
        body = entry_header(p, meta) + f'<article class="prose">{markdown(p["body"])}</article>'
        body += '<p class="back"><a href="index.html">→ همه‌ی نوشته‌ها</a></p>'
        write(f"blog/{p['slug']}.html", page(p["title"], body, "../", "blog"))

    body, year = "<h1>وبلاگ</h1>", None
    for p in posts:
        y = p.get("date", "")[:4]
        if y != year:
            body += ("</ul>" if year else "") + f"<h2>{fa(y)}</h2><ul class=\"list posts\">"
            year = y
        body += (f'<li><a href="{p["slug"]}.html">{html.escape(p["title"])}</a>'
                 f'<time>{fa_date(p.get("date", ""))}</time></li>')
    body += "</ul>"
    write("blog/index.html", page("وبلاگ", body, "../", "blog"))

    print(f"✓ {len(projects)} پروژه و {len(posts)} نوشته ساخته شد ← public/")


if __name__ == "__main__":
    build()
