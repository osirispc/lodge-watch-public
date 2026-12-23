# Lodge Watch — Infrastructure Health Monitoring

Read-only operational checks for Linux infrastructure using Ansible and SSH. This portfolio edition demonstrates Proxmox VE, Proxmox Backup Server (PBS), Docker, Pi-hole and Unbound monitoring, with a consolidated local Markdown report.

## Why this project exists

Manual checks across multiple systems take time and can overlook individual failures. Lodge Watch gathers comparable health indicators in one report without restarting services or modifying remote configurations.

## What it checks

- Uptime, load, memory, filesystem capacity (85% warning threshold).
- Proxmox VE and PBS systemd units, including standalone PBS hosts.
- Docker container state/health and actual IPv4 DNS answers through Pi-hole and Unbound.
- Shared storage grouped by source; EFI and virtual filesystems separated.
- PASS, WARN, FAIL and UNKNOWN. Known failures take priority over unavailable checks.

## Try the offline demo first

Requires Python 3.12 or newer on a Linux controller. No SSH or network access is required for this demonstration.

```sh
python3 scripts/render_report.py < examples/fictional-results.json
python3 -m unittest discover -s tests -v
```

The [example report](examples/sample-report.md) is generated from **fictional data**. Tests use simulated Docker commands, not live services. No production data or credentials are included.

## Run in an authorized environment

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp inventory/hosts.example.yml inventory/hosts.yml
```

Edit the copied inventory with **your own authorized SSH host aliases** and DNS container names/endpoints. The example uses reserved .invalid names deliberately. Set up SSH host keys and authorized accounts first. Do not disable host key checking.

```sh
LODGE_WATCH_INVENTORY=inventory/hosts.example.yml sh bin/lodge-watch --syntax-check
sh bin/lodge-watch
```

The live report is saved locally to `reports/latest.md` with mode 0600 and excluded from Git, as is the live inventory. Do not publish real reports.

## Safety and limitations

- No privilege escalation is requested. The commands inspect system state; Ansible may create its normal temporary execution files. The local report is the only intended persistent write.
- Docker daemon access is highly privileged even when using read-only commands. Only use an appropriately authorized account.
- The DNS probe requires dig in the Pi-hole container and access from it to Unbound, with the configured endpoint and port. A missing probe/tool becomes UNKNOWN; a known failed query becomes FAIL.
- This is a point-in-time report, not a continuous alerting system. Storage capacity alone is not a backup integrity test.
- CI validates inventory, syntax, shell scripts, offline regression tests and a localhost-only PBS collection on a disposable CI runner. These tests are not a full live integration test; validate on an authorized test system before wider deployment.
- This portfolio edition is separate from the operational installation. No private repository history is included.

## Author

Osiris Ortiz · [Professional portfolio](https://portfolio.osirispc.com)

