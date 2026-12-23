#!/bin/sh
# Observational queries only. Configuration values are passed as environment variables.
set -u
pihole=${PIHOLE_CONTAINER:-pihole}
unbound=${UNBOUND_CONTAINER:-unbound}
endpoint=${UNBOUND_ENDPOINT:-unbound}
port=${UNBOUND_PORT:-5335}

unknown_all() {
    printf '%s\n' 'docker=UNKNOWN' 'pihole-container=UNKNOWN' 'unbound-container=UNKNOWN' 'pihole-dns=UNKNOWN' 'unbound-dns=UNKNOWN'
}
if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
    unknown_all
    exit 0
fi
printf '%s\n' 'docker=PASS'
container_state() {
    out=$(docker container inspect --format '{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}}' "$1" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        case "$out" in
            *'No such container'*) printf '%s\n' 'FAIL (missing)' ;;
            *) printf '%s\n' 'UNKNOWN (inspect unavailable)' ;;
        esac
    else
        case "$out" in
            'running|healthy') printf '%s\n' 'PASS (running, healthy)' ;;
            'running|no-healthcheck') printf '%s\n' 'WARN (running, no healthcheck)' ;;
            'running|starting') printf '%s\n' 'WARN (starting)' ;;
            *) printf '%s\n' 'FAIL (not healthy or not running)' ;;
        esac
    fi
}
query_dns() {
    # dig is run inside Pi-hole, which must have access to the resolver.
    # Exit 125 marks unavailable tooling, 9 is dig's no-reply code.
    out=$(docker exec "$pihole" sh -c 'command -v dig >/dev/null 2>&1 || exit 125; exec dig +time=2 +tries=1 +short "@$1" -p "$2" example.org A' sh "$1" "$2" 2>&1)
    rc=$?
    case "$rc" in
        0)
            if printf '%s\n' "$out" | awk -F. 'NF==4 { valid=1; for(i=1;i<=4;i++) if($i !~ /^[0-9]+$/ || $i>255) valid=0; if(valid) good=1 } END{exit !good}'; then
                printf '%s\n' 'PASS (IPv4 answer)'
            else
                printf '%s\n' 'FAIL (no IPv4 answer)'
            fi ;;
        9) printf '%s\n' 'FAIL (no reply)' ;;
        *) printf '%s\n' 'UNKNOWN (probe unavailable)' ;;
    esac
}
pstate=$(container_state "$pihole")
ustate=$(container_state "$unbound")
printf 'pihole-container=%s\nunbound-container=%s\n' "$pstate" "$ustate"
case "$pstate" in
    PASS*|WARN*) printf 'pihole-dns=%s\n' "$(query_dns 127.0.0.1 53)" ;;
    *) printf '%s\n' 'pihole-dns=UNKNOWN (probe container unavailable)' ;;
esac
case "$pstate/$ustate" in
    PASS*/PASS*|PASS*/WARN*|WARN*/PASS*|WARN*/WARN*) printf 'unbound-dns=%s\n' "$(query_dns "$endpoint" "$port")" ;;
    *) printf '%s\n' 'unbound-dns=UNKNOWN (probe or resolver unavailable)' ;;
esac

