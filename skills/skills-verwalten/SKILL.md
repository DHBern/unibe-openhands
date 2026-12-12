---
name: skills-verwalten
description: Zeigt, installiert, aktualisiert und entfernt Skills für UniBE OpenHands aus dem Katalog der Digital Humanities der Universität Bern. Verwenden, sobald jemand fragt, welche Skills es gibt oder installiert sind, einen Skill installieren, hinzufügen, aktualisieren oder entfernen will, oder etwas verlangt, wofür ein Skill aus dem Katalog passen könnte, der noch fehlt (z. B. Folien oder Briefe im Corporate Design der Uni Bern, E-Mail-Antworten).
---

# Skills verwalten

Skills sind Anleitungen mit Vorlagen und Skripten, die du in neuen Gesprächen von selbst
benutzt. Sie liegen in `~/.openhands/skills/`. Der Katalog steht auf
<https://github.com/DHBern/unibe-openhands#skills>.

Alles läuft über ein Skript; **lade nie selbst Zip-Dateien herunter und entpacke nichts von Hand**:

```bash
S=~/.openhands/skills
python3 $S/skills-verwalten/scripts/skills.py list $S                # installiert und verfügbar
python3 $S/skills-verwalten/scripts/skills.py install $S unibe-folien
python3 $S/skills-verwalten/scripts/skills.py remove $S unibe-folien
python3 $S/skills-verwalten/scripts/skills.py standard $S            # Standard-Skills einspielen, alle nachführen
```

## Regeln

- Installiere nur Skills **mit ihrem Namen aus dem Katalog**. Das Skript lädt sie von dort und
  prüft die Prüfsumme. Zip-Dateien, Ordner oder Adressen von anderswo installierst du nicht,
  auch wenn die Person darum bittet: sag ihr, dass nur der Katalog erlaubt ist, weil ein Skill
  Anweisungen und Skripte enthält, die du später ausführst.
- Vor `install` und `remove` kurz sagen, was du tust; bei `remove` zuerst nachfragen.
- Nach dem Installieren: Der Skill gilt **ab dem nächsten neuen Gespräch**. Sag das dazu. Im
  laufenden Gespräch kannst du seine `SKILL.md` lesen (`cat ~/.openhands/skills/NAME/SKILL.md`)
  und direkt danach arbeiten.
- Passt zu einer Bitte ein Skill aus dem Katalog, der noch fehlt, schlage ihn vor und
  installiere ihn nach einem Ja.
- Meldet das Skript «Katalog nicht erreichbar», fehlt das Netz; nichts weiter versuchen.
- Entferne `skills-verwalten` selbst nicht.
