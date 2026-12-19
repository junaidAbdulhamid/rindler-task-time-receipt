# Rindler task-time receipt

Independent, offline portfolio prototype inspired by [Rindler's Maxxwell](https://maxxwell.dev/), a local desktop tool for managing parallel coding-agent sessions. Its founders already describe visibility into progress and blockers in their [launch](https://news.ycombinator.com/item?id=49625975); this demo illustrates an auditable timing summary, not a product integration or a claim of missing functionality.

```sh
python main.py demo.json
python -m unittest -v
```

Two fictional workers build a local notes search and export preview. The parent task takes 180 seconds. Human attention sums to 40 session-seconds, but just 30 distinct wall-clock seconds. Waiting for a human totals 110 session-seconds and 70 distinct wall-clock seconds. These categories overlap across sessions: one session may wait while another receives attention. Do not add the wall-clock categories to estimate task duration or infer individual labor, productivity, or causality. Output is arithmetic over supplied evidence, not instrumentation.

Input uses parent-relative integer seconds. Each session has a unique ID and a half-open declared window. Within that window, its spans use `agent_work`, `human_attention`, or `waiting_for_human`; they may be out of order but cannot overlap within the same session. Overlaps across sessions are expected. Explicit gaps in session windows produce HOLD; time outside all session windows is allowed. No timestamps, paths, identities, credentials, or live services are collected.

Exit 0: complete, valid fixture (READY); exit 1: valid fixture with missing coverage (HOLD); exit 2: malformed input. Python 3 standard library only.
