# ShopLab checkout incident postmortem

2026-11-26 · Final Challenge · All times UTC

## Summary

Payments 1.1.0 introduced payment failures for UnionPay orders, which shop returned as checkout 502s. The planned two-minute stop of payments then made every checkout during the observed outage fail. Restarting payments restored availability, and rolling back to 1.0.0 ended the release regression.

## Impact

Prometheus estimated **163 failed checkouts out of 1407 attempts (11.6%)** during the incident, using `increase()` on shop's counters over the window around the episode. Loki recorded **163** checkout 502 lines between the start of deployment and the end of the count window. The first and last failed checkout logs were 15:02:06 and 15:23:28, spanning **21m 22s**. During the 2m 00s outage, **24 of 24** checkout log entries were HTTP 502, including one tagged probe. The probe returned HTTP 502 and `payments unreachable`.

The healthy ten-minute sample averaged 1.20 checkouts/s. If that rate held for 30 days, the 0.5% error budget would allow about 15,552 failed checkouts. The Prometheus estimate used **1.05% of that projected budget**, equivalent to about 2.26 minutes of complete failure at the same request rate. The estimate uses observed lab throughput to project a monthly volume.

```promql
sum(increase(http_requests_total{job="shop",route="/api/checkout",status=~"5.."}[1353s] @ 1795706655))

sum(increase(http_requests_total{job="shop",route="/api/checkout"}[1353s] @ 1795706655))

sum(rate(http_requests_total{job="shop",route="/api/checkout"}[10m]))

(sum(rate(http_requests_total{job="shop",route="/api/checkout",status=~"5.."}[1m])) or 0 * sum(rate(http_requests_total{job="shop",route="/api/checkout"}[1m]))) / sum(rate(http_requests_total{job="shop",route="/api/checkout"}[1m]))
```

```logql
{service="shop"} | json path="path", status="status", request_id="request_id", upstream_status="upstream_status", upstream_error="upstream_error" | path="/api/checkout" | line_format `{{.status}} id={{.request_id}} upstream={{.upstream_status}} error={{.upstream_error}}`

{service="shop"} | json path="path", status="status", request_id="request_id", upstream_status="upstream_status", upstream_error="upstream_error" | path="/api/checkout" | status=502 | line_format `{{.status}} id={{.request_id}} upstream={{.upstream_status}} error={{.upstream_error}}`
```

![Checkout 5xx ratio during the incident](evidence/final-checkout-prometheus.png)

[Outage probe and query responses](evidence/final-results.json)

## Timeline

| UTC | Event | Evidence |
| --- | --- | --- |
| 15:01:47 | Started deployment of payments 1.1.0. | `PAYMENTS_VERSION=1.1.0 docker compose up -d --no-deps payments`. |
| 15:01:52 | Payments 1.1.0 confirmed. | Container `/healthz` version check. |
| 15:02:06 | First recorded release-related payment error. | Loki returned `currency KZT not supported by the new unionpay client id=1a091c3ee4de419a`. |
| 15:02:06 | First checkout 502 recorded. | Shop's checkout LogQL query in Impact. |
| 15:02:39 | First webhook after deploy, `ErrorsDetected` via `/everyone`. | UTC webhook log and Prometheus `ALERTS`. |
| 15:06:39 | First actionable webhook, `ServiceHttpErrorRatioHigh` via `/tickets`. | A sustained error condition with a runbook. |
| 15:16:53 | Payments stopped. | `docker compose stop -t 0 payments` and `up` dropped to zero. |
| 15:17:44 | Availability page, `TargetDown` via `/pager`. | Alertmanager and webhook. |
| 15:18:53 | Payments restarted after two minutes. | `docker compose start payments`, target recovered and process start time changed. |
| 15:23:59 | Payments health check confirmed 1.0.0 five minutes after restart. | `docker compose up -d --no-deps payments` with `PAYMENTS_VERSION` unset. |
| 15:48:04 | Last incident-related resolved webhook, `CheckoutBurnSlow` via `/tickets`. | Timestamped webhook `RESOLVED` entry. |
| 15:48:46 | Follow-up check. | Prometheus and Alertmanager showed no incident-related active alerts. |

At the recovery snapshot seven minutes after rollback, `changes(...)` returned 3 payments process-start changes over the available samples in its one-hour lookback. The deployment, restart and rollback account for those changes. The two-minute stop is also visible as a gap in target availability.

```promql
up{job="payments"}

changes(process_start_time_seconds{job="payments"}[1h])

ALERTS{alertstate="firing",alertname=~"ErrorsDetected|CheckoutBurn.*|ServiceHttpErrorRatioHigh|TargetDown"}[2879s] @ 1795708126.023
```

[Payments availability graph](evidence/final-payments-prometheus.png) · [Alertmanager during the outage](evidence/final-alertmanager.png) · [Timestamped webhook output](evidence/final-correlated-webhook.log)

## Detection

The first webhook was `ErrorsDetected` via `/everyone`. It surfaced a 5xx series without assessing its ratio, duration or impact. The first useful notification was `ServiceHttpErrorRatioHigh` via `/tickets` with a runbook. `TargetDown` later paged for the dependency outage. I temporarily enabled the original `ErrorsDetected` route to `/everyone` on the separate challenge stack to reproduce the noisy history alongside the tuned rules. It generated **53 firing entries**, including 10 for `/api/search`. Repeats for a known regression and transient search 500s added noise. The submission uses the tuned configuration.

## Root cause

Before the planned stop, the Prometheus status breakdown showed payments emitting HTTP 500 on `/api/pay` while shop emitted HTTP 502 on `/api/checkout`. Loki grouped the failed payment requests by card type (unionpay 230). The payment log recorded that the 1.1.0 UnionPay client did not support KZT. During the explicit stop, every observed checkout failed because shop had no reachable upstream. The same release also wrote full synthetic card-number values into **2341** payment log lines in the incident window. The evidence includes the count and leaves individual card values out.

```promql
sum by (job, route, status) (rate(http_requests_total{status=~"5.."}[5m]))
```

```logql
{service="payments"} | json | level="ERROR" | msg != "request" | line_format `{{.msg}} id={{.request_id}}`

sum by (card) (count_over_time({service="payments"} | json card="card", status="status", version="version" | version="1.1.0" | status=~"5.." [1353s]))

sum(count_over_time({service="payments"} | json card_number="card_number", version="version" | version="1.1.0" | card_number=~`[0-9]{16}` [1353s]))
```

[Payment error in Loki](evidence/final-root-cause-grafana.png) · [Query responses](evidence/final-results.json)

## What went well and what went badly

- The request ID linked the user-visible checkout failure to the payment error. `TargetDown` identified the outage promptly. The rollback restored checkout success.
- Compatibility checks did not catch KZT for UnionPay before the release. The legacy rule made persistent and unrelated single errors look equally urgent. The release also logged a field that would require redaction in production.

## Action items

| Owner | Type | Action |
| --- | --- | --- |
| KasymM3 | prevent | Run payment contract tests for every supported currency and card type, including UnionPay with KZT. |
| KasymM3 | detect | Canary payments releases and compare checkout 5xx and burn rate by version before full rollout. |
| KasymM3 | mitigate | Add a verified rollback command and checkout health probe to the deployment procedure. |
| KasymM3 | prevent | Allowlist payment log fields and add a test that rejects unmasked card-number values. |
| KasymM3 | detect | Keep the noisy legacy route disabled and review notifications against the runbooks after each incident. |
