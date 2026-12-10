#!/usr/bin/env python3
"""Write a reply draft as an unsent .eml file. Never sends anything.

    python3 entwurf_eml.py entwurf.txt ausgabe.eml [--antwort-auf original.eml]
                           [--an ADRESSE] [--cc ADRESSE] [--betreff TEXT]

entwurf.txt holds the reply text only (greeting to signature). With
--antwort-auf, recipient, subject ("AW: …") and the threading headers
(In-Reply-To, References) come from the original mail.

The file carries "X-Unsent: 1"; Outlook for Windows opens such a file as an
editable draft. Other mail programs may open it read-only; then copy the text.
There is deliberately no SMTP or Graph code in this skill.
"""

import argparse
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formatdate, getaddresses
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("ausgabe")
    ap.add_argument("--antwort-auf")
    ap.add_argument("--an")
    ap.add_argument("--cc")
    ap.add_argument("--betreff")
    a = ap.parse_args()

    msg = EmailMessage(policy=policy.default)
    msg["X-Unsent"] = "1"
    msg["Date"] = formatdate(localtime=True)
    to, subject = a.an, a.betreff
    if a.antwort_auf:
        with open(a.antwort_auf, "rb") as f:
            orig = BytesParser(policy=policy.default).parse(f)
        to = to or str(orig["Reply-To"] or orig["From"] or "")
        s = str(orig["Subject"] or "")
        subject = subject or (s if s.lower().startswith(("aw:", "re:")) else f"AW: {s}")
        if orig["Message-ID"]:
            msg["In-Reply-To"] = orig["Message-ID"]
            refs = str(orig["References"] or "").split()
            msg["References"] = " ".join(refs + [str(orig["Message-ID"])])
    if not to or not getaddresses([to])[0][1]:
        raise SystemExit("Fehler: Empfänger fehlt (--an oder --antwort-auf).")
    msg["To"] = to
    if a.cc:
        msg["Cc"] = a.cc
    msg["Subject"] = subject or "(ohne Betreff)"
    msg.set_content(Path(a.text).read_text(encoding="utf-8"))
    Path(a.ausgabe).write_bytes(msg.as_bytes())
    print(f"Entwurf geschrieben: {a.ausgabe} (nicht versendet)")


if __name__ == "__main__":
    main()
