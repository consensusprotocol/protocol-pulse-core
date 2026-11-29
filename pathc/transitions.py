"""pathc/transitions.py: (c) the transition contract, three states and nothing else (no transition-classifier
model: the state is the director's, the checks decide what plays).

  DIRECT           no host line. Plays only when the package check finds the straight cut followable (join PASS).
  OPTIONAL_BRIDGE  a host line helps. Kept when the line passes its rules, its checks and synthesis. If it fails any
                   of them it is OMITTED, but only once the direct cut is verified followable; otherwise the
                   transition fails (the next clip is repaired, or the build abstains).
  REQUIRED_BRIDGE  the line supplies essential context. Kept when it passes everything. If it fails: REPAIR (one
                   rewrite of the line, then a replacement for the next clip, whose straight cut must then be
                   verified), within the shared repair allowance; else ABSTAIN. It is never dropped silently: the
                   render handoff (pathc/handoff.py) refuses a package whose REQUIRED_BRIDGE has no voiced line.

A line never covers a defect: a bridge after a clip that ends on a question (R3) or whose out-edge or second listen
did not pass is refused before its checks (pathc/build.py), so no line can disguise an incomplete thought or a bad
cut."""
from pathc.verify import FAIL, PASS, UNMEASURED

DIRECT, OPTIONAL, REQUIRED = "DIRECT", "OPTIONAL_BRIDGE", "REQUIRED_BRIDGE"


def decide(state, line_ok, line_why, join):
    """One transition, after its line was checked and voiced (line_ok: True only when the line passed its rules, its
    model checks and synthesis) and the straight cut was judged where it had to be (join: PASS / FAIL / UNMEASURED /
    None = not asked). -> {"plays": DIRECT | "BRIDGE", "action": "keep" | "omit" | "direct" | "repair" | "abstain",
    "status": PASS | FAIL | UNMEASURED, "why"}."""
    if state == DIRECT:
        if join == PASS:
            return {"plays": DIRECT, "action": "direct", "status": PASS, "why": "the straight cut is followable"}
        return {"plays": None, "action": "repair", "status": join if join in (FAIL, UNMEASURED) else UNMEASURED,
                "why": f"the straight cut is not verified followable ({join})"}
    if state not in (OPTIONAL, REQUIRED):
        return {"plays": None, "action": "abstain", "status": FAIL, "why": f"unknown state {state!r}"}
    if line_ok:
        return {"plays": "BRIDGE", "action": "keep", "status": PASS, "why": "the line passed its rules, checks and voice"}
    if state == OPTIONAL:
        if join == PASS:
            return {"plays": DIRECT, "action": "omit", "status": PASS,
                    "why": f"optional line omitted ({line_why}); the straight cut is verified followable"}
        return {"plays": None, "action": "repair", "status": join if join in (FAIL, UNMEASURED) else UNMEASURED,
                "why": f"optional line failed ({line_why}) and the straight cut is not verified ({join})"}
    return {"plays": None, "action": "repair", "status": FAIL, "why": f"required line failed: {line_why}"}
