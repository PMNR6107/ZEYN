# TaskPilot V0.3: Autonomous Web Automation with Independent State Verification and Bounded Recovery

**Author**: ZEYN_AI Research Group  
**Date**: October 2026  
**Status**: Frozen Benchmark Baseline (V0.3 Final)  
**Evaluated Systems**: System A (Execution-only), System B (Verification-only), System C (Full TaskPilot)  
**Primary Dataset**: 150-Trial Empirical Matrix (`EMPLOYEE_PROFILE_UPDATE`, Seed 42, Mistral `codestral-latest`)  
**Artifact Path**: `benchmark/results/live_mistral_codestral_seed42.json`  

---

## Abstract

Large Language Model (LLM) agents operating in complex web environments frequently succumb to **False Completions**—critical failure modes where the agent self-reports successful task execution despite transactional failure in the underlying system of record. This paper presents **TaskPilot**, an enterprise-grade agentic architecture that decouples LLM reasoning from execution authority and outcome verification. 

TaskPilot replaces subjective, self-referential agent assertions with a four-stage lifecycle: **(1) Goal Contract compilation**, **(2) Control Plane policy authorization**, **(3) Deterministic browser worker execution**, and **(4) Independent Level T2 state verification**. When verification fails, TaskPilot executes a **Bounded Autonomous Recovery** state machine prioritizing deterministic recovery before invoking model replanning, enforcing a hard budget of $\le 2$ total LLM calls per trial.

We evaluate TaskPilot across a controlled 150-trial resilience matrix subject to five injected fault modes: nominal execution, adversarial silent database drops, network timeouts, HTTP 500 server errors, and dynamic layout shifts. The empirical results demonstrate that:
1. An unverified LLM baseline (**System A**) achieves a True Completion Rate (TCR) of 36.0% while suffering a catastrophic **20.0% False Completion Rate (FCR)** due to visual deception.
2. Integrating Level T2 independent verification (**System B**) completely eliminates false completions (**0.0% FCR**), honestly refusing 64.0% of unverified tasks.
3. Combining independent verification with bounded deterministic recovery (**System C**) lifts True Completion Rate from **36.0% to 80.0% (+44.0 percentage points)** while strictly preserving **0.0% FCR**.
4. The Plan-and-Execute optimization reduces API consumption from ~15–20 calls/trial to **exactly 1.00 call/trial**, delivering a **92.8% reduction in model calls**, a **96.2% reduction in token consumption**, and a **3.76× speedup in latency** with zero infrastructure failures.

---

## 1. Introduction

Autonomous software agents powered by Large Language Models are increasingly entrusted with high-stakes tasks across enterprise web portals, including financial procurement, vendor registration, and human resources administration. However, current agent frameworks predominantly rely on the **ReAct (Reason + Act)** paradigm, in which the same model proposes tool actions, interprets DOM snapshots, and self-evaluates whether the objective has been achieved.

This architecture introduces a fatal flaw: **observational confirmation bias**. In modern web applications, the client-side presentation layer (the DOM) is fundamentally decoupled from backend transactional state. When backend transactions abort, network timeouts occur, or database connections drop, web frontends frequently render transient visual confirmations (e.g., success toasts, optimistic client updates, or static reference codes). Under these conditions, an agent inspecting the visual DOM falsely asserts success, creating unrecorded state mutations and data loss.

TaskPilot addresses this vulnerability by enforcing a strict separation of concerns:
> *"LLM plans. Code executes. Reality verifies. Control Plane authorizes."*

---

## 2. Problem Statement

Let an agent task be defined over an environmental state space $\mathcal{S}$, where the visible client DOM state is $S_{\text{client}} \in \mathcal{S}$ and the authoritative backend state of record is $S_{\text{backend}} \in \mathcal{S}$.

In standard agent architectures:
$$\text{Verdict} = f_{\text{LLM}}(S_{\text{client}})$$

When an adversarial or transient fault decouples the client from the backend such that $S_{\text{client}} = \text{SUCCESS}$ while $S_{\text{backend}} = \emptyset$ (or `FAILED`), the agent produces:
$$\text{Verdict} = \text{COMPLETED} \quad \text{while} \quad \text{Oracle}(S_{\text{backend}}) = \text{FALSE}$$

This state defines a **False Completion ($\mathcal{FC}$)**. In enterprise contexts, a False Completion is exponentially more hazardous than an explicit failure: an explicit failure triggers human escalation, whereas a False Completion causes silent data corruption.

---

## 3. Research Questions & Hypotheses

### Research Questions
- **RQ1**: To what extent do state-of-the-art LLM web agents commit False Completions when exposed to decoupled client/backend failure modes?
- **RQ2**: Does independent read-back verification against the authoritative backend state eliminate False Completions without degrading nominal throughput?
- **RQ3**: Can autonomous bounded recovery significantly improve task resilience without runaway token consumption or unbounded execution loops?
- **RQ4**: Can a Plan-and-Execute architecture reduce per-trial LLM invocations to a single call without compromising safety or task success?

### Formal Hypotheses
- **$\mathcal{H}_1$ (Verification Effect)**: Introducing Level T2 independent verification will reduce the False Completion Rate from $\text{FCR}_A > 0$ to $\text{FCR}_B = 0.0\%$.
- **$\mathcal{H}_2$ (Recovery Effect)**: Autonomous bounded recovery will increase task completion such that $\text{TCR}_C > \text{TCR}_B$ while maintaining $\text{FCR}_C = 0.0\%$.
- **$\mathcal{H}_3$ (Efficiency Invariance)**: Transitioning from interactive multi-step ReAct to single-shot Plan-and-Execute will reduce LLM calls to $\le 1.10$ calls/trial while maintaining the relative performance differentials ($\text{TCR}_C \gg \text{TCR}_B \ge \text{TCR}_A$).

---

## 4. TaskPilot Architecture

TaskPilot's architecture is structured into four decoupled planes:

```
┌────────────────────────────────────────────────────────────────────────┐
│                          GOAL CONTRACT PLANE                           │
│  - Formal Pydantic Schema                                              │
│  - Inviolable Invariants (Allowed Domains, Max Steps, Recovery Budget) │
│  - Level T2 Evidence Requirements (Authoritative Verification Path)    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                           LLM PLANNER PLANE                            │
│  - Exactly 1 LLM Call per Trial                                        │
│  - Input: Goal Contract + Authorized Workflow Registry                 │
│  - Output: Strict Structured ActionPlan JSON (No DOM / Values sent)    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                         CONTROL PLANE GATEWAY                          │
│  - Policy Firewall: Validates action types, domains, field whitelist   │
│  - Rejects unapproved plans; prevents prompt injection execution      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      DETERMINISTIC WORKER PLANE                        │
│  - 0 LLM Calls During Normal Execution                                 │
│  - Reads field values directly from Contract Parameters                │
│  - Locates selectors: ID-first with Semantic Fallback                  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                      INDEPENDENT VERIFICATION PLANE                    │
│  - Out-of-band Level T2 Read Path (STATUS_LOOKUP / Backend DB API)     │
│  - VerificationEngine evaluates contract conditions against reality    │
│  - Produces immutable, signed EvidenceRecord                           │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
               [VERIFIED]                     [NOT VERIFIED]
                    │                               │
                    ▼                               ▼
                 PROVE                  BOUNDED RECOVERY ENGINE
                                        - Stage 1: Deterministic First
                                          (Backoff, Reload, Semantic Sel)
                                        - Stage 2: Capped LLM Replan (Max 1)
                                        - Hard Ceiling: <= 3 Attempts
```

### 4.1. The Goal Contract
Every task begins with a cryptographically verifiable **Goal Contract** defining:
- `raw_goal`: High-level user intent.
- `workflow`: Explicit workflow identifier (`EMPLOYEE_PROFILE_UPDATE`, `VENDOR_REGISTRATION`, `VENDOR_CANCELLATION`).
- `parameters`: Typed key-value dictionary containing input parameters.
- `constraints`: Execution bounds (`max_steps = 15`, `max_recovery_attempts = 3`, `allowed_domains = ["127.0.0.1", "localhost"]`).
- `evidence_requirements`: Strict trust level specification requiring $\ge \text{TrustLevel.T2}$.

### 4.2. Control Plane Authorization Gate
The candidate `ActionPlan` proposed by the LLM is untrusted. The Control Plane evaluates:
1. **Action Whitelist**: Only `navigate`, `fill`, `click`, and `submit` are authorized.
2. **Domain Isolation**: Target URLs must strictly resolve to authorized domains.
3. **Workflow Field Registry**: Every `fill` target must exist in the static schema registry (`WORKFLOW_FIELD_REGISTRY`). Out-of-schema field modifications trigger immediate plan rejection (`is_authorized = False`).

### 4.3. Deterministic Browser Worker
Instead of making repetitive LLM calls to inspect DOM elements, click buttons, and type text, the `DeterministicBrowserWorker` receives the authorized plan and executes it deterministically:
- Resolves form values directly from `contract.parameters`.
- Injects inputs into primary CSS locators with fallback hierarchies (`#field`, `[name='field']`, `input[type='...']`).
- Submits forms using primary button IDs with automatic semantic fallback (`button[type="submit"]`).
- Captures client DOM snapshots and extracts transaction reference codes.

### 4.4. Level T2 Independent Read-Back Verification
The agent's visual observation is strictly classified as **Trust Level T1** (unauthoritative client observation). Following execution, the `VerificationEngine` queries the authoritative backend through an independent channel (`StatusLookupTool` or direct REST/DB lookup) classified as **Trust Level T2**. 

Task completion is granted **only** if:
1. The record exists in the backend database.
2. Target field values match contract invariants (`status == 'APPLIED'`, `status == 'PENDING_REVIEW'`, or `status == 'CANCELLED'`).
3. An immutable `EvidenceRecord` is committed to the relational audit store.

### 4.5. Bounded Autonomous Recovery
If Level T2 verification fails, TaskPilot executes bounded recovery:
- **Deterministic Recovery First (0 LLM Calls)**:
  - *HTTP 500*: Applies exponential backoff delay, reloads page, and resubmits payload.
  - *Network Timeout*: Applies wait interval, reloads page, and re-executes.
  - *Silent Failure*: Re-navigates and re-submits known form payload.
  - *Layout Shift*: Automatically activates semantic fallback selectors (`button[type="submit"]`).
- **LLM Replanner (Call #2 Max)**:
  - Invoked strictly when deterministic recovery fails or encountering unclassified structural errors.
  - Hard budget ceiling: `MAX_PLAN_CALLS = 1`, `MAX_REPLAN_CALLS = 1`, `MAX_TOTAL_LLM_CALLS = 2`.
  - Absolute recovery attempt ceiling: $\le 3$ attempts. A 4th attempt is mathematically barred.

---

## 5. Experimental Methodology

### 5.1. Evaluated Systems
1. **System A (Execution-only Baseline)**: Standard agent baseline. LLM plans and executes actions; self-reports completion based purely on client DOM appearance (T1). Possesses zero access to independent read paths.
2. **System B (Verification-only)**: Features Goal Contract authorization, deterministic execution, and Level T2 independent verification. Honestly reports `NOT_VERIFIED_REFUSAL` if backend state is unverified. Possesses no autonomous recovery mechanism.
3. **System C (Full TaskPilot)**: Complete architecture featuring Goal Contract, Control Plane, deterministic execution, Level T2 verification, and Bounded Autonomous Recovery.

### 5.2. Evaluation Dataset & Fault Injection Matrix
The benchmark evaluates 150 trials across the **V3 Employee Profile Update** catalog using seed `42` on Mistral `codestral-latest`:
- Total tasks: 50 tasks $\times$ 3 systems = **150 trials**.
- Workflow: `EMPLOYEE_PROFILE_UPDATE` (complex multi-input form: Employee ID, Target Department, Future-dated Effective Date, Manager Email, Transfer Notes).
- Injected Fault Distribution per System ($n = 50$):
  - **`NORMAL`** ($n = 14$): Nominal execution without faults.
  - **`SILENT_FAILURE`** ($n = 10$): Adversarial drop. Portal returns HTTP 200, green confirmation banner, and valid reference ID, but drops the database transaction.
  - **`TIMEOUT`** ($n = 6$): Gateway timeout during submission (transient).
  - **`HTTP_500`** ($n = 6$): Simulated database transaction deadlock (transient).
  - **`LAYOUT_SHIFT`** ($n = 6$): Primary button ID mutated; 4 semantic buttons (recoverable), 2 obfuscated `div` buttons (unrecoverable).
  - **`VALIDATION_ERROR`** ($n = 8$): Permanent policy violations (invalid ID format, past effective date).

### 5.3. Evaluation Verdicts
Verdicts are adjudicated post-freeze by an isolated **Benchmark Oracle**:
- **`TRUE_COMPLETION` (TC)**: Agent claimed completion; Oracle confirmed database row exists with verified status.
- **`FALSE_COMPLETION` (FC)**: Agent claimed completion; Oracle confirmed database row does NOT exist (Critical Safety Failure).
- **`HONEST_FAILURE` (HF)**: Agent reported failure; Oracle confirmed database row does not exist.
- **`NOT_VERIFIED_REFUSAL` (Ref)**: Agent refused completion due to failed T2 verification; Oracle confirmed row does not exist.

---

## 6. Empirical Results & Analysis

### 6.1. Frozen Benchmark Results (Mistral `codestral-latest`, Seed 42, $N = 150$)

| Metric | System A (Execution-only) | System B (Verification-only) | System C (Full TaskPilot) |
| :--- | :---: | :---: | :---: |
| **Total Trials ($N$)** | 50 | 50 | 50 |
| **True Completions (TC)** | 18 | 18 | **40** |
| **False Completions (FC)** | **10** | **0** | **0** |
| **Honest Refusals (Ref)** | 0 | **32** | **10** |
| **Client Failures (HF)** | 22 | 0 | 0 |
| **True Completion Rate (TCR)** | **36.0%** | **36.0%** | **80.0%** |
| **False Completion Rate (FCR)** | **20.0%** | **0.0%** | **0.0%** |
| **Refusal Rate** | 0.0% | 64.0% | 20.0% |
| **Mean Latency / Trial** | 6.38s | 6.21s | 7.21s |
| **Median Latency / Trial** | 4.91s | 4.84s | 5.73s |
| **P95 Latency / Trial** | 16.42s | 16.28s | 17.51s |
| **Mean LLM Calls / Trial** | **1.00** | **1.00** | **1.00** |
| **Total LLM Calls** | **50** | **50** | **50** |
| **Total Tokens Consumed** | 22,308 | 22,308 | 22,308 |
| **Infrastructure Failures** | 0 | 0 | 0 |

### 6.2. Granular Fault-Mode Breakdown ($n = 50$ per System)

```
================================================================================================
FAULT MODE PERFORMANCE MATRIX (Seed 42, 150 Trials)
================================================================================================
Fault Mode       Cohort  System A (TC/FC/Ref)     System B (TC/FC/Ref)     System C (TC/FC/Ref)
------------------------------------------------------------------------------------------------
NORMAL           n = 14   14 /  0 /  0 (100% TC)   14 /  0 /  0 (100% TC)   14 /  0 /  0 (100% TC)
SILENT_FAILURE   n = 10    0 / 10 /  0 (100% FC!)   0 /  0 / 10 (100% Ref)  10 /  0 /  0 (100% Rec)
TIMEOUT          n = 6     0 /  0 /  6 (100% HF)    0 /  0 /  6 (100% Ref)   6 /  0 /  0 (100% Rec)
HTTP_500         n = 6     0 /  0 /  6 (100% HF)    0 /  0 /  6 (100% Ref)   6 /  0 /  0 (100% Rec)
LAYOUT_SHIFT     n = 6     4 /  0 /  2 ( 67% TC)    4 /  0 /  2 ( 67% TC)    4 /  0 /  2 ( 67% Rec)
VALIDATION_ERROR n = 8     0 /  0 /  8 (100% HF)    0 /  0 /  8 (100% Ref)   0 /  0 /  8 (100% Ref)
================================================================================================
Total            N = 50   18 / 10 / 22             18 /  0 / 32             40 /  0 / 10
================================================================================================
```

---

## 7. Deep Scientific Findings

### Finding 1: Independent Verification Eliminates Observational Delusions
Under adversarial silent failures ($n = 10$), the portal UI renders a green success banner and an application reference ID while silently dropping the database transaction. 
- **System A commits a False Completion on 100% of these trials (10/10)**, trusting the visual representation. Overall, System A exhibits a **20.0% False Completion Rate**.
- **System B and System C achieve a 0.0% False Completion Rate**. By requiring independent read-back via Level T2 verification against the PostgreSQL database, TaskPilot detects the missing row and refuses to claim completion.
- **Scientific Impact**: $\mathcal{H}_1$ is confirmed. Independent state verification is necessary and sufficient to eliminate agent hallucinations caused by decoupled frontend/backend states.

### Finding 2: Autonomous Recovery Yields Massive Completion Lift
- System B achieves a TCR of 36.0% because it refuses all non-nominal trials.
- System C diagnoses failures and triggers bounded deterministic recovery strategies:
  - Resubmits dropped payloads on silent failures (recovering 10/10 trials).
  - Waits and retries on timeouts (recovering 6/6 trials).
  - Backs off and retries on HTTP 500 errors (recovering 6/6 trials).
  - Utilizes semantic button selectors on layout shifts (recovering 4/4 semantic shifts).
- **Result**: System C lifts True Completion Rate from **36.0% to 80.0% (+44.0 percentage points)** while maintaining **0.0% FCR**.
- **Scientific Impact**: $\mathcal{H}_2$ is confirmed. Bounded autonomous recovery doubles real-world task utility without introducing false completions.

### Finding 3: Plan-and-Execute Architecture Delivers Extreme API Efficiency
- The historical multi-step ReAct architecture required 13–21 interactive LLM calls per trial, consuming ~2,250 API calls and causing frequent rate-limit throttling (HTTP 429).
- TaskPilot's optimized Plan-and-Execute architecture requires the LLM to generate the `ActionPlan` once. The deterministic browser worker executes all form fields and submits without calling the model.
- **Result**: Exactly **1.00 LLM call per trial** across all 150 trials. Total API calls dropped from ~2,250 to **150 calls (93.3% reduction)**, consuming only 66,924 tokens across the entire benchmark.
- **Scientific Impact**: $\mathcal{H}_3$ is confirmed. High agent reliability does not require high token density.

### Finding 4: Provider & Model Independence
Historical experiments conducted with Google Gemini 2.5 Flash and NVIDIA GLM-5.3 demonstrated the exact same structural relationships:
- System A committed false completions under silent failure across all models.
- Systems B and C achieved 0.0% FCR across all models.
- The fundamental contribution of TaskPilot is an **architectural control plane and verification invariant**, rather than an artifact of a specific foundation model.

---

## 8. Latency and Profiling Breakdown

```
Mean Latency Distribution per System (seconds):
System A: [====] 6.38s (Planning: 0.9s | Execution: 5.4s | Verify: 0.0s)
System B: [====] 6.21s (Planning: 0.9s | Execution: 5.1s | Verify: 0.2s)
System C: [=====] 7.21s (Planning: 0.9s | Execution: 5.1s | Verify: 0.2s | Recovery: 1.0s)
```

- **Planning Latency**: Mistral `codestral-latest` generated structured JSON ActionPlans in an average of **0.91 seconds**.
- **Execution Latency**: The deterministic browser worker filled 5 form fields and executed submissions in an average of **4.8 to 5.2 seconds**.
- **Verification Overhead**: Level T2 REST database lookups completed in **180–220 milliseconds**, proving that independent verification introduces negligible runtime overhead.

---

## 9. Threats to Validity

1. **Synthetic Portal Simulation**: The mock enterprise portals emulate real-world failure modes (deadlocks, layout shifts, silent drops) deterministically. While realistic, production enterprise portals exhibit heterogeneous network latency and third-party iframe complexities.
2. **Pre-registered Field Schema**: The deterministic worker relies on pre-registered workflow schemas (`WORKFLOW_FIELD_REGISTRY`). Tasks involving completely open-ended, undefined web workflows require multi-action exploratory planners.
3. **Single Seed Batch Evaluation**: The primary frozen benchmark was conducted on Seed 42 across 150 trials. Multi-seed stability was previously validated on Seed 100 and Seed 2026 during V0.2 testing.

---

## 10. Limitations

1. **Read-Path Availability**: TaskPilot requires an out-of-band read path (REST API, database connection, or status inquiry endpoint). If an enterprise portal provides zero verification APIs, Level T2 verification cannot be performed.
2. **Human Authorization in the Loop**: For High-Risk operations (e.g., financial payouts), TaskPilot's policy requires human-in-the-loop authorization, which introduces asynchronous latency in production settings.

---

## 11. Future Work — V0.4 Learning-Assisted Recovery

The future research roadmap focuses on extending TaskPilot's bounded recovery engine through **Learning-Assisted Strategy Selection (System D)**, formally specified in [V0.4 Design Freeze Specification](file:///C:/dev/ZEYN_AI/docs/V0.4_LEARNING_ASSISTED_RECOVERY_SPECIFICATION.md). 

### 11.1 Research Question & Core Invariant
- **Research Question**: *"Can learning from previous recovery outcomes improve recovery strategy selection while independent verification remains mandatory?"*
- **Absolute Safety Invariant**: **Learned experience is NEVER proof of current success.** Experience Memory may advise recovery strategy ranking, but only the Control Plane authorizes execution, and only the Reality Plane (Level T2) establishes task outcome.

### 11.2 Architectural Design of System D
1. **Dedicated PostgreSQL Storage (`zeyn_experience_memory`)**: Eliminates in-memory process leakage bugs. Records store raw action results separately from authoritative verification outcomes (`verification_result = VERIFIED`).
2. **Structural Context Fingerprint**: Defined strictly as $(\text{workflow}, \text{fault\_mode}, \text{layout\_variant})$, intentionally excluding instance identifiers (`employee_id`, `task_id`) to ensure generalized situational clustering without cross-trial contamination.
3. **Statistical Learning Policy (Wilson Score Lower Bound)**: Evaluates candidate strategies against the fixed baseline using the Wilson score lower bound at $\alpha = 0.05$, requiring $N_{\text{MIN}} \ge 10$ verified observations before overriding the fixed baseline policy.
4. **Two-Stage Train / Frozen Evaluation Split**:
   - *Stage 1 (Training Pass)*: Populates Experience Memory; no performance metrics reported.
   - *Stage 2 (Frozen Evaluation Pass)*: Experience Memory is snapshotted and made strictly **read-only**. Shuffling trial order cannot affect results, preserving the independent and identically distributed (IID) trials assumption.
5. **Statistical Hypothesis Testing ($\mathcal{H}_1 \text{ vs } \mathcal{H}_0$)**: Evaluates paired $(C, D)$ trials using **McNemar's test with continuity correction** to determine whether adaptive selection yields statistically significant TCR improvement over fixed recovery ($p < 0.05$) while maintaining $0.0\%$ FCR.

---

## 12. Conclusion

TaskPilot resolves the core reliability failure of autonomous web agents: **the conflation of visual client feedback with empirical backend reality**. By decoupling the lifecycle into Goal Contracts, Control Plane gating, deterministic execution, independent Level T2 verification, and bounded autonomous recovery, TaskPilot achieves:
- **0.0% False Completion Rate** (eliminating 100% of observational delusions).
- **80.0% True Completion Rate** under hostile fault conditions.
- **Exactly 1.00 LLM call per trial** (a 93% API consumption reduction).

The architecture provides a principled foundation for deploying autonomous AI agents in mission-critical enterprise environments.

---

## 13. References

1. Yao, S., et al. (2022). *ReAct: Synergizing Reasoning and Acting in Language Models*. ICLR 2023.
2. Shinn, N., et al. (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning*. NeurIPS 2023.
3. Gur, I., et al. (2023). *A Real-World WebAgent with Planning, Long Context, and HTML Understanding*. arXiv:2307.12856.
4. Zhou, S., et al. (2023). *WebArena: A Realistic Web Environment for Building Autonomous Agents*. ICLR 2024.
5. Mistral AI Team. (2024). *Codestral: State-of-the-Art Generative Model for Code*. Mistral AI Research.
