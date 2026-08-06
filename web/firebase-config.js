/* Credentials of the Firebase project.
 *
 * These values are not secrets. Firebase web keys only identify the
 * project, they authorise nothing - who may read and write is decided
 * exclusively by firestore.rules. That is why they sit here in plain text
 * and may live in a public repository.
 *
 * Where to find them in the Firebase console:
 *   Project settings (gear) -> General -> Your apps
 *   -> Web app -> SDK setup and configuration -> Config
 *
 * If there is no web app yet, create one (the "</>" icon). Hosting is not
 * needed, the page lives on GitHub Pages.
 *
 * Nothing has to be switched on under Authentication: the page signs
 * nobody in. Firestore and published firestore.rules are the whole setup.
 */

export const FIREBASE_CONFIG = {
  apiKey: "AIzaSyB4hafTkpbNLEz8y9mFJDyLe-v8dNXHNcE",
  authDomain: "scrummastery-3107d.firebaseapp.com",
  projectId: "scrummastery-3107d",
  storageBucket: "scrummastery-3107d.firebasestorage.app",
  messagingSenderId: "857920560261",
  appId: "1:857920560261:web:90d4f6f807115470a55dec",
  measurementId: "G-BSH2ZYYTN2"
};
