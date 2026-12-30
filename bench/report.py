import json
import sys

PAGES = {"bench": "12 panels, 87 curves", "series-1": "1 curve", "series-10": "10 curves", "series-50": "50 curves"}


def show(value, digits=0):
    return f"{value:,.{digits}f}"


def ratio(grafana, bloodana, more_is_better=False):
    ours, theirs = (bloodana, grafana) if more_is_better else (grafana, bloodana)
    if not theirs or not ours:
        return "-"
    times = ours / theirs
    if 0.95 < times < 1.05:
        return "same"
    return f"Bloodana {times:.1f}×" if times > 1 else f"Grafana {1 / times:.1f}×"


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(row) + " |" for row in rows])


def compared(name, grafana, bloodana, unit="", digits=0, more=False):
    return [name, show(grafana, digits) + unit, show(bloodana, digits) + unit, ratio(grafana, bloodana, more)]


def ranged(name, grafana, bloodana, unit):
    cell = lambda one: f"{show(one['median'])}{unit} ({show(one['min'])} to {show(one['max'])})"
    return [name, cell(grafana), cell(bloodana), ratio(grafana["median"], bloodana["median"])]


def sections(results):
    g, b, head = results["Grafana"], results["Bloodana"], ["", "Grafana 13.4.1", "Bloodana", "Better"]
    yield "Size and rest", table(head, [
        compared("On disk", g["disk_mb"], b["disk_mb"], " MB"),
        ranged("First start, until it answers", g["start_ms"], b["start_ms"], " ms"),
        compared("Memory at rest", g["idle_mb"], b["idle_mb"], " MB"),
        compared("CPU at rest, share of one core", g["idle_cpu_percent"], b["idle_cpu_percent"], " %", 2),
    ])
    rows = []
    for page, about in PAGES.items():
        for visit, words in (("cold", "first visit"), ("warm", "returning")):
            rows.append(ranged(f"{about}, {words}", g["page"][page][visit]["ready_ms"], b["page"][page][visit]["ready_ms"], " ms"))
    yield "Opening a dashboard in Chrome", table(head, rows)
    first, last = g["page"]["bench"], b["page"]["bench"]
    names = [("kb", "Transferred", " KB", 0), ("requests", "Requests", "", 0), ("cpu_ms", "Browser CPU", " ms", 0), ("heap_mb", "JavaScript memory", " MB", 1), ("nodes", "Page nodes", "", 0)]
    yield "What the browser pays for the 12 panels", table(head, [
        compared(f"{name}, {words}", first[visit][key]["median"], last[visit][key]["median"], unit, digits)
        for key, name, unit, digits in names for visit, words in (("cold", "first visit"), ("warm", "returning"))])
    rows = []
    for users in g["load"]:
        one, two, who = g["load"][users], b["load"][users], f"{users} at once"
        rows += [compared(f"{who}: dashboards per second", one["per_second"], two["per_second"], "", 1, True), compared(f"{who}: median wait", one["p50"], two["p50"], " ms"),
                 compared(f"{who}: 95 % wait less than", one["p95"], two["p95"], " ms"), compared(f"{who}: 99 % wait less than", one["p99"], two["p99"], " ms"),
                 compared(f"{who}: server CPU per dashboard", one["cpu_ms_each"], two["cpu_ms_each"], " ms"), compared(f"{who}: memory", one["memory_mb"], two["memory_mb"], " MB")]
    yield "Refreshing the 12 panels under load", table(head, rows)
    rows = []
    for count in g["alerts"]:
        one, two = g["alerts"][count], b["alerts"][count]
        rows += [compared(f"{int(count):,} rules: CPU, share of one core", one["cpu_percent"], two["cpu_percent"], " %", 1), compared(f"{int(count):,} rules: memory", one["memory_mb"], two["memory_mb"], " MB"),
                 [f"{int(count):,} rules: checks per minute, {one['expected']:,} expected", show(one["checks_per_minute"]), show(two["checks_per_minute"]), ""]]
    yield "Alert rules checked every 10 seconds", table(head, rows)


def main():
    results = json.load(open(sys.argv[1]))
    for title, body in sections(results):
        print(f"### {title}\n\n{body}\n")


main()
