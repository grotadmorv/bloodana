# Parity with Grafana

What Bloodana covers, checked against the Grafana documentation. A line is marked done only when tests cover it. "Engine" means the behavior is written and tested in the code. The screens now use these engines, but have not been checked line by line yet. Recovery thresholds, inhibition rules and the import of an alert setup have no screen.

| Concept | Status |
| --- | --- |
| Field calculations | Engine |
| Relative time ranges, `$__interval`, `$__rate_interval` | Engine |
| Variable syntax and formatting options | Engine |
| Units | Engine, 32 units |
| Thresholds and value mappings | Engine |
| Expressions: math, reduce, resample, threshold | Engine |
| Transformations | Engine, 34 of them; not applied to annotations, and lookup only knows countries, US states and airports |
| Data source: this machine, 37 live metrics | Engine, history in memory |
| Data source: Prometheus | Engine, range queries checked against a real server; no exemplars or native histograms |
| Data source: Loki | Engine, tested against stand-ins only |
| Data sources: CSV, JSON, test data, mixed, another panel, expressions | Engine |
| Other data sources, plugins, streaming | Not started |
| Dashboards, nested folders, versions with compare and restore, library panels, playlists, snapshots, annotations, links | Engine, kept in files |
| Dashboard variables: query, custom, text box, constant, data source, interval, switch, label filters | Engine, label filters are not added to queries by themselves |
| Repeated panels and rows, field overrides, relative time | Engine |
| Provisioning | Engine, read at start only |
| Time series, bar chart, stat, gauge, bar gauge, pie, state timeline, status history, heatmap, histogram, candlestick, trend, XY chart | Engine, drawn as SVG on the server |
| Live charts: scrolling with time, updates without reloading, shared crosshair with one tooltip, dragging to zoom, double click to zoom out, legend click | Engine, one small script; no zoom by touch, hidden series do not rescale the axis |
| Without JavaScript | Charts, axes and legend values stay and the page reloads at the refresh interval; time series and trends lose the tooltip of each point |
| Table, logs, text, news, alert list, dashboard list, annotation list, node graph, flame graph, traces, canvas | Engine, drawn on the server; no action buttons, no dragging |
| Geomap: markers, heatmap, route, night and day, network, photos | Engine, on a built-in outline map; no street map tiles, no GeoJSON |
| Explore: run a query, read the graph and the table, keep it as a panel | Usable, one query at a time |
| Alert rule states, pending period, no data, errors, missing series | Engine |
| Notification policies, grouping, repeat | Engine |
| Silences, mute and active timings, inhibition | Engine, with named time zones |
| Rule groups, keep firing for, recording rules, message templates, history | Engine |
| Contact points: webhook, email, Slack, Discord, Telegram, Teams, PagerDuty, Opsgenie, Pushover, Google Chat | Engine, tested against stand-ins only; email needs TLS 1.3 |
| Other contact points, images in notifications, YAML provisioning | Not started |
| Users, roles, teams, service accounts, folder and dashboard permissions, public links | Engine, one organization |
| Custom roles, LDAP, OAuth | Not started |
| Grafana dashboard import and export, each unsupported setting named in a notice | Engine; the V2 resource model is refused |
