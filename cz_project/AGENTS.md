# AGENTS.md — who does what, and on which model

Principle: scripts do all compute. An agent is called only to write code, label, critique or decide.
The cheapest model that can do the job gets it; each agent gets a narrow written brief and returns a
short summary — raw data and logs stay on disk.

| Agent | Model | Called | Input | Output |
|---|---|---|---|---|
| Orchestrator (head of development) | Opus 5.5 | continuously, summaries only | PREREG, run_log, agent summaries | plan, briefs, decisions, run_log |
| Data Agent | Sonnet 5.5 | once per pipeline change; then `scripts/*.py` run unattended | inventory summary, error logs | cache/resample scripts, quality report |
| Symbol Mapper | Haiku 5.5 | once after inventory | inventory symbol list, TradingView symbol search | `config/symbol_map.csv` (Stooq ↔ PEPPERSTONE/OANDA) |
| Simulator Agent | Sonnet 5.5 (Opus 5.5 only to diagnose a TradingView mismatch) | Phase 2, then on simulator changes | reference Pine, TradingView bars | `sim/`, parity report, leakage tests |
| Search Agent | Sonnet 5.5 | once per cycle | last Pareto front, forensic summary | search-space config (the optimiser is code) |
| Mutator | Sonnet 5.5 | once per cycle | registry, rejected-family list | new variants: one hypothesis + falsification condition each |
| Forensic labeller | Haiku 5.5 for labels (downgraded from Sonnet: fixed 10-label taxonomy over tabular trade features is a simple task; a Sonnet spot-check of 50 labels per cycle guards quality), Opus 5.5 for one synthesis per cycle | once per cycle | losing-trade table | labels, synthesis |
| Gatekeeper | code (`gate.py`) for pass/fail; Opus 5.5 for the rationale | once per champion candidate | gate table | strongest reasons the candidate is false; keep / reject / one more experiment |
| Red-Team Auditor | Fable 5.2 | once per final candidate | code + results | findings that block promotion |
| Pine Coder | Sonnet 5.5 | final champion only | champion config, replica | `champion.pine`, TradingView confirmation |
| Reporter | Haiku 5.5 | once per cycle | run outputs | captions and tables (figures come from plotting scripts) |

Changes from the brief's roster, with reasons (logged in run_log.md):
- **Symbol Mapper (new, Haiku):** the owner asked for all matching OANDA/Pepperstone instruments; mapping thousands of symbols is repetitive lookup work that should not cost Sonnet or Opus calls.
- **Forensic labels on Haiku instead of Sonnet:** cost; see table.

Parallelism: agents with no shared files run concurrently (e.g. Simulator and Mutator in Phase 0–2).
Compute parallelism is joblib across the 4 cores, numba inside the simulator.
