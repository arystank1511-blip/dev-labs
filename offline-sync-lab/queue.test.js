import test from "node:test";
import assert from "node:assert/strict";
import {makeClient,optimisticNote,enqueue,confirm,block,discardNoteChanges} from "./queue.js";
const add=(client,id,text,noteId="n")=>enqueue(client,{id,noteId,text});
test("queued edits display latest text and depend on increasing versions",()=>{
  let c=add(add(makeClient(),"a","1"),"b","2");
  assert.deepEqual(c.queue.map(e=>e.op.baseVersion),[0,1]);
  assert.deepEqual(optimisticNote(c,"n"),{text:"2",version:2});
  c=confirm(c,"a",{text:"1",version:1});
  assert.equal(optimisticNote(c,"n").text,"2");
});
test("bad acknowledgement cannot remove an edit",()=>{
  const c=add(makeClient(),"a","1");
  assert.throws(()=>confirm(c,"a",{text:"wrong",version:1}));
  assert.equal(c.queue.length,1);
});
test("blocked note stops new edits until explicit discard; other notes remain",()=>{
  let c=add(add(makeClient(),"a","draft"),"b","other","m");
  c=block(c,"a",{status:"conflict"});
  assert.throws(()=>add(c,"c","lost"));
  c=discardNoteChanges(c,"n",{text:"server",version:2});
  assert.equal(c.queue.length,1);
  assert.equal(optimisticNote(c,"n").text,"server");
});
