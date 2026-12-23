# Lodge Watch health check

Each host reports PASS, WARN, FAIL or UNKNOWN. Do not publish live reports.

## example-dns — FAIL

- uptime=86400
- load=0.20 0.30 0.40
- memory=8192000/4096000

**Role checks**

- docker=PASS
- pihole-dns=FAIL (no reply)
- unbound-dns=UNKNOWN (probe unavailable)

**Local filesystems**

~~~text
/dev/example ext4 100000 30000 70000 30% /
~~~

## example-pbs — WARN

- uptime=86400
- load=0.20 0.30 0.40
- memory=8192000/4096000

**Role checks**

- proxmox-backup=PASS (active)

**Local filesystems**

~~~text
/dev/example ext4 100000 91000 9000 91% /
~~~

## example-pve — PASS

- uptime=86400
- load=0.20 0.30 0.40
- memory=8192000/4096000

**Role checks**

- pvedaemon=PASS (active)

**Local filesystems**

~~~text
/dev/example ext4 100000 30000 70000 30% /
~~~

## example-unreachable — UNKNOWN

Collection: UNKNOWN (no result received).

## Shared storage (deduplicated by source)

No shared filesystems reported.
