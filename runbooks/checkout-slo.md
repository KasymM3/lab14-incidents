# Checkout SLO burn rate

**Alerts** `CheckoutBurnFast` (page) and `CheckoutBurnSlow` (ticket).

The SLO allows HTTP 5xx responses on at most 0.5% of checkout requests over 30 days. The alerts divide the measured error ratio by `0.005`. Fast uses 5m and 1h at 14.4×. Slow uses 30m and 6h at 6×.

See the response priorities for [CheckoutBurnFast](checkout-burn-fast.md) and [CheckoutBurnSlow](checkout-burn-slow.md).

1. Check `job:checkout_errors:ratio_rate5m / 0.005` and the corresponding long-window series in **ShopLab — RED**. Check checkout traffic with `sum(rate(http_requests_total{job="shop",route="/api/checkout"}[5m]))`.
2. Identify the failing dependency with `sum by (job, route, status) (rate(http_requests_total{status=~"5.."}[5m]))` and `up{job="payments"}`. In Loki, use `{service="shop"} | json | path="/api/checkout" | status=502` and look up the same request ID across both services.
3. For a payments release regression, roll back in the lab with `docker compose up -d --no-deps payments` with `PAYMENTS_VERSION` unset. If `TargetDown` fires, follow [the availability runbook](target-down.md).
4. Confirm new checkouts succeed, the short window falls below the threshold, and Alertmanager sends a resolved notification. Preserve the UTC timestamps and query results.
