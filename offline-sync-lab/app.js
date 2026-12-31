import {initialState,addDraft,remoteDraft,resolveWithServer} from "./scenarios.js";
import {optimisticNote} from "./queue.js";
import {syncPass} from "./sync.js";
import {restoreState,saveState,KEY} from "./persistence.js";
const el=id=>document.getElementById(id);
const read=restoreState(localStorage,initialState());
let state=read.state, writable=read.status!=="unavailable";
const id=()=>crypto.randomUUID();
function render(){
  const local=optimisticNote(state.client,"note");
  const server=state.server.notes.note??{text:"",version:0};
  el("local-version").textContent="Version "+local.version;
  el("server-version").textContent="Version "+server.version;
  el("local-text").textContent=local.text||"(empty)";
  el("server-text").textContent=server.text||"(empty)";
  el("count").textContent=state.client.queue.length+" queued";
  const rows=state.client.queue.map(e=>{
    const li=document.createElement("li");
    li.textContent=e.status+" · v"+e.op.baseVersion+" → "+e.op.text;
    return li;
  });
  el("pending").replaceChildren(...rows);
  el("resolve").disabled=!writable||!state.client.queue.some(e=>e.status==="blocked");
  for(const key of ["queue","remote","sync","lost","offline"]) el(key).disabled=!writable;
  el("events").textContent=JSON.stringify(state.events??[],null,2);
  el("storage").textContent=writable?"Local storage available":"Storage unavailable; reset required";
}
function change(fn){
  el("error").textContent="";
  if(!writable)return;
  try{
    const next=fn(state);
    saveState(localStorage,next);
    state=next;
    render();
  }catch(error){el("error").textContent=String(error.message??error);}
}
el("queue").onclick=()=>change(s=>addDraft(s,el("draft").value,id()));
el("remote").onclick=()=>change(s=>remoteDraft(s,"Remote edit",id()));
el("sync").onclick=()=>change(s=>syncPass(s));
el("lost").onclick=()=>change(s=>syncPass(s,{dropId:s.client.queue.find(e=>e.status==="pending")?.op.id}));
el("offline").onclick=()=>change(s=>syncPass(s,{online:false}));
el("resolve").onclick=()=>change(s=>resolveWithServer(s));
el("reset").onclick=()=>{
  if(!window.confirm("Reset this fictional demo and delete queued edits?"))return;
  try{localStorage.removeItem(KEY);state=initialState();writable=true;el("error").textContent="";render();}
  catch(error){el("error").textContent=String(error.message??error);}
};
render();
