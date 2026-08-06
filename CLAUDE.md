# Sprint Zero — PSM I Trainer

Ein Lerntrainer für die PSM-I-Prüfung. Eine Seite, drei Modi, dazu eine
Firestore-Anbindung für den Fortschritt.

Das Projekt ist bewusst wie **AstronomyFunFactCards** aufgebaut (gleiches
GitHub-Konto). Wo hier etwas anders ist, steht unten warum.

## Sprache

Drei Ebenen, klar getrennt:

- **Code ist englisch.** Bezeichner, Kommentare, CSS-Klassen, Feldnamen in
  der Datenbank, Namen der Workflow-Schritte.
- **Dokumentation ist deutsch.** Diese Datei, `README.md`, die
  Konsolenausgaben der Skripte.
- **Die Oberfläche ist englisch.** Anders als beim Schwesterprojekt, und
  das ist keine Nachlässigkeit: die PSM-I-Prüfung findet auf Englisch
  statt. Wer die Begriffe auf Deutsch lernt, lernt an der Prüfung vorbei.
  Fragen, Karten, Beschriftungen, Erklärungen — alles bleibt englisch.

Der Benutzer schreibt englisch. Das betrifft **nur das Gespräch** — an den
drei Ebenen oben ändert es nichts.

---

## Schnellstart

```bash
python3 build_web.py            # Online-Fassung nach ./site
python3 seed_content.py --dry-run
```

`index.html` lässt sich direkt im Browser öffnen; das ist die
Offline-Fassung.

---

## Dateien

| Datei | Rolle |
|---|---|
| `index.html` | **Der ganze Trainer.** Markup, CSS, Fragen, Karten, Logik |
| `web/firebase-app.js` | Datenbankanbindung. Spricht nur über `window.PSM` |
| `web/firebase-config.js` | Projektkennung. Kein Geheimnis, siehe unten |
| `firestore.rules` | **Die eigentliche Zugriffssperre** |
| `firebase.json` | Verweist nur auf `firestore.rules` |
| `build_web.py` | Hängt das Modul an und stempelt es, nach `site/` |
| `seed_content.py` | Füllt `questions`/`flashcards`. Einmalwerkzeug |
| `.github/workflows/pages.yml` | Baut und veröffentlicht |
| `site/`, `content.json` | Erzeugnisse, nicht von Hand bearbeiten |

---

## Die Trennlinie: `window.PSM`

`index.html` weiß nichts von Firestore. `web/firebase-app.js` weiß nichts
vom Innenleben des Trainers. Dazwischen liegt `window.PSM`, am Ende von
`index.html` definiert:

| Aufruf | Richtung | Zweck |
|---|---|---|
| `getState()` | App → DB | was gespeichert wird |
| `setState(s)` | DB → App | Stand aus der Datenbank übernehmen |
| `setContent({bank, flash})` | DB → App | Fragen/Karten ersetzen |
| `bundled()` | App → DB | der eingebaute Stand, als Vorlage |
| `busy()` | App → DB | läuft gerade ein Quiz oder eine Kartenanimation? |
| `setDatabase(fn)` | DB → App | `saveSoon()` scharf schalten |
| `status(text, err)` | DB → App | Fehler auf die Seite |
| `qid(q)` | beide | Schlüssel einer Frage |

Diese Trennung ist der Grund, warum `index.html` allein geöffnet weiterhin
funktioniert: ohne Modul daneben wird nichts davon je aufgerufen.
**Nicht auflösen.** Wer Firestore direkt in `index.html` aufruft, nimmt der
Datei ihre Eigenständigkeit.

`saveSoon()` wird an jeder Stelle gerufen, an der sich speicherbarer
Zustand ändert: Karte weitergeblättert, Frage beantwortet, Timebox beendet,
Musik umgeschaltet. Ohne Datenbank tut es nichts.

---

## Datenmodell

```
users/solo        flashcardIndex, stats{answered,correct}, settings{musicOn},
                  examHistory[{date,score,total,pct,passed,perTopic}],
                  questionStats{<qid>: {seen,correct}}
questions/<qid>   pos, cat, q, o[], c[], e
flashcards/<qid>  pos, l, q, v, a
```

- **Es gibt keine Anmeldung.** Ein Nutzer, ein festes Dokument, alle Geräte
  teilen sich denselben Stand. `request.auth` ist immer null, die Regeln
  können daher niemanden aussperren — sie deckeln nur. Was das kostet und
  was es begrenzt, steht ausführlich im Kopf von `firestore.rules`; wer
  daran etwas ändert, liest das zuerst.
- Die Regelsprache kennt **keine** Byte-Größe eines Dokuments. `size()`
  zählt Einträge. Die Zahl der Einträge ist gedeckelt, die Bytes dahinter
  nur durch Firestores eigene 1 MiB je Dokument — deshalb bleibt die
  beschreibbare Fläche bei genau einem Dokument.

- `qid` wird aus dem **Fragetext** abgeleitet, nicht aus der Position im
  Array. Die Position verschiebt sich, sobald eine Frage eingefügt oder der
  Katalog umsortiert wird, und jede alte Statistik gehörte danach still zu
  einer anderen Frage. Wird eine Frage umformuliert, beginnt die Zählung neu
  — das ist das ehrliche Ergebnis, es *ist* dann eine andere Frage.
- `qid` steht **zweimal** im Code: in `index.html` und in `seed_content.py`.
  Beide müssen gleich rechnen. Driften sie auseinander, sucht die App ihre
  Statistiken unter Schlüsseln, die die Datenbank nicht hat, und jeder
  Zähler steht stumm auf null.
- `examHistory` ist bei 50 Einträgen gedeckelt, in der App *und* in den
  Regeln. Die ganze Historie liegt in einem Dokument, und ein
  Firestore-Dokument endet bei 1 MiB.
- Abgebrochene Prüfungen kommen **nicht** in die Historie. Die
  Ergebnisseite weigert sich, dafür ein Bestanden/Nicht-bestanden zu
  nennen; ein Eintrag mit genau dieser Zahl wäre ein Widerspruch.

---

## Was von AstronomyFunFactCards übernommen ist

- Firebase modular v11.6.0 vom gstatic-CDN, ES-Module, kein npm
- `web/firebase-config.js` im Klartext im Repository. Webschlüssel sind
  keine Geheimnisse, die Sperre ist allein `firestore.rules`
- `firestore.rules` + `firebase.json` im Wurzelverzeichnis
- Pages über einen Actions-Workflow nach `site/`, kein `docs/`, kein
  `gh-pages`-Branch, `.nojekyll` dazu
- Der `?v=`-Stempel auf dem Modul. Pages liefert Assets mit zehn Minuten
  Cache, Seite und Modul verfallen getrennt; ohne Stempel läuft ein
  Rückkehrer altes Modul gegen frisches HTML — ein Fehler, der sich nie
  reproduzieren lässt
- Inhalt eingebaut *und* aus der Datenbank, mit dem eingebauten Stand als
  Rückfallebene und als Vorlage zum Befüllen
- Eine Datenbankschicht, die nur redet, wenn etwas kaputt ist
- Commit-Stil: eine Zeile, Imperativ, kein Präfix

## Wo es abweicht, und warum

| Abweichung | Grund |
|---|---|
| Gar keine Anmeldung statt Google + Redaktionsliste | Dort schreibt *ein* Redaktionsteam gemeinsamen Inhalt, den zu schützen sich lohnt. Hier gibt es einen Nutzer und einen Gegenstand: Übungsstatistik, die sich nachüben lässt. Eine Anmeldemaske wäre eine Hürde vor einer Lern-App ohne Gegenwert. Bewusst entschieden, mit offenem Schreibzugriff als bekanntem Preis |
| Kein `facts.json` als Datenquelle | Die Karten bauen ihre Grafiken beim Laden aus Hilfsfunktionen. Sie in eine Datendatei zu ziehen hieße, HTML in JSON zu schreiben. `index.html` bleibt die Quelle; `content.json` entsteht daraus (siehe Kopf von `seed_content.py`) |
| `build_web.py` kopiert nur | Dort baut Python PDFs und bettet Schriften ein. Hier gibt es nichts zu übersetzen. Nur der Stempel bleibt, weil er ein echtes Problem löst |
| Oberfläche englisch | Siehe *Sprache* |

---

## Bewusste Entscheidungen (nicht „reparieren")

1. **Kein `prefers-reduced-motion`.** Der Benutzer hat es systemweit an und
   will die Animationen trotzdem. Wurde absichtlich entfernt.
2. **Nur Überblendungen.** Kein Schieben, Springen, Wackeln, Umklappen. Das
   Umklappen der Lernkarte wurde mit Absicht durch eine Überblendung
   ersetzt.
3. **Musik nur auf der Startseite.** In allen Modi blendet sie aus.
4. **Die Kartenreihenfolge steht fest** (didaktisch). Gemischt wird nur der
   Fragenpool des Quiz.
5. **`renderCard` benutzt `.snap`**, um ohne sichtbare Überblendung auf die
   Frageseite zu wechseln. Ohne das blitzt kurz die Rückseite der nächsten
   Karte auf.
6. **Modusabhängige Beschriftungen** sind Absicht: „End exam early" gegen
   „End practice", „Continue"/„Finish exam" gegen „Submit".
7. **Der Katalog ist für den Browser nicht schreibbar**, der Fortschritt
   schon. Kein Widerspruch: verlorene Statistik übt man nach, ein
   verlorener Fragenkatalog ist die App.

---

## Landkarte von `index.html`

Alles in einem `<script>` am Ende.

| Symbol | Zweck |
|---|---|
| `BANK` | 40 Fragen `{cat,q,o[],c[],e}` (c = Indizes der richtigen Antworten) |
| `FLASH` | 32 Karten `{l,q,v,a}` (v = HTML-Grafik, gebaut von `chips/flow/loop/clock/dots/trio/vmap/cols/stat/vlist/pillars/splitBlocks`) |
| `session` | Zustand des laufenden Quiz; `session.finished` sichert die Schleife aus Abbruch und Ergebnis |
| `startPractice/startExam/startLearn` | Einstiegspunkte der Modi |
| `show(id)` | Abschnittswechsel (`home/learn/quiz/results`), setzt `curSection` und die Musiklautstärke |
| `renderCard/goCard/flipCard` | Kartenfluss; `cardBusy` entprellt die Übergänge |
| `finishSession` | Ergebnisseite samt Teilabbruch |
| `initAudio/schedMusic/toggleMusic/applyMusicVolume` | ein AudioContext, ein Scheduler, Musik nur bei `curSection==='home'` |
| `sfxFlip/sfxNext/sfxCorrect/sfxWrong/sfxWin` | Klangeffekte |
| `catHTML/peekCat` | Maskottchen |
| `sTotal/sCorrect` | Sitzungsstatistik auf der Startseite |
| `lTotal/lCorrect` | dasselbe über alle Sitzungen, für die Datenbank |
| `qid/qStats/examHistory` | Statistik je Frage und Prüfungshistorie |
| `saveSoon` | meldet der Datenbankschicht eine Änderung |

`BANK` und `FLASH` sind `let`, nicht `const`: `setContent` ersetzt sie.

---

## Offene Punkte

- `web/firebase-config.js` enthält noch Platzhalter. Bis sie ersetzt sind,
  läuft die Seite und speichert nichts.
- Aus `questionStats` ließe sich eine Ansicht „schwache Themen" bauen. Die
  Daten werden bereits erhoben, angezeigt werden sie nirgends.
