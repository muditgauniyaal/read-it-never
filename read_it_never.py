#!/usr/bin/env python3
"""read-it-never: your read-later list, audited.

Parses a browser bookmarks export (Chrome, Firefox, Edge, Safari all
export the same Netscape HTML format) and reports what you have been
saving for a version of yourself who does not exist: oldest bookmark,
duplicates, hoarded domains, 3am saves, and your total reading debt
in hours.

100% local. No server, no network code, nothing uploaded or stored.
It does not check whether links are dead, because that would mean
phoning every site you ever bookmarked. Zero dependencies.
"""
from __future__ import annotations

import argparse
import collections
import html
import json
import re
import sys
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

__version__ = "0.1.0"
READ_LATER_WORDS = ("read later", "read-later", "to read", "later",
                    "articles", "reading", "misc", "stuff", "someday")


class BookmarkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.bookmarks = []
        self.folder_stack: list[str] = []
        self._pending_folder = None
        self._current = None
        self._in_h3 = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h3":
            self._in_h3 = True
            self._pending_folder = ""
        elif tag == "dl" and self._pending_folder:
            self.folder_stack.append(self._pending_folder)
            self._pending_folder = None
        elif tag == "a" and a.get("href", "").startswith(("http://", "https://")):
            self._current = {"url": a["href"],
                             "add_date": a.get("add_date"),
                             "folder": " / ".join(self.folder_stack) or "(root)",
                             "title": ""}

    def handle_endtag(self, tag):
        if tag == "h3":
            self._in_h3 = False
        elif tag == "dl" and self.folder_stack:
            self.folder_stack.pop()
        elif tag == "a" and self._current:
            self._current["title"] = self._current["title"].strip() or "(untitled)"
            self.bookmarks.append(self._current)
            self._current = None

    def handle_data(self, data):
        if self._in_h3:
            self._pending_folder = (self._pending_folder or "") + data.strip()
        elif self._current is not None:
            self._current["title"] += data


def parse(text: str) -> list[dict]:
    parser = BookmarkParser()
    parser.feed(text)
    out = []
    for b in parser.bookmarks:
        when = None
        if b["add_date"] and str(b["add_date"]).isdigit():
            try:
                when = datetime.fromtimestamp(int(b["add_date"]))
            except (OverflowError, OSError, ValueError):
                when = None
        domain = urlparse(b["url"]).netloc.lower().removeprefix("www.")
        out.append({**b, "when": when, "domain": domain})
    return out


def _minutes(domain: str) -> int:
    if any(d in domain for d in ("youtube", "vimeo", "twitch")):
        return 12
    if any(d in domain for d in ("reddit", "twitter", "x.com", "instagram")):
        return 3
    return 6


def analyze(bookmarks: list[dict], today: date | None = None) -> dict:
    today = today or date.today()
    if not bookmarks:
        return {"bookmarks": 0, "verdict": "No bookmarks. Either enlightened or lying.",
                "reading_debt_hours": 0}
    domains = collections.Counter(b["domain"] for b in bookmarks)
    folders = collections.Counter(b["folder"] for b in bookmarks)
    urls = collections.Counter(
        re.sub(r"[?#].*$", "", b["url"].rstrip("/").lower()) for b in bookmarks)
    dupes = {u: c for u, c in urls.items() if c > 1}
    dated = [b for b in bookmarks if b["when"]]
    oldest = min(dated, key=lambda b: b["when"]) if dated else None
    night = sum(1 for b in dated if b["when"].hour < 5)
    insecure = sum(1 for b in bookmarks if b["url"].startswith("http://"))
    read_later = sum(1 for b in bookmarks
                     if any(w in b["folder"].lower() for w in READ_LATER_WORDS))
    debt_minutes = sum(_minutes(b["domain"]) for b in bookmarks)
    debt_hours = round(debt_minutes / 60, 1)
    years_at_30min = round(debt_minutes / 30 / 365, 2)
    shame = min(100, round(min(len(bookmarks), 1000) / 1000 * 40
                           + min(debt_hours, 100) / 100 * 35
                           + min(len(dupes), 50) / 50 * 25))
    if shame >= 65:
        verdict = "This is not a reading list, it is a guilt archive."
    elif shame >= 35:
        verdict = "Serious sediment. Future you is not coming to read this."
    elif shame >= 15:
        verdict = "Mild hoarding. There is still hope for you."
    else:
        verdict = "Suspiciously disciplined. Who hurt you?"
    return {
        "bookmarks": len(bookmarks), "verdict": verdict, "shame_score": shame,
        "reading_debt_hours": debt_hours,
        "years_at_30_min_a_day": years_at_30min,
        "duplicates": len(dupes), "duplicate_copies": sum(dupes.values()) - len(dupes),
        "top_domains": domains.most_common(5),
        "folders": len(folders), "biggest_folder": folders.most_common(1)[0],
        "read_later_bookmarks": read_later,
        "night_saves": night, "insecure_http": insecure,
        "oldest": ({"title": oldest["title"], "url": oldest["url"],
                    "date": str(oldest["when"].date()),
                    "age_years": round((today - oldest["when"].date()).days / 365, 1)}
                   if oldest else None),
    }


def render_text(r: dict) -> str:
    if not r["bookmarks"]:
        return f"\n  📚 READ-IT-NEVER\n\n  Verdict: {r['verdict']}\n"
    lines = [f"\n  📚 READ-IT-NEVER  -  {r['bookmarks']} bookmarks\n",
             f"  Verdict: {r['verdict']}",
             f"  Shame score: {r['shame_score']}/100",
             f"  Reading debt: {r['reading_debt_hours']} hours "
             f"({r['years_at_30_min_a_day']} years at 30 min a day)\n"]
    if r["oldest"]:
        o = r["oldest"]
        lines.append(f"  Oldest: {o['date']} ({o['age_years']} years) - {o['title']}")
    lines.append(f"  Biggest folder: {r['biggest_folder'][0]} "
                 f"({r['biggest_folder'][1]} bookmarks)")
    lines.append(f"  In read-later-ish folders: {r['read_later_bookmarks']}")
    lines.append(f"  Duplicates: {r['duplicates']} URLs saved more than once "
                 f"({r['duplicate_copies']} extra copies)")
    lines.append(f"  Saved between midnight and 5am: {r['night_saves']}")
    lines.append(f"  Plain http, living dangerously: {r['insecure_http']}")
    lines.append("\n  Most hoarded domains:")
    for domain, count in r["top_domains"]:
        lines.append(f"    {count:>4}  {domain}")
    lines.append("\n  Nothing was uploaded, stored or clicked. "
                 "You were never going to read it.\n")
    return "\n".join(lines)


def render_markdown(r: dict) -> str:
    out = [f"# 📚 Read It Never\n\n**{r['bookmarks']} bookmarks.** {r['verdict']}\n",
           f"Reading debt: **{r['reading_debt_hours']} hours** "
           f"({r['years_at_30_min_a_day']} years at 30 min a day). "
           f"Shame score **{r['shame_score']}/100**.\n"]
    if r.get("oldest"):
        out.append(f"Oldest: {r['oldest']['date']} - {r['oldest']['title']}\n")
    out.append("Generated locally by [read-it-never]"
               "(https://github.com/muditgauniyaal/read-it-never). "
               "Nothing uploaded, stored or clicked.")
    return "\n".join(out)


def render_card(r: dict) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="330" viewBox="0 0 640 330">
<style>.title{{font:700 30px system-ui,sans-serif;fill:#fff}}
.label{{font:15px system-ui,sans-serif;fill:#aaa}}
.score{{font:700 64px system-ui,sans-serif;fill:#fff}}
.foot{{font:13px system-ui,sans-serif;fill:#888}}</style>
<rect width="640" height="330" rx="16" fill="#141414"/>
<text x="32" y="56" class="title">📚 Read It Never</text>
<text x="32" y="92" class="label">{r["bookmarks"]} bookmarks · {r["reading_debt_hours"]} hours of reading debt</text>
<text x="32" y="196" class="score">{r.get("shame_score", 0)}/100</text>
<text x="32" y="232" class="label">shame score</text>
<rect x="32" y="252" width="520" height="14" rx="7" fill="#2a2a2a"/>
<rect x="32" y="252" width="{5.2 * r.get("shame_score", 0):.0f}" height="14" rx="7" fill="#ffb03e"/>
<text x="32" y="306" class="foot">{html.escape(r["verdict"])}</text>
</svg>
'''


DEMO_HTML = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
<DT><H3 ADD_DATE="1600000000">Read Later</H3>
<DL><p>
<DT><A HREF="https://example.com/how-to-focus" ADD_DATE="1609459200">How to focus deeply</A>
<DT><A HREF="https://example.com/how-to-focus" ADD_DATE="1612137600">How to focus deeply</A>
<DT><A HREF="https://youtube.com/watch?v=demo1" ADD_DATE="1635724800">3 hour lofi productivity mix</A>
<DT><A HREF="http://oldblog.example.com/post" ADD_DATE="1546300800">A blog post from another era</A>
</DL><p>
<DT><H3 ADD_DATE="1650000000">misc</H3>
<DL><p>
<DT><A HREF="https://reddit.com/r/demo" ADD_DATE="1704067200">Thread I will definitely finish</A>
<DT><A HREF="https://example.com/tax-guide" ADD_DATE="1735689600">Tax guide, important</A>
</DL><p>
</DL><p>
"""


def _demo_bookmarks() -> list[dict]:
    """240 fictional bookmarks, because 6 does not convey the shame."""
    import random
    rng = random.Random(42)
    domains = ["youtube.com", "reddit.com", "example.com", "medium.example.com",
               "news.example.com", "github.com"]
    folders = ["Read Later", "misc", "Articles", "Someday", "Bookmarks Bar"]
    titles = ["How to focus deeply", "The productivity system that finally works",
              "10 habits of people who read their bookmarks",
              "Tax guide, important", "Thread I will definitely finish",
              "3 hour lofi productivity mix", "A blog post from another era"]
    out = []
    for i in range(240):
        domain = rng.choice(domains)
        year = rng.randint(2019, 2026)
        when = datetime(year, rng.randint(1, 12), rng.randint(1, 28),
                        rng.choice([2, 3, 9, 14, 22, 23]))
        out.append({"url": f"https://{domain}/post-{i % 190}",
                    "title": rng.choice(titles),
                    "folder": rng.choice(folders),
                    "when": when, "domain": domain, "add_date": None})
    out.append({"url": "http://oldblog.example.com/post",
                "title": "A blog post from another era",
                "folder": "Read Later", "when": datetime(2018, 12, 31, 23, 59),
                "domain": "oldblog.example.com", "add_date": None})
    return out


def main(argv=None) -> None:
    p = argparse.ArgumentParser(
        prog="read-it-never",
        description="Your read-later list, audited. 100% local.")
    p.add_argument("export", nargs="?",
                   help="browser bookmarks export .html file")
    p.add_argument("--demo", action="store_true", help="fictional demo data")
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--card", metavar="PATH", help="write a shareable SVG card")
    p.add_argument("--version", action="version",
                   version=f"read-it-never {__version__}")
    a = p.parse_args(argv)
    if a.demo:
        result = analyze(_demo_bookmarks())
    elif a.export:
        text = Path(a.export).read_text(encoding="utf-8", errors="replace")
        result = analyze(parse(text))
    else:
        p.error("give me a bookmarks export .html, or use --demo")
    if a.card:
        Path(a.card).write_text(render_card(result), encoding="utf-8")
        print(f"card written: {a.card}", file=sys.stderr)
    if a.json:
        print(json.dumps(result, indent=2, default=str))
    elif a.markdown:
        print(render_markdown(result))
    else:
        print(render_text(result))


if __name__ == "__main__":
    main()
