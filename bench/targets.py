import base64
import html
import http.cookiejar
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

from board import boards

GRAFANA_IMAGE = "grafana/grafana:13.4.1"
PROMETHEUS_IMAGE = "prom/prometheus:latest"
PROMETHEUS = "http://127.0.0.1:9490"
LIMITS = ["--cpus", "2", "--memory", "1g", "--network", "host", "--security-opt", "label=disable"]


def docker(*words, check=True):
    return subprocess.run(["docker", *words], check=check, capture_output=True, text=True).stdout.strip()


def answers(url):
    try:
        with urllib.request.urlopen(url, timeout=2) as answer:
            return answer.status == 200
    except OSError:
        return False


def wait_for(url, seconds=90):
    began = time.perf_counter()
    while not answers(url):
        if time.perf_counter() - began > seconds:
            raise SystemExit(f"{url} does not answer")
        time.sleep(0.005)


class Target:
    def __init__(self, work):
        self.work = work
        self.box = f"bench-{self.name.lower()}"

    def start(self):
        self.stop()
        self.prepare()
        began = time.perf_counter()
        docker("run", "-d", "--name", self.box, *LIMITS, *self.options())
        wait_for(self.base + self.health)
        return time.perf_counter() - began

    def stop(self):
        docker("rm", "-f", self.box, check=False)

    def group(self):
        number = docker("inspect", self.box, "--format", "{{.State.Pid}}")
        path = open(f"/proc/{number}/cgroup").read().strip().split("::")[-1]
        return "/sys/fs/cgroup" + path

    def cpu_seconds(self):
        stat = dict(line.split() for line in open(self.group() + "/cpu.stat"))
        return int(stat["usage_usec"]) / 1e6

    def memory_mb(self):
        stat = dict(line.split() for line in open(self.group() + "/memory.stat"))
        return (int(open(self.group() + "/memory.current").read()) - int(stat["inactive_file"])) / 1048576


class Grafana(Target):
    name = "Grafana"
    base = "http://127.0.0.1:3400"
    health = "/api/health"
    ready = """document.querySelectorAll('[data-testid^="data-testid Panel header"]').length >= PANELS
        && document.querySelectorAll('.uplot canvas').length >= GRAPHS && !document.querySelector('[aria-label="Panel loading bar"]')
        && [...document.querySelectorAll('[data-testid^="data-testid Panel header"]')].filter((one) => /Zone|Peak/.test(one.textContent)).every((one) => /[0-9]/.test(one.textContent.replace(/Zone .|Peak/, '')))"""

    def prepare(self):
        shutil.rmtree(self.work + "/grafana", ignore_errors=True)
        for folder in ("datasources", "dashboards"):
            os.makedirs(f"{self.work}/grafana/{folder}")
        source = {"name": "Bench", "type": "prometheus", "uid": "bench", "access": "proxy", "url": PROMETHEUS, "isDefault": True, "jsonData": {"timeInterval": "15s"}}
        json.dump({"apiVersion": 1, "datasources": [source]}, open(self.work + "/grafana/datasources/bench.yaml", "w"))
        provider = {"name": "bench", "type": "file", "options": {"path": "/etc/grafana/provisioning/dashboards"}}
        json.dump({"apiVersion": 1, "providers": [provider]}, open(self.work + "/grafana/dashboards/bench.yaml", "w"))
        for one in boards():
            json.dump(one, open(f"{self.work}/grafana/dashboards/{one['uid']}.json", "w"))

    def options(self):
        settings = {
            "GF_SERVER_HTTP_PORT": "3400", "GF_SERVER_HTTP_ADDR": "127.0.0.1", "GF_AUTH_ANONYMOUS_ENABLED": "true", "GF_ANALYTICS_REPORTING_ENABLED": "false",
            "GF_ANALYTICS_CHECK_FOR_UPDATES": "false", "GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES": "false", "GF_NEWS_NEWS_FEED_ENABLED": "false",
        }
        words = [word for name, value in settings.items() for word in ("-e", f"{name}={value}")]
        return [*words, "-v", f"{self.work}/grafana:/etc/grafana/provisioning:ro", GRAFANA_IMAGE]

    def sign_in(self):
        wait_for(self.base + "/api/dashboards/uid/bench")
        return ""

    def page(self, uid, start, end):
        return f"{self.base}/d/{uid}/{uid}?orgId=1&from={start}&to={end}&timezone=utc&kiosk"

    def ready_for(self, panels, graphs):
        return self.ready.replace("PANELS", str(panels)).replace("GRAPHS", str(graphs))

    def refresh(self, cookie, start, end):
        calls = []
        for panel in boards()[0]["panels"]:
            points = 760 if panel["type"] == "timeseries" else 240
            query = {**panel["targets"][0], "range": True, "instant": False, "intervalMs": 15000, "maxDataPoints": points, "datasourceId": 1}
            body = json.dumps({"queries": [query], "from": str(start), "to": str(end)})
            calls.append({"url": self.base + "/api/ds/query?ds_type=prometheus", "method": "POST", "headers": {"Content-Type": "application/json"}, "body": body})
        return calls

    def call(self, path, body):
        key = base64.b64encode(b"admin:admin").decode()
        headers = {"Content-Type": "application/json", "Authorization": "Basic " + key, "X-Disable-Provenance": "true"}
        with urllib.request.urlopen(urllib.request.Request(self.base + path, json.dumps(body).encode(), headers), timeout=60) as answer:
            return json.load(answer)

    def add_rules(self, first, last):
        if first == 0:
            self.call("/api/folders", {"uid": "bench", "title": "Bench rules"})
        for number in range(first, last):
            ask = {"refId": "A", "queryType": "", "relativeTimeRange": {"from": 300, "to": 0}, "datasourceUid": "bench",
                   "model": {"refId": "A", "expr": f'bench_load{{node="node-{number % 50:02d}"}}', "range": True, "instant": False, "intervalMs": 15000, "maxDataPoints": 100}}
            last_value = {"refId": "B", "datasourceUid": "__expr__", "model": {"refId": "B", "type": "reduce", "reducer": "last", "expression": "A"}}
            limit = {"refId": "C", "datasourceUid": "__expr__", "model": {"refId": "C", "type": "threshold", "expression": "B", "conditions": [{"evaluator": {"type": "gt", "params": [1000]}}]}}
            self.call("/api/v1/provisioning/alert-rules", {"title": f"Rule {number}", "ruleGroup": f"group-{number // 10}", "folderUID": "bench", "orgID": 1,
                      "condition": "C", "for": "0s", "noDataState": "OK", "execErrState": "Error", "data": [ask, last_value, limit]})
        for group in range(first // 10, last // 10):
            path = f"/api/v1/provisioning/folder/bench/rule-groups/group-{group}"
            key = base64.b64encode(b"admin:admin").decode()
            headers = {"Content-Type": "application/json", "Authorization": "Basic " + key, "X-Disable-Provenance": "true"}
            with urllib.request.urlopen(urllib.request.Request(self.base + path, headers=headers)) as answer:
                body = json.load(answer)
            body["interval"] = 10
            urllib.request.urlopen(urllib.request.Request(self.base + path, json.dumps(body).encode(), headers, method="PUT")).read()

    def disk_mb(self):
        found = subprocess.run(["docker", "run", "--rm", "--entrypoint", "du", GRAFANA_IMAGE, "-sxm", "/"], capture_output=True, text=True).stdout
        return int(found.split()[0])


class Bloodana(Target):
    name = "Bloodana"
    base = "http://127.0.0.1:3500"
    health = "/login"
    ready = "document.readyState === 'complete' && document.querySelectorAll('section.panel').length >= PANELS && document.querySelectorAll('.canvas svg').length >= GRAPHS"

    def __init__(self, work, binary):
        super().__init__(work)
        self.binary = os.path.abspath(binary)

    def prepare(self):
        shutil.rmtree(self.work + "/bloodana", ignore_errors=True)
        os.makedirs(self.work + "/bloodana")

    def options(self):
        host = [word for folder in ("/usr", "/etc/ssl", "/etc/pki") if os.path.exists(folder) for word in ("-v", f"{folder}:{folder}:ro")]
        return [*host, "-v", f"{self.binary}:/bloodana:ro", "-v", f"{self.work}/bloodana:/data", "--user", f"{os.getuid()}:{os.getgid()}",
                "bench-empty", "/bloodana", "--port", "3500", "--data", "/data/store"]

    def open(self, path, fields=None):
        data = None
        if fields is not None:
            data = urllib.parse.urlencode({"token": self.token, **fields}).encode()
        try:
            with self.web.open(urllib.request.Request(self.base + path, data, {"Origin": self.base}), timeout=60) as answer:
                text, url = answer.read().decode(), answer.url
        except urllib.error.HTTPError as error:
            raise SystemExit(f"{path}: {error.code} " + re.sub(r"<[^>]+>|\s+", " ", error.read().decode())[-600:])
        found = re.search(r"name=['\"]token['\"] value=['\"]([^'\"]*)", text)
        if found:
            self.token = html.unescape(found.group(1))
        return url, text

    def sign_in(self):
        log = subprocess.run(["docker", "logs", self.box], capture_output=True, text=True)
        password = re.search(r"^    Password  (\S+)$", log.stdout + log.stderr, re.M).group(1)
        self.jar = http.cookiejar.CookieJar()
        self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.open("/login")
        self.open("/login", {"login": "admin", "password": password, "next": "/"})
        self.open("/connections/new?kind=prometheus")
        self.open("/connections", {"uid": "", "kind": "prometheus", "name": "Bench", "url": PROMETHEUS, "scrape": "15s"})
        for one in boards():
            self.bring(one)
        return "; ".join(f"{cookie.name}={cookie.value}" for cookie in self.jar)

    def bring(self, one):
        text = json.dumps(one)
        self.open("/import")
        page = self.open("/import/review", {"json": text})[1]
        fields = {name: html.unescape(value) for name, value in re.findall(r"<input[^>]*name='([^']+)'[^>]*value='([^']*)'", page)}
        fields.pop("token", None)
        for name, body in re.findall(r"<select[^>]*name='([^']+)'[^>]*>(.*?)</select>", page, re.S):
            options = re.findall(r"<option value='([^']*)'\s*(selected)?\s*>([^<]*)", body)
            chosen = [value for value, _, label in options if label.startswith("Bench") and name != "folder"] or [value for value, mark, _ in options if mark] or [""]
            fields[name] = chosen[0]
            if any(label.startswith("Bench") for _, _, label in options):
                self.source = chosen[0]
        self.open("/import", {**fields, "json": text})

    def page(self, uid, start, end):
        return f"{self.base}/d/{uid}?from={start}&to={end}"

    def ready_for(self, panels, graphs):
        return self.ready.replace("PANELS", str(panels)).replace("GRAPHS", str(graphs))

    def refresh(self, cookie, start, end):
        return [{"url": self.page("bench", start, end), "headers": {"Cookie": cookie, "Accept-Encoding": "gzip"}}]

    def add_rules(self, first, last):
        self.open("/alerts/new")
        for number in range(first, last):
            self.open("/alerts/rules", {
                "name": f"Rule {number}", "folder": "", "group": f"group-{number // 10}", "every": "10s", "pending": "0", "look_back": "5m", "condition": "C", "q": "3",
                "q0.ref": "A", "q0.kind": "query", "q0.source": self.source, "q0.text": f'bench_load{{node="node-{number % 50:02d}"}}', "q1.ref": "B", "q1.kind": "reduce",
                "q1.input": "A", "q1.reducer": "last", "q2.ref": "C", "q2.kind": "threshold", "q2.input": "B", "q2.test": "above", "q2.limit": "1000", "labels": "", "summary": "",
                "step": "save"})

    def disk_mb(self):
        return round(os.path.getsize(self.binary) / 1048576, 1)
