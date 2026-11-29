"""pipeline/overshoot.py: the OVERSHOOT POLICY (pp-pathc STEP 6), used by providers.Router._settle in ceiling mode.

Today a paid call that bills above its own reservation STOPS the one ledger for every program (build 173: one xAI
vision call billed $0.1966 against $0.1790, and the build stopped at 03:00:28Z). Under this policy such a bill is
BOOKED and the build continues, ONLY when every one of these holds:
  1. the overshoot is at most MAX_SHARE (15 %) of the call's reservation;
  2. it is at most MAX_USD ($0.03);
  3. this run's booked overshoots, this one included, total at most RUN_MAX_USD ($0.10);
  4. after it, the completion reserve still fits under the ceiling (spent + held + reserve <= limit): the overshoot
     is paid from a contingency INSIDE the ceiling, never past it.
A booked overshoot flags its back-end, and its later reservations are raised to list (the ruling 123 / 130 tripwire
already in _settle). The policy never clears an existing stop: with a stop on the ledger nothing is booked. Anything
else stops the ledger as before. The launcher turns it on for its builds (PP_OVERSHOOT_POLICY=1); off, nothing
changes."""
import os

MAX_SHARE = 0.15
MAX_USD = 0.03
RUN_MAX_USD = 0.10
ENV = "PP_OVERSHOOT_POLICY"
EPS = 1e-9


def enabled():
    return os.environ.get(ENV) == "1"


def decide(bill, reserved, run_booked, spent_after, held_after, limit, completion_reserve):
    """-> (book, why). bill / reserved: this call's; run_booked: this run's overshoots already booked; spent_after /
    held_after: the ledger with this bill counted and its reservation released; completion_reserve: what must still
    fit (0 while the router is completing a package)."""
    over = float(bill) - float(reserved)
    if over <= EPS:
        return True, "not an overshoot"
    fails = []
    if over > MAX_SHARE * float(reserved) + EPS:
        fails.append(f"${over:.4f} is {over / float(reserved):.1%} of its ${float(reserved):.4f} reservation "
                     f"(at most {MAX_SHARE:.0%})" if reserved else "no reservation")
    if over > MAX_USD + EPS:
        fails.append(f"${over:.4f} is above ${MAX_USD:.2f}")
    if float(run_booked) + over > RUN_MAX_USD + EPS:
        fails.append(f"this run's overshoots would total ${float(run_booked) + over:.4f}, above ${RUN_MAX_USD:.2f}")
    if float(spent_after) + float(held_after) + float(completion_reserve) > float(limit) + EPS:
        fails.append(f"the completion reserve ${float(completion_reserve):.4f} would no longer fit under the "
                     f"${float(limit):.2f} ceiling (spent ${float(spent_after):.4f}, held ${float(held_after):.4f})")
    if fails:
        return False, "; ".join(fails)
    return True, (f"booked ${over:.4f} over its ${float(reserved):.4f} reservation from the contingency inside the "
                  f"ceiling ({over / float(reserved):.1%}; this run's overshoots ${float(run_booked) + over:.4f})")
