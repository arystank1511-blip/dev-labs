import {applyOperation} from "./protocol.js";
import {block,confirm} from "./queue.js";
// Simulated transport. A lost response still updates the mock server.
export function syncPass(state,{online=true,dropId=null}={}) {
  let {server,client}=state;
  const events=[];
  if(!online) return {...state,events:[{status:"offline"}]};
  const blocked=new Set(client.queue.filter(e=>e.status==="blocked").map(e=>e.op.noteId));
  for(const entry of [...client.queue]) {
    const op=entry.op;
    if(blocked.has(op.noteId)) continue;
    const response=applyOperation(server,op);
    server=response.server;
    if(op.id===dropId && response.result.status==="applied") {
      events.push({id:op.id,status:"response_lost"});
      blocked.add(op.noteId);
    } else if(response.result.status==="applied") {
      client=confirm(client,op.id,response.result.current);
      events.push({id:op.id,status:response.result.replay?"replayed":"applied"});
    } else {
      client=block(client,op.id,response.result);
      events.push({id:op.id,status:response.result.status});
      blocked.add(op.noteId);
    }
  }
  return {server,client,events};
}
