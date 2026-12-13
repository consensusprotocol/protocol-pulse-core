"""m1/shadow/decisions.py — immutable decision records for the shadow harness.

Each shadow decision stores one row in decisions.jsonl per A2.
The decision_id is a sha256 of the inputs that define the question.
"""
import hashlib
import json
import os
import time
import datetime

_DEFAULT_SHADOW_OUT = "/home/ultron/pp_shadow_out"


def _decisions_path():
    """Resolve decisions.jsonl path dynamically from env."""
    shadow_out = os.environ.get("PP_SHADOW_OUT", _DEFAULT_SHADOW_OUT)
    return os.path.join(shadow_out, "decisions.jsonl")

# Valid roles
ROLES = frozenset({
    "opener_step_a", "support_step_a", "out_edge", "hook",
    "closing_fidelity", "crop_face", "crop_text",
})

# Parse statuses
PARSE_OK = "ok"
PARSE_EMPTY = "empty"
PARSE_MALFORMED = "malformed"
PARSE_TIMEOUT = "timeout"
PARSE_REFUSED_PAID = "refused_paid"
PARSE_TRANSPORT = "transport"

# Agreement values
AGREE = "agree"
DISAGREE = "disagree"
UNMEASURED = "unmeasured"


def decision_id(role, prompt_version, heard_words, predecessor_text,
                policy_version, show_date, cut_id):
    """Compute decision_id as sha256 of the question-defining inputs.

    A support asked alone and the same cut asked with <preceding> are two
    different decisions. The key is by decision_id, never by cut_id alone.
    """
    parts = [
        str(role),
        str(prompt_version),
        str(heard_words),
        str(predecessor_text) if predecessor_text is not None else "",
        str(policy_version),
        str(show_date),
        str(cut_id),
    ]
    blob = "\n".join(parts).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def attempt_id():
    """Generate a unique attempt id."""
    import uuid
    return uuid.uuid4().hex[:16]


def _now_et():
    """Current time in ET as ISO string."""
    utc = datetime.datetime.now(datetime.timezone.utc)
    et = utc - datetime.timedelta(hours=5)
    return et.strftime("%Y-%m-%dT%H:%M:%S ET")


def compute_agreement(parsed_verdict, parse_status, recorded_paid_verdict):
    """Compute agreement between shadow and recorded paid verdict.

    An empty or malformed answer is UNMEASURED: never agree, never disagree,
    never a pass, never a refusal.
    """
    if parse_status not in (PARSE_OK,):
        return UNMEASURED
    if recorded_paid_verdict is None:
        return UNMEASURED
    # Compare verdicts
    # Both are strings like "PASS", "FAIL", "REFUSE", etc.
    shadow_pass = parsed_verdict in ("PASS", "pass", "complete", "Complete",
                                      "COMPLETE", True, "true", "True")
    recorded_pass = recorded_paid_verdict in ("PASS", "pass", "complete",
                                                "Complete", "COMPLETE")
    if shadow_pass == recorded_pass:
        return AGREE
    return DISAGREE


def write_decision(row):
    """Append one decision row to decisions.jsonl.

    Raises ValueError if agreement is not in {agree, disagree, unmeasured}.
    """
    a = row.get("agreement")
    if a not in (AGREE, DISAGREE, UNMEASURED):
        raise ValueError(
            f"non-canonical agreement value {a!r}; "
            f"must be one of {AGREE!r}, {DISAGREE!r}, {UNMEASURED!r}"
        )
    p = _decisions_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(row, default=str) + "\n")


def make_decision_row(
    role, prompt_version, heard_words, predecessor_text, policy_version,
    show_date, cut_id, backend, model_revision, raw_answer, parsed_verdict,
    parse_status, latency_ms, recorded_paid_verdict=None,
    recorded_check_name=None, recorded_variant=None,
    recorded_fail_codes=None, recorded_at=None,
    reconstructed=False,
):
    """Build a complete decision row dict per A2."""
    did = decision_id(role, prompt_version, heard_words, predecessor_text,
                      policy_version, show_date, cut_id)
    aid = attempt_id()
    agreement = compute_agreement(parsed_verdict, parse_status,
                                  recorded_paid_verdict)
    return {
        "decision_id": did,
        "attempt_id": aid,
        "ts_et": _now_et(),
        "role": role,
        "prompt_version": prompt_version,
        "heard_words": heard_words,
        "predecessor_text": predecessor_text,
        "policy_version": policy_version,
        "show_date": show_date,
        "cut_id": cut_id,
        "backend": backend,
        "model_revision": model_revision,
        "raw_answer": raw_answer,
        "parsed_verdict": parsed_verdict,
        "parse_status": parse_status,
        "latency_ms": latency_ms,
        "recorded_paid_verdict": recorded_paid_verdict,
        "recorded_check_name": recorded_check_name,
        "recorded_variant": recorded_variant,
        "recorded_fail_codes": recorded_fail_codes,
        "recorded_at": recorded_at,
        "agreement": agreement,
        "reconstructed": reconstructed,
    }


def load_decisions(path=None):
    """Load all decisions from decisions.jsonl."""
    p = path or _decisions_path()
    if not os.path.exists(p):
        return []
    rows = []
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows
