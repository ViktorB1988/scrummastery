# Sprint Zero — PSM I Trainer

Ein Trainer für das Assessment **Professional Scrum Master I** von Scrum.org,
auf Grundlage des Scrum Guide 2020.

- **Learning mode**: 32 illustrierte Lernkarten, Grundlagen → Vertiefung
- **Practice mode**: 40 Prüfungsfragen mit sofortiger Erklärung, nach Themen filterbar
- **Exam simulation**: 20 Fragen · 15 Minuten · 85 % zum Bestehen, Auswertung pro Thema

Dazu eine Katze, die über die Karten lugt, und eine im Browser erzeugte
Spieluhr-Melodie samt Klangeffekten — ohne eine einzige Audiodatei.

Fragen, Karten und Oberfläche sind **englisch**: die echte PSM-I-Prüfung ist
es auch, und wer sie auf Deutsch übt, übt an der Prüfung vorbei.

## Aufbau

```
index.html                  Der ganze Trainer. Läuft für sich allein
web/firebase-app.js         Datenbankanbindung der Online-Fassung
web/firebase-config.js      Projektkennung. Kein Geheimnis, siehe unten
firestore.rules             Die eigentliche Zugriffssperre
firebase.json               Verweist nur auf firestore.rules
build_web.py                Baut die Online-Fassung nach site/
seed_content.py             Füllt die Inhalts-Collections. Einmalwerkzeug
.github/workflows/pages.yml Baut und veröffentlicht bei jedem Push auf main
```

`site/` ist ein Erzeugnis und nicht im Repository.

## Lokal ausprobieren

`index.html` im Browser öffnen. Kein Build, keine Abhängigkeiten außer den
Google Fonts. Das ist zugleich die Offline-Fassung: ohne das Modul daneben
wird `window.PSM` nie aufgerufen, der Trainer hält seinen Stand im
Arbeitsspeicher und vergisst ihn beim Neuladen.

Die Online-Fassung bauen:

```bash
python3 build_web.py
```

Danach `site/index.html` — dort hängt das Datenbankmodul mit dran.

## Fortschritt speichern

**Es gibt keine Anmeldung.** Die Seite hat einen einzigen Nutzer, und alle
seine Geräte sollen denselben Stand sehen — also liegt der Fortschritt in
einem festen Dokument `users/solo`, ohne Konto davor:

| Feld | Inhalt |
|---|---|
| `flashcardIndex` | letzte Position im Kartenstapel |
| `stats` | `answered`, `correct` über alle Sitzungen |
| `examHistory` | je Prüfungssimulation ein Eintrag, die letzten 50 |
| `settings` | `musicOn` |
| `questionStats` | je Frage `seen` und `correct` |

Handy und Rechner teilen sich diesen Stand automatisch, ohne dass irgendwo
etwas anzumelden wäre.

Der Preis dafür steht ausgeschrieben im Kopf von `firestore.rules` und sei
hier nicht verschwiegen: **wer das Projekt findet, kann den Fortschritt
lesen und überschreiben.** Die Regeln sperren niemanden aus — sie können es
nicht, es gibt kein Konto zu prüfen —, sie begrenzen nur den Schaden auf
genau ein Dokument mit fester Form. Verloren gehen kann also
Übungsstatistik, sonst nichts. Wird der Stand irgendwann wertvoller, ist
der Weg dahin eine Anmeldung mit einer Erlaubnisliste aus einer Adresse, so
wie das Schwesterprojekt es macht.

Fällt Firebase aus oder ist es nicht eingerichtet, läuft der Trainer
vollständig weiter und merkt sich nur nichts. Nur ein *Fehler* sagt etwas —
oben auf der Seite, dauerhaft. Alles in Ordnung sieht aus wie nichts, und
das ist richtig: es gibt nichts zu tun.

## Inhalte aus der Datenbank

Fragen und Karten stehen fest in `index.html` und werden von den
Collections `questions` und `flashcards` überschrieben, sobald es sie gibt.
So lässt sich der Fragenkatalog ändern, ohne neu zu veröffentlichen. Sind
die Collections leer oder unlesbar, bleibt der eingebaute Stand stehen — er
ist zugleich die Vorlage, aus der sie befüllt werden.

Schreiben darf der Browser sie **nicht**. Beim Fortschritt ist ein offener
Schreibzugriff vertretbar — der lässt sich nachüben. Der Fragenkatalog ist
dagegen die App selbst. Befüllt wird er mit `seed_content.py` und einem
Dienstkonto, für das die Regeln nicht gelten.

## Einrichtung von Firebase

1. In der [Firebase-Konsole](https://console.firebase.google.com/) ein
   Projekt anlegen, darin eine Web-App (`</>`). Hosting wird nicht
   gebraucht, die Seite liegt auf GitHub Pages.
2. Firestore anlegen (Produktionsmodus).
3. Den Konfigurationsblock nach `web/firebase-config.js` übertragen.
4. `firestore.rules` veröffentlichen — in der Konsole einfügen oder
   `firebase deploy --only firestore:rules`.

Authentication wird **nicht** gebraucht und muss nirgends eingeschaltet
werden; ebenso wenig die Liste der autorisierten Domains, die nur die
Anmeldung betrifft.

Der Schlüssel in `web/firebase-config.js` ist **kein Geheimnis** und darf im
öffentlichen Repository stehen. Firebase-Webschlüssel kennzeichnen nur das
Projekt, sie berechtigen zu nichts. Wer was darf, entscheidet allein
`firestore.rules`. Ein echtes Geheimnis ist dagegen `serviceAccountKey.json`
für `seed_content.py` — das steht in `.gitignore`.

## Veröffentlichen

Ein Push auf `main` genügt: der Workflow baut `site/` und schiebt es nach
GitHub Pages. Unter *Settings → Pages* muss als Quelle **GitHub Actions**
eingestellt sein, nicht ein Branch.

Die Übergabe an Claude Code steht in `CLAUDE.md`.
