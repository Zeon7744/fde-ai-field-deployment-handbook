"""Synthetic capacity calculations; no model provider, GPU, network, or prices required."""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics


def kv_bytes(*, layers, kv_heads, head_dim, bytes_per_element, tokens, sequences):
    values = (layers, kv_heads, head_dim, bytes_per_element, tokens, sequences)
    if any(type(v) is not int or v <= 0 for v in values):
        raise ValueError("KV dimensions must be positive integers")
    return 2 * layers * kv_heads * head_dim * bytes_per_element * tokens * sequences


def expected_cost(*, calls, input_tokens, output_tokens, cached_fraction,
                  input_price, cached_price, output_price, attempt_factor=1.0):
    """Prices use the same currency per million tokens; all prices are caller inputs."""
    if any(not math.isfinite(x) or x < 0 for x in
           (calls, input_tokens, output_tokens, input_price, cached_price, output_price)):
        raise ValueError("Amounts must be finite and nonnegative")
    if not 0 <= cached_fraction <= 1 or not math.isfinite(attempt_factor) or attempt_factor < 1:
        raise ValueError("Invalid cache fraction or attempt factor")
    unit = (input_tokens * (1-cached_fraction) * input_price
            + input_tokens * cached_fraction * cached_price
            + output_tokens * output_price) / 1_000_000
    return calls * unit * attempt_factor


def simulate_mm1(utilization, *, service_mean=0.5, requests=200_000, warmup=10_000, seed=42):
    """FCFS, one server, independent Poisson arrivals/exponential service, infinite buffer."""
    if not 0 < utilization < 1 or service_mean <= 0 or not math.isfinite(service_mean):
        raise ValueError("Require 0 < utilization < 1 and positive finite service_mean")
    if type(requests) is not int or requests < 100 or type(warmup) is not int or warmup < 0:
        raise ValueError("Require at least 100 requests and nonnegative integer warmup")
    rng = random.Random(seed)
    arrival_rate = utilization / service_mean
    now = available = 0.0
    latencies, waits = [], []
    for index in range(requests + warmup):
        now += rng.expovariate(arrival_rate)
        service = rng.expovariate(1 / service_mean)
        start = max(now, available)
        available = start + service
        if index >= warmup:
            waits.append(start - now)
            latencies.append(available - now)
    ordered = sorted(latencies)
    denominator = (1/service_mean) - arrival_rate
    return {
        "utilization": utilization, "arrival_rate_per_second": arrival_rate,
        "mean_response_seconds": statistics.fmean(latencies),
        "mean_wait_seconds": statistics.fmean(waits),
        "p95_response_seconds": ordered[math.ceil(0.95 * len(ordered))-1],
        "theory_mean_seconds": 1 / denominator,
        "theory_p95_seconds": -math.log(0.05) / denominator,
        "requests": requests, "warmup": warmup, "seed": seed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=int, default=200_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    result = {
        "warning": "Synthetic M/M/1 illustration, not an LLM throughput benchmark.",
        "queues": [simulate_mm1(rho, requests=args.requests, seed=args.seed)
                   for rho in (0.4, 0.7, 0.85, 0.95)],
        "kv_example": {
            "architecture": {"layers": 32, "kv_heads": 8, "head_dim": 128,
                             "bytes_per_element": 2, "tokens": 8192, "sequences": 16},
            "bytes": kv_bytes(layers=32, kv_heads=8, head_dim=128, bytes_per_element=2,
                              tokens=8192, sequences=16),
            "gib": kv_bytes(layers=32, kv_heads=8, head_dim=128, bytes_per_element=2,
                            tokens=8192, sequences=16) / 2**30,
            "excludes": "Weights, activations, workspace, fragmentation, and runtime overhead",
        },
        "fictional_cost_example": {
            "currency": "arbitrary units; input=3, cached=0.3, output=12 per million tokens",
            "million_tasks_before_retries": expected_cost(
                calls=1_000_000, input_tokens=2400, output_tokens=400, cached_fraction=0.4,
                input_price=3, cached_price=0.3, output_price=12),
        },
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
