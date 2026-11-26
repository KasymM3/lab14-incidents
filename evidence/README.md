# Lab evidence

These files were captured from live local Docker Compose runs with synthetic traffic. Times in the figures, reports and webhook logs are UTC.

| Experiment | Evidence |
| --- | --- |
| Search latency | [Prometheus](search-latency-prometheus.png), [Grafana Explore](search-slow-grafana.png), [API query results](search-results.json) |
| Checkout burn rate | [Prometheus](checkout-burn-prometheus.png), [Alertmanager](improved-alertmanager.png), [API query results](slo-results.json), [webhook output through minute 35](improved-slo-webhook.log) |
| Alert routing | [Webhook excerpt screenshot](webhook-before-after.png), [config and route validation](validation.txt), [original Prometheus firing samples](starter-alert-samples.json) |
| Request correlation | [Automatic request](checkout-trace-natural.png), [manual request](checkout-trace-manual.png), [Loki responses and HTTP result](checkout-traces.json) |
| Dashboard provisioning | [ShopLab — RED](shoplab-red.png), [down/up verification](recreation-check.txt) |
| Final Challenge | [Checkout ratio](final-checkout-prometheus.png), [payments target availability](final-payments-prometheus.png), [Alertmanager during the outage](final-alertmanager.png), [payment error logs](final-root-cause-grafana.png), [timestamped webhook output](final-correlated-webhook.log), [query responses and actual timeline](final-results.json) |

## Notification windows

| Raw webhook output | Start UTC | End UTC |
| --- | --- | --- |
| [starter-normal](starter-normal-webhook.log) | 14:42:05 | 14:57:11 |
| [starter-regression](starter-regression-webhook.log) | 14:57:11 | 15:12:11 |
| [improved-normal](improved-normal-webhook.log) | 14:51:39 | 15:06:45 |
| [improved-regression](improved-regression-webhook.log) | 15:06:45 | 15:21:45 |

[Startup container list](initial-compose-ps.txt)
