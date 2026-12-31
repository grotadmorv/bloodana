import io
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tarfile
import time
import urllib.request

import data
from targets import PROMETHEUS, PROMETHEUS_IMAGE, Bloodana, Grafana, answers, docker, wait_for

HERE = os.path.dirname(os.path.abspath(__file__))
HOUR_MS = 3_600_000


def spread(values):
    return {"median": round(statistics.median(values), 1), "min": round(min(values), 1), "max": round(max(values), 1)}


def empty_image():
    held = io.BytesIO()
    with tarfile.open(fileobj=held, mode="w") as pack:
        for name in ("lib", "lib64", "bin"):
            link = tarfile.TarInfo(name)
            link.type, link.linkname = tarfile.SYMTYPE, "usr/" + name
            pack.addfile(link)
    return held.getvalue()


def start_prometheus(work):
    if answers(PROMETHEUS + "/-/ready"):
        return
    folder = work + "/prometheus"
    if not os.path.exists(folder + "/tsdb"):
        os.makedirs(folder, exist_ok=True)
        open(folder + "/prometheus.yml", "w").write("global: {}\n")
        with open(folder + "/data.txt", "w") as out:
            data.write(out, int(time.time()) // data.STEP * data.STEP)
        docker("run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "--security-opt", "label=disable", "-v", f"{folder}:/p", "--entrypoint", "promtool", PROMETHEUS_IMAGE,
               "tsdb", "create-blocks-from", "openmetrics", "/p/data.txt", "/p/tsdb")
    docker("rm", "-f", "bench-prometheus", check=False)
    docker("run", "-d", "--name", "bench-prometheus", "--user", f"{os.getuid()}:{os.getgid()}", "--network", "host", "--security-opt", "label=disable", "-v", f"{folder}:/p",
           PROMETHEUS_IMAGE, "--config.file=/p/prometheus.yml", "--storage.tsdb.path=/p/tsdb", "--storage.tsdb.retention.time=30d", "--web.listen-address=127.0.0.1:9490")
    wait_for(PROMETHEUS + "/-/ready")


def window(hours=1):
    end = int(time.time() * 1000) // 60_000 * 60_000
    return end - hours * HOUR_MS, end


def asked():
    text = urllib.request.urlopen(PROMETHEUS + "/metrics").read().decode()
    return sum(float(count) for count in re.findall(r'^prometheus_http_requests_total\{[^}]*handler="/api/v1/query(?:_range)?"[^}]*\} (\S+)', text, re.M))


def node(script, *words):
    return json.loads(subprocess.run(["node", f"{HERE}/{script}", *words], check=True, capture_output=True, text=True).stdout)


def size(target):
    return {"disk_mb": target.disk_mb()}


def start(target):
    return {"start_ms": spread([target.start() * 1000 for _ in range(10)])}


def idle(target):
    target.start()
    target.sign_in()
    time.sleep(30)
    before = target.cpu_seconds()
    time.sleep(60)
    return {"idle_mb": round(target.memory_mb(), 1), "idle_cpu_percent": round((target.cpu_seconds() - before) / 60 * 100, 2)}


def page(target):
    target.start()
    cookie, times = target.sign_in(), window()
    shot = f"{target.work}/{target.name.lower()}.png"
    found = {"bench": node("page.mjs", target.page("bench", *times), cookie, target.ready_for(12, 6), "10", shot)}
    for count in (1, 10, 50):
        found[f"series-{count}"] = node("page.mjs", target.page(f"series-{count}", *times), cookie, target.ready_for(1, 1), "5")
    return {"page": found}


def heavy(target):
    target.start()
    cookie, times = target.sign_in(), window(6)
    before = target.cpu_seconds()
    found = node("page.mjs", target.page("heavy", *times), cookie, target.ready_for(16, 12), "7", f"{target.work}/{target.name.lower()}-heavy.png")
    return {"heavy": {**found, "server_cpu_ms": round((target.cpu_seconds() - before) * 1000 / 18), "memory_mb": round(target.memory_mb(), 1)}}


def load(target):
    target.start()
    cookie, times, found = target.sign_in(), window(), {}
    for users in (1, 8, 32):
        before = target.cpu_seconds()
        one = node("load.mjs", json.dumps({"requests": target.refresh(cookie, *times), "users": users, "seconds": 20}))
        one["cpu_ms_each"] = round((target.cpu_seconds() - before) * 1000 / max(one["refreshes"], 1), 1)
        one["memory_mb"] = round(target.memory_mb(), 1)
        found[str(users)] = one
    return {"load": found}


def crowd(target):
    target.room = ["--cpus", "4", "--memory", "8g", "--ulimit", "nofile=65536:65536"]
    target.start()
    cookie, times, found = target.sign_in(), window(), {}
    time.sleep(5)
    for users in (50, 100, 250, 500, 1000):
        before, began, peak = target.cpu_seconds(), time.perf_counter(), 0
        job = json.dumps({"requests": target.refresh(cookie, *times), "users": users, "seconds": 40, "every": 10_000})
        with subprocess.Popen(["node", f"{HERE}/load.mjs", job], stdout=subprocess.PIPE, text=True) as run:
            while run.poll() is None:
                peak = max(peak, target.memory_mb())
                time.sleep(0.5)
            one = json.loads(run.stdout.read())
        spent = target.cpu_seconds() - before
        one.update(peak_mb=round(peak, 1), cpu_percent=round(spent / (time.perf_counter() - began) * 100, 1), cpu_ms_each=round(spent * 1000 / max(one["refreshes"], 1), 1), asked_per_second=users / 10)
        found[str(users)] = one
    return {"crowd": found}


def limit(target):
    target.room = ["--cpus", "4", "--memory", "8g", "--ulimit", "nofile=65536:65536"]
    target.start()
    cookie, times, tries, held, users = target.sign_in(), window(), [], 0, 200
    time.sleep(5)
    while users <= 1000:
        job = json.dumps({"requests": target.refresh(cookie, *times), "users": users, "seconds": 30, "every": 10_000})
        one = {"users": users, **node("load.mjs", job)}
        tries.append(one)
        if one["failed"] == 0 and one["p95"] < 1000:
            held, users = users, users + 25
        elif len(tries) > 1 and tries[-2]["users"] == users:
            break
        time.sleep(5)
    return {"limit": {"held": held, "tries": tries}}


def small(target):
    target.room = ["--cpus", "4", "--memory", "1g", "--memory-swap", "1g", "--ulimit", "nofile=65536:65536"]
    target.start()
    cookie, times, points = target.sign_in(), window(), []
    time.sleep(5)
    folder = target.group()
    job = json.dumps({"requests": target.refresh(cookie, *times), "users": 500, "seconds": 40, "every": 10_000, "trace": True})
    with subprocess.Popen(["node", f"{HERE}/load.mjs", job], stdout=subprocess.PIPE, text=True) as run:
        began = time.perf_counter()
        while run.poll() is None:
            try:
                points.append([round(time.perf_counter() - began, 2), round(int(open(folder + "/memory.current").read()) / 1048576, 1)])
            except OSError:
                break
            time.sleep(0.1)
        one = json.loads(run.stdout.read())
    state = json.loads(docker("inspect", target.box, "--format", "{{json .State}}"))
    return {"small": {**one, "memory": points, "running": state["Running"], "killed": state["OOMKilled"], "exit": state["ExitCode"]}}


def alerts(target):
    target.start()
    target.sign_in()
    found, made = {}, 0
    for count in (10, 100, 1000):
        target.add_rules(made, count)
        made = count
        time.sleep(25)
        cpu, queries = target.cpu_seconds(), asked()
        time.sleep(60)
        found[str(count)] = {"cpu_percent": round((target.cpu_seconds() - cpu) / 60 * 100, 1), "checks_per_minute": round(asked() - queries), "expected": count * 6, "memory_mb": round(target.memory_mb(), 1)}
    return {"alerts": found}


STEPS = {step.__name__: step for step in (size, start, idle, page, heavy, load, crowd, limit, small, alerts)}


def machine():
    model = re.search(r"model name\s*: (.*)", open("/proc/cpuinfo").read())
    memory = int(re.search(r"MemTotal:\s+(\d+)", open("/proc/meminfo").read()).group(1)) // 1048576
    return {"cpu": model.group(1) if model else platform.processor(), "cores": os.cpu_count(), "memory_gb": memory, "kernel": platform.release(), "load_before": os.getloadavg()[0]}


def main():
    binary, work, *names = sys.argv[1:]
    work = os.path.abspath(work)
    os.makedirs(work, exist_ok=True)
    if not docker("images", "-q", "bench-empty"):
        subprocess.run(["docker", "import", "-", "bench-empty"], input=empty_image(), check=True, capture_output=True)
    path = work + "/results.json"
    results = json.load(open(path)) if os.path.exists(path) else {}
    start_prometheus(work)
    for name in names or STEPS:
        for target in (Grafana(work), Bloodana(work, binary)):
            began = time.perf_counter()
            results.setdefault("machine", {})[f"{target.name} {name}"] = machine()
            found = STEPS[name](target)
            results.setdefault(target.name, {}).update(found)
            json.dump(results, open(path, "w"), indent=1)
            target.stop()
            print(f"{name} {target.name} {time.perf_counter() - began:.0f} s {json.dumps(found)}", flush=True)


main()
