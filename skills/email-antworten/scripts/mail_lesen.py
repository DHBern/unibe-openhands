#!/usr/bin/env python3
"""Show an .eml file as plain text: headers, body, attachment list.

    python3 mail_lesen.py /projects/mail/anfrage.eml [--max 20000]

Attachments are listed by name, type and size; their content is not read.
HTML-only mails are reduced to text. Standard library only.
"""

import argparse
import sys
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path


class _Text(HTMLParser):
    BLOCK = frozenset({"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "blockquote"})

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "head"):
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("style", "script", "head") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(html):
    p = _Text()
    p.feed(html)
    lines = [ln.strip() for ln in "".join(p.out).splitlines()]
    text, blank = [], 0
    for ln in lines:
        blank = blank + 1 if not ln else 0
        if blank <= 1:
            text.append(ln)
    return "\n".join(text).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eml")
    ap.add_argument("--max", type=int, default=20000, help="höchstens so viele Zeichen Text")
    a = ap.parse_args()
    path = Path(a.eml)
    if path.suffix.lower() == ".msg":
        sys.exit("Fehler: .msg (Outlook-Format) kann ich nicht lesen. Bitte als .eml sichern "
                 "oder den Text einfügen.")
    msg = BytesParser(policy=policy.default).parse(path.open("rb"))

    for h in ("From", "To", "Cc", "Reply-To", "Date", "Subject", "Message-ID"):
        if msg[h]:
            print(f"{h}: {msg[h]}")

    body = msg.get_body(preferencelist=("plain", "html"))
    text = ""
    if body is not None:
        text = body.get_content()
        if body.get_content_type() == "text/html":
            text = html_to_text(text)
    print("\n--- Text ---")
    print(text[: a.max].strip())
    if len(text) > a.max:
        print(f"\n[… gekürzt, {len(text) - a.max} weitere Zeichen; mit --max mehr zeigen]")

    atts = list(msg.iter_attachments())
    if atts:
        print("\n--- Anhänge (Inhalt nicht gelesen) ---")
        for p in atts:
            size = len(p.get_payload(decode=True) or b"")
            print(f"- {p.get_filename() or '(ohne Namen)'} ({p.get_content_type()}, {size // 1024} KB)")


if __name__ == "__main__":
    main()
