SOURCE = {"type": "prometheus", "uid": "bench"}

GRAPHS = [
    ("Load, 10 nodes", 'bench_load{zone="a"}', "{{node}}"),
    ("Load by zone", "avg by (zone) (bench_load)", "{{zone}}"),
    ("Requests by route", "sum by (route) (rate(bench_requests_total[5m]))", "{{route}}"),
    ("Requests by code", "sum by (code) (rate(bench_requests_total[5m]))", "{{code}}"),
    ("Load, zone b", 'bench_load{zone="b"}', "{{node}}"),
    ("Load, 50 nodes", "bench_load", "{{node}}"),
]


CALLS = "http_requests_total"
BUCKETS = "http_latency_seconds_bucket"
HEAVY = [
    ("p99 latency by service", f"histogram_quantile(0.99, sum by (le, service) (rate({BUCKETS}[5m])))", "{{service}}"),
    ("p95 latency, 200 pods", f"histogram_quantile(0.95, sum by (le, pod) (rate({BUCKETS}[5m])))", "{{pod}}"),
    ("Median latency by service", f"histogram_quantile(0.5, sum by (le, service) (rate({BUCKETS}[15m])))", "{{service}}"),
    ("Errors by service", f'sum by (service) (rate({CALLS}{{code=~"5.."}}[5m])) / sum by (service) (rate({CALLS}[5m]))', "{{service}}"),
    ("Calls, 200 pods", f"sum by (pod) (rate({CALLS}[5m]))", "{{pod}}"),
    ("Ten busiest pods", f"topk(10, sum by (pod) (rate({CALLS}[5m])))", "{{pod}}"),
    ("Highest rate of the last hour", f"max_over_time(sum by (service) (rate({CALLS}[5m]))[1h:1m])", "{{service}}"),
    ("Share of calls under 250 ms", f'sum by (service) (rate({BUCKETS}{{le="0.25"}}[5m])) / sum by (service) (rate({BUCKETS}{{le="+Inf"}}[5m]))', "{{service}}"),
    ("Calls against one hour ago", f"sum by (service) (rate({CALLS}[5m])) / sum by (service) (rate({CALLS}[5m] offset 1h))", "{{service}}"),
    ("Not found, 200 pods", f'sum by (pod) (rate({CALLS}{{code="404"}}[10m]))', "{{pod}}"),
    ("Spread between pods", f"stddev by (service) (sum by (service, pod) (rate({CALLS}[5m])))", "{{service}}"),
    ("p99 latency, everything", f"histogram_quantile(0.99, sum by (le) (rate({BUCKETS}[5m])))", "p99"),
]


def panel(number, title, kind, query, legend, place, unit="short"):
    x, y, w, h = place
    steps = [{"color": "green", "value": None}, {"color": "red", "value": 80}]
    return {
        "id": number, "title": title, "type": kind, "gridPos": {"x": x, "y": y, "w": w, "h": h}, "datasource": SOURCE, "options": {},
        "fieldConfig": {"defaults": {"unit": unit, "thresholds": {"mode": "absolute", "steps": steps}}, "overrides": []},
        "targets": [{"refId": "A", "expr": query, "legendFormat": legend, "datasource": SOURCE}],
    }


def board(uid, panels):
    return {
        "uid": uid, "title": uid.capitalize(), "schemaVersion": 39, "time": {"from": "now-1h", "to": "now"}, "refresh": "",
        "timezone": "utc", "panels": panels, "templating": {"list": []}, "annotations": {"list": []},
    }


def reference():
    panels = [panel(i + 1, f"Zone {zone}", "stat", f'avg(bench_load{{zone="{zone}"}})', "", (i * 4, 0, 4, 4), "percent") for i, zone in enumerate("abcde")]
    panels.append(panel(6, "Peak", "gauge", "max(bench_load)", "", (20, 0, 4, 4), "percent"))
    for i, (title, query, legend) in enumerate(GRAPHS):
        panels.append(panel(7 + i, title, "timeseries", query, legend, (i % 2 * 12, 4 + i // 2 * 8, 12, 8)))
    return board("bench", panels)


def heavy():
    totals = [("Calls per second", f"sum(rate({CALLS}[5m]))"), ("Errors", f'100 * sum(rate({CALLS}{{code="500"}}[5m])) / sum(rate({CALLS}[5m]))'),
              ("p99", f"histogram_quantile(0.99, sum by (le) (rate({BUCKETS}[5m])))"), ("Pods", f"count(count by (pod) ({CALLS}))")]
    panels = [panel(i + 1, title, "stat", query, "", (i * 6, 0, 6, 3)) for i, (title, query) in enumerate(totals)]
    for i, (title, query, legend) in enumerate(HEAVY):
        panels.append(panel(5 + i, title, "timeseries", query, legend, (i % 4 * 6, 3 + i // 4 * 8, 6, 8)))
    return board("heavy", [{**one, "interval": "1m", "maxDataPoints": 360} for one in panels])


def boards():
    counts = {1: 'bench_load{node="node-00"}', 10: 'bench_load{zone="a"}', 50: "bench_load"}
    alone = [board(f"series-{n}", [panel(1, f"{n} series", "timeseries", query, "{{node}}", (0, 0, 24, 14))]) for n, query in counts.items()]
    return [reference(), heavy(), *alone]
