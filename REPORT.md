# Lab 14 report · Variant A

The experiments ran on 2026-11-26. Times below are UTC. I used the app as a black box for diagnosis and checked the request forwarding code after correlating the logs.

## Setup

I ran `docker compose config --quiet`, `docker compose build shop`, `docker compose up -d` and `docker compose ps`. Prometheus scraped `shop` and `payments` every five seconds, Alloy forwarded both services' JSON logs, and Grafana used the provisioned Prometheus and Loki datasources. The comparison and the Final Challenge used isolated clones of the same stack so one run's metrics and alert state could not affect another. See [startup evidence](evidence/initial-compose-ps.txt) and [deployment commands](README.md#deploy-and-roll-back-payments).


## Task 1 · Search latency

Measurements cover 14:43:05–14:48:05 UTC. Prometheus identified `/api/search` as the slow route.

| Route | Mean | p50 | p95 |
| --- | ---: | ---: | ---: |
| `/api/checkout` | 58.8 ms | 64.8 ms | 96.5 ms |
| `/api/search` | 118.6 ms | 41.8 ms | 1261.7 ms |

**6.70%** of searches took more than 500 ms. Most search requests took tens of milliseconds, so the median and mean stayed low even though the slow group waited around a second or more. The histogram's p95 is an interpolation through bucket counts. Loki shows the duration of each actual request.

I evaluated these PromQL expressions in order for the mean, p50, p95 and fraction over 500 ms.

```promql
sum by (route) (rate(http_request_duration_seconds_sum{job="shop"}[5m])) / sum by (route) (rate(http_request_duration_seconds_count{job="shop"}[5m]))

histogram_quantile(0.50, sum by (route, le) (rate(http_request_duration_seconds_bucket{job="shop"}[5m])))

histogram_quantile(0.95, sum by (route, le) (rate(http_request_duration_seconds_bucket{job="shop"}[5m])))

1 - sum(rate(http_request_duration_seconds_bucket{job="shop",route="/api/search",le="0.5"}[5m])) / sum(rate(http_request_duration_seconds_count{job="shop",route="/api/search"}[5m]))
```

The slow-query logs shared a query text length over 20 characters. The LogQL grouping measured **1200.8 ms** for 53 long searches and **40.8 ms** for 735 short searches. Metrics locate and quantify the latency tail. Logs reveal the input pattern behind that tail.

```logql
{service="shop"} | json | path="/api/search" | duration_ms > 500 | line_format `{{.duration_ms}}ms q={{.query}}`

avg_over_time({service="shop"} | json | path="/api/search" | label_format query_class=`{{ if gt (len .query) 20 }}long{{ else }}short{{ end }}` | unwrap duration_ms | __error__="" [5m]) by (query_class)

sum by (query_class) (count_over_time({service="shop"} | json | path="/api/search" | label_format query_class=`{{ if gt (len .query) 20 }}long{{ else }}short{{ end }}` [5m]))
```

![Prometheus latency graph](evidence/search-latency-prometheus.png)

[Loki logs in Grafana](evidence/search-slow-grafana.png) · [Query responses](evidence/search-results.json)


## Task 2 · Checkout SLO and burn rate

The goal is 99.5% successful checkouts over 30 days. The allowable failed fraction is 0.005. At uniform request volume the budget is `30 × 24 × 60 × 0.005 = 216 minutes` of complete failure. The rules record the HTTP 5xx fraction for `job="shop"` and `route="/api/checkout"` over 5m, 30m, 1h and 6h. A measured ratio of 7.2% corresponds to 14.4× burn, and a ratio of 3% corresponds to 6× burn.

I deployed `payments` 1.1.0 at 15:06:45 UTC and observed it for 35m 00s before rollback. These are the first `firing` samples in Prometheus. The 1h and 6h windows used the samples available in this fresh lab run.

| Alert | First firing UTC | Short-window burn | Long-window burn |
| --- | --- | ---: | ---: |
| `CheckoutBurnFast` | No firing sample | 28.31× peak (5m) | 14.13× peak (1h) |
| `CheckoutBurnSlow` | 15:12:44 | 6.09× (30m) | 6.09× (6h) |

Fast stayed quiet because the one-hour window peaked at 14.13×. Healthy checkouts from before the release kept it below 14.4× even after the five-minute window jumped. Paging whenever the ratio crosses 0.5% would also page for short disturbances the monthly budget can absorb. Burn rate measures how quickly the budget is being used. The long window requires substantial spend and the short window confirms it is still happening.

```promql
job:checkout_errors:ratio_rate5m / 0.005

job:checkout_errors:ratio_rate30m / 0.005

job:checkout_errors:ratio_rate1h / 0.005

job:checkout_errors:ratio_rate6h / 0.005

ALERTS{alertname=~"CheckoutBurn.*",alertstate="firing"}[3007s] @ 1795707705.942
```

```sh
docker compose exec -T prometheus promtool check rules /etc/prometheus/lab/rules.yml

curl -fsS -X POST http://127.0.0.1:9090/-/reload
```

![Prometheus checkout burn-rate graph](evidence/checkout-burn-prometheus.png)

[Recording and alerting rules](monitoring/rules.yml) · [Checkout runbook](runbooks/checkout-slo.md) · [Alertmanager firing alerts](evidence/improved-alertmanager.png) · [Query responses](evidence/slo-results.json)


## Task 3 · Noisy alert and routing

I ran two fresh instances with the same traffic generator and version schedule. The starter run began at 14:42:05 UTC and the tuned run at 14:51:39 UTC. Each ran 1.0.0 for 15 minutes, then 1.1.0 for 15 minutes. Traffic choices are random. Counts below are webhook log entries per alert, split by firing and resolved status.

| Phase | Starter firing | Starter resolved | Tuned firing, all rules | Tuned resolved, all rules | Tuned firing, service rule only |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.0.0 for 15m | 11 | 5 | 0 | 0 | 0 |
| 1.1.0 for 15m | 39 | 5 | 2 | 0 | 1 |
| Total | 50 | 10 | 2 | 0 | 1 |

Firing entries went from **50 to 2**, a **96.0% reduction** in this run. The correlated and sustained payments 500s and checkout 502s warranted investigation. Occasional search 500s and repeats of the same known regression added little information. A single search error, in this traffic profile, calls for a record in metrics and logs. A page is appropriate for immediate action on a sustained or severe problem. Frequent low-value pages train responders to mute the channel and can hide an outage.

The replacement uses `job:http_errors:ratio_rate5m`, a threshold of 5%, a minimum request rate of 0.2/s per service, and `for: 1m`. Its summary includes the measured percentage and the runbook. Alertmanager groups by `alertname` and `job`, waits 10 seconds for a group, sends updates at a one-minute interval, and repeats unchanged groups every 30 minutes. Pages go to `/pager` and other alerts go to `/tickets`.

```promql
job:http_errors:ratio_rate5m > 0.05
and on (job) job:http_requests:rate5m >= 0.2

ALERTS{alertname=~"ErrorsDetected|ServiceHttpErrorRatioHigh",alertstate="firing"}
```

I validated both configs and tested receiver selection with these commands. For each interval I ran `docker compose logs --no-color -t --since <start-UTC> --until <end-UTC> webhook` and counted `[FIRING]` and `[RESOLVED]` entries.

```sh
docker compose exec -T alertmanager amtool check-config /etc/alertmanager/lab/alertmanager.yml

curl -fsS -X POST http://127.0.0.1:9093/-/reload

docker compose exec -T alertmanager amtool config routes test --config.file=/etc/alertmanager/lab/alertmanager.yml --verify.receivers=pager severity=page alertname=TargetDown

docker compose exec -T alertmanager amtool config routes test --config.file=/etc/alertmanager/lab/alertmanager.yml --verify.receivers=tickets severity=ticket alertname=ServiceHttpErrorRatioHigh
```

![Webhook output from the original and tuned configurations](evidence/webhook-before-after.png)

[Webhook logs and window details](evidence/README.md#notification-windows) · [Validation output](evidence/validation.txt)


## Task 4 · Correlate one checkout across services

I selected the first checkout returning 502 with an upstream 500 during the tuned 1.1.0 run. The shop log supplied request ID `a5c4377f63d6486a`. One LogQL query returned the payment error, the payment request log with HTTP 500, and the checkout request log with HTTP 502.

```logql
{service="shop"} | json | path="/api/checkout" | status=502 | upstream_status=500 | line_format `{{.request_id}}`

{service=~"shop|payments"} | json request_id="request_id", path="path", status="status", msg="msg", version="version", upstream_status="upstream_status", duration_ms="duration_ms" | request_id="a5c4377f63d6486a" | line_format `{{.service}} {{.version}} {{.msg}} {{.path}} {{.status}} id={{.request_id}}{{if .upstream_status}} upstream={{.upstream_status}}{{end}}{{if .duration_ms}} {{.duration_ms}}ms{{end}}`
```

```text
15:06:49  payments 1.1.0 currency KZT not supported by the new unionpay client   id=a5c4377f63d6486a
15:06:49  payments 1.1.0 request /api/pay 500 id=a5c4377f63d6486a 41.4ms
15:06:49  shop 1.0.0 request /api/checkout 502 id=a5c4377f63d6486a upstream=500 43.8ms
```

I then sent a POST to `/api/checkout` with `X-Request-ID: lab-KasymM3-1` and a synthetic UnionPay order. The response was HTTP 502 with the same ID and body `{"error":"payment failed","order":"failed"}`. This `curl` command reproduces the POST. The second LogQL query retrieved the corresponding lines from both services.

```sh
curl -si -X POST http://localhost:8000/api/checkout -H 'X-Request-ID: lab-KasymM3-1' -H 'Content-Type: application/json' -d '{"card":"unionpay","amount":1000,"card_number":"0000000000000000"}'
```

```logql
{service=~"shop|payments"} | json request_id="request_id", path="path", status="status", msg="msg", version="version", upstream_status="upstream_status", duration_ms="duration_ms" | request_id="lab-KasymM3-1" | line_format `{{.service}} {{.version}} {{.msg}} {{.path}} {{.status}} id={{.request_id}}{{if .upstream_status}} upstream={{.upstream_status}}{{end}}{{if .duration_ms}} {{.duration_ms}}ms{{end}}`
```

```text
15:21:46  payments 1.1.0 currency KZT not supported by the new unionpay client   id=lab-KasymM3-1
15:21:46  payments 1.1.0 request /api/pay 500 id=lab-KasymM3-1 70.2ms
15:21:46  shop 1.0.0 request /api/checkout 502 id=lab-KasymM3-1 upstream=500 72.3ms
```

`checkout()` forwards `g.request_id` in the outbound `X-Request-ID` header at [app/app.py line 108](app/app.py#L108). Removing the header would cause payments to generate a new ID and break the join. `service` has few stable values and is suitable for a Loki stream label. A unique request ID per request would create a high-cardinality label and many small streams, so it stays as a JSON field. A distributed trace would also show parent and child spans, time spent in each hop, and retries or other dependencies if instrumented.

![The same checkout request ID in shop and payments](evidence/checkout-trace-natural.png)

[Manual checkout in Grafana](evidence/checkout-trace-manual.png) · [Query responses and HTTP result](evidence/checkout-traces.json)


## Task 5 · Dashboard as code

**ShopLab — RED** has five provisioned panels. The top row gives the on-call engineer per-route traffic, per-service 5xx ratio and per-route p95. The bottom row lets the SLO owner track checkout budget burn against 6× and 14.4× and lets the incident responder inspect error logs from both services with the request ID.

The Grafana fields use requests per second, percent-unit ratios, seconds, and a zero minimum for the time-series axes. The source JSON and provisioning files belong in Git so dashboard changes can be reviewed, versioned, rolled back and recreated alongside the alerts and datasources.

```promql
sum by (job, route) (rate(http_requests_total{job=~"shop|payments",route=~"/api/.*"}[5m]))

(sum by (job) (rate(http_requests_total{job=~"shop|payments",route=~"/api/.*",status=~"5.."}[5m])) or 0 * sum by (job) (rate(http_requests_total{job=~"shop|payments",route=~"/api/.*"}[5m]))) / sum by (job) (rate(http_requests_total{job=~"shop|payments",route=~"/api/.*"}[5m]))

histogram_quantile(0.95, sum by (job, route, le) (rate(http_request_duration_seconds_bucket{job=~"shop|payments",route=~"/api/.*"}[5m])))

job:checkout_errors:ratio_rate5m / 0.005

job:checkout_errors:ratio_rate30m / 0.005

job:checkout_errors:ratio_rate1h / 0.005

job:checkout_errors:ratio_rate6h / 0.005
```

```logql
{service=~"shop|payments"} | json | level="ERROR" | line_format `{{.msg}} {{.path}} {{.status}} id={{.request_id}}`
```

I ran `docker compose down` and `docker compose up -d` and verified that Grafana returned the provisioned dashboard by UID with all five panels. The verification uses `curl -fsS http://127.0.0.1:3000/api/dashboards/uid/shoplab-red`.

![ShopLab RED dashboard during the regression](evidence/shoplab-red.png)

[Recreation check](evidence/recreation-check.txt) · [Dashboard JSON](dashboards/shoplab.json)
