# Offline Sync Lab

A dependency-free browser simulation of optimistic note editing, an outbox,
idempotent replay and version conflicts. All data is fictional. No real server,
network requests, auth, service worker, multi-tab lock or production guarantee.

## Run

- `node --test` — tests for protocol, client queue, transport, storage, scenarios.
- `node demo.js` — deterministic lost-response and conflict trace.
- `python -m http.server 8000` from this directory, then open `http://localhost:8000`.
  Queue a draft, choose **Lose response once**, then **Sync**. The server version
  stays 1 on replay; the pending operation disappears only on acknowledgement.
  To see conflict: reset, queue a draft, simulate remote edit, sync. The stale
  local change remains blocked until you explicitly discard it.

Browser storage can fail or be corrupted. The demo stops editing on a failed
restore and requires explicit reset; it does not silently overwrite that store.
Do not enter sensitive information.
