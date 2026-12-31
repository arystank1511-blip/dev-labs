// Fictional note service: pure state transitions, no network or authentication.
export function createServer(notes = {}) {
  return {notes: structuredClone(notes), receipts: {}};
}
export function operation({id, noteId, baseVersion, text}) {
  if (typeof id !== "string" || !/^[A-Za-z0-9_-]{1,80}$/.test(id) ||
      typeof noteId !== "string" || !/^[A-Za-z0-9_-]{1,80}$/.test(noteId) ||
      ["__proto__", "constructor", "prototype"].includes(id) ||
      ["__proto__", "constructor", "prototype"].includes(noteId) ||
      !Number.isSafeInteger(baseVersion) || baseVersion < 0 ||
      typeof text !== "string" || text.length > 2000) throw new TypeError("invalid operation");
  return {id, noteId, baseVersion, text};
}
export function applyOperation(server, input) {
  const op = operation(input);
  const key = JSON.stringify(op);
  if (Object.hasOwn(server.receipts, op.id)) {
    const prior = server.receipts[op.id];
    return prior.key === key
      ? {server, result: {...prior.result, replay: true}}
      : {server, result: {status: "id_collision"}};
  }
  const note = Object.hasOwn(server.notes, op.noteId)
    ? server.notes[op.noteId] : {version: 0, text: ""};
  if (note.version !== op.baseVersion) {
    return {server, result: {status: "conflict", current: {...note}}};
  }
  if (note.version === Number.MAX_SAFE_INTEGER) throw new RangeError("version exhausted");
  const next = {version: note.version + 1, text: op.text};
  const result = {status: "applied", current: next, replay: false};
  return {server: {notes: {...server.notes, [op.noteId]: next},
    receipts: {...server.receipts, [op.id]: {key, result}}}, result};
}
