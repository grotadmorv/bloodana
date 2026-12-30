SOURCE = {"type": "prometheus", "uid": "bench"}

GRAPHS = [
    ("Load, 10 nodes", 'bench_load{zone="a"}', "{{node}}"),
    ("Load by zone", "avg by (zone) (bench_load)", "{{zone}}"),
    ("Requests by route", "sum by (route) (rate(bench_requests_total[5m]))", "{{route}}"),
    ("Requests by code", "sum by (code) (rate(bench_requests_total[5m]))", "{{code}}"),
    ("Load, zone b", 'bench_load{zone="b"}', "{{node}}"),
    ("Load, 50 nodes", "bench_load", "{{node}}"),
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


def boards():
    counts = {1: 'bench_load{node="node-00"}', 10: 'bench_load{zone="a"}', 50: "bench_load"}
    alone = [board(f"series-{n}", [panel(1, f"{n} series", "timeseries", query, "{{node}}", (0, 0, 24, 14))]) for n, query in counts.items()]
    return [reference(), *alone]
