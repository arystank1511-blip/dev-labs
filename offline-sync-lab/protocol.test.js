import test from "node:test";
import assert from "node:assert/strict";
import {createServer, applyOperation} from "./protocol.js";
const edit = {id:"a1",noteId:"note",baseVersion:0,text:"draft"};
test("replaying lost acknowledgement applies exactly once",()=>{
  const first=applyOperation(createServer(),edit);
  const repeat=applyOperation(first.server,edit);
  assert.equal(repeat.result.replay,true);
  assert.equal(repeat.server.notes.note.version,1);
});
test("reusing operation ID for a different payload is rejected",()=>{
  const first=applyOperation(createServer(),edit);
  assert.equal(applyOperation(first.server,{...edit,text:"changed"}).result.status,"id_collision");
});
test("stale version preserves current text",()=>{
  const first=applyOperation(createServer(),edit);
  const second=applyOperation(first.server,{...edit,id:"a2",text:"stale"});
  assert.equal(second.result.status,"conflict");
  assert.equal(second.server.notes.note.text,"draft");
});
test("invalid versions and unsafe object keys fail closed",()=>{
  for(const bad of [{...edit,baseVersion:-1},{...edit,baseVersion:1.5},{...edit,id:"__proto__"}])
    assert.throws(()=>applyOperation(createServer(),bad),TypeError);
});
