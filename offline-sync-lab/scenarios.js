import {createServer,applyOperation} from "./protocol.js";
import {makeClient,enqueue,discardNoteChanges} from "./queue.js";
import {syncPass} from "./sync.js";
export const initialState=()=>({server:createServer(),client:makeClient(),events:[]});
export function addDraft(s,text,id,noteId="note"){
  return {...s,client:enqueue(s.client,{id,noteId,text}),events:[{status:"queued",id}]};
}
export function remoteDraft(s,text,id,noteId="note"){
  const version=s.server.notes[noteId]?.version??0;
  const {server,result}=applyOperation(s.server,{id,noteId,baseVersion:version,text});
  if(result.status!=="applied")throw Error("remote change rejected");
  return {...s,server,events:[{status:"remote_applied",id}]};
}
export function resolveWithServer(s,noteId="note"){
  const current=s.server.notes[noteId]??{version:0,text:""};
  return {...s,client:discardNoteChanges(s.client,noteId,current),events:[{status:"discarded"}]};
}
export function runScenarios(){
  let s=addDraft(initialState(),"Original draft","a");
  s=syncPass(s,{dropId:"a"});
  const lost={serverVersion:s.server.notes.note.version,pending:s.client.queue.length};
  s=syncPass(s);
  const replay={serverVersion:s.server.notes.note.version,pending:s.client.queue.length,status:s.events[0].status};
  let c=addDraft(initialState(),"Local draft","a");
  c=remoteDraft(c,"Remote draft","remote1");
  c=syncPass(c);
  const conflict={serverText:c.server.notes.note.text,blocked:c.client.queue[0].status};
  c=resolveWithServer(c);
  return {lost,replay,conflict,resolved:{confirmed:c.client.confirmed.note.text,pending:c.client.queue.length}};
}
