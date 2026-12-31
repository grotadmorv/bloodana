# Bloodana

<picture><source media="(max-width: 600px)" srcset="docs/banner-phone.svg"><img src="docs/banner.svg" alt="A red graph scrolls in ASCII characters, crosses its threshold, and its alert goes from normal to firing and back." width="100%"></picture>

**Grafana, rebuilt in [Blood](https://blood-lang.org).** Query, chart and alert on your metrics from one 11 MB program.

On a 1 GB server with 500 people watching, Grafana runs out of memory in 7 seconds. Bloodana keeps running. [See the benchmark](#benchmark).

![A Bloodana dashboard: 16 panels of latency, errors and traffic for 200 pods, on a black background.](docs/dashboard.png)

> [!WARNING]
> Bloodana is young, and Blood itself is pre-alpha. Try it, but do not trust it with your only monitoring yet.

## Get started

Needs Linux, Blood 0.0.26 and Clang 16 or later.

```sh
git clone https://github.com/grotadmorv/bloodana && cd bloodana
blood build apps/bloodana --release -o ./bloodana.bin
./bloodana.bin --port 3300
```

The first start prints the password of `admin` once. Open http://127.0.0.1:3300 and sign in: a dashboard of your own machine is already there.

The data stays in `~/.local/share/bloodana`. Lost the password? `./bloodana.bin --reset-password admin`.

## What it does

- **Panels:** 26 kinds, from time series, gauges and heatmaps to logs, traces, maps and canvases, all drawn on the server as HTML and SVG.
- **Live charts:** curves scroll with time, one crosshair crosses every chart, dragging zooms, and panels update without reloading the page. One small script does it; without JavaScript the page still works and reloads itself.
- **Data sources:** this machine, Prometheus, Loki, CSV, JSON and test data. Prometheus was checked against a real server, Loki only against a stand-in.
- **Transformations:** 34, such as joins, group by, pivot, calculated fields and trendlines. Expressions combine and reduce queries.
- **Dashboards:** variables, folders, versions, library panels, playlists, snapshots, annotations and provisioning.
- **Alerting:** rules, policies, silences, timings, templates and 10 kinds of contact points, tested without calling the real services.
- **Access:** users, teams, roles, permissions, service accounts and public links.
- **Grafana import and export:** each setting that Bloodana cannot keep is named.

[docs/parity.md](docs/parity.md) compares Bloodana with Grafana, line by line.

**What Grafana has and Bloodana does not:** plugins, most data sources, LDAP and OAuth, several organizations, and years of use in production.

## Benchmark

Grafana 13.4.1 and Bloodana, on the same laptop, with the same Prometheus data and the same limits.

| Test | Grafana | Bloodana |
| --- | ---: | ---: |
| 1 GB server, 500 people | out of memory in 7 s | **still running** |
| Wait for a refresh, 500 people | 19.1 s | **0.04 s** |
| People served before a refresh takes 1 s | 350 | **600** |
| CPU, 250 people | 2.9 cores | **0.7 cores** |
| Memory, 500 people | 2,356 MB | **68 MB** |
| Memory, 1,000 people | 3,892 MB | **260 MB** |
| Memory, 1,000 alert rules | 322 MB | **116 MB** |
| Open a heavy dashboard | 3.68 s | **1.87 s** |
| Data sent to the browser for it | 4,845 KB | **368 KB** |
| Refreshes per second, 32 people without a pause | 26.5 | 27.0 |
| Elements in the heavy page | **5,818** | 6,837 |

<details>
<summary>How it was measured, and what to keep in mind</summary>

- **Machine:** Intel i5-8365U, 8 threads, 38 GB of memory, Fedora. Both programs run in Docker. Prometheus and the simulated people run on the same laptop.
- **People:** each one refreshes a 12-panel dashboard every 10 seconds, for 40 seconds. The server gets 4 cores and 8 GB, except in the 1 GB test. The waits are medians.
- **People served:** the number grows by 25 until 5% of the refreshes take more than 1 second, twice in a row.
- **Heavy dashboard:** 16 PromQL queries over 6 hours, 3,400 series, 415 million samples read. Both ask Prometheus for the same precision. Median of 7 first visits in Chrome, with 2 cores and 1 GB.
- **At 1,000 people, Bloodana refuses 42% of the refreshes** with a 503 to stay up, which also keeps its memory low. Grafana refuses none, but its median wait is 41 seconds.
- **600 people is Bloodana's limit on a quiet laptop.** On a busier one, its median wait reached 0.8 to 1 second with 500.
- **The 1 GB test ran twice.** Grafana was killed after 5.9 and 7.5 seconds. Bloodana peaked at 255 MB, then at 56 MB.
- **Grafana does far more**, which explains part of the difference. This compares two programs, not two languages.

To run it yourself, with Docker, Node.js, Python 3 and Chrome:

```sh
python3 bench/run.py ./bloodana.bin results
```

</details>

## Architecture

Each folder in `pkg` is a package that declares its dependencies and the host access it may use. The domain packages declare `caps: []`: the compiler refuses any file, network or clock access in them.

Every outside format is translated at the edge by its own package, so the domain never sees the vocabulary of Prometheus or Grafana.

## Contributing

Issues and pull requests are welcome. This turns on the checks that run before each push:

```sh
git config core.hooksPath .githooks
scripts/check.sh
```

## License

[MIT](LICENSE). Bloodana is not affiliated with Grafana Labs. It contains no Grafana code.
