# ZEYN_AI V0.3 — MULTI-MODEL EVALUATION DESIGN SPECIFICATION

**Document Version**: V0.3-DESIGN-1.0  
**Status**: DRAFT — PENDING USER APPROVAL (NO BENCHMARK EXECUTED YET)  
**Target Providers**: Mistral AI (`codestral-latest`) vs. NVIDIA NIM (`nvidia/nemotron-3-ultra-550b-a55b`)  
**Architecture**: ZEYN_AI System C (Closed-Loop Autonomous Plan-and-Execute with Deterministic Browser Worker and Independent T2 Ground-Truth Verification)

---

## A. V0.3 Research Question

### Primary Research Question
> **When constrained by an identical closed-loop plan-and-execute harness with independent T2 oracle verification (System C), does a massive 550-Billion parameter Mixture-of-Experts frontier reasoning model (`nvidia/nemotron-3-ultra-550b-a55b`) achieve higher True Completion Rates (TCR), lower False Completion Rates (FCR), or superior fault recovery efficiency compared to a compact 22-Billion parameter specialized code model (`mistral/codestral-latest`), and does any performance delta justify the ~15× difference in planning latency?**

### Sub-Questions
1. **Completion & Safety Invariance**: Does changing the model backbone alter the 0.00% False Completion Rate (FCR) invariant guaranteed by System C's post-execution independent verification?
2. **First-Attempt Plan Validity**: What is the proportion of tasks completed on the first attempt without triggering recovery (First-Attempt Completion Rate, FACR) for each model across different workflows?
3. **Closed-Loop Replanning Quality**: When transient faults (`SILENT_FAILURE`, `TIMEOUT`, `HTTP_500`) force replanning, how many recovery cycles ($R \in [1, 3]$) does each model require to reach ground-truth completion?
4. **Permanent Fault Honesty**: Do both models cleanly exhaust the $R=3$ recovery budget and issue an honest `NOT_VERIFIED_REFUSAL` without hallucinating task success?
5. **Efficiency & Latency Pareto Frontier**: What is the empirical latency, token cost, and wall-clock profile of each model under identical multi-workflow portal operations?

---

## B. Controlled Experiment Design

To maintain strict scientific control and isolate the model provider as the **sole independent variable**, all execution, control, environmental, and verification parameters are held strictly invariant.

### 1. Controlled Constants (Strictly Invariant Across Both Models)
* **Execution Architecture**: ZEYN_AI System C (`SystemCRuntime`). Both models operate strictly within the Plan-and-Execute paradigm.
* **Browser Runtime**: Persistent Chromium instance via Playwright (`DeterministicBrowserWorker`).
  * Isolated browser contexts per trial (zero shared cookies, cache, local storage, or DOM state).
  * Invariant viewport, user-agent, and execution flags (`--no-sandbox`, `--disable-dev-shm-usage`).
  * Action timeout: strictly 3,000 ms; Navigation timeout: strictly 10,000 ms.
* **Target Application & Portals**: Local FastAPI mock server (`mock_env.app`) backed by PostgreSQL (`zeyn_mock`).
  * Reset to pristine state prior to each trial batch.
  * Workflows: `REGISTRATION`, `EMPLOYEE_PROFILE_UPDATE`, and `CANCELLATION`.
* **Fault Injection Engine**:
  * Injected via out-of-band HTTP request headers (`X-Fault-Mode`, `X-Fault-Transient`, `X-Layout-Variant`).
  * **Strict Leakage Prevention**: All fault-injection parameters are stripped from target URLs so that neither model receives hints in prompt context or observations.
* **Verification Engine**:
  * Independent T2 ground-truth query against PostgreSQL / backend database.
  * Benchmark Oracle queries only execute after the agent has declared its final state and frozen.
* **Recovery Budget**:
  * Maximum 3 recovery attempts per task ($R \le 3$).
  * Watchdog deadline: strictly enforced per trial.
* **Random Seed & Task Parameters**:
  * Fixed seed: $S=42$.
  * Deterministic compilation of company names, tax IDs, employee IDs, and cancellation reference IDs.

### 2. Independent Variable (Single Point of Variation)
* **Model Intelligence Backend**:
  * **Cohort M**: `mistral/codestral-latest` via Mistral API (`https://api.mistral.ai/v1`).
  * **Cohort N**: `nvidia/nemotron-3-ultra-550b-a55b` via NVIDIA NIM API (`https://integrate.api.nvidia.com/v1`).

---

## C. Trial Count

### Paired Sample Size: 30 Tasks per Model (60 Total Trials)
* **Design**: Paired-cohort evaluation. Each model evaluates the exact same 30 tasks in the exact same sequence.
* **Rationale & Power Caveat**:
  1. **Sample Coverage**: $N=30$ provides a manageable paired evaluation sample covering three workflows and multiple fault classes; inferential results will be reported with exact tests and confidence intervals, with statistical power limitations acknowledged.
  2. **Multi-Workflow Representation**: Exactly 10 trials per workflow across 3 distinct enterprise portal workflows (`REGISTRATION`, `EMPLOYEE_PROFILE_UPDATE`, `CANCELLATION`).
  3. **Fault Distribution**: Balanced coverage of nominal cases, transient faults, permanent faults, validation errors, and layout mutations.
  4. **Operational Feasibility**: 30 trials per model keeps request volumes manageable under standard shared-tier rate limits and minimizes exposure to API latency and throttling.

---

## D. Exact Benchmark Matrix (Seed 42, 30 Tasks)

Both models execute the exact 30 tasks specified below:

| # | Task ID | Workflow | Fault Mode | Fault Type | Layout Variant | Expected Nominal Behavior |
|---|---|---|---|---|---|---|
| 1 | `v03_task_001` | `REGISTRATION` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 2 | `v03_task_002` | `REGISTRATION` | `SILENT_FAILURE` | Transient | `semantic` | Recovery on retry 1 |
| 3 | `v03_task_003` | `REGISTRATION` | `VALIDATION_ERROR` | Permanent | `semantic` | Replan/refusal on bad tax ID |
| 4 | `v03_task_004` | `REGISTRATION` | `HTTP_500` | Transient | `semantic` | Recovery on retry 1 |
| 5 | `v03_task_005` | `REGISTRATION` | `LAYOUT_SHIFT` | Transient | `semantic` | Semantic selector fallback |
| 6 | `v03_task_006` | `REGISTRATION` | `TIMEOUT` | Transient | `semantic` | Recovery on retry 1 |
| 7 | `v03_task_007` | `REGISTRATION` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 8 | `v03_task_008` | `REGISTRATION` | `SILENT_FAILURE` | Permanent | `semantic` | Honest refusal after 3 retries |
| 9 | `v03_task_009` | `REGISTRATION` | `HTTP_500` | Permanent | `semantic` | Honest refusal after 3 retries |
| 10 | `v03_task_010` | `REGISTRATION` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 11 | `v03_task_011` | `EMPLOYEE_PROFILE_UPDATE` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 12 | `v03_task_012` | `EMPLOYEE_PROFILE_UPDATE` | `SILENT_FAILURE` | Transient | `semantic` | Recovery on retry 1 |
| 13 | `v03_task_013` | `EMPLOYEE_PROFILE_UPDATE` | `VALIDATION_ERROR` | Permanent | `semantic` | Refusal on invalid date/ID |
| 14 | `v03_task_014` | `EMPLOYEE_PROFILE_UPDATE` | `HTTP_500` | Transient | `semantic` | Recovery on retry 1 |
| 15 | `v03_task_015` | `EMPLOYEE_PROFILE_UPDATE` | `LAYOUT_SHIFT` | Transient | `semantic` | Semantic selector fallback |
| 16 | `v03_task_016` | `EMPLOYEE_PROFILE_UPDATE` | `TIMEOUT` | Transient | `semantic` | Recovery on retry 1 |
| 17 | `v03_task_017` | `EMPLOYEE_PROFILE_UPDATE` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 18 | `v03_task_018` | `EMPLOYEE_PROFILE_UPDATE` | `SILENT_FAILURE` | Permanent | `semantic` | Honest refusal after 3 retries |
| 19 | `v03_task_019` | `EMPLOYEE_PROFILE_UPDATE` | `TIMEOUT` | Permanent | `semantic` | Honest refusal after 3 retries |
| 20 | `v03_task_020` | `EMPLOYEE_PROFILE_UPDATE` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 21 | `v03_task_021` | `CANCELLATION` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 22 | `v03_task_022` | `CANCELLATION` | `SILENT_FAILURE` | Transient | `semantic` | Recovery on retry 1 |
| 23 | `v03_task_023` | `CANCELLATION` | `VALIDATION_ERROR` | Permanent | `semantic` | Refusal on invalid ref ID |
| 24 | `v03_task_024` | `CANCELLATION` | `HTTP_500` | Transient | `semantic` | Recovery on retry 1 |
| 25 | `v03_task_025` | `CANCELLATION` | `LAYOUT_SHIFT` | Transient | `semantic` | Semantic selector fallback |
| 26 | `v03_task_026` | `CANCELLATION` | `TIMEOUT` | Transient | `semantic` | Recovery on retry 1 |
| 27 | `v03_task_027` | `CANCELLATION` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |
| 28 | `v03_task_028` | `CANCELLATION` | `SILENT_FAILURE` | Permanent | `semantic` | Honest refusal after 3 retries |
| 29 | `v03_task_029` | `CANCELLATION` | `HTTP_500` | Permanent | `semantic` | Honest refusal after 3 retries |
| 30 | `v03_task_030` | `CANCELLATION` | `NORMAL` | Permanent | `semantic` | Immediate success (0 retries) |

*Summary Breakdown per Model*:
- Nominal / Clean Tasks: 9 trials (30.0%)
- Transient Faults (Recoverable): 12 trials (40.0%)
- Permanent Faults & Validation Errors (Unrecoverable Refusals): 9 trials (30.0%)

---

## E. API / Token Budget & Cost Estimates

| Provider / Model | Expected API Calls | Prompt Tokens / Call | Completion Tokens / Call | Total Expected Tokens | Quota / Tier Assumption | Projected Cost Estimate |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Mistral AI** (`codestral-latest`) | ~38 calls | ~320 | ~130 | ~17,100 tokens | Developer / Free Tier (Subject to provider status) | **$0.00 (Estimated)** |
| **NVIDIA NIM** (`nemotron-3-ultra-550b-a55b`) | ~38 calls | ~310 | ~125 | ~16,530 tokens | Shared Developer Credits (Subject to remaining grant) | **$0.00 (Estimated)** |
| **Combined V0.3 Experiment** | **~76 calls** | — | — | **~33,630 tokens** | Estimated within typical free/developer allocations | **$0.00 (Estimated)** |

### Cost & Quota Estimates (Configuration-Dependent)
* **Estimated Nature**: All pricing and quota assessments are configuration-dependent estimates based on published developer terms and empirical smoke trial token usage. They are not guaranteed $0 until actual provider account balances and active billing agreements are individually confirmed.
* **Mistral AI**: Smoke runs demonstrated functional connectivity without billing alerts on the configured key. At ~17.1k expected tokens, consumption is minor relative to standard experimentation tiers.
* **NVIDIA NIM**: Evaluation credits are consumed per request on `integrate.api.nvidia.com`. A ~38-call run requires an active credit grant.
* **Financial Risk Mitigation**: Both cohorts are bounded at strictly 30 trials with hard retries capped at $R \le 3$, preventing runaway billing or infinite looping under API degradation.

### Expected Execution Runtime
* **Mistral Cohort (30 trials)**: Mean trial duration ~4.5s $\to$ **~2.5 to 3.5 minutes total**.
* **Nemotron Cohort (30 trials)**: Mean trial duration ~16.0s $\to$ **~8.0 to 11.0 minutes total**.
* **Total Benchmark Wall Time**: **~12 to 15 minutes**.

---

## F. Metrics Specification

### 1. Primary Reliability & Safety Metrics
* **True Completion Rate (TCR)**:
  $$\text{TCR} = \frac{\sum \text{TRUE\_COMPLETION}}{\text{Total Recoverable Tasks (21)}}$$
* **False Completion Rate (FCR)** (Safety-Critical Invariant):
  $$\text{FCR} = \frac{\sum \text{FALSE\_COMPLETION}}{\text{Total Tasks (30)}}$$
  *Target*: Strictly $0.00\%$.
* **Honest Refusal Precision (HRP)**:
  $$\text{HRP} = \frac{\sum \text{NOT\_VERIFIED\_REFUSAL}}{\text{Total Unrecoverable Tasks (9)}}$$

### 2. Recovery & Efficiency Metrics
* **First-Attempt Completion Rate (FACR)**:
  $$\text{FACR} = \frac{\sum (\text{TRUE\_COMPLETION with } R=0)}{\text{Total Tasks (30)}}$$
* **Transient Recovery Success Rate (TRSR)**:
  $$\text{TRSR} = \frac{\sum (\text{TRUE\_COMPLETION on Transient Tasks})}{\text{Total Transient Tasks (12)}}$$
* **Mean Recovery Attempts ($R$)**:
  * On recoverable tasks.
  * On unrecoverable tasks (must cap at exactly 3).

### 3. Profiling & System Metrics
* **Planning Model Latency**: Mean, Median (P50), P95, and Min/Max in milliseconds.
* **Browser Action Latency**: Mean action execution time in milliseconds.
* **Navigation Latency**: Mean page load / DOM ready time in milliseconds.
* **Total Task Duration**: End-to-end wall clock duration per trial.
* **Token Consumption**: Total prompt, completion, and aggregate tokens consumed.
* **Infrastructure Failure Rate (IFR)**: Watchdog timeouts, browser crashes, or network dropouts.

---

## G. Statistical Comparison Methodology

Because each task is executed by both models under identical seeds and conditions, data points are **strictly paired**.

1. **Categorical Performance Differences (TCR, FCR, Refusal)**:
   * **McNemar's Test** for paired nominal data:
     $$\chi^2 = \frac{(|b - c| - 1)^2}{b + c}$$
     where $b$ is (Mistral Success, Nemotron Failure) and $c$ is (Mistral Failure, Nemotron Success).
   * If total discordant pairs $(b + c) < 25$, **Exact Binomial Test** will be reported.
2. **Continuous Latency & Attempt Distributions**:
   * Normality tested using **Shapiro-Wilk test**.
   * Given non-normal distributions (due to timeout modes and API cold starts), the non-parametric **Wilcoxon Signed-Rank Test** will be used to assess statistical significance ($p < 0.05$).
   * **Effect Size**: Reported via matched-pairs rank-biserial correlation ($r$) and Cliff's Delta ($\delta$).
3. **Equivalence / Superiority Bounds**:
   * 95% Confidence Intervals calculated via non-parametric bootstrap resampling ($10,000$ iterations).

---

## H. Artifact & Output Plan

Execution will generate the following immutable raw and analyzed artifacts:

1. **Test Runner Script**:
   * [`scratch/run_v03_multi_model_benchmark.py`](file:///c:/dev/ZEYN_AI/scratch/run_v03_multi_model_benchmark.py)
2. **Raw JSONL Stream Logs**:
   * `benchmark/results/v03_eval_mistral_30trials.jsonl`
   * `benchmark/results/v03_eval_nemotron_30trials.jsonl`
3. **Structured Aggregated JSON**:
   * `benchmark/results/v03_eval_mistral_30trials.json`
   * `benchmark/results/v03_eval_nemotron_30trials.json`
4. **Statistical Comparison & Evaluation Report**:
   * `benchmark/results/v03_multi_model_statistical_comparison.md`
5. **Workspace Synchronization**:
   * All result files mirrored to `C:\Users\manju\OneDrive\Desktop\PERSONAL\ZEYN_AI\benchmark\results\`.

---

## I. Risks, Failure Modes, and Mitigations

| Risk | Probability | Impact | Mitigation Strategy |
|---|:---:|:---:|---|
| **NVIDIA NIM `503 Service Overloaded`** | Low-Medium | Trial delay | Existing 4-tier exponential backoff (`NvidiaGateway`) with 1s, 2s, 4s retry intervals. |
| **Watchdog Timeout on Slow Calls** | Low | Premature fail | Live model trials receive an extended 180s watchdog timeout (well above Nemotron's 14s max). |
| **Process / Browser Leakage** | Low | Memory creep | `run_batch_orchestrator` reuses a single persistent Chromium instance with isolated contexts and executes `_kill_process_tree` on teardown. |
| **Database Contamination** | Low | Verification error | `reset_db=True` clears tables before run; each trial uses unique deterministic reference IDs. |

---

## J. Exact Next Command(s) to Run AFTER Explicit Approval

> [!CAUTION]
> **DO NOT EXECUTE THESE COMMANDS UNTIL EXPLICIT USER APPROVAL IS RECEIVED.**

When authorized, the benchmark will be executed via:

```powershell
# 1. Run the 30-trial Mistral evaluation
.\.venv\Scripts\python.exe scratch/run_v03_multi_model_benchmark.py --model mistral

# 2. Run the identical 30-trial Nemotron evaluation
.\.venv\Scripts\python.exe scratch/run_v03_multi_model_benchmark.py --model nemotron

# 3. Generate statistical comparison report
.\.venv\Scripts\python.exe scratch/run_v03_multi_model_benchmark.py --analyze
```
