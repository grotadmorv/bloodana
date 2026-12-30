# Bloodana

<picture><source media="(max-width: 600px)" srcset="docs/banner-phone.svg"><img src="docs/banner.svg" alt="A red graph scrolls in ASCII characters, crosses its threshold, and its alert goes from normal to firing and back." width="100%"></picture>

The monitoring and observability platform, written in [Blood](https://blood-lang.org).

The goal: query, visualize and alert on your metrics, wherever they are stored. Bloodana takes the concepts of [Grafana](https://github.com/grafana/grafana) and rebuilds them from scratch as one small native program.

> [!WARNING]
> Bloodana is under construction: there is no server to run yet, only the engines below. Blood itself is pre-alpha.

**Written and tested**

- **Expressions:** math on labelled series, reduce, resample and thresholds.
- **Transformations:** joins, group by, pivot, calculated fields, histograms, trendlines and more.
- **Template variables:** Grafana's syntax and formatting options.
- **Alerting:** rule states, notification policies, grouping, silences, timings and inhibition.
- **Display:** units, thresholds and value mappings.

**Next**

- Data sources, dashboards and visualizations drawn by the server.
- Explore, contact points, roles and permissions.

[docs/parity.md](docs/parity.md) compares Bloodana with Grafana, line by line.

## Build

Needs Blood 0.0.26 and Clang 16 or later.

```sh
blood check
blood test
```

## Architecture

Each folder in `pkg` is a package that declares its dependencies and the host access it may use. The domain packages declare `caps: []`: the compiler refuses any file, network or clock access in them.

Every outside format will be translated at the edge by its own package, so the domain never sees the vocabulary of Prometheus or Grafana.

## Contributing

```sh
git config core.hooksPath .githooks
scripts/check.sh
```

## License

[MIT](LICENSE). Bloodana is not affiliated with Grafana Labs. It contains no Grafana code.
