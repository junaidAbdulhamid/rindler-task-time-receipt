"""Offline timing receipt for independently recorded coding sessions."""
import json
import sys
from pathlib import Path

STATES = {"agent_work", "human_attention", "waiting_for_human"}


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"expected fields: {names}")


def integer(n):
    if type(n) is not int or not 0 <= n <= 10**12:
        raise ValueError("seconds must be nonnegative bounded integers")
    return n


def union_seconds(intervals):
    end = 0
    total = 0
    for left, right in sorted(intervals):
        total += max(0, right - max(end, left))
        end = max(end, right)
    return total


def receipt(data):
    fields(data, "wall_seconds sessions")
    wall = integer(data["wall_seconds"])
    sessions = data["sessions"]
    if wall == 0 or not isinstance(sessions, list) or not sessions:
        raise ValueError("positive task duration and at least one session required")
    by_state = {state: [] for state in sorted(STATES)}
    gaps, seen = {}, set()
    for session in sessions:
        fields(session, "id start end spans")
        sid = session["id"]
        if not isinstance(sid, str) or not sid or sid.strip() != sid or sid in seen:
            raise ValueError("session ID must be nonblank and unique")
        seen.add(sid)
        lo, hi = integer(session["start"]), integer(session["end"])
        if not lo < hi <= wall or not isinstance(session["spans"], list):
            raise ValueError("invalid session window or spans")
        spans = []
        for span in session["spans"]:
            fields(span, "start end state")
            a, b = integer(span["start"]), integer(span["end"])
            state = span["state"]
            if not lo <= a < b <= hi or not isinstance(state, str) or state not in STATES:
                raise ValueError("invalid span")
            spans.append((a, b))
            by_state[state].append((a, b))
        end = lo
        covered = 0
        for a, b in sorted(spans):
            if a < end:
                raise ValueError("overlapping states within one session")
            covered += b - a
            end = b
        if covered < hi - lo:
            gaps[sid] = hi - lo - covered
    return {
        "status": "HOLD" if gaps else "READY",
        "wall_seconds": wall,
        "wall_union_seconds_by_state": {k: union_seconds(v) for k, v in by_state.items()},
        "session_seconds_by_state": {k: sum(b-a for a,b in v) for k,v in by_state.items()},
        "unobserved_seconds_by_session": gaps,
    }


def main(argv):
    if len(argv) != 1:
        print("usage: python main.py demo.json", file=sys.stderr)
        return 2
    try:
        with Path(argv[0]).open("rb") as f:
            raw = f.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("fixture exceeds byte limit")
        def reject_constant(_value):
            raise ValueError("non-JSON constant")
        report = receipt(json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates,
                                    parse_constant=reject_constant))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"invalid fixture: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(report["status"] == "HOLD")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
