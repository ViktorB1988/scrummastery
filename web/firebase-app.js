/* Database layer for the online version.
 *
 * Runs as a module and therefore after the app script. It never touches
 * the app's state directly, only through window.PSM - that way the
 * offline version (index.html opened on its own, without this module)
 * stays untouched and fully usable.
 *
 * Layout in the database:
 *   users/solo         the progress: flashcardIndex, stats, settings,
 *                      examHistory, questionStats.
 *   questions/<id>     the quiz bank, one document per question, ordered
 *                      by `pos`. Public read, no write from the browser.
 *   flashcards/<id>    the deck, same shape.
 *
 * There is no sign-in of any kind, and therefore no uid: the site has one
 * user, and every device is meant to see the same progress. `solo` is that
 * one document, and it is world-writable - see firestore.rules for what
 * that costs and what caps the damage. Nothing here identifies anybody, so
 * nothing here can go wrong at sign-in time either.
 */

import { initializeApp }
  from "https://www.gstatic.com/firebasejs/11.6.0/firebase-app.js";
import { getFirestore, collection, doc, onSnapshot, orderBy, query, setDoc }
  from "https://www.gstatic.com/firebasejs/11.6.0/firebase-firestore.js";

import { FIREBASE_CONFIG } from "./firebase-config.js";

const P = window.PSM;

/* The trainer is running; only the database is not wired up yet. If this
   module fails, a usable - if forgetful - page is left standing, which is
   exactly the state the app was in before Firestore existed. */
if (!P){
  console.error("window.PSM missing - database stays off.");
} else if (!FIREBASE_CONFIG || /HIER_EINTRAGEN/.test(FIREBASE_CONFIG.apiKey || "")){
  console.warn("web/firebase-config.js is not filled in - progress is not saved.");
} else {
  start();
}

function start(){
  const app = initializeApp(FIREBASE_CONFIG);
  const db  = getFirestore(app);

  const ref = doc(db, "users", "solo");
  /* Until the first snapshot has arrived, the local state is only the
     empty starting position. Writing that out would erase the stored
     progress before it has even been read, so saving stays shut until
     there is something to compare against. */
  let haveState = false;
  let pending = null;          // snapshot waiting because a quiz is running

  /* ---------- Reading the progress ---------- */
  onSnapshot(ref, snap => {
    // Do not play our own unconfirmed writes back at ourselves.
    if (snap.metadata.hasPendingWrites) return;
    const wasFirst = !haveState;
    haveState = true;
    if (!snap.exists()){
      // Nothing stored yet. The local state is the truth from here on,
      // and the next change writes it out.
      return;
    }
    adopt(snap.data(), wasFirst);
  }, e => {
    const t = e.code === "permission-denied"
      ? "Progress is not being saved: the security rules refuse access. "
        + "Are firestore.rules published?"
      : "Progress is not being saved: " + (e.code || e.message);
    P.status(t, true);
  });

  /* Do not cut in while somebody is answering a question or a card is
     mid-transition: setState can move the flashcard index and would swap
     the card out under their hands. The snapshot waits for the quiet
     moment instead. */
  function adopt(data, force){
    if (P.busy() && !force){ pending = data; return; }
    pending = null;
    P.setState(data);
  }

  /* ---------- Reading the content ----------
     Optional. Without these collections the page keeps the bundled bank,
     which is the same content the collections would be seeded from, so a
     missing or empty result is not an error and says nothing on screen. */
  onSnapshot(query(collection(db, "questions"), orderBy("pos")), snap => {
    if (snap.empty) return;
    const bank = [];
    snap.forEach(d => { const k = d.data();
      bank.push({cat:k.cat, q:k.q, o:k.o, c:k.c, e:k.e}); });
    swapContent({bank});
  }, quietly("questions"));

  onSnapshot(query(collection(db, "flashcards"), orderBy("pos")), snap => {
    if (snap.empty) return;
    const flash = [];
    snap.forEach(d => { const k = d.data();
      flash.push({l:k.l, q:k.q, v:k.v || "", a:k.a}); });
    swapContent({flash});
  }, quietly("flashcards"));

  /* Same reasoning as adopt(): swapping the bank mid-question would change
     the question being answered. Waiting is cheap, content changes are
     rare. */
  let heldContent = null;
  function swapContent(part){
    heldContent = {...heldContent, ...part};
    if (P.busy()) return;
    const c = heldContent; heldContent = null;
    P.setContent(c);
  }

  function quietly(what){
    return e => console.warn(`Collection ${what} not readable, `
                           + `keeping the bundled content:`, e.code || e.message);
  }

  /* ---------- Writing ----------
     Every change routes through here: turning a card, answering, finishing
     a timebox, the music toggle. Turning thirty cards in a row must not
     become thirty writes, hence the delay - and a quiz answered quickly
     would otherwise cost one write per question. */
  const DELAY = 1500;
  let timer = null;
  let saving = false;
  let queued = false;
  let lastWritten = null;

  P.setDatabase(() => {
    if (!haveState) return;
    clearTimeout(timer);
    timer = setTimeout(push, DELAY);
  });

  /* A tab being closed or hidden is the one moment a delayed write would
     be lost for good, so the pending one goes out immediately. */
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden" && timer){ clearTimeout(timer); push(); }
  });

  async function push(){
    if (!haveState) return;
    /* A second change can arrive while the previous write is in flight.
       Do not interleave: note it down and run once more afterwards, with
       the state as it is by then. */
    if (saving){ queued = true; return; }

    const state = P.getState();
    const body = JSON.stringify(state);
    if (body === lastWritten) return;      // nothing actually changed

    saving = true;
    try {
      await setDoc(ref, state);
      lastWritten = body;
      P.status("", false);
      if (pending){ const p = pending; pending = null; P.setState(p); }
    } catch (e){
      const t = e.code === "permission-denied"
        ? "Progress is not being saved: the security rules refuse the write."
        : "Progress is not being saved: " + (e.code || e.message);
      P.status(t, true);
    } finally {
      saving = false;
      if (queued){ queued = false; push(); }
    }
  }
}
