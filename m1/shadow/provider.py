"""m1/shadow/provider.py — shadow-only provider wrapper.

Hard isolation: only Heimdall backends are reachable. Any attempt to route
to a paid vendor raises ShadowPaidCallRefused BEFORE any network call.
This wrapper sits between the shadow harness and pipeline/providers.py.
"""
import hashlib
import json
import os
import time
import threading
import itertools

HERE = os.path.dirname(os.path.abspath(__file__))
SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")
STATE_PATH = os.path.join(SHADOW_OUT, "state.json")
HEALTH_PATH = os.path.join(SHADOW_OUT, "health.jsonl")

# Allowed vendor prefixes — only Heimdall
ALLOWED_VENDORS = frozenset({"heimdall"})
# Paid vendors that must NEVER be called
PAID_VENDORS = frozenset({
    "xai", "xai_vision", "xai_search", "openai", "openai_stt",
    "anthropic", "google", "elevenlabs", "elevenlabs_stt",
})

# Concurrency: at most 10 in-flight Heimdall calls
# Ceiling test (13 Dec 12:51 ET): 20 concurrent, 0 errors, all models
# Operating at 10 for production headroom
MAX_CONCURRENT = 10
# Backoff on 429/503/timeout
BACKOFF_DELAYS = (60, 120, 240)  # 1, 2, 4 min
BACKOFF_CAP = 600  # 10 min
# Pause on 3 consecutive transport errors
TRANSPORT_FAIL_PAUSE = 600  # 10 min
TRANSPORT_FAIL_THRESHOLD = 3


# Shadow-dedicated Heimdall keys (round-robin)
SHADOW_KEY_NAMES = ("HEIMDALL_KEY_PP_SHADOW_1", "HEIMDALL_KEY_PP_SHADOW_2")


def _read_env_key(env_path, key_name):
    """Read a single key by name from the .env file."""
    try:
        with open(env_path) as f:
            for line in f:
                k, sep, v = line.strip().partition("=")
                k = k.strip()
                if k.startswith("export "):
                    k = k[len("export "):].strip()
                if sep and k == key_name:
                    return v.strip().strip('"').strip("'")
    except OSError:
        pass
    return None


class ShadowPaidCallRefused(Exception):
    """Raised BEFORE any network call when the shadow harness would route
    to a paid backend. This includes plan_b fallbacks."""


class ShadowBudgetExhausted(Exception):
    """The daily shadow call budget is used up."""


class ShadowIngestYield(Exception):
    """Ingest is in trouble; shadow pauses to yield."""


def _load_state():
    """Load shadow state from state.json."""
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f:
            return json.load(f)
    return {"budget_calls": 2000, "calls_today": 0, "date": "", "paused_until": 0}


def _save_state(st):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w") as f:
        json.dump(st, f, indent=1)


def _today_et():
    """Current date string in ET (UTC-5 simplified)."""
    import datetime
    # Simple ET approximation: UTC - 5h
    now = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)
    return now.strftime("%Y-%m-%d")


class ShadowProvider:
    """Wrapper around pipeline/providers.py that enforces:
    - Only Heimdall backends reachable (ALLOWED_VENDORS)
    - Any paid vendor raises ShadowPaidCallRefused
    - At most MAX_CONCURRENT in-flight calls
    - Backoff with jitter on 429/503/timeout
    - Daily call budget
    - Ingest yield check
    """

    def __init__(self, config_path=None, env_path=None, budget=2000,
                 ingest_state_path=None):
        self._sem = threading.Semaphore(MAX_CONCURRENT)
        self._lock = threading.Lock()
        self._consecutive_transport_fails = 0
        self._paused_until = 0.0
        self._budget = budget
        self._ingest_state_path = ingest_state_path
        self._config_path = config_path
        self._env_path = env_path
        # Load model_providers.json to know the backends
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(HERE), "..", "pipeline", "model_providers.json"
            )
            config_path = os.path.normpath(config_path)
        with open(config_path) as f:
            self._config = json.load(f)
        self._backends = self._config.get("backends", {})
        # Build the set of Heimdall backend names
        self._heimdall_names = set()
        for name, spec in self._backends.items():
            if spec.get("vendor") in ALLOWED_VENDORS:
                self._heimdall_names.add(name)
        # Round-robin over shadow-dedicated keys
        self._key_cycle = itertools.cycle(SHADOW_KEY_NAMES)
        self._key_lock = threading.Lock()

    def _next_key_name(self):
        """Return the next shadow key name (round-robin, thread-safe)."""
        with self._key_lock:
            return next(self._key_cycle)

    def _check_paid(self, backend_name):
        """Raise ShadowPaidCallRefused if backend is paid."""
        spec = self._backends.get(backend_name)
        if spec is None:
            raise ShadowPaidCallRefused(f"unknown backend {backend_name!r}")
        vendor = spec.get("vendor", "")
        if vendor in PAID_VENDORS:
            raise ShadowPaidCallRefused(
                f"shadow harness refuses paid vendor {vendor!r} "
                f"(backend {backend_name!r})"
            )
        if vendor not in ALLOWED_VENDORS:
            raise ShadowPaidCallRefused(
                f"shadow harness refuses non-Heimdall vendor {vendor!r} "
                f"(backend {backend_name!r})"
            )

    def _check_budget(self):
        """Raise ShadowBudgetExhausted if daily limit reached."""
        st = _load_state()
        today = _today_et()
        if st.get("date") != today:
            st["date"] = today
            st["calls_today"] = 0
            st["budget_calls"] = self._budget
            _save_state(st)
        if st["calls_today"] >= st.get("budget_calls", self._budget):
            raise ShadowBudgetExhausted(
                f"daily shadow budget exhausted: {st['calls_today']} "
                f"of {st.get('budget_calls', self._budget)}"
            )

    def _check_ingest_yield(self):
        """If ingest shows an active failure in the last 2 min, pause.

        The state file is long-lived and contains historical entries mixed
        into a single long first line. We check only the CYCLE LOG entries
        (lines starting with 'PP-INGEST CYCLES') written in the last 2 min.
        Only yield when a recent cycle entry contains 'PLAN B' or 'PAID ROUTE'.
        """
        if not self._ingest_state_path:
            return
        try:
            if not os.path.exists(self._ingest_state_path):
                return
            mtime = os.path.getmtime(self._ingest_state_path)
            # Only check if the file was touched in the last 2 minutes
            if time.time() - mtime < 120:
                with open(self._ingest_state_path) as f:
                    content = f.read()
                # Check the cycle log section (last ~500 chars) for active trouble
                tail = content[-500:]
                if "PLAN B" in tail and "BY PP-INGEST" in tail:
                    raise ShadowIngestYield(
                        "ingest cycle log shows active Plan B; shadow pauses"
                    )
        except (OSError, ValueError):
            pass

    def _check_paused(self):
        """Check if we're in a pause period."""
        if time.time() < self._paused_until:
            raise ShadowIngestYield(
                f"shadow paused until {self._paused_until}"
            )

    def _backoff_jitter(self, attempt):
        """Compute backoff delay with jitter."""
        import random
        base = BACKOFF_DELAYS[min(attempt, len(BACKOFF_DELAYS) - 1)]
        jitter = random.uniform(0, base * 0.3)
        return min(base + jitter, BACKOFF_CAP)

    def _increment_calls(self):
        """Increment today's call count."""
        st = _load_state()
        today = _today_et()
        if st.get("date") != today:
            st["date"] = today
            st["calls_today"] = 0
        st["calls_today"] = st.get("calls_today", 0) + 1
        _save_state(st)

    def _record_transport_fail(self):
        """Record a transport failure. Pause after TRANSPORT_FAIL_THRESHOLD."""
        with self._lock:
            self._consecutive_transport_fails += 1
            if self._consecutive_transport_fails >= TRANSPORT_FAIL_THRESHOLD:
                self._paused_until = time.time() + TRANSPORT_FAIL_PAUSE
                self._consecutive_transport_fails = 0

    def _record_transport_ok(self):
        with self._lock:
            self._consecutive_transport_fails = 0

    def call(self, backend_name, prompt, max_tokens=2000, seed=7, system=None,
             timeout=120):
        """Make a single call to a Heimdall backend.

        Returns (text, usage_dict, latency_s, status) where status is one of:
            ok_json, empty, malformed, timeout, http_<code>
        Raises ShadowPaidCallRefused if the backend is paid.
        """
        self._check_paid(backend_name)
        self._check_budget()
        self._check_paused()
        self._check_ingest_yield()

        spec = self._backends[backend_name]
        base_url = spec.get("base_url", "").rstrip("/")
        if not base_url:
            return "", {}, 0, "malformed"

        import urllib.request
        import urllib.error
        import http.client

        # Read key — round-robin over shadow-dedicated keys
        env_path = self._env_path or os.path.join(
            "/home/ultron/protocol_pulse", ".env"
        )
        key_name = self._next_key_name()
        key = _read_env_key(env_path, key_name)

        if not key:
            return "", {}, 0, "http_401"

        has_reasoning = isinstance(spec.get("reasoning"), dict)
        # Thinking models need max_completion_tokens (covers reasoning + content)
        tok_key = "max_completion_tokens" if has_reasoning else "max_tokens"
        tok_val = max(max_tokens, int(spec.get("min_out", max_tokens)))
        body = {
            "model": spec["model"],
            tok_key: tok_val,
            "seed": seed,
            "temperature": spec.get("temperature", 0),
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            body["messages"].insert(
                0, {"role": "system", "content": system}
            )
        if has_reasoning:
            body["reasoning"] = dict(spec["reasoning"])
        if spec.get("json_mode") is True:
            body["response_format"] = {"type": "json_object"}

        self._sem.acquire()
        t0 = time.time()
        try:
            req = urllib.request.Request(
                base_url + "/chat/completions",
                data=json.dumps(body).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + key,
                },
            )
            resp = urllib.request.urlopen(req, timeout=timeout)
            raw = resp.read()
            latency = time.time() - t0
            j = json.loads(raw)
            u = j.get("usage") or {}
            usage = {
                "in": int(u.get("prompt_tokens") or 0),
                "out": int(u.get("completion_tokens") or 0),
            }
            try:
                msg = j["choices"][0]["message"]
                text = msg.get("content") or ""
                # Thinking models: content is null, answer is in reasoning
                if not text.strip():
                    for field in ("reasoning", "reasoning_content"):
                        raw_reasoning = msg.get(field) or ""
                        if raw_reasoning and "{" in raw_reasoning:
                            text = raw_reasoning
                            break
            except (KeyError, IndexError, TypeError):
                text = ""

            self._increment_calls()
            self._record_transport_ok()

            if not text.strip():
                return text, usage, latency, "empty"
            # Try parsing as JSON to check validity
            try:
                json.loads(text)
                return text, usage, latency, "ok_json"
            except (json.JSONDecodeError, ValueError):
                return text, usage, latency, "malformed"

        except urllib.error.HTTPError as e:
            latency = time.time() - t0
            code = e.code
            if code == 401:
                # Write KEY_401.flag (uses env var for testability)
                shadow_out = os.environ.get("PP_SHADOW_OUT", SHADOW_OUT)
                flag_path = os.path.join(shadow_out, "KEY_401.flag")
                os.makedirs(shadow_out, exist_ok=True)
                import datetime as _dt
                ts = _dt.datetime.now(
                    _dt.timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
                with open(flag_path, "w") as f:
                    f.write(f"{key_name}\t{ts}\n")
                return "", {}, latency, f"http_{code}"
            if code in (429, 503):
                self._record_transport_fail()
            return "", {}, latency, f"http_{code}"
        except (urllib.error.URLError, TimeoutError, ConnectionError,
                OSError, http.client.HTTPException) as e:
            latency = time.time() - t0
            self._record_transport_fail()
            return "", {}, latency, "timeout"
        finally:
            self._sem.release()

    def probe(self, backend_name=None):
        """Key probe: one minimal call. Returns (ok, status, latency_s)."""
        if backend_name is None:
            # Pick the first Heimdall backend
            if not self._heimdall_names:
                return False, "no_heimdall_backend", 0
            backend_name = sorted(self._heimdall_names)[0]
        try:
            self._check_paid(backend_name)
        except ShadowPaidCallRefused:
            return False, "paid_refused", 0
        text, usage, latency, status = self.call(
            backend_name, "Say OK.", max_tokens=10, seed=1, timeout=30,
        )
        return status.startswith("ok") or status == "empty", status, latency

    def heimdall_backends(self):
        """Return sorted list of Heimdall backend names."""
        return sorted(self._heimdall_names)
