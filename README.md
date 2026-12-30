# Bloodana

The monitoring and observability platform, written in [Blood](https://blood-lang.org).

Bloodana lets you query, visualize, alert on and understand your metrics, wherever they are stored. It takes the concepts of [Grafana](https://github.com/grafana/grafana) and rebuilds them from scratch as one small native program.

> [!WARNING]
> Bloodana is under construction, and Blood itself is pre-alpha. Do not use it in production. [docs/parity.md](docs/parity.md) lists what works today.

- **Visualizations:** graphs, stats, gauges, tables and more, drawn by the server.
- **Dynamic dashboards:** template variables that appear as dropdowns at the top of the dashboard.
- **Explore:** ad-hoc queries, without building a dashboard first.
- **Alerting:** rules evaluated continuously, with routing, grouping and silences.
- **Mixed data sources:** a data source per query, in the same graph.

## Get started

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

Bloodana is not affiliated with Grafana Labs. It contains no Grafana code.
