import {operation} from "./protocol.js";
export function makeClient(notes = {}) {
  return {confirmed:structuredClone(notes),queue:[]};
}
export function optimisticNote(client,noteId) {
  let note = Object.hasOwn(client.confirmed,noteId)
    ? {...client.confirmed[noteId]} : {text:"",version:0};
  for(const entry of client.queue.filter(e=>e.op.noteId===noteId)) {
    if(entry.status !== "pending" || entry.op.baseVersion !== note.version) break;
    note={text:entry.op.text,version:note.version+1};
  }
  return note;
}
export function enqueue(client,{id,noteId,text}) {
  if(client.queue.some(e=>e.op.id===id)) throw new Error("duplicate queue ID");
  if(client.queue.some(e=>e.op.noteId===noteId && e.status!=="pending"))
    throw new Error("resolve note conflict first");
  const op=operation({id,noteId,text,baseVersion:optimisticNote(client,noteId).version});
  return {...client,queue:[...client.queue,{op,status:"pending"}]};
}
export function confirm(client,id,current) {
  const entry=client.queue.find(e=>e.op.id===id);
  if(!entry || entry.status!=="pending") throw new Error("unknown pending operation");
  if(current.version!==entry.op.baseVersion+1 || current.text!==entry.op.text)
    throw new Error("acknowledgement does not match operation");
  return {...client,confirmed:{...client.confirmed,[entry.op.noteId]:{...current}},
    queue:client.queue.filter(e=>e.op.id!==id)};
}
export function block(client,id,result) {
  const entry=client.queue.find(e=>e.op.id===id);
  if(!entry) throw new Error("unknown operation");
  return {...client,queue:client.queue.map(e=> e.op.id===id ? {...e,status:"blocked",result}:e)};
}
export function discardNoteChanges(client,noteId,current) {
  if(!client.queue.some(e=>e.op.noteId===noteId&&e.status==="blocked"))
    throw new Error("note is not blocked");
  if(!Number.isSafeInteger(current.version)||current.version<0||typeof current.text!=="string")
    throw new Error("invalid server snapshot");
  return {...client,confirmed:{...client.confirmed,[noteId]:{...current}},
    queue:client.queue.filter(e=>e.op.noteId!==noteId)};
}
