# SECURITY FLAG — the Turnstile CAPTCHA check fails open

**Severity: P0, pending independent verification.** On the server, the bot check passes whenever a request leaves out the token, on every endpoint that uses the shared check. One of those endpoints sends email to any address it is given.

**Status: flagged, not fixed.**
- Found during the read-only homepage audit (`01_AUDIT.md` §1, Newsletter row; §10).
- No authentication or security code was modified.
- No production endpoint received a test submission.

**Evidence base.**
- Source at production HEAD `aff5e601b`.
- The production working-tree copies of every file cited below are byte-identical to that commit: `evidence/turnstile_files_cmp.txt` (`cmp`, read-only, 17:02 ET on 2026-11-24).
- Each claim below is either traced in the code or marked UNVERIFIED or "not traced".

## 1. Evidence

### 1.1 The shared check: `verify_turnstile`, `core/routes_helpers.py:28-51`

```python
def verify_turnstile(token):                                              # :28
    """Verify a Cloudflare Turnstile token. Returns True if valid.
    Fails open if secret key is not configured or is a test/placeholder key."""
    secret = os.environ.get('TURNSTILE_SECRET_KEY', '')                   # :31
    if not secret or secret.startswith('1x0000000000') or secret == 'your_secret_key_here':   # :32
        logging.warning("TURNSTILE_SECRET_KEY not configured — skipping captcha check")
        return True                                                       # :34
    if not token:                                                         # :35
        logging.warning("Turnstile token empty — skipping captcha check")
        return True                                                       # :37
    try:
        resp = requests.post('https://challenges.cloudflare.com/turnstile/v0/siteverify',
                             data={'secret': secret, 'response': token}, timeout=5)   # :39-43
        result = resp.json()
        if result.get('success', False):
            return True                                                   # :46
        logging.warning(f"Turnstile verification failed: {result.get('error-codes', [])}")
        return False                                                      # :48
    except Exception as e:
        logging.error(f"Turnstile verification error: {e}")
        return True                                                       # :51
```

Three paths return `True` without any verified token:

| Path | Lines | Condition | Effect |
|---|---|---|---|
| a | `:32-34` | the secret is missing, a Cloudflare test key, or the placeholder | every request passes |
| b | `:35-37` | **the token is empty, even when a real secret is configured** | a client that simply omits `cf-turnstile-response` passes |
| c | `:49-51` | any exception: network error, timeout, a non-JSON reply | the request passes |

Only a reachable siteverify that answers `success: false` returns `False`. In other words, the check stops only clients that send a token and fail.

### 1.2 A second, different implementation: `_verify_turnstile`, `core/blueprints/newsletter.py:24-39`

- **Secret missing:** returns `True` (`:27-29`).
- **Otherwise:** returns siteverify's `success` (`:30-36`).
- **Any exception:** returns `False` (`:37-39`).

With a configured secret, this version fails **closed** on an empty token. It fails open only when the secret is missing.

### 1.3 The endpoints that call them (served code)

| Endpoint | Handler | Check | Rate limit | What a request that passes the check does |
|---|---|---|---|---|
| `POST /login` | `core/routes_auth.py:50-64` (`login`) | `verify_turnstile` at `:62`: open on an empty token | `@limiter.limit("10 per minute")` (`:51`) | goes on to the credential check. The CSRF check that follows is commented in the code as "lenient: if token missing from session, allow but warn" (`:66`): noted, not analysed |
| `POST /api/newsletter/subscribe` (the homepage newsletter form, `01_AUDIT.md` C5) | `core/routes_api.py:1254-1300` (`api_newsletter_subscribe`) | `verify_turnstile` at `:1261`: open on an empty token | `@limiter.limit("5 per minute")` (`:1255`) | creates or re-activates a `NewsletterSubscriber` row for **any** supplied address (`:1268-1288`), queues a welcome email under `data/email_queue`, and sends it immediately via `_send_welcome_email` (`:1290-1299`) |
| `POST /newsletter/subscribe` | `core/blueprints/newsletter.py:333-356` (`newsletter_subscribe`) | `_verify_turnstile` at `:353`: open only if the secret is missing | none on the handler (`:333-334`) | saves the subscriber and, per its docstring (`:338`), sends a Resend welcome email (not traced) |
| `POST /newsletter/subscribe`, second registration of the same path | `core/routes_pages.py:1827` | not examined | not examined | which of the two handlers Flask serves depends on registration order: UNVERIFIED |

The repo-root `routes.py` also defines `verify_turnstile` (`:39`) and calls it (`:2305`). The running app does not import that file (`01_AUDIT.md` P0-4), so it is not served.

### 1.4 Configuration facts

- **The production page renders the widget with an empty sitekey** (`data-sitekey=""`). This raises a page error on every load (`01_AUDIT.md` §1, Newsletter row; `screenshots/current/metrics.json`, `page_errors`). Real browsers therefore send **no token**, and today the site accepts genuine sign-ups only because of the empty-token pass in §1.1(b).
- **Whether `TURNSTILE_SECRET_KEY` is set in production is not known.** The env file was not opened, by rule. If the secret is unset, all three endpoints are open whatever the token.
- **Rate-limit keying.** The limiter is `Limiter(key_func=get_remote_address)` (`core/app.py:19,73`), and a search of `core/` finds no `ProxyFix`. Behind the Cloudflare tunnel, `request.remote_addr` may be the tunnel's local address for every client. That would make the limits global instead of per client. UNVERIFIED: it depends on the Waitress and cloudflared configuration.

## 2. What an attacker could automate

These are read from the code. Nothing was attempted.

1. **Email abuse through Protocol Pulse's sender.** A script that posts `{"email": "<anyone>"}` to `/api/newsletter/subscribe` with no token can:
   - enrol arbitrary third-party addresses;
   - trigger a welcome email to each one.

   The only brake is 5 requests per minute per limiter key. Consequences:
   - unsolicited mail from Protocol Pulse's domain;
   - sender-reputation and blocklist risk;
   - email-provider quota and cost;
   - a polluted subscriber list.
2. **Credential stuffing and password spraying on `/login`.** No challenge is faced, and the only bound is 10 requests per minute per limiter key.
3. **If the secret is unset:** the same abuse via `/newsletter/subscribe`, which has no rate limit on the handler.
4. **If keying is global (§1.4):** an attacker who exhausts the shared bucket locks real users out of login and sign-up.

## 3. Recommended verification procedure (independent; never against production)

1. **Code review.** An independent reviewer reads the line ranges in §1 at `aff5e601b`, and confirms the three fail-open paths and the four call sites. Re-check that production still matches by comparing each cited file with `/home/ultron/protocol_pulse/<file>` (`cmp`, read-only).
2. **Local harness.**
   - **Setup.** Run the app from a worktree:
     - a throwaway SQLite database;
     - outbound email and CRM disabled (their keys unset);
     - `requests.post` to siteverify mocked.
   - **Cases.** With Flask's test client, POST to each endpoint in four cases: (1) token absent, (2) token empty, (3) a token present with siteverify mocked to return `success: false`, (4) siteverify raising an exception. Run each case twice: with `TURNSTILE_SECRET_KEY` unset, and set to a dummy non-test value.
   - **Expected, per the code:**
     - `verify_turnstile` passes cases 1, 2 and 4 and rejects case 3;
     - `_verify_turnstile` rejects cases 2–4 when the secret is set, and passes every case when it is unset.
3. **Owner-only configuration check.** The owner confirms whether `TURNSTILE_SECRET_KEY` and the public sitekey are configured in production. Presence only (yes or no); the values are never printed.
4. **Routing check (local).** Print the local app's `url_map` to confirm which handler serves `POST /newsletter/subscribe`.
5. **Rate-limit keying.** By reading the Waitress and cloudflared configuration, or with a local request that carries forwarded headers, confirm what `request.remote_addr` is for proxied requests. No load against production.
6. **Do not:**
   - post to any production endpoint;
   - run automated sign-ups;
   - attempt logins against production.

## 4. Fix direction (for the owner and a security reviewer; not implemented in this branch)

- **Fail closed, but coordinated so real users are not locked out** (owner amendment, 2026-11-24). Today real browsers send no token at all (§1.4). Making the backend strict on its own would therefore reject every legitimate sign-up and login. Ship the fail-closed change as one coordinated release:
  1. **Sitekey.** Configure the real public sitekey and confirm the widget renders on every form that posts to these endpoints.
  2. **Frontend.** The widget generates a token, and every form and JSON caller sends it as `cf-turnstile-response` (the homepage's JSON call included).
  3. **Backend.** An empty token or a siteverify error rejects the request whenever a secret is configured. A missing secret in production raises an alert or stops start-up, instead of silently turning the check off.
  4. **Staged rollout.** First log-only, recording what would have been rejected without rejecting it. Switch to enforcing only once the logs show legitimate traffic carrying valid tokens.
  5. **Rollback.** A single configuration switch returns to log-only. The release notes state who may flip it and how fast.
  - Credential values are never displayed or logged in any of these steps. Verification uses only the local harness (§3), with no live submissions.
- **One implementation** for every endpoint (remove the duplicate in `blueprints/newsletter.py`), and **one registered handler per path**.
- **A real sitekey.** Load the Turnstile script only when a visitor uses a form. Today the homepage downloads 28.3 KB of Turnstile for an empty sitekey (`evidence/prod_requests_mobile.json`).
- **Rate limits.** Add one to `/newsletter/subscribe`. Key all limits on the real client address, behind a trusted-proxy setting.
- **Double opt-in** for newsletter sign-ups (owner amendment, 2026-11-24):
  - **What is sent.** The confirmation email itself is still sent: it is the opt-in mechanism.
  - **What waits for confirmation.** Enrolment in the subscriber list, the welcome campaign and every marketing message.
  - **Rate limits.** Confirmation sends are rate-limited separately from the sign-up endpoint: per address, so the same address cannot be re-sent within a cooldown, and globally, so a flood is capped. Limits are keyed on the real client address (see the rate-limit item above).
  - **Content.** The confirmation email carries no marketing content.
  - **Expiry.** An unconfirmed address expires without being enrolled.
- **A cross-LLM code audit** per `CROSS_LLM_AUDIT_LAW.md` before any fix is merged.
