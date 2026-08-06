#!/usr/bin/env python3
"""
Fills the questions and flashcards collections from content.json.

  pip install firebase-admin
  python3 seed_content.py            # upload
  python3 seed_content.py --dry-run  # show what would change

Runs with a service account and therefore past firestore.rules, which
forbid the browser to write these collections. That is the whole reason
this is a script and not a button: the bank is shared by every visitor,
and every visitor is an anonymous account.

Where content.json comes from
-----------------------------
index.html is the source of the content. The flashcard visuals are built
by helper functions at load time, so the arrays cannot simply be read out
of the file - the page has to have run once. Open index.html in a browser
and in the console:

    copy(JSON.stringify(PSM.bundled(), null, 1))

then paste into content.json next to this script.

The service account key
-----------------------
Firebase console -> Project settings -> Service accounts
-> Generate new private key -> save as serviceAccountKey.json here.
That file *is* a secret, unlike web/firebase-config.js, and .gitignore
keeps it out of the repository.

Document ids are derived from the question text, the same way the app
derives them (window.PSM.qid). Re-running after an edit therefore updates
the question in place instead of creating a second copy - but changing the
wording of a question makes a new id, and the old document has to go. The
script deletes what is no longer in content.json, so that resolves itself.
"""

import argparse
import json
import pathlib
import sys

BASE = pathlib.Path(__file__).parent
KEY = BASE / "serviceAccountKey.json"
CONTENT = BASE / "content.json"


def qid(text):
    """Mirror of window.PSM.qid in index.html. Both must stay in step:
    if they drift apart, the app looks up statistics under ids that the
    database does not have, and every counter silently reads zero.

    JavaScript hashes UTF-16 code units, Python hashes code points. The
    two agree for everything below U+10000, which covers every accent and
    symbol the bank uses; an emoji in a question text would not agree."""
    h = 0
    for ch in text:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
        if h >= 0x80000000:            # JavaScript's | 0 wraps to signed
            h -= 0x100000000
    return "q" + _base36(h & 0xFFFFFFFF)


def _base36(n):
    if n == 0:
        return "0"
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = digits[r] + out
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true",
                    help="nur zeigen, was geschrieben wuerde")
    args = ap.parse_args()

    if not CONTENT.exists():
        sys.exit(f"{CONTENT.name} fehlt. Wie sie entsteht, steht im Kopf dieser Datei.")

    data = json.loads(CONTENT.read_text(encoding="utf-8"))
    bank = data.get("bank") or []
    flash = data.get("flash") or []
    if not bank or not flash:
        sys.exit("content.json enthaelt keine Fragen oder keine Karten.")

    plan = {
        "questions": {qid(q["q"]): {"pos": i, "cat": q["cat"], "q": q["q"],
                                    "o": q["o"], "c": q["c"], "e": q["e"]}
                      for i, q in enumerate(bank)},
        "flashcards": {qid(k["q"]): {"pos": i, "l": k["l"], "q": k["q"],
                                     "v": k.get("v", ""), "a": k["a"]}
                       for i, k in enumerate(flash)},
    }

    for name, docs in plan.items():
        print(f"{name}: {len(docs)} Dokumente")

    if args.dry_run:
        print("\nDry run, nichts geschrieben.")
        return

    if not KEY.exists():
        sys.exit(f"{KEY.name} fehlt. Wo der Schluessel herkommt, steht im Kopf "
                 f"dieser Datei.")

    import firebase_admin
    from firebase_admin import credentials, firestore

    firebase_admin.initialize_app(credentials.Certificate(str(KEY)))
    db = firestore.client()

    for name, docs in plan.items():
        col = db.collection(name)
        # Delete first, so a question whose wording changed does not stay
        # behind under its old id as a second, stale copy.
        gone = [d.id for d in col.stream() if d.id not in docs]
        batch = db.batch()
        n = 0
        for doc_id in gone:
            batch.delete(col.document(doc_id))
            n += 1
        for doc_id, body in docs.items():
            batch.set(col.document(doc_id), body)
            n += 1
            # One batch holds at most 500 operations.
            if n % 400 == 0:
                batch.commit()
                batch = db.batch()
        batch.commit()
        print(f"{name}: {len(docs)} geschrieben, {len(gone)} geloescht")


if __name__ == "__main__":
    main()
