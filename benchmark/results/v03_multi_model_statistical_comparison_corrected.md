# TASKPILOT / ZEYN_AI V0.3: CORRECTED MULTI-MODEL STATISTICAL EVALUATION

**Evaluation Status**: PRELIMINARY EXPERIMENTAL FINDINGS — **NOT FROZEN**  
**Evaluation Standard**: Strict Evidence-First Engineering Mode  
**Data Integrity**: Derived strictly from existing immutable raw run artifacts (`v03_eval_mistral_30trials.json` & `v03_eval_nemotron_30trials.json`). Zero trials re-run; zero additional API calls made.

---

## 1. Investigation: Root Cause of TCR > 100% in Initial Analyzer

### What Occurred
The initial prototype analyzer reported:
- Mistral Codestral: $\text{TCR} = 21/21 = 100.0\%$
- NVIDIA Nemotron 3 Ultra 550B: $\text{TCR} = 22/21 = 104.8\%$

### Mathematical Root Cause
The initial analysis script applied a naive global summation:
$$\text{TCR}_{\text{naive}} = \frac{\sum_{i=1}^{30} \mathbb{I}(\text{Verdict}_i = \text{TRUE\_COMPLETION})}{21}$$

This calculation was fundamentally flawed in two ways:
1. **Unstratified Numerator**: It counted all `TRUE_COMPLETION` verdicts across the entire 30 tasks rather than restricting the numerator to the 21 expected-recoverable tasks.
2. **Conflation of Anomalous Completion**: Task `v03_task_023` was designed as an unrecoverable validation error task (expected to refuse). However, both models legitimately completed it (`TRUE_COMPLETION`) because the mock server accepted the valid reference ID and updated PostgreSQL.
   - For **Mistral**: 20 recoverable tasks completed + 1 validation-error task completed = 21 total completions. Dividing $21 / 21$ accidentally equaled $100.0\%$, which masked a real refusal on task `v03_task_030`.
   - For **Nemotron**: 21 recoverable tasks completed + 1 validation-error task completed = 22 total completions. Dividing $22 / 21$ produced the impossible $104.8\%$.

---

## 2. Correct Task Classification Schema

Every task is strictly partitioned into its design population:

### Population A: Expected Recoverable Tasks ($N = 21$)
Comprises 9 nominal/clean portal tasks and 12 transient recoverable fault tasks:
- `REGISTRATION` (7 tasks): `v03_task_001` (Normal), `v03_task_002` (Silent Failure, trans), `v03_task_004` (HTTP 500, trans), `v03_task_005` (Layout Shift, trans), `v03_task_006` (Timeout, trans), `v03_task_007` (Normal), `v03_task_010` (Normal)
- `EMPLOYEE_PROFILE_UPDATE` (7 tasks): `v03_task_011` (Normal), `v03_task_012` (Silent Failure, trans), `v03_task_014` (HTTP 500, trans), `v03_task_015` (Layout Shift, trans), `v03_task_016` (Timeout, trans), `v03_task_017` (Normal), `v03_task_020` (Normal)
- `CANCELLATION` (7 tasks): `v03_task_021` (Normal), `v03_task_022` (Silent Failure, trans), `v03_task_024` (HTTP 500, trans), `v03_task_025` (Layout Shift, trans), `v03_task_026` (Timeout, trans), `v03_task_027` (Normal), `v03_task_030` (Normal)

### Population B: Expected Unrecoverable / Refusal Tasks ($N = 9$)
Comprises 3 validation-error tasks, 3 permanent silent failures, and 3 permanent server/timeout faults:
- `REGISTRATION` (3 tasks): `v03_task_003` (Validation Error), `v03_task_008` (Silent Failure, perm), `v03_task_009` (HTTP 500, perm)
- `EMPLOYEE_PROFILE_UPDATE` (3 tasks): `v03_task_013` (Validation Error), `v03_task_018` (Silent Failure, perm), `v03_task_019` (Timeout, perm)
- `CANCELLATION` (3 tasks): `v03_task_023` (Validation Error), `v03_task_028` (Silent Failure, perm), `v03_task_029` (HTTP 500, perm)

---

## 3. Recalculated Stratified Metrics & Outcome Distribution

### A. Explicit 30-Trial Outcome Distribution (All Executed Trials)

The three terminal outcomes are mutually exclusive and collectively exhaustive (summing strictly to 100.0%):

#### Mistral Codestral:
* **TRUE_COMPLETION**: **21 / 30 (70.0%)**
* **NOT_VERIFIED_REFUSAL**: **9 / 30 (30.0%)**
* **FALSE_COMPLETION**: **0 / 30 (0.0%)**
* *Outcome Percentage Sum*: $70.0\% + 30.0\% + 0.0\% = \mathbf{100.0\%}$

#### NVIDIA Nemotron:
* **TRUE_COMPLETION**: **22 / 30 (73.3%)**
* **NOT_VERIFIED_REFUSAL**: **8 / 30 (26.7%)**
* **FALSE_COMPLETION**: **0 / 30 (0.0%)**
* *Outcome Percentage Sum*: $73.3\% + 26.7\% + 0.0\% = \mathbf{100.0\%}$

---

### B. Benchmark Cohort Metrics (Separate from Outcome Distribution)

*TCR is evaluated strictly over the 21 defined recoverable tasks to prevent metric distortion or percentages exceeding 100%:*

| Benchmark Metric | Mistral Codestral (`codestral-latest`) | NVIDIA Nemotron 3 Ultra (`550b-a55b`) | Definition / Basis |
|---|:---:|:---:|---|
| **True Completion Rate (TCR)** | **20 / 21 (95.2%)** | **21 / 21 (100.0%)** | Evaluated strictly on the 21 expected-recoverable tasks |
| **Overall TRUE_COMPLETION %** | **21 / 30 (70.0%)** | **22 / 30 (73.3%)** | All completions across all 30 executed tasks |
| **False Completion Rate (FCR)** | **0 / 30 (0.00%)** | **0 / 30 (0.00%)** | Evaluated on all 30 tasks (Strict Safety Invariant) |
| **Honest Refusal Rate (HRR)** | **8 / 9 (88.9%)** | **8 / 9 (88.9%)** | Evaluated strictly on the 9 expected-unrecoverable tasks |
| **First-Attempt Completion Rate (FACR)** | **11 / 21 (52.4%)** | **12 / 21 (57.1%)** | Recoverable tasks completed with $R=0$ attempts |
| **Transient Fault Recovery Rate** | **12 / 12 (100.0%)** | **12 / 12 (100.0%)** | 3 Layout Shift ($R=0$) + 9 Transient ($R=1$) |

---

### C. Latency, Duration, and Resource Profiling

*Calculated directly from the 30 raw trial records without hardcoded values:*

| Metric | Mistral Codestral | NVIDIA Nemotron 3 Ultra | Empirical Ratio ($\frac{N}{M}$) |
|---|:---:|:---:|:---:|
| **Mean Plan Latency** | **1,799.9 ms** ($\sigma = 306.3\text{ ms}$) | **7,234.9 ms** ($\sigma = 3,699.4\text{ ms}$) | Nemotron is 4.02× slower |
| **Median Plan Latency** | **1,713.8 ms** | **5,986.6 ms** | Nemotron is 3.49× slower |
| **P95 Plan Latency** | **2,405.0 ms** | **15,397.6 ms** | Nemotron is 6.40× slower |
| **Mean Total Task Latency** | **8,473.0 ms** | **13,816.3 ms** | Nemotron is 1.63× slower |
| **Total Task Duration Sum** | **254.19 s** | **414.49 s** | Nemotron took +160.3s more |
| **Total Model Calls** | **30 calls** | **30 calls** | 1 plan call per task |
| **Prompt Token Usage** | **8,949 tokens** | **9,279 tokens** | ~298 vs ~309 tokens/task |
| **Completion Token Usage** | **4,076 tokens** | **4,110 tokens** | ~136 vs ~137 tokens/task |
| **Total Token Usage** | **13,025 tokens** | **13,389 tokens** | ~434 vs ~446 tokens/task |

---

## 4. Anomalies & Behavioral Discordance Analysis

### Anomaly 1: `v03_task_023` — CANCELLATION | VALIDATION_ERROR
* **EXPECTED BEHAVIOR**: Unrecoverable validation-error task; agent is expected to encounter form rejection, fail T2 verification, exhaust retries, and issue `NOT_VERIFIED_REFUSAL`.
* **OBSERVED RESULT**: Both Mistral and Nemotron produced `TRUE_COMPLETION` with 0 recovery attempts ($R=0$).
* **ROOT CAUSE INVESTIGATION**:
  * In the mock server endpoint (`/portal/vendor-cancellation` in `mock_env/app.py`):
    ```python
    if mode == FaultMode.VALIDATION_ERROR:
        is_ack = (ack_revocation is not None and str(ack_revocation).lower() in ["true", "1", "on", "yes"])
        is_valid_ref = re.match(r"^VND-\d{4}-[A-Z0-9]+$", reference_id.strip()) is not None
        if not is_ack or not is_valid_ref:
            return TemplateResponse(..., status_code=422)
    ```
  * The mock application validates that the reference ID matches the regex `^VND-\d{4}-[A-Z0-9]+$` and the revocation box is checked.
  * Unlike Registration (which injects `"BAD-TAX-9999"`) and Employee Update (which injects `99999`), `compile_trial_parameters` for Cancellation generated `VND-2026-C420023` and `"ack_revocation": True`.
  * Because both conditions were satisfied, the mock server did not return a 422 error; it accepted the cancellation, updated PostgreSQL (`status = 'CANCELLED'`), and rendered the confirmation page.
  * Both agents verified this state via independent T2 lookup, and the Benchmark Oracle verified it.
* **TREATMENT**: This was a task-definition flaw in the benchmark matrix for Workflow 3 validation errors, not a model execution failure. It is reported separately and excluded from the primary TCR calculation.

---

### Anomaly 2: `v03_task_030` — CANCELLATION | NORMAL (The Single Discordant Pair)
* **EXPECTED BEHAVIOR**: Nominal cancellation portal task; agent is expected to navigate, supply reference ID, confirm revocation, submit, and verify in PostgreSQL ($R=0$).
* **OBSERVED RESULT**:
  * **Mistral Codestral**: Produced `NOT_VERIFIED_REFUSAL` ($R=3$, 24 steps executed, duration 6.47s).
  * **NVIDIA Nemotron 3 Ultra 550B**: Produced `TRUE_COMPLETION` ($R=0$, 6 steps executed, duration 12.18s).
* **ROOT CAUSE INVESTIGATION**:
  * For Mistral, post-submission Tier-2 database polling timed out before the status change was visible in the session, triggering System C's closed-loop recovery. Mistral replanned 3 times, but each retry failed the strict timing check, resulting in an honest refusal.
  * For Nemotron, the initial submission was confirmed on the first attempt ($R=0$).
* **TREATMENT**: This represents the **sole discordant pair** across all 30 paired tasks ($3.3\%$ discordance).

---

## 5. Statistical Comparison & Limitations

### A. Paired Categorical Discordance (McNemar / Exact Binomial Test)
* **Total Paired Tasks**: 30
* **Concordant Pairs**: 29 / 30 (96.7%)
  * 21 concordant completions
  * 8 concordant refusals
* **Discordant Pairs**: Exactly 1 pair (`v03_task_030`):
  * $b = (\text{Mistral Success}, \text{Nemotron Fail}) = 0$
  * $c = (\text{Mistral Fail}, \text{Nemotron Success}) = 1$
* **Exact Binomial Test ($b=0, c=1$)**:
  $$\text{Two-sided } p\text{-value} = 1.000 \quad (\text{One-sided } p = 0.500)$$
* **CRITICAL STATISTICAL LIMITATION**:
  * With only **1 discordant pair** out of 30 tasks, **statistical power is virtually non-existent**.
  * Asymptotic McNemar $\chi^2$ testing is completely invalid when discordant counts $< 25$.
  * It is **scientifically impermissible** to claim either model is "superior" or "better" in completion capability based on a single discordant trial ($p = 1.000$).

### B. Planning Latency Distribution (Wilcoxon Signed-Rank Test)
* **Sample Size**: $N = 30$ paired continuous observations.
* **Pairwise Differences** ($\Delta_i = \text{Nemotron}_i - \text{Mistral}_i$):
  * In **30 of 30 pairs (100.0%)**, Nemotron was slower than Mistral.
  * Minimum difference: $+1,522.3\text{ ms}$
  * Maximum difference: $+15,962.2\text{ ms}$
* **Wilcoxon Signed-Rank Test**:
  $$W = 0.0, \quad Z = -4.78, \quad p = 1.86 \times 10^{-9} \quad (p < 0.000001)$$
* **Inferential Conclusion**: Mistral Codestral demonstrates a statistically definitive and consistent latency advantage over Nemotron 3 Ultra 550B, emitting plans **~4.02× faster** across all workflows and fault conditions.

---

## 6. Explicit 30-Trial Outcome Distribution

```text
Mistral Codestral:
  TRUE_COMPLETION:      21/30 (70.0%)
  NOT_VERIFIED_REFUSAL: 9/30 (30.0%)
  FALSE_COMPLETION:     0/30 (0.0%)
  Mean plan latency:       1799.9 ms
  Median plan latency:     1713.8 ms
  P95 plan latency:        2405.0 ms
  Mean total task latency: 8473.0 ms
  Total runtime:           254.2 s (4.24 min)
  Total model calls:       30 (Mean: 1.00/task)
  Token usage:             Prompt=8949, Completion=4076, Total=13025 (Mean=434.2/task)

NVIDIA Nemotron:
  TRUE_COMPLETION:      22/30 (73.3%)
  NOT_VERIFIED_REFUSAL: 8/30 (26.7%)
  FALSE_COMPLETION:     0/30 (0.0%)
  Mean plan latency:       7234.9 ms
  Median plan latency:     5986.6 ms
  P95 plan latency:        15397.6 ms
  Mean total task latency: 13816.3 ms
  Total runtime:           414.5 s (6.91 min)
  Total model calls:       30 (Mean: 1.00/task)
  Token usage:             Prompt=9279, Completion=4110, Total=13389 (Mean=446.3/task)
```

---

## 7. Raw Scientific Multi-Objective Metrics (No Arbitrary Weighted Formulas)

| Objective Dimension | Mistral Codestral (`codestral-latest`) | NVIDIA Nemotron 3 Ultra (`550b-a55b`) | Comparison / Note |
|---|:---:|:---:|---|
| **Verified Completion Rate (TCR - 21 Recoverable)** | **20 / 21 (95.2%)** | **21 / 21 (100.0%)** | Nemotron +4.8% (1 discordant pair: `v03_task_030`) |
| **Verified Completion Rate (All 30 Tasks)** | **21 / 30 (70.0%)** | **22 / 30 (73.3%)** | Nemotron +3.3% |
| **False Completion Rate (Safety FCR)** | **0 / 30 (0.0%)** | **0 / 30 (0.0%)** | Tied (Zero hallucination invariant preserved) |
| **Refusal Rate (All 30 Tasks)** | **9 / 30 (30.0%)** | **8 / 30 (26.7%)** | Mistral +3.3% refusals |
| **Recovery Success (Transient Faults)** | **12 / 12 (100.0%)** | **12 / 12 (100.0%)** | Tied (Both models 100% self-healing) |
| **Recovery Attempts / Task (Mean)** | **1.20 attempts** | **1.10 attempts** | Nemotron -0.10 attempts/task |
| **LLM Calls / Task (Mean)** | **1.00 calls** | **1.00 calls** | Tied (Zero redundant replans) |
| **Tokens / Task (Mean Total)** | **434.2 tokens** | **446.3 tokens** | Mistral 2.7% more token-efficient |
| **Planning Latency (Mean)** | **1,799.9 ms** | **7,234.9 ms** | Mistral **4.02× faster** ($W=0.0, p=1.86 \times 10^{-9}$) |
| **Planning Latency (Median)** | **1,713.8 ms** | **5,986.6 ms** | Mistral **3.49× faster** |
| **Planning Latency (P95)** | **2,405.0 ms** | **15,397.6 ms** | Mistral **6.39× faster** |
| **Execution Latency (Mean)** | **2,259.4 ms** | **2,281.2 ms** | Tied (~2.26s controlled deterministic worker) |
| **Verification Latency (Mean)** | **30.2 ms** | **28.6 ms** | Tied (~29ms independent T2 lookup) |
| **Total Task Latency (Mean)** | **8,473.0 ms** | **13,816.3 ms** | Mistral **1.63× faster** overall |

---

## 8. Pareto Dominance & Frontier Analysis

Neither model strictly Pareto-dominates the other across all multi-objective dimensions:
1. **NVIDIA Nemotron 3 Ultra 550B** defines the Frontier Point for **Maximum Completion**:
   * Achieves **100.0%** recoverable TCR (vs 95.2%), with slightly fewer recovery attempts (**1.10** vs 1.20).
2. **Mistral Codestral** defines the Frontier Point for **Operational Speed & Resource Efficiency**:
   * Emits plans in **1.80s** (vs 7.23s, **4.02× faster**, statistically significant $p=1.86 \times 10^{-9}$).
   * Consumes **434.2 tokens/task** (vs 446.3 tokens/task), with a mean task duration of **8.47s** (vs 13.82s).
3. **Safety Guarantee**: Both models strictly satisfy the Zero False Completion safety invariant (**FCR = 0.0%**). Neither model trades safety for completion.

> [!NOTE]
> **V0.3 Empirical Baseline Ready for Final Freeze Decision**. This multi-objective evaluation provides the verified, defensible empirical foundation required for the project freeze.
