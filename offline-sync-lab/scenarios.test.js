import test from "node:test";
import assert from "node:assert/strict";
import {runScenarios} from "./scenarios.js";
test("full fictional replay tracks loss and conflict separately",()=>{
  assert.deepEqual(runScenarios(),{
    lost:{serverVersion:1,pending:1},
    replay:{serverVersion:1,pending:0,status:"replayed"},
    conflict:{serverText:"Remote draft",blocked:"blocked"},
    resolved:{confirmed:"Remote draft",pending:0}
  });
});
