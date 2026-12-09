#!/usr/bin/env python3
"""
همه‌ی تصاویری را که فعلاً از garousian.ir لود می‌شوند دانلود می‌کند
و آدرس‌شان را در فایل‌های Markdown به نسخه‌ی محلی (static/media/...) تغییر می‌دهد.

یک بار روی سیستم خودتان اجرا کنید:

    python3 fetch_images.py
    python3 build.py
"""
import os
import re
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
MEDIA = os.path.join(ROOT, "static")
PREFIX = "https://garousian.ir/media/"
URL_RE = re.compile(re.escape(PREFIX) + r"(?:[^()\s\"']|\([^()\s\"']*\))+")


def local_path(url):
    rel = urllib.parse.unquote(url[len(PREFIX):])
    return os.path.join(MEDIA, "media", *rel.split("/")), "/media/" + url[len(PREFIX):]


def main():
    ok = fail = streak = 0
    for folder, _, files in os.walk(CONTENT):
        for name in files:
            if not name.endswith(".md"):
                continue
            path = os.path.join(folder, name)
            text = open(path, encoding="utf-8").read()
            for url in set(URL_RE.findall(text)):
                dest, web = local_path(url)
                if not os.path.exists(dest):
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    try:
                        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=15) as r, open(dest, "wb") as f:
                            f.write(r.read())
                        ok += 1
                        streak = 0
                        print("✓", url, flush=True)
                    except Exception as e:
                        print("✗", url, e, flush=True)
                        fail += 1
                        streak += 1
                        if streak >= 5 and ok == 0:
                            print("سرور در دسترس نیست؛ دانلود متوقف شد.", flush=True)
                            return
                        continue
                text = text.replace(url, web)
            open(path, "w", encoding="utf-8").write(text)
    print(f"✓ {ok} تصویر دانلود شد، {fail} خطا. تصاویر در static/media/ هستند.")


if __name__ == "__main__":
    main()
