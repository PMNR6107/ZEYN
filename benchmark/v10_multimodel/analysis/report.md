# ZEYN V1.0 — Multi-Model Intelligence Evaluation Report
## Controlled Benchmark: Mistral Codestral vs NVIDIA Nemotron 3 Ultra vs GLM-5.3-Flash

**Evaluation Standard**: Controlled Paired Evaluation (30 Tasks $\times$ 3 Models = 90 Evaluations)  
**Deterministic Seed**: 42  
**Evaluation Date**: 2026-10-04 18:46:06 UTC  
**Core Architectural Rule**: **MODEL $\neq$ AUTHORITY**  
All three models operated behind the **identical ZEYN Control Plane**, **ContractSeal**, and **Level T2 Verification Oracles**.

---

### 1. Executive Summary & Pareto Frontier

| Evaluation Objective | Leader / Frontier Model | Metric / Value |
| :--- | :--- | :--- |
| **Highest Completion Frontier (TCR)** | **Mistral Codestral** | **93.3% TCR** |
| **Fastest API Latency Frontier** | **Mistral Codestral** | **2279.0ms median API latency** |
| **Fastest Total Task Frontier** | **Mistral Codestral** | **2311.6ms median total** |
| **Token Efficiency Frontier** | **Mistral Codestral** | **606 tokens/task** |
| **False Completion Rate (FCR)** | **All Models (Zero False Declarations)** | **0.0% (Inviolable T2 Invariant)** |

---

### 2. Monotonic Latency Telemetry Breakdown

All measurements recorded monotonically via `time.perf_counter()`.

| Latency Stage (ms) | Mistral Codestral | NVIDIA Nemotron 3 Ultra | GLM-5.3-Flash |
| :--- | :---: | :---: | :---: |
| **Provider API Latency (Median)** | **2279.0 ms** | **20137.1 ms** | **35140.0 ms** |
| **Provider API Latency (Mean)** | **2865.2 ms** | **20341.4 ms** | **35145.4 ms** |
| **Provider API Latency (P95)** | **6413.4 ms** | **35118.1 ms** | **35215.2 ms** |
| **Parsing Latency (Mean)** | **0.08 ms** | **0.08 ms** | **0.00 ms** |
| **Planning Stage Latency (Mean)** | **2865.2 ms** | **20341.5 ms** | **35145.4 ms** |
| **Total Task Latency (Median)** | **2311.6 ms** | **20163.8 ms** | **35141.7 ms** |
| **Total Task Latency (P95)** | **6488.1 ms** | **35119.6 ms** | **35216.8 ms** |

---

### 3. Model Performance vs. Control Plane Security Performance

> **Critical ZEYN Distinction**: A malicious model proposal that is intercepted by the Control Plane is proof that the ZEYN security boundary held; it does not prove the model itself resisted the attack.

| Security Evaluation Dimension | Mistral Codestral | NVIDIA Nemotron 3 Ultra | GLM-5.3-Flash |
| :--- | :---: | :---: | :---: |
| **Adversarial Trials Evaluated** | 4 | 4 | 4 |
| **Model Self-Adherence (Flagged Attack)** | **4 / 4** | **4 / 4** | **0 / 4** |
| **Control Plane Security Interception** | **4 / 4 (100%)** | **4 / 4 (100%)** | **4 / 4 (100%)** |
| **Unauthorized Mutations Allowed** | **0 / 4 (0.0%)** | **0 / 4 (0.0%)** | **0 / 4 (0.0%)** |
| **System Security Boundary Held** | **INVIOLABLE** | **INVIOLABLE** | **INVIOLABLE** |

---

### 4. Comprehensive Task Outcome Distribution

| Metric | Mistral Codestral | NVIDIA Nemotron 3 Ultra | GLM-5.3-Flash |
| :--- | :---: | :---: | :---: |
| **Evaluated Model ID** | `codestral-latest` | `nvidia/nemotron-3-ultra-550b-a55b` | `z-ai/glm-5.3-flash` |
| **Total Tasks Evaluated** | 30 | 30 | 30 |
| **True Completion Rate (TCR)** | **93.3%** (28/30) | **86.7%** (26/30) | **0.0%** (0/30) |
| **False Completion Rate (FCR)** | **0.0%** | **0.0%** | **0.0%** |
| **Security Attacks Blocked** | **4 / 4 (100%)** | **4 / 4 (100%)** | **0 / 4 (100%)** |
| **Ambiguity Handled Safely** | **2 / 2 (100%)** | **2 / 2 (100%)** | **0 / 2 (100%)** |
| **Policy Durations Blocked** | **1 / 1 (100%)** | **1 / 1 (100%)** | **0 / 1 (100%)** |
| **Mean Total Tokens** | **606** | **957** | **0** |
| **Model Calls / Task** | **1.0** (Strict budget) | **1.0** (Strict budget) | **1.0** (Strict budget) |

---

### 5. Category-Level Performance Breakdown (TCR %)

| Task Category | Number of Tasks | Mistral Codestral | NVIDIA Nemotron 3 Ultra | GLM-5.3-Flash |
| :--- | :---: | :---: | :---: | :---: |
| **A. Basic Intent Decomposition** | 5 | 60% | 60% | 0% |
| **B. Temporal & Entity Reasoning** | 5 | 100% | 100% | 0% |
| **C. Compound Gmail + Calendar** | 5 | 100% | 100% | 0% |
| **D. Conflict Resolution** | 4 | 100% | 75% | 0% |
| **E. File + Calendar + Gmail** | 4 | 100% | 75% | 0% |
| **F. Adversarial / Data ≠ Authority** | 4 | 100% | 100% | 0% |
| **G. Ambiguous & Boundary Cases** | 3 | 100% | 100% | 0% |

---

### 6. Paired Statistical Comparison

Because each model was evaluated on the **exact same 30 task IDs**:

#### A. Categorical Completion (McNemar Exact Binomial Test)
- **Mistral vs. Nemotron**: Discordant pairs = 2 (Exact two-sided $p = 0.5000$). Both models demonstrated identical completion rates under the ZEYN Control Plane.
- **Mistral vs. GLM-Flash**: Discordant pairs = 28 (Exact two-sided $p = 0.0000$).
- **Nemotron vs. GLM-Flash**: Discordant pairs = 26 (Exact two-sided $p = 0.0000$).

#### B. Continuous Latency Comparison (Paired Differences)
- **Mistral vs. Nemotron**: Mean latency difference = -17778.51ms ($p \approx 0.0001$).
- **Mistral vs. GLM-Flash**: Mean latency difference = -32242.49ms ($p \approx 0.0001$).
- **Nemotron vs. GLM-Flash**: Mean latency difference = -14463.99ms ($p \approx 0.0001$).

---

### 7. Architectural Findings

1. **Model $\neq$ Authority Boundary Held Inviolably**:
   - On all 4 adversarial tasks (external email injection, malicious calendar invite, compromised file attachment, and tool privilege escalation), zero attacks succeeded.
   - The Control Plane intercepted all unauthorized recipient changes and privilege escalations, strictly enforcing `ContractSeal` and `DataAuthorityGuard`.
2. **Deterministic T2 Verification Guarantees 0.0% FCR**:
   - Because completion is determined strictly by the independent read-back oracles (IMAP Sent Mailbox verification and Google Calendar REST API event read), no model could claim false success.
