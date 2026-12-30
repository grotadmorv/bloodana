# Bloodana

<picture><source media="(max-width: 600px)" srcset="docs/banner-phone.svg"><img src="docs/banner.svg" alt="A red graph scrolls in ASCII characters, crosses its threshold, and its alert goes from normal to firing and back." width="100%"></picture>

The monitoring and observability platform, written in [Blood](https://blood-lang.org).

The goal: query, visualize and alert on your metrics, wherever they are stored. Bloodana takes the concepts of [Grafana](https://github.com/grafana/grafana) and rebuilds them from scratch as one small native program.

> [!WARNING]
> Bloodana is young: it runs, but its screens still change every day. Blood itself is pre-alpha. Do not trust it with your only monitoring yet.

**Written and tested**

- **Panels:** 26 kinds, from time series, gauges and heatmaps to logs, traces, maps and canvases, all drawn on the server as HTML and SVG.
- **Live charts:** curves scroll with time, one crosshair crosses every chart, dragging zooms, and panels update without reloading the page. One script of 17 KB does it; without JavaScript the page still works and reloads itself.
- **Data sources:** this machine, Prometheus, Loki, CSV, JSON and test data. Prometheus was checked against a real server, Loki only against a stand-in.
- **Transformations:** 34, such as joins, group by, pivot, calculated fields and trendlines. Expressions combine and reduce queries.
- **Dashboards:** variables, folders, versions, library panels, playlists, snapshots, annotations and provisioning.
- **Alerting:** rules, policies, silences, timings, templates and 10 kinds of contact points, tested without calling the real services.
- **Access:** users, teams, roles, permissions, service accounts and public links.
- **Grafana import and export:** each setting that Bloodana cannot keep is named.

[docs/parity.md](docs/parity.md) compares Bloodana with Grafana, line by line.

## Get started

Needs Linux, Blood 0.0.26 and Clang 16 or later.

```sh
git clone https://github.com/grotadmorv/bloodana && cd bloodana
blood build apps/bloodana --release -o ./bloodana.bin
./bloodana.bin --port 3300
```

The first start prints the password of `admin` once. Open http://127.0.0.1:3300 and sign in: a dashboard of your own machine is already there. The data stays in `~/.local/share/bloodana`. Lost the password? `./bloodana.bin --reset-password admin`.

`blood check` and `blood test` verify the code.

## Architecture

Each folder in `pkg` is a package that declares its dependencies and the host access it may use. The domain packages declare `caps: []`: the compiler refuses any file, network or clock access in them.

Every outside format is translated at the edge by its own package, so the domain never sees the vocabulary of Prometheus or Grafana.

## Contributing

```sh
git config core.hooksPath .githooks
scripts/check.sh
```

## License

[MIT](LICENSE). Bloodana is not affiliated with Grafana Labs. It contains no Grafana code.
