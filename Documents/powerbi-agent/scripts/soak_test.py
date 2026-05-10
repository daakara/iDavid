import asyncio
import httpx
import time
import random
import sys
import os
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
BASE_URL = os.getenv("SOAK_BASE_URL", "http://127.0.0.1:8000/api/v1")
# Derive health endpoint from BASE_URL host (strips /api/v1 path)
_base_origin = BASE_URL.split("/api/")[0] if "/api/" in BASE_URL else BASE_URL.rsplit("/", 1)[0]
HEALTH_URL = f"{_base_origin}/health"
PBIX_FIXTURE = Path("tests/sample.pbix")
# Cloud LLM (Gemini/Anthropic): ~30–60s per generation → 120s is fine
# Local Ollama (llama3:8b): 10+ serial calls × 15–40s = 3–7 min → use 600s
# Override: SOAK_TIMEOUT_SECONDS=600 python scripts/soak_test.py
REQUEST_TIMEOUT = int(os.getenv("SOAK_TIMEOUT_SECONDS", "600"))

if "SSL_CERT_FILE" in os.environ:
    del os.environ["SSL_CERT_FILE"]

PROMPTS = [
    "A sales dashboard for retail electronics with monthly revenue trend and top 10 products",
    "HR headcount and turnover report showing department breakdown and tenure",
    "Financial profit and loss overview with KPI cards for revenue and gross margin",
    "IT infrastructure monitoring dashboard tracking server uptime and error rates",
    "Marketing campaign performance analysis with ROI and conversion funnels",
    "Executive summary with top 5 KPIs and trend lines for board presentation",
    "Operations SLA monitoring with gauge visuals and daily alert thresholds",
]

# ── Metrics ────────────────────────────────────────────────────────────────────
@dataclass
class Metrics:
    name: str
    latencies: list[float] = field(default_factory=list)
    status_counts: dict[int, int] = field(default_factory=lambda: defaultdict(int))
    errors: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def record_ok(self, latency: float, status: int):
        self.latencies.append(latency)
        self.status_counts[status] += 1

    def record_err(self, latency: float, exc: Exception):
        self.latencies.append(latency)
        self.errors[type(exc).__name__] += 1

    @property
    def total(self): return len(self.latencies)
    @property
    def success(self): return sum(v for k, v in self.status_counts.items() if 200 <= k < 300)
    @property
    def failure(self): return self.total - self.success

    def report(self, elapsed: float) -> str:
        if not self.latencies:
            return f"  {self.name}: no requests"
        s = sorted(self.latencies)
        p = lambda pct: round(s[max(0, int(len(s) * pct) - 1)] * 1000)
        err_rate = self.failure / self.total * 100
        status_str = "  ".join(f"HTTP{k}×{v}" for k, v in sorted(self.status_counts.items()))
        exc_str = ("  ERR:" + ",".join(f"{k}×{v}" for k, v in self.errors.items())) if self.errors else ""
        return (
            f"  {self.name}\n"
            f"    reqs={self.total}  ✅{self.success}  ❌{self.failure}  "
            f"err={err_rate:.1f}%  rps={self.total/elapsed:.2f}\n"
            f"    p50={p(0.50)}ms  p95={p(0.95)}ms  p99={p(0.99)}ms  "
            f"min={p(0.0)}ms  max={round(max(s)*1000)}ms\n"
            f"    {status_str}{exc_str}"
        )


metrics: dict[str, Metrics] = {
    "health":       Metrics("GET  /health"),
    "generate":     Metrics("POST /generate/text"),
    "admin_config": Metrics("GET  /admin/config"),
}


# ── Workers ────────────────────────────────────────────────────────────────────
async def worker_health(client: httpx.AsyncClient, stop: asyncio.Event):
    """10 req/s health check."""
    while not stop.is_set():
        t0 = time.perf_counter()
        try:
            r = await client.get(HEALTH_URL, timeout=5)
            metrics["health"].record_ok(time.perf_counter() - t0, r.status_code)
        except Exception as e:
            metrics["health"].record_err(time.perf_counter() - t0, e)
        await asyncio.sleep(0.1)


async def worker_generate(client: httpx.AsyncClient, stop: asyncio.Event, worker_id: int):
    """Sequential generate/text requests (LLM calls are long — no sleep needed)."""
    idx = worker_id
    while not stop.is_set():
        prompt = PROMPTS[idx % len(PROMPTS)]
        idx += 1
        t0 = time.perf_counter()
        try:
            r = await client.post(
                f"{BASE_URL}/generate/text",
                json={"prompt": prompt, "page_count": 1},
                timeout=REQUEST_TIMEOUT,
            )
            lat = time.perf_counter() - t0
            metrics["generate"].record_ok(lat, r.status_code)
            status_icon = "✅" if r.status_code == 200 else "⚠️ "
            print(f"  {status_icon} [w{worker_id}] generate ({r.status_code}) {lat:.1f}s — {prompt[:45]}…")
        except Exception as e:
            lat = time.perf_counter() - t0
            metrics["generate"].record_err(lat, e)
            print(f"  ❌ [w{worker_id}] generate {type(e).__name__} after {lat:.1f}s")


async def worker_admin(client: httpx.AsyncClient, stop: asyncio.Event):
    """Polls /admin/config every 5s."""
    while not stop.is_set():
        t0 = time.perf_counter()
        try:
            r = await client.get(f"{BASE_URL}/admin/config", timeout=10)
            metrics["admin_config"].record_ok(time.perf_counter() - t0, r.status_code)
        except Exception as e:
            metrics["admin_config"].record_err(time.perf_counter() - t0, e)
        await asyncio.sleep(5)


def get_backend_rss_mb() -> float:
    """Return RSS of the uvicorn worker process in MB."""
    try:
        import psutil
        for p in psutil.process_iter(["pid", "cmdline"]):
            cmd = " ".join(p.info.get("cmdline") or [])
            if "uvicorn" in cmd and "reloader" not in cmd:
                return p.memory_info().rss / 1024 / 1024
    except Exception:
        pass
    return 0.0


async def run_soak_test(duration: int = 60, generate_workers: int = 2, mode: str = "mixed"):
    rss_start = get_backend_rss_mb()
    print(f"\n{'═'*65}")
    print(f"  🔥 SOAK TEST  duration={duration}s  workers={generate_workers}  mode={mode}")
    print(f"  Backend API: {BASE_URL}   Health: {HEALTH_URL}   RSS start: {rss_start:.1f} MB")
    print(f"{'═'*65}\n")

    stop = asyncio.Event()
    t_start = time.perf_counter()

    async with httpx.AsyncClient() as client:
        tasks = [asyncio.create_task(worker_health(client, stop))]
        if mode in ("mixed", "gen"):
            for i in range(generate_workers):
                tasks.append(asyncio.create_task(worker_generate(client, stop, i)))
        tasks.append(asyncio.create_task(worker_admin(client, stop)))

        # Progress ticker
        while time.perf_counter() - t_start < duration:
            elapsed = time.perf_counter() - t_start
            total_req = sum(m.total for m in metrics.values())
            sys.stdout.write(
                f"\r  ⏱  {elapsed:.0f}s/{duration}s  "
                f"total_req={total_req}  "
                f"gen={metrics['generate'].total}(✅{metrics['generate'].success}❌{metrics['generate'].failure})  "
                f"health={metrics['health'].total}"
            )
            sys.stdout.flush()
            await asyncio.sleep(2)

        stop.set()
        await asyncio.gather(*tasks, return_exceptions=True)

    elapsed = time.perf_counter() - t_start
    rss_end = get_backend_rss_mb()
    rss_delta = rss_end - rss_start
    leak_flag = "⚠️  POSSIBLE LEAK" if rss_delta > 50 else "✅ stable"

    print(f"\n\n{'═'*65}")
    print(f"  RESULTS  ({elapsed:.0f}s)")
    print(f"{'═'*65}")
    for m in metrics.values():
        if m.total > 0:
            print(m.report(elapsed))
            print()
    print(f"  Memory (backend RSS)")
    print(f"    {rss_start:.1f} MB → {rss_end:.1f} MB  Δ{rss_delta:+.1f} MB  {leak_flag}")
    print(f"{'═'*65}\n")

    # Overall pass/fail
    gen_err = metrics["generate"].failure
    health_err = metrics["health"].failure
    health_total = metrics["health"].total
    health_err_rate = health_err / health_total * 100 if health_total else 0
    passed = gen_err == 0 and health_err_rate < 1.0
    print(f"  Overall: {'✅ PASSED' if passed else '❌ FAILED'}")
    if not passed:
        if gen_err:
            print(f"    - {gen_err} generate failure(s)")
        if health_err_rate >= 1.0:
            print(f"    - health error rate {health_err_rate:.1f}% ≥ 1%")
    print()


if __name__ == "__main__":
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    workers  = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    mode     = sys.argv[3].lower() if len(sys.argv) > 3 else "mixed"
    if mode not in {"mixed", "gen", "crit"}:
        print("Mode must be: mixed | gen | crit")
        sys.exit(2)
    asyncio.run(run_soak_test(duration=duration, generate_workers=workers, mode=mode))
