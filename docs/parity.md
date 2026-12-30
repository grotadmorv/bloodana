# Parity with Grafana

What Bloodana covers, checked against the Grafana documentation. A line is marked done only when tests cover it. "Engine" means the behavior is written and tested, but no screen uses it yet.

| Concept | Status |
| --- | --- |
| Field calculations | Engine |
| Relative time ranges, `$__interval`, `$__rate_interval` | Engine |
| Variable syntax and formatting options | Engine |
| Units | Engine, 32 units |
| Thresholds and value mappings | Engine |
| Expressions: math, reduce, resample, threshold | Engine |
| Transformations | Engine, 23 of them |
| Transformations: config from query results, format string, format time, group to nested tables, heatmap, join by labels, lookup fields, prepare time series, smoothing, spatial, time series to table | Not started |
| Data sources | Not started |
| Dashboards, folders, versions, library panels, playlists, snapshots | Not started |
| Visualizations | Not started |
| Explore | Not started |
| Alert rule states, pending period, no data, errors, missing series | Engine |
| Notification policies, grouping, repeat | Engine |
| Silences, mute and active timings, inhibition | Engine, time zones as a fixed offset |
| Contact points, message templates, rule groups, keep firing for | Not started |
| Users, roles, teams, service accounts, folder and dashboard permissions, public links | Engine, one organization |
| Custom roles, LDAP, OAuth | Not started |
| Grafana dashboard import | Not started |
