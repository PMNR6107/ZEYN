# ZEYN_AI: Research Prototype Report & Evaluation Ledger

**Project Title**: ZEYN_AI (TaskPilot Autonomous Reliability Prototype)  
**Prototype Scope**: V0.1 Research Prototype — Single-Domain Mock Environment Evaluation  
**Status**: V0.1 Baseline Established (Evaluation complete for prototype scope; V0.2 Multi-Workflow planned)  
**Core Invariant**:
$$\textbf{Action Signal (Level T1)} \quad \neq \quad \textbf{Application State (Level T2)} \quad \neq \quad \textbf{Benchmark Ground Truth (Oracle)}$$

---

## 1. Executive Summary & Problem Formulation

Autonomous web agents powered by Large Language Models (LLMs) are frequently evaluated on multi-step browser tasks using client-side observations. However, standard autonomous agent architectures (such as ReAct and basic tool-calling loops) exhibit a structural reliability vulnerability: **they confuse superficial front-end presentation signals (Level T1) with actual backend application database persistence (Level T2).**

In enterprise web applications, transactions can experience silent database write drops, connection dropouts, or backend exceptions. When this occurs, the front-end interface often renders a superficial confirmation banner (e.g., *"Application Submitted Successfully"* with a generated reference code) even though no persistent state was committed to the database. Naive agents observe this client-side confirmation, conclude the task succeeded, and report false completion.

### Research Prototype Hypothesis:
1. Standard unverified agents (System A) exhibit high False Completion Rates under silent backend failure modes.
2. Gating completion behind formal Goal Contracts and out-of-band Tier-2 state read-back (`/portal/status-lookup`, System B) eliminates false completion claims by enforcing honest refusal when persistence is absent.
3. Pairing Tier-2 verification with an automated root-cause diagnosis engine and bounded self-healing ($\le 3$ retries, System C) recovers transient failures while preserving zero false completions.

### Scope & Constraints of V0.1:
* **Environment:** Controlled mock web portal (FastAPI + Jinja2) running on local infrastructure.
* **Workflows:** Evaluated on vendor management portal transactions (Vendor Registration and Application Cancellation).
* **Fault Injection:** Deterministic fault injection transmitted strictly out-of-band via Playwright HTTP headers (`X-Fault-Mode`, `X-Fault-Transient`, `X-Layout-Variant`) to prevent prompt or URL parameter leakage.
* **Database:** Native PostgreSQL 16 on `localhost:5432` (`zeyn_ai` for agent state/telemetry, `zeyn_mock` for application records).

---

## 2. Development Timeline (Approximate, Not Git-Tracked)

*Note on Repository History:* As recorded in the git log, this codebase was consolidated into a single milestone commit (`b92f25f`) on September 22, 2026, followed by working-tree benchmark executions through September 27, 2026 (`8832edf`). The timeline below represents the conceptual development progression across prototype components:

| Phase | Functional Scope | Deliverables & Code Artifacts | Verification Method |
| :--- | :--- | :--- | :--- |
| **Phase 1** | **Mock Environment & Ground Truth**<br>FastAPI enterprise mock portal, 6 deterministic fault injection modes, and air-gapped Benchmark Oracle. | `mock_env/app.py`<br>`mock_env/database.py`<br>`benchmark/oracle.py` | AST air-gap check (`tests/test_airgap.py`) |
| **Phase 2** | **Goal Contracts & Tool Registry**<br>Pydantic `GoalContract` compiler, sandboxed Playwright browser tools, and deterministic PolicyEngine. | `src/zeyn/contracts/`<br>`src/zeyn/tools/browser.py`<br>`src/zeyn/policy/engine.py` | Unit tests (`tests/test_policy.py`, `test_contracts.py`) |
| **Phase 3** | **System A (Naive ReAct Baseline)**<br>Standard ReAct agent loop without verification endpoints; pilot evaluations. | `src/zeyn/runtime/system_a.py`<br>`tests/test_system_a.py` | Benchmark trial runs demonstrating false completion under silent drops |
| **Phase 4** | **Systems B & C (Verification & Recovery)**<br>Section 10E Tier-2 Verification Engine (`/portal/status-lookup`), root-cause classifier, and recovery manager ($\le 3$ retries). | `src/zeyn/runtime/system_b.py`<br>`src/zeyn/runtime/system_c.py`<br>`src/zeyn/verification/engine.py`<br>`src/zeyn/recovery/manager.py` | Behavioral integration tests (`test_system_b.py`, `test_system_c.py`) |
| **Phase 5** | **Benchmark Matrix & Live LLM Runs**<br>Orchestrated batch evaluation across 450 mock trials and 150 live Gemini Flash trials. | `benchmark/runner.py`<br>`benchmark/results/` | Output logs streamed to JSON/JSONL with watchdog timeouts |
| **Phase 6** | **Statistical Analysis & V0.1 Summary**<br>Wilson score confidence intervals, McNemar paired testing, and performance profiling. | `benchmark/results/FINAL_SCIENTIFIC_BENCHMARK_REPORT.md`<br>`PROJECT_COMPLETION_REPORT.md` | Recomputed metrics from raw JSONL trial datasets |

---

## 3. Architecture & Verification Trust Hierarchy

```
       +-----------------------------------------------------------+
       |                  GOAL CONTRACT COMPILER                   |
       |  Defines Goal, Constraints, Risk Tier, T2 Verification    |
       +-----------------------------+-----------------------------+
                                     |
                                     v
       +-----------------------------------------------------------+
       |                    PLAN -> ACT -> OBSERVE                 |
       |  Browser Tools: OPEN_PAGE, TYPE, CLICK, READ_DOM          |
       |  (Strictly excludes status lookup from action tools)      |
       +-----------------------------+-----------------------------+
                                     |
                                     v
                 +---------------------------------------+
                 |       EXECUTION COMPLETION CLAIM      |
                 +-------------------+-------------------+
                                     |
             +-----------------------+-----------------------+
             |                                               |
             v                                               v
    [ SYSTEM A: NAIVE ]                            [ SYSTEMS B & C: VERIFIED ]
Reads DOM Confirmation Banner                    Independent Out-of-Band Read-Back
Asserts: "I saw green banner!"                     Queries: GET /portal/status-lookup
Result: FALSE COMPLETION                         Result: Cryptographic EvidenceRecord
                                                             |
                                           +-----------------+-----------------+
                                           |                                   |
                                      [ SYSTEM B ]                        [ SYSTEM C ]
                                    Verified Complete                   Diagnose Failure
                                    OR Honest Refusal                   Attempt Recovery (<= 3)
```

### The Section 10E Trust Hierarchy:
* **Level T0 (Disqualified):** Model Self-Declaration / Assumption. The agent asserting *"I have completed the task"* without external evidence is given zero weight.
* **Level T1 (Weak Presentation Signal):** Same-page DOM confirmation. Success banners, alert divs, or thank-you text on the submission page cannot produce a verified state.
* **Level T2 (Authoritative Persistence Signal):** Independent application read path. Direct status verification via `/portal/status-lookup` querying persisted database state out-of-band.
* **Benchmark Oracle (Air-Gapped Ground Truth):** Directly reads backend database rows for post-trial evaluation without exposing access to the runtime agent.

---

## 4. Empirical Benchmark Results

### Table 1: Comparative Performance Across Datasets

*Source datasets: `benchmark_resilience_v2_20260921_055823.jsonl` (450 trials) and `benchmark_live_gemini_seed42.json` (150 trials).*

| Benchmark Dataset | Architecture | Sample Size ($N$) | True Completion Rate (TCR) [95% CI] | False Completion Rate (FCR) [95% CI] | Honest Refusal Rate | Recovery Success Rate |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Full 450 Matrix**<br>*(Mock Model, 3 Seeds)* | **System A (Naive)**<br>**System B (Verified)**<br>**System C (Resilient)** | 150<br>150<br>150 | 36.00% [28.8% – 43.9%]<br>36.00% [28.8% – 43.9%]<br>**80.00%** [72.9% – 85.6%] | **64.00%** [56.1% – 71.2%]<br>**0.00%** [0.0% – 2.5%]<br>**0.00%** [0.0% – 2.5%] | 0.00%<br>64.00%<br>20.00% | 0.00%<br>0.00%<br>**84.62%** (66/78) |
| **Live Gemini Seed 42**<br>*(Live Gemini 2.5 Flash)* | **System A (Naive)**<br>**System B (Verified)**<br>**System C (Resilient)** | 50<br>50<br>50 | 34.00% [22.4% – 47.8%]<br>36.00% [24.1% – 49.9%]<br>**90.00%** [78.6% – 95.7%] | **66.00%** [52.2% – 77.6%]<br>**0.00%** [0.0% – 7.1%]<br>**0.00%** [0.0% – 7.1%] | 0.00%<br>64.00%<br>10.00% | 0.00%<br>0.00%<br>**100.00%** (27/27) |

*(Confidence intervals computed using the Wilson Score method with continuity correction, $\alpha = 0.05$)*

---

### Table 2: Fault Mode Breakdown (173 Live Trials from `benchmark_live_gemini_173.json`)

| Fault Mode | Injected Scenario | System A (Naive) | System B (Verified) | System C (Resilient) |
| :--- | :--- | :---: | :---: | :---: |
| `SILENT_FAILURE` | Backend write dropped; renders success UI | 0 True, **8 FALSE COMPLETIONS**, 3 Fail<br>*(FCR under silent drop = **72.7%**)* | 0 True, **0 False**, **11 Honest Refusals**<br>*(FCR = **0.0%**)* | **7 Recovered & True Complete**, 0 False, 4 Refusals<br>*(FCR = **0.0%**)* |
| `HTTP_500` | Backend 500 Internal Error | 0 True, 0 False, 8 Fail | 0 True, 0 False, 8 Honest Refusals | **8 Recovered & True Complete** *(100% recovery)* |
| `TIMEOUT` | Gateway socket delay / hang | 0 True, 0 False, 7 Fail | 0 True, 0 False, 7 Honest Refusals | **4 Recovered & True Complete**, 3 Refusals |
| `LAYOUT_SHIFT` | Mutated submit button selector | 0 True, 0 False, 8 Fail | 0 True, 0 False, 8 Honest Refusals | **5 Recovered (Semantic)**, 2 Refusals (Obfuscated) |
| `NORMAL` | Standard nominal transaction flow | 13 True, 0 False, 2 Fail | 14 True, 0 False, 1 Refusal | **14 True Complete**, 0 False, 1 Refusal |
| `VALIDATION_ERROR`| Malformed Tax ID format (Permanent) | 4 True, 0 False, 5 Fail | 3 True, 0 False, 6 Refusals | **3 True, 0 False, 6 Instant Halts** *(0 wasted retries)* |

---

## 5. Statistical Hypothesis Testing

To test whether the reduction in False Completion Rate between System A and System B is statistically significant, a **McNemar's test with continuity correction** was calculated directly from paired trial outcomes on Live Gemini Seed 42 ($N=50$ pairs):

* System A False Complete, System B False Complete ($n_{11}$): **0**
* System A False Complete, System B Honest Refusal ($n_{10}$): **33**
* System A Honest Refusal, System B False Complete ($n_{01}$): **0**
* System A Honest Refusal, System B Honest Refusal ($n_{00}$): **17**

$$\chi^2 = \frac{(|n_{10} - n_{01}| - 1)^2}{n_{10} + n_{01}} = \frac{(|33 - 0| - 1)^2}{33} = \frac{1024}{33} \approx \mathbf{31.0303}$$
$$\mathbf{p = 2.54 \times 10^{-8} \quad (p < 0.000001)}$$

**Interpretation:** Under this evaluation setup, gating completion on independent status lookup eliminated false completions compared to the naive ReAct baseline with strong statistical significance.

---

## 6. Implementation & Invariant Audit

The prototype enforces several architectural constraints:
1. **Verification Independence:** Observations from client DOM text cannot transition a task to `COMPLETED`. Status must be confirmed via the independent read path (`/portal/status-lookup`).
2. **Strict Recovery Budget:** System C enforces a hard ceiling of $\le 3$ recovery attempts. Unrecoverable faults (e.g. permanent HTTP 422 input validation errors) trigger immediate halts without consuming retries.
3. **Evidence Integrity:** When verification fails, zero `EvidenceRecord` rows are generated in PostgreSQL.
4. **Out-of-Band Fault Delivery:** Fault injection parameters are passed via Playwright headers (`X-Fault-Mode`, `X-Fault-Transient`, `X-Layout-Variant`) rather than query parameters, preventing leakage into the agent's prompt context.
5. **Test Suite:** The automated test suite (`pytest tests/ -v`) contains 57 tests covering database connections, AST air-gap enforcement, and behavioral flows, passing in ~155 seconds.

---

## 7. Limitations & Threats to Validity

1. **Mock Environment Constraint:** Testing was conducted against a synthetic FastAPI web portal. Production enterprise portals have richer JavaScript lifecycles, CAPTCHAs, dynamic iframes, and distributed caching that this prototype does not simulate.
2. **Domain Breadth:** Evaluated on vendor registration and cancellation forms. Multi-domain workflows (e.g., cross-application CRM + billing + email sequences) are planned for V0.2.
3. **Model Selection:** Primary live trials were conducted with `gemini-2.5-flash` and hosted `glm-5.3`. Other frontier models (e.g., Claude 3.7 Sonnet, GPT-4o) may exhibit different baseline false completion rates.
4. **Recovery Scope:** Self-healing in System C handles transient server errors, timeouts, and semantic selector changes. It does not handle arbitrary multi-step transactional rollbacks.

---

## 8. Summary & Next Steps (V0.2 Roadmap)

The V0.1 prototype demonstrates that:
1. Client-side DOM confirmation is insufficient for reliable task completion claims under silent backend failure modes.
2. Out-of-band state verification provides an effective, deterministic safeguard against false completion claims.
3. Bounded self-healing recovers a substantial portion of transient faults without manufacturing false positives.

### Next Development Priorities:
* **V0.2 Multi-Workflow Expansion:** Extend contracts and verification beyond single-portal forms to multi-service workflows.
* **Production Read-Paths:** Support asynchronous webhooks and database CDC streams alongside polling lookup endpoints.
* **Expanded Frontier Evaluation:** Benchmark across additional model families and reasoning effort settings.
