# RC05-F-H1 — RECENT-1 stage 2, finalists of the 1-hour candles

Written 2026-12-10 under `library/exact/RECENT1.md` (SHA-256 b4cda78eac8c7cde5549440f9c696903a0350a531a0b7248a555d654267fa324), frozen with the
owner's yes (O-242), whose stage 2 reads: "The finalists are put in their own list per bar size (units unchanged), opened through the
gate with a short text naming this one, and run with the same `--from` and `--include-financing` plus `--stress-trades`." Nothing here
adds to that text or changes it.

- List `RC05-F-H1`: 17 units, SHA-256 7f51aead7af4634dfe5a41e61d7e040ecf0e925ff141e583a6fa1be01635efcc
  (the H1 finalists of the stage-1 choice P3-0271, unit entries copied unchanged from `RC02-A-H1` by `recent1_select.py finalist-lists`;
  compressed copy `research/p3_exact/lists/units_RC05-F-H1.json.gz`).
- One run: `run_level --units <list> --sha256 7f51aead7af4634dfe5a41e61d7e040ecf0e925ff141e583a6fa1be01635efcc --period exact --addendum-id RC05-F-H1 --include-financing --stress-trades --n-sets 1 --luck-share 0.01 --workers 4 --from 2018-12-01`.
- Its normal trades must equal those of P3-0269 for the same units (any difference stops RECENT-1 and is reported); its stress trades give
  T8 through `recent1_select.py stress --stage1 P3-0271`.
