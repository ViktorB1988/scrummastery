#!/usr/bin/env python3
"""
Builds the version for GitHub Pages.

  python3 build_web.py   ->  site/

There is nothing to compile here - index.html is the whole trainer and
runs as it stands. What this script does is attach the database layer and
stamp it, which is the one thing the browser cannot be trusted to get
right on its own (see INCLUDE below).

Opening index.html directly still works and is the offline version: no
module beside it, so window.PSM is never called and the trainer keeps its
state in memory, exactly as it did before Firestore.
"""

import hashlib
import pathlib
import shutil

BASE = pathlib.Path(__file__).parent
TARGET = BASE / "site"
WEB = BASE / "web"

# Inserted into index.html at the <!--__FIREBASE__--> marker. A module
# always runs after the classic script, so the window.PSM interface is
# guaranteed to be in place by the time this executes.
#
# The ?v= is a content stamp and it matters: GitHub Pages hands out assets
# with a ten-minute cache lifetime, and the page and its module expire
# separately. Without the stamp a returning visitor can end up running a
# stale module against fresh HTML - which looks exactly like a bug that
# will not reproduce. A changed module gets a new address and is fetched.
INCLUDE = '<script type="module" src="firebase-app.js?v={stamp}"></script>'


def main():
    # Empty the folder rather than removing it: on Windows a directory
    # that something else has open - a dev server serving site/, say -
    # cannot be deleted, and the build would fail for no good reason.
    TARGET.mkdir(exist_ok=True)
    for item in TARGET.iterdir():
        shutil.rmtree(item) if item.is_dir() else item.unlink()

    html = (BASE / "index.html").read_text(encoding="utf-8")
    app_js = (WEB / "firebase-app.js").read_text(encoding="utf-8")
    config_js = (WEB / "firebase-config.js").read_text(encoding="utf-8")

    # One stamp for both files: the module and its configuration are only
    # ever correct as a pair, so a change to either has to invalidate both.
    stamp = hashlib.sha256((app_js + config_js).encode("utf-8")).hexdigest()[:10]
    include = INCLUDE.format(stamp=stamp)

    if "<!--__FIREBASE__-->" not in html:
        raise SystemExit("index.html no longer contains <!--__FIREBASE__--> - "
                         "without that marker the page gets no database.")
    html = html.replace("<!--__FIREBASE__-->", include)

    (TARGET / "index.html").write_text(html, encoding="utf-8")

    # The module imports its configuration itself, so that address needs the
    # same stamp - otherwise a fresh module could pick up a stale config.
    (TARGET / "firebase-app.js").write_text(
        app_js.replace('"./firebase-config.js"', f'"./firebase-config.js?v={stamp}"'),
        encoding="utf-8")
    (TARGET / "firebase-config.js").write_text(config_js, encoding="utf-8")

    # GitHub Pages runs everything through Jekyll, which swallows files
    # starting with an underscore. Does not affect us today, costs nothing.
    (TARGET / ".nojekyll").write_text("", encoding="utf-8")

    if "HIER_EINTRAGEN" in config_js:
        print("\n  Hinweis: web/firebase-config.js ist noch nicht ausgefuellt.")
        print("  Die Seite laeuft, merkt sich den Fortschritt aber nicht.")

    size = (TARGET / "index.html").stat().st_size // 1024
    print(f"\nsite/index.html  ({size} kB)")
    print("site/firebase-app.js, site/firebase-config.js")


if __name__ == "__main__":
    main()
