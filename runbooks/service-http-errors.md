# High service HTTP 5xx ratio

**Alert** `ServiceHttpErrorRatioHigh` (ticket).

One service has returned HTTP 5xx on more than 5% of `/api/` calls in a five-minute window, with at least 0.2 requests per second. The condition must persist for one minute.

1. Identify the service from `job`. Check `job:http_errors:ratio_rate5m` and `job:http_requests:rate5m`.
2. Compare routes and statuses with `sum by (job, route, status) (rate(http_requests_total{status=~"5.."}[5m]))`. Use `{service=~"shop|payments"} | json | level="ERROR"` in Loki and correlate entries by `request_id`.
3. If a release introduced the errors, confirm its timing and roll it back. If its target is down, use [the availability runbook](target-down.md). If checkout burn is high, follow [the checkout runbook](checkout-slo.md).
4. Check that the error ratio recovers and the receiver logs `[RESOLVED]`.
