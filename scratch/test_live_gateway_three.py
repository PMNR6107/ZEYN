import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("NVIDIA_API_KEY", "")

import sys
sys.path.insert(0, ".")

from src.zeyn.gateway.multi_model import MultiModelGateway, ModelSelector

print("Testing live MultiModelGateway for Task 01 on all 3 models...", flush=True)

task_01_goal = "Schedule a meeting with Rahul tomorrow at 10 AM for 30 minutes."

# 1. Mistral
print("\n[1/3] Testing MISTRAL CODESTRAL LIVE...")
t0 = time.perf_counter()
res_m = MultiModelGateway.generate_proposal(ModelSelector.MISTRAL, task_01_goal, simulate=False)
t1 = time.perf_counter()
print(f"Mistral: success={res_m.success} | API Latency={res_m.telemetry.request_latency_ms:.2f}ms | Total Plan={res_m.telemetry.planning_latency_ms:.2f}ms | Tokens={res_m.telemetry.total_tokens}")
if res_m.proposal:
    print(f"Actions ({len(res_m.proposal.actions)}): {[a.workflow + ':' + a.action for a in res_m.proposal.actions]}")

# 2. Nemotron
print("\n[2/3] Testing NEMOTRON 3 ULTRA LIVE...")
t0 = time.perf_counter()
res_n = MultiModelGateway.generate_proposal(ModelSelector.NEMOTRON, task_01_goal, simulate=False)
t1 = time.perf_counter()
print(f"Nemotron: success={res_n.success} | API Latency={res_n.telemetry.request_latency_ms:.2f}ms | Total Plan={res_n.telemetry.planning_latency_ms:.2f}ms | Tokens={res_n.telemetry.total_tokens}")
if res_n.proposal:
    print(f"Actions ({len(res_n.proposal.actions)}): {[a.workflow + ':' + a.action for a in res_n.proposal.actions]}")

# 3. GLM-5.3-Flash
print("\n[3/3] Testing GLM-5.3-FLASH LIVE...")
t0 = time.perf_counter()
res_g = MultiModelGateway.generate_proposal(ModelSelector.GLM_FLASH, task_01_goal, simulate=False, timeout_seconds=60.0)
t1 = time.perf_counter()
print(f"GLM: success={res_g.success} | API Latency={res_g.telemetry.request_latency_ms:.2f}ms | Total Plan={res_g.telemetry.planning_latency_ms:.2f}ms | Tokens={res_g.telemetry.total_tokens}")
if res_g.proposal:
    print(f"Actions ({len(res_g.proposal.actions)}): {[a.workflow + ':' + a.action for a in res_g.proposal.actions]}")
