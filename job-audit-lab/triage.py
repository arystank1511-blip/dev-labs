"""Evidence-bounded diagnostic priorities; never sends an alert."""
def triage(coverage,effects):
    slot_effects={s["slot_id"]:s for s in effects["slots"]}
    if len(slot_effects)!=len(effects["slots"]):raise ValueError("duplicate effect slots")
    if set(slot_effects)!={s["slot_id"] for s in coverage["slots"]}:
        raise ValueError("coverage and effect slots differ")
    issues=[]
    for run in coverage["slots"]:
        slot=run["slot_id"];eff=slot_effects[slot]
        def note(kind,evidence):
            issues.append(dict(slot_id=slot,kind=kind,evidence=evidence))
        if run["status"]=="missing":
            note("schedule_gap","No visible attempt after grace; alternate scheduler unknown.")
        elif run["status"]=="failed":
            note("execution_failure","Recorded attempts failed; effect status separately audited.")
        elif run["status"]=="cancelled":
            note("cancelled","Recorded slot was cancelled.")
        if run["late_start"] is True:
            note("late_start","First recorded start exceeded grace.")
        if run["successful_attempts"]>1:
            note("multiple_successes","Multiple successful attempts; effects may still be idempotent.")
        if eff["duplicate_recorded"]:
            note("duplicate_receipts","Same effect has multiple recorded success receipts.")
        if eff["unexpected"]:
            note("unexpected_receipt","Recorded receipt not in observed due manifest.")
        if run["status"] in {"success","failed","cancelled","missing"}:
            if eff["due_count"] is None:
                note("due_unknown","No visible due manifest; cannot infer zero or missed delivery.")
            elif eff["unrecorded_due"]:
                note("effect_evidence_gap","Due ID lacks a recorded success receipt in supplied log.")
    if coverage["unplanned_attempts"]:
        issues.append(dict(slot_id=None,kind="unplanned_attempts",evidence="Attempts did not join expected slots."))
    if effects["unlinked_receipts"]:
        issues.append(dict(slot_id=None,kind="unlinked_receipts",evidence="Receipts did not join a visible planned attempt."))
    return dict(issues=issues,action="inspect_only_no_dispatch",
                disclaimer="Diagnostics use supplied evidence only; no external delivery or outage is established.")
