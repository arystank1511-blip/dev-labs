import test from "node:test";
import assert from "node:assert/strict";
test("UI controller actions update notes, queue count and storage (mock DOM)",async()=>{
  const nodes=new Map();
  function node(){return {textContent:"",value:"",disabled:false,children:[],replaceChildren(...rows){this.children=rows;}};}
  const disk=new Map();
  globalThis.document={getElementById(id){if(!nodes.has(id)) nodes.set(id,node());return nodes.get(id);},createElement:node};
  globalThis.localStorage={getItem:k=>disk.get(k)??null,setItem:(k,v)=>disk.set(k,v),removeItem:k=>disk.delete(k)};
  globalThis.window={confirm:()=>true};
  await import("./app.js?first");
  const el=id=>document.getElementById(id);
  el("draft").value="local draft";el("queue").onclick();el("lost").onclick();
  assert.equal(el("server-version").textContent,"Version 1");
  assert.equal(el("count").textContent,"1 queued");
  await import("./app.js?reload");
  el("sync").onclick();
  assert.equal(el("server-version").textContent,"Version 1");
  assert.equal(el("count").textContent,"0 queued");
  el("draft").value="second";el("queue").onclick();el("remote").onclick();el("sync").onclick();
  assert.match(el("pending").children[0].textContent,/blocked/);
  el("resolve").onclick();
  assert.equal(el("local-text").textContent,"Remote edit");
  assert.equal(el("count").textContent,"0 queued");
});
