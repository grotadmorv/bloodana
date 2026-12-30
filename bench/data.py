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
    out.write("# EOF\n")


if __name__ == "__main__":
    write(sys.stdout, int(time.time()) // STEP * STEP)
