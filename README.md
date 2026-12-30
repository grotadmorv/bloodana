# Bloodana

<picture><source media="(max-width: 600px)" srcset="docs/banner-phone.svg"><img src="docs/banner.svg" alt="A red graph scrolls in ASCII characters, crosses its threshold, and its alert goes from normal to firing and back." width="100%"></picture>

The monitoring and observability platform, written in [Blood](https://blood-lang.org).

The goal: query, visualize and alert on your metrics, wherever they are stored. Bloodana takes the concepts of [Grafana](https://github.com/grafana/grafana) and rebuilds them from scratch as one small native program.

> [!WARNING]
> Bloodana is under construction: there is no server to run yet, only the engines below. Blood itself is pre-alpha.

**Written and tested**

- **Panels:** 26 kinds, from time series, gauges and heatmaps to logs, traces, maps and canvases, all drawn on the server without JavaScript.
- **Data sources:** this machine, Prometheus, Loki, CSV, JSON and test data. Prometheus and Loki have only met stand-ins so far.
- **Transformations:** 34, such as joins, group by, pivot, calculated fields and trendlines. Expressions combine and reduce queries.
- **Dashboards:** variables, folders, versions, library panels, playlists, snapshots, annotations and provisioning.
- **Alerting:** rules, policies, silences, timings, templates and 10 kinds of contact points, tested without calling the real services.
- **Access:** users, teams, roles, permissions, service accounts and public links.
- **Grafana import and export:** each setting that Bloodana cannot keep is named.

**Next**

- The server and its screens, then Explore.
- A benchmark against Grafana.

[docs/parity.md](docs/parity.md) compares Bloodana with Grafana, line by line.

## Build

Needs Blood 0.0.26 and Clang 16 or later.

```sh
blood check
blood test
```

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
