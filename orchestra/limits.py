"""Spot the Claude plan's usage limit in what the CLI says, so a run stops cleanly instead of retrying.

When the plan limit is hit, Claude Code answers with a short line instead of doing the work, e.g.
"You've hit your session limit · resets 3pm (Asia/Jakarta)" or "Claude AI usage limit reached|1764583200".
"""

import re
from datetime import datetime

MAX_LEN = 300   # the limit notice is one short line; a long report that mentions "rate limit" is real work

_LIMIT = re.compile(
    r"(hit your (session|usage|weekly|daily|opus|sonnet|5-hour)? ?limit"
    r"|reached your (session|usage|weekly|daily)? ?limit"
    r"|(session|usage|weekly|daily|5-hour|opus|sonnet) limit (reached|hit|exceeded)"
    r"|usage limit reached)",
    re.I,
)
_RESETS = re.compile(r"resets?\s+(?:at\s+)?(.+?)\s*[.!]?\s*$", re.I | re.M)
_EPOCH = re.compile(r"limit reached\|(\d{10})")


class PlanLimitHit(Exception):
    """The plan's usage limit stopped the run. `resets` is the reset time as the CLI gave it ('' if unknown)."""

    def __init__(self, resets: str = "", text: str = ""):
        self.resets = resets
        super().__init__(text or "Claude plan usage limit reached")


def detect(text: str | None) -> str | None:
    """The reset time ('' when none is given) if `text` is the plan-limit notice, else None."""
    t = (text or "").strip()
    if not t or len(t) > MAX_LEN:
        return None
    if m := _EPOCH.search(t):
        return datetime.fromtimestamp(int(m.group(1))).strftime("%H:%M on %d %b")
    if not _LIMIT.search(t):
        return None
    m = _RESETS.search(t)
    return m.group(1).strip(" ·∙-") if m else ""


def hint(resets: str) -> str:
    when = f" It resets at {resets}." if resets else " Wait for it to reset."
    return f"You've hit your Claude plan's usage limit.{when} Then press Continue: finished work is kept."
