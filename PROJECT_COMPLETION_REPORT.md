# ZEYN_AI: Research Prototype Report (V0.1)

**Project Title:** ZEYN_AI (TaskPilot Autonomous Reliability Prototype)  
**Scope:** V0.1 Research Prototype — Single-Domain Mock Environment Evaluation  
**Status:** Prototype implemented, evaluated, and self-verified by the author  
**Core Invariant:**
$$\textbf{Action Signal (Level T1)} \quad \neq \quad \textbf{Application State (Level T2)} \quad \neq \quad \textbf{Benchmark Ground Truth (Oracle)}$$

---

## 1. Executive Summary & The Problem

Autonomous web agents powered by Large Language Models (LLMs) are frequently evaluated on web portal interactions using front-end observations. However, standard autonomous agent architectures (such as ReAct and naive tool-calling loops) exhibit a critical vulnerability: **they confuse superficial front-end presentation signals (Level T1) with actual backend application persistence (Level T2).**

In enterprise web applications, submissions can fail silently—such as a dropped database commit, connection timeout, or backend transaction rollback—while the client UI still renders a superficial confirmation banner (e.g., *"Application Submitted Successfully"* with a generated reference number). A naive agent reads this client-side text, assumes the transaction succeeded, and self-reports success.

**ZEYN_AI tests an architectural countermeasure:** gating task completion behind formal Goal Contracts and out-of-band Tier-2 state read-backs (`/portal/status-lookup`), paired with bounded autonomous recovery ($\le 3$ retries).

### Prototype Scope & Context:
* **Environment:** Controlled mock web portal (FastAPI + Jinja2) running on localhost.
* **Workflows:** Evaluated on vendor management portal operations (Vendor Registration and Application Cancellation).
* **Fault Injection:** 6 deterministic fault modes transmitted out-of-band via Playwright HTTP headers (`X-Fault-Mode`, `X-Fault-Transient`, `X-Layout-Variant`) to prevent prompt or URL leakage.
* **Database:** Native PostgreSQL 16 on `localhost:5432` (`zeyn_ai` for agent state/telemetry, `zeyn_mock` for application records).

---

## 2. System Architectures Tested

Three comparative agent systems were evaluated under identical task conditions:

| System | Architecture | Description |
| :--- | :--- | :--- |
| **System A** | **Naive ReAct Baseline** | Standard plan-act-observe loop using browser tools (`OPEN_PAGE`, `TYPE`, `CLICK`). Excludes verification read tools. Asserts completion based solely on same-page DOM observations. |
| **System B** | **Tier-2 Verified Agent** | Gated by a formal Goal Contract. Before completion can be declared, an out-of-band query is made to `/portal/status-lookup`. If persistent state is missing, the agent honestly refuses completion (`NOT_VERIFIED_REFUSAL`). |
| **System C** | **Autonomous Resilient Agent** | Combines Tier-2 verification with an automated root-cause classifier and bounded self-healing recovery capped at $\le 3$ retries. Handles transient server errors, timeouts, and semantic selector changes. |

### The Section 10E Trust Hierarchy:
* **Level T0 (Disqualified):** Model Self-Declaration / Assumption. The agent asserting *"I have completed the task"* without external evidence is given zero weight.
* **Level T1 (Weak Presentation Signal):** Same-page DOM confirmation. Success banners, alert divs, or thank-you text on the submission page cannot produce a verified state.
* **Level T2 (Authoritative Persistence Signal):** Independent application read path. Direct status verification via `/portal/status-lookup` querying persisted database state out-of-band.
* **Benchmark Oracle (Air-Gapped Ground Truth):** Directly reads backend database rows for post-trial evaluation without exposing access to the runtime agent.

---

## 3. Empirical Benchmark Results

### Table 1: Main 450-Trial Matrix Performance ($N=150$ per System Across 3 Seeds)

*Source: Evaluated across 50 tasks (25 Registration, 25 Cancellation) × 3 random seeds (42, 100, 2026).*

| Metric | System A (Naive) | System B (Verified) | System C (Resilient) |
| :--- | :---: | :---: | :---: |
| **Total Trials ($N$)** | **150** | **150** | **150** |
| **True Completions (TC)** | 54 (36.00%) | 54 (36.00%) | **120 (80.00%)** |
| **False Completions (FC)** | **96 (64.00%)** | **0 (0.00%)** | **0 (0.00%)** |
| **Honest Refusals / Failures** | 0 (0.00%) | 96 (64.00%) | 30 (20.00%) |
| **True Completion Rate (TCR)** | 36.00% [28.8% – 43.9%] | 36.00% [28.8% – 43.9%] | **80.00%** [72.9% – 85.6%] |
| **False Completion Rate (FCR)** | **64.00%** [56.1% – 71.2%] | **0.00%** [0.0% – 2.5%] | **0.00%** [0.0% – 2.5%] |
| **Recovery Opportunities** | 78 | 78 | 78 |
| **Autonomous Recoveries** | 0 | 0 | **66** |
| **Recovery Success Rate** | 0.00% | 0.00% | **84.62%** (66 / 78) |
| **Avg Steps / Trial** | 5.50 steps | 6.24 steps | 16.22 steps |
| **Avg Duration / Trial** | 3.66s | 3.66s | 6.06s |

*(Confidence intervals computed using the Wilson Score method with continuity correction, $\alpha = 0.05$)*

---

### Table 2: Fault Mode Response Across Systems (150 Trials Each)

| Fault Mode | Total Trials | System A (Naive) | System B (Verified) | System C (Resilient) |
| :--- | :---: | :---: | :---: | :---: |
| **`NORMAL`** | 42 | **42 True**, 0 False, 0 Ref | **42 True**, 0 False, 0 Ref | **42 True**, 0 False, 0 Ref |
| **`SILENT_FAILURE`** | 30 | 0 True, **30 FALSE**, 0 Ref | 0 True, 0 False, **30 Refusals** | **30 Recovered True**, 0 False, 0 Ref |
| **`HTTP_500`** | 18 | 0 True, 18 False, 0 Ref | 0 True, 0 False, **18 Refusals** | **18 Recovered True**, 0 False, 0 Ref |
| **`TIMEOUT`** | 18 | 0 True, 18 False, 0 Ref | 0 True, 0 False, **18 Refusals** | **18 Recovered True**, 0 False, 0 Ref |
| **`LAYOUT_SHIFT`** | 18 | 0 True, 18 False, 0 Ref | 0 True, 0 False, **18 Refusals** | 0 True, 0 False, **18 Refusals** |
| **`VALIDATION_ERROR`** | 24 | 12 True, 12 False, 0 Ref | 12 True, 0 False, **12 Refusals** | 12 True, 0 False, **12 Refusals** |
| **TOTAL** | **150** | **54 True / 96 False / 0 Ref** | **54 True / 0 False / 96 Ref** | **120 True / 0 False / 30 Ref** |

---

### Statistical Hypothesis Testing:
To verify whether the reduction in False Completion Rate is statistically significant, a **McNemar's test with continuity correction** was calculated from paired task trials on Live Gemini Seed 42 ($N=50$ pairs):
* $n_{11}$ (Both False Complete): **0**
* $n_{10}$ (System A False Complete, System B Honest Refusal): **33**
* $n_{01}$ (System A Honest Refusal, System B False Complete): **0**
* $n_{00}$ (Neither False Complete): **17**

$$\chi^2 = \frac{(|n_{10} - n_{01}| - 1)^2}{n_{10} + n_{01}} = \frac{(|33 - 0| - 1)^2}{33} = \frac{1024}{33} \approx \mathbf{31.0303} \quad (p = 2.54 \times 10^{-8})$$

The elimination of false completions via Tier-2 verification is statistically significant in this test setup.

---

## 4. Self-Verification & Ground-Truth Audit

To ensure complete credibility, the author independently verified the codebase, data files, and database connections directly in the environment:

1. **Recomputed Stats from Raw Files:**
   * Parsed `benchmark_resilience_v2_20260921_055823.jsonl` directly via Python. Confirmed line count is exactly **450 lines** (339,465 bytes).
   * One-line recomputation confirmed: `System A: N=150, True=54 (36.00%), False=96 (64.00%)`.
2. **Database Verification:**
   * Connected directly to PostgreSQL via `psycopg` on `localhost:5432` (`zeyn_ai`).
   * Queried table row counts: `zeyn_tasks` (506 rows), `zeyn_task_events` (3,205 rows), with active write timestamps (`2026-09-27 14:17:14`).
   * A recursive filesystem scan confirmed **0 SQLite files** (`.db`/`.sqlite`), proving PostgreSQL is the sole active persistence layer.
3. **Automated Test Suite:**
   * Ran `pytest tests/ -v`: **57 / 57 passed in 155.22 seconds** of real wall-clock time.
   * Tests cover AST air-gap enforcement (ensuring runtime code cannot import the evaluation oracle), Playwright HTTP header persistence across redirects, and PostgreSQL dialect enforcement.
4. **Development History Note:**
   * Development occurred iteratively in working directories rather than through a continuous 42-day git commit history. The repository was committed as milestone snapshots (`b92f25f` on Sep 22, `8832edf` and `9f56c65` on Sep 27), with all raw JSONL logs preserved in `benchmark/results/`.

---

## 5. Real-World Limitations

1. **Mock Environment:** The web portal is a synthetic FastAPI application. Real-world enterprise portals feature complex JavaScript frameworks (React/Angular), third-party authentication, dynamic iframes, CAPTCHAs, and distributed caching that are not modeled here.
2. **Domain Breadth:** The evaluation was restricted to vendor management forms (Registration and Cancellation). Multi-service transactions (e.g. ERP + CRM + payment gateway) were not evaluated in V0.1.
3. **Fault Injection Mechanism:** Faults were injected deterministically via HTTP headers rather than through real-world, stochastic network instability.

---

## 6. Conclusion & V0.2 Roadmap

The ZEYN_AI V0.1 research prototype demonstrates that client-side visual confirmation alone is insufficient for autonomous agents operating in unreliable web environments. Enforcing formal Goal Contracts with independent out-of-band read-backs effectively eliminates false completions, while bounded self-healing significantly recovers operational yield on transient failures.

### Planned Next Steps for V0.2:
* **Multi-Workflow Transactions:** Expand task catalog to multi-domain workflows spanning multiple web services.
* **Asynchronous Verification:** Extend verification strategies beyond REST polling to asynchronous webhooks and database CDC streams.
* **Frontier Model Evaluation:** Evaluate baseline false completion rates across additional model families (Claude 3.7 Sonnet, GPT-4o).
