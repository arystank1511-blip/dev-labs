import {operation} from "./protocol.js";
const safeName = key => /^[A-Za-z0-9_-]{1,80}$/.test(key) && !["__proto__","constructor","prototype"].includes(key);
const object = value => value!==null && typeof value==="object" && !Array.isArray(value);
function notes(value) {
  if(!object(value)) throw new Error("invalid note map");
  for(const [key,note] of Object.entries(value)) {
    if(!safeName(key)||!object(note)||!Number.isSafeInteger(note.version)||note.version<0||
       typeof note.text!=="string"||note.text.length>2000) throw new Error("invalid note");
  }
}
export function validateState(state) {
  if(!object(state)||!object(state.server)||!object(state.client)||!Array.isArray(state.client.queue))
    throw new Error("invalid state");
  notes(state.server.notes); notes(state.client.confirmed);
  const receipts=state.server.receipts;
  if(!object(receipts)) throw new Error("invalid receipts");
  for(const [id,receipt] of Object.entries(receipts)) {
    if(!safeName(id)||!object(receipt)||typeof receipt.key!=="string") throw new Error("invalid receipt");
    const op=operation(JSON.parse(receipt.key));
    if(op.id!==id||JSON.stringify(op)!==receipt.key||receipt.result?.status!=="applied"||
       receipt.result.current?.text!==op.text||receipt.result.current?.version!==op.baseVersion+1)
      throw new Error("receipt mismatch");
  }
  const ids=new Set();
  for(const entry of state.client.queue) {
    const op=operation(entry.op);
    if(ids.has(op.id)||!["pending","blocked"].includes(entry.status)) throw new Error("invalid queue");
    ids.add(op.id);
  }
  return state;
}
export const KEY="offline-sync-lab-v1";
export function saveState(storage,state) {
  validateState(state);
  storage.setItem(KEY,JSON.stringify({schema:1,state}));
}
export function restoreState(storage,fallback) {
  try {
    const raw=storage.getItem(KEY);
    if(raw===null) return {state:fallback,status:"empty"};
    const envelope=JSON.parse(raw);
    if(envelope.schema!==1) throw new Error("unsupported version");
    return {state:validateState(envelope.state),status:"restored"};
  } catch {
    // Do not overwrite corrupt or inaccessible storage; user must decide.
    return {state:fallback,status:"unavailable"};
  }
}
