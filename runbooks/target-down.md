# Prometheus target is down

**Alert** `TargetDown` (page).

Prometheus has been unable to scrape a target for at least 30 seconds.

1. Open Prometheus **Status → Targets** and inspect the scrape error. Use `up{job=~"shop|payments"}` to see which target is affected.
2. Check `docker compose ps -a` and `docker compose logs -t --tail 50 <service>`. Check network reachability if the container is running.
3. If payments was stopped during the lab, restore it with `docker compose start payments`. If health checks succeed but scraping still fails, check `/metrics` on the Compose network.
4. Confirm `up == 1`, check checkout success, and record the recovery time and `/pager [RESOLVED]` notification.
