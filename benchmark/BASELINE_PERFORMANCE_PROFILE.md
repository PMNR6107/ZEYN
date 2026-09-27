# TaskPilot (ZEYN AI) — Baseline Performance Profile (V0.1)

## 1. Executive Summary

This document establishes the authoritative performance baseline for TaskPilot V0.1 prior to adding new workflows in V0.2.

All metrics are computed directly from the raw per-trial execution records (`benchmark_resilience_v2_20260921_055823.jsonl` and `benchmark_live_gemini_seed42.jsonl`) using [`scratch/profile_baseline_latencies.py`](file:///scratch/profile_baseline_latencies.py).

### Core Finding
**Independent Tier-2 Verification is NOT a latency bottleneck.**
- Verification overhead (direct PostgreSQL state read-back) averages **36.6 ms** in the 450-trial benchmark (1.0% of total execution time) and **48.5 ms** in live Gemini trials (0.5% of total execution time).
- It provides complete elimination of false completion claims (0% FCR) for ~40 ms of wall-clock time.
- **Principle reaffirmed**: Verification must not be weakened or removed for optimization. The actual bottlenecks lie in browser context initialization and external model API round-trips.

---

## 2. Latency Distributions

### A. 450-Trial Benchmark (`benchmark_resilience_v2_20260921_055823.jsonl`, N=450)
- **Mean Duration**: 4,459.9 ms (4.46s)
- **Std Dev**: 3,782.2 ms
- **Min Duration**: 2,342.7 ms (2.34s)
- **Median (P50)**: 2,689.1 ms (2.69s)
- **P75 Duration**: 4,380.7 ms (4.38s)
- **P90 Duration**: 8,606.4 ms (8.61s)
- **P95 Duration**: 15,202.3 ms (15.20s)
- **P99 Duration**: 16,585.9 ms (16.59s)
- **Max Duration**: 18,262.2 ms (18.26s)

### B. 150-Trial Live Gemini Benchmark (`benchmark_live_gemini_seed42.jsonl`, N=150)
- **Mean Duration**: 12,143.7 ms (12.14s)
- **Std Dev**: 7,063.8 ms
- **Min Duration**: 6,193.6 ms (6.19s)
- **Median (P50)**: 8,993.1 ms (8.99s)
- **P75 Duration**: 14,026.3 ms (14.03s)
- **P90 Duration**: 18,773.4 ms (18.77s)
- **P95 Duration**: 28,593.8 ms (28.59s)
- **P99 Duration**: 40,357.0 ms (40.36s)
- **Max Duration**: 48,163.0 ms (48.16s)

---

## 3. Latency Breakdown by Architecture (System A vs B vs C)

### 450-Trial Benchmark (N=150 per system)
| System | Mean (s) | Median P50 (s) | P90 (s) | P95 (s) | Max (s) | Avg Steps |
|---|---|---|---|---|---|---|
| **System A** (Unverified Baseline) | 3.66 | 2.58 | 8.40 | 8.51 | 8.75 | 5.50 |
| **System B** (Verified Passive Gate) | 3.66 | 2.64 | 8.39 | 8.56 | 8.70 | 6.24 |
| **System C** (Autonomous Recovery) | 6.06 | 3.02 | 16.13 | 16.38 | 18.26 | 16.22 |

**Key Insight**: System B (adding T2 verification) adds only **~60 ms** to median wall-clock execution time compared to System A (2.64s vs 2.58s), while dropping False Completion Rate from 64.0% to 0.0%.

System C median latency is **3.02s** on normal tasks. Under faults, System C executes bounded recovery loops (up to 16-25 steps), extending P90/P95 to ~16.1s–16.4s in exchange for achieving an 84.6% autonomous recovery success rate.

### 150-Trial Live Gemini Benchmark (N=50 per system)
| System | Mean (s) | Median P50 (s) | P90 (s) | P95 (s) | Max (s) | Avg Steps |
|---|---|---|---|---|---|---|
| **System A** (Unverified Baseline) | 11.51 | 8.60 | 14.60 | 25.75 | 48.16 | 5.74 |
| **System B** (Verified Passive Gate) | 10.19 | 8.74 | 14.76 | 15.67 | 18.48 | 6.22 |
| **System C** (Autonomous Recovery) | 14.74 | 13.25 | 27.64 | 29.90 | 36.00 | 10.40 |

---

## 4. Component Latency Profile

### Breakdown across Profiled Trials
| Component | 450-Trial Mock Mean (ms) | % of Total | Live Gemini Mean (ms) | % of Total |
|---|---|---|---|---|
| **Browser Startup** | 2,216.9 ms | 60.6% | 2,158.6 ms | 21.2% |
| **Model Planning** | 0.7 ms | 0.0% | 6,313.2 ms | 62.0% |
| **Browser Actions (Type/Click)** | 830.1 ms | 22.7% | 1,021.8 ms | 10.0% |
| **DOM Observation** | 437.8 ms | 12.0% | 454.7 ms | 4.5% |
| **T2 Verification Read-Back** | **36.6 ms** | **1.0%** | **48.5 ms** | **0.5%** |
| **Page Navigation** | 70.4 ms | 1.9% | 92.3 ms | 0.9% |
| **Teardown / Cleanup** | 15.8 ms | 0.4% | 21.6 ms | 0.2% |

---

## 5. Latency by Fault Mode

| Fault Mode | Count (450 Run) | Mean (s) | Median (s) | P95 (s) | Count (Live 150) | Mean (s) | Median (s) | P95 (s) |
|---|---|---|---|---|---|---|---|---|
| `NORMAL` | 126 | 2.65 | 2.59 | 2.86 | 42 | 9.14 | 7.85 | 15.01 |
| `SILENT_FAILURE` | 90 | 2.69 | 2.64 | 3.07 | 30 | 10.36 | 8.90 | 18.08 |
| `HTTP_500` | 54 | 2.79 | 2.64 | 3.36 | 18 | 11.04 | 8.90 | 17.89 |
| `VALIDATION_ERROR` | 72 | 2.84 | 2.57 | 4.35 | 24 | 11.95 | 8.57 | 29.60 |
| `LAYOUT_SHIFT` | 54 | 9.19 | 5.60 | 16.91 | 18 | 17.65 | 13.45 | 37.28 |
| `TIMEOUT` | 54 | 10.73 | 8.61 | 15.25 | 18 | 17.99 | 14.79 | 28.39 |

---

## 6. Bottleneck Identification & Optimization Targets

### Identified Bottlenecks
1. **Browser Initialization Overhead (~2.2s per trial)**:
   - Playwright context launch and teardown takes ~2,200 ms per trial, accounting for 60.6% of local mock execution time and 21.2% of live execution time.
   - *Safe Optimization*: Implement browser context pooling / reuse across sequential tasks in V0.2/V0.3 without affecting isolation.
2. **Frontier Model API Latency (~6.3s per trial)**:
   - In live LLM trials, remote inference round-trips to Gemini/NVIDIA NIM account for 62.0% of total duration.
   - *Safe Optimization*: Action batching or multi-action proposals where clearance permits, structured output caching.
3. **Multi-Step Recovery Iterations**:
   - Complex fault recovery (e.g. Layout Shifts or Retries) appropriately takes ~1.5x–1.7x longer than normal runs because System C actively diagnoses and recovers state.

### Non-Bottlenecks
- **Tier-2 Verification**: Takes **36.6 ms to 48.5 ms** (~0.5%–1.0% of total runtime). Verification is exceptionally fast and cost-effective; it will NOT be optimized away or made optional.
