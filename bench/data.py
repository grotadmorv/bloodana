import math
import random
import sys
import time

STEP = 15
PAST = 6 * 3600
AHEAD = 12 * 3600


def write(out, now):
    random.seed(7)
    start, end = now - PAST, now + AHEAD
    out.write("# TYPE bench_load gauge\n")
    for series in range(50):
        phase, base, noise = random.random() * 6.28, random.uniform(20, 60), 0.0
        labels = f'node="node-{series:02d}",zone="{"abcde"[series % 5]}"'
        for at in range(start, end, STEP):
            noise = noise * 0.9 + random.uniform(-2, 2)
            out.write(f"bench_load{{{labels}}} {base + 15 * math.sin(at / 1800 + phase) + noise:.3f} {at}\n")
    out.write("# TYPE bench_requests counter\n")
    for series in range(20):
        total, rate = 0.0, random.uniform(5, 80)
        labels = f'route="/r{series % 10}",code="{"200" if series < 10 else "500"}"'
        for at in range(start, end, STEP):
            total += max(0.0, rate * STEP * (1 + 0.5 * math.sin(at / 900 + series)))
            out.write(f"bench_requests_total{{{labels}}} {total:.0f} {at}\n")
    shop(out, now - 7 * 3600, now + 4 * 3600)
    out.write("# EOF\n")


def shop(out, start, end):
    limits = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, math.inf)
    for number in range(200):
        service, base, rate, phase = f"service-{number % 20:02d}", random.uniform(0.02, 0.4), random.uniform(5, 60), random.random() * 6.28
        labels, buckets, codes, lines = f'service="{service}",pod="{service}-{number // 20}"', [0.0] * len(limits), [0.0] * 3, [[] for _ in range(len(limits) + 3)]
        for at in range(start, end, STEP):
            calls = rate * STEP * (1 + 0.5 * math.sin(at / 2400 + phase)) * random.uniform(0.8, 1.2)
            slow = base * (1 + 0.6 * math.sin(at / 1500 + phase)) * random.uniform(0.85, 1.15)
            for i, limit in enumerate(limits):
                buckets[i] += calls * (1 - math.exp(-((limit / slow) ** 1.4)))
                lines[i].append(f"{buckets[i]:.1f} {at}")
            bad = 0.01 + 0.03 * max(0.0, math.sin(at / 1100 + phase))
            for i, share in enumerate((1 - bad - 0.02, 0.02, bad)):
                codes[i] += calls * share
                lines[len(limits) + i].append(f"{codes[i]:.1f} {at}")
        for i, limit in enumerate(limits):
            name = f'http_latency_seconds_bucket{{{labels},le="{"+Inf" if limit == math.inf else limit}"}} '
            out.write("".join(name + line + "\n" for line in lines[i]))
        for i, code in enumerate(("200", "404", "500")):
            name = f'http_requests_total{{{labels},code="{code}"}} '
            out.write("".join(name + line + "\n" for line in lines[len(limits) + i]))


if __name__ == "__main__":
    write(sys.stdout, int(time.time()) // STEP * STEP)
