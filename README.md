# Lab 14 · ShopLab observability

Variant A and the shared Final Challenge. ShopLab runs `shop`, `payments` and a synthetic traffic generator. Prometheus records request metrics, Alertmanager sends alerts to the local webhook, Alloy ships container logs to Loki, and Grafana provisions the ShopLab dashboard from Git.

## Start ShopLab

Use Docker with Linux containers and the Docker Compose plugin.

```sh
docker compose build shop
docker compose up -d
docker compose ps
```

| Local UI | Address |
| --- | --- |
| Prometheus query and alerts | [localhost:9090](http://localhost:9090) |
| Alertmanager | [localhost:9093](http://localhost:9093) |
| Grafana ShopLab — RED | [localhost:3000/d/shoplab-red/shoplab-red](http://localhost:3000/d/shoplab-red/shoplab-red) |
| Loki API | [localhost:3100/ready](http://localhost:3100/ready) |

The published ports bind to `127.0.0.1`. Grafana uses anonymous access for this local lab. Checkout traffic and card numbers are synthetic. Keep the lab on a local machine.

## Deploy and roll back payments

PowerShell commands for Windows.

```powershell
$env:PAYMENTS_VERSION = '1.1.0'
docker compose up -d --no-deps payments
Remove-Item Env:PAYMENTS_VERSION
docker compose up -d --no-deps payments
```

On a POSIX shell, use `PAYMENTS_VERSION=1.1.0 docker compose up -d --no-deps payments` to deploy and `docker compose up -d --no-deps payments` to roll back with the variable unset. Check each deployment and rollback in UTC.

```sh
docker compose logs -t webhook
docker compose exec -T payments python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/healthz').read().decode())"
```

The root `monitoring/rules.yml` and `monitoring/alertmanager.yml` contain the final rules. The original alert and routing files are in `monitoring/starter/` for the before-and-after experiment. [REPORT.md](REPORT.md) records the comparison and the commands to validate and reload the configurations. The [postmortem](POSTMORTEM.md) records the separate Final Challenge run.

Dashboard JSON lives in `dashboards/shoplab.json`. Grafana reads it at startup with stable Prometheus and Loki datasource UIDs. The `runbooks/` directory contains the response steps for each alert.

## Stop ShopLab

```sh
docker compose down -v
docker image rm shoplab-app:1
```

`-v` removes the local lab's stored metrics, alert state and logs.
