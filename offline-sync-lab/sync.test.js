import test from "node:test";
import assert from "node:assert/strict";
import {createServer,applyOperation} from "./protocol.js";
import {makeClient,enqueue} from "./queue.js";
import {syncPass} from "./sync.js";
const make=()=>({server:createServer(),client:makeClient()});
const add=(s,id,text,noteId="n")=>({...s,client:enqueue(s.client,{id,noteId,text})});
test("offline leaves queue and server unchanged",()=>{
  const s=add(make(),"a","draft");
  assert.deepEqual(syncPass(s,{online:false}),{...s,events:[{status:"offline"}]});
});
test("lost response, second attempt and dependent edit converge",()=>{
  let s=add(add(make(),"a","draft"),"b","final");
  s=syncPass(s,{dropId:"a"});
  assert.equal(s.server.notes.n.version,1);
  assert.equal(s.client.queue.length,2);
  s=syncPass(s);
  assert.deepEqual(s.events.map(e=>e.status),["replayed","applied"]);
  assert.equal(s.server.notes.n.version,2);
  assert.equal(s.client.queue.length,0);
});
test("remote edit blocks only stale note, not independent work",()=>{
  let s=add(add(make(),"a","local"),"b","other","m");
  s.server=applyOperation(s.server,{id:"remote",noteId:"n",baseVersion:0,text:"remote"}).server;
  s=syncPass(s);
  assert.equal(s.client.queue[0].status,"blocked");
  assert.equal(s.server.notes.n.text,"remote");
  assert.equal(s.server.notes.m.text,"other");
});
