import test from "node:test";
import assert from "node:assert/strict";
import {createServer} from "./protocol.js";
import {makeClient,enqueue} from "./queue.js";
import {syncPass} from "./sync.js";
import {saveState,restoreState,KEY} from "./persistence.js";
const fallback=()=>({server:createServer(),client:makeClient()});
const storage=()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)}};
test("lost response persists server receipt and pending op across reload",()=>{
  let s=fallback();
  s.client=enqueue(s.client,{id:"a",noteId:"n",text:"draft"});
  s=syncPass(s,{dropId:"a"});
  let disk=storage();saveState(disk,s);
  s=syncPass(restoreState(disk,fallback()).state);
  assert.equal(s.events[0].status,"replayed");
  assert.equal(s.server.notes.n.version,1);
});
test("corrupt storage is not silently overwritten",()=>{
  const disk=storage();disk.setItem(KEY,"{broken");
  assert.equal(restoreState(disk,fallback()).status,"unavailable");
  assert.equal(disk.getItem(KEY),"{broken");
});
test("storage quota errors propagate rather than claiming persisted",()=>{
  assert.throws(()=>saveState({setItem(){throw Error("quota")}},fallback()),/quota/);
});
