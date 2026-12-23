"""Format collected results without contacting infrastructure."""
import json
import re
import sys

THRESHOLD = 85
SHARED_TYPES = {"nfs", "nfs4", "cifs", "smb3", "ceph", "glusterfs"}


def disks(lines):
    for line in lines:
        columns = line.split()
        if len(columns) >= 7 and re.fullmatch(r"\d+%", columns[5]):
            yield line, columns[0], columns[1], int(columns[5][:-1])


def shared(source, kind):
    return kind in SHARED_TYPES or ":/" in source or source.startswith("//")


def status(result):
    if not result:
        return "UNKNOWN"
    checks = result.get("checks", [])
    states = [m.group(1) for item in checks
              if (m := re.search(r"=(PASS|WARN|FAIL|UNKNOWN)(?:\s|$)", item))]
    if "FAIL" in states:
        return "FAIL"
    if (result.get("collection_unknown", True) or not checks
            or len(states) != len(checks) or "UNKNOWN" in states):
        return "UNKNOWN"
    if "WARN" in states or any(pct >= THRESHOLD for _, src, kind, pct in
                              disks(result.get("disks", [])) if not shared(src, kind)):
        return "WARN"
    return "PASS"


def render(results):
    out = ["# Lodge Watch health check", "",
           "Each host reports PASS, WARN, FAIL or UNKNOWN. Do not publish live reports.", ""]
    shared_usage = {}
    if not results:
        out += ["No target hosts configured — UNKNOWN.", ""]
    for host, result in sorted(results.items()):
        out += [f"## {host} — {status(result)}", ""]
        if not result:
            out += ["Collection: UNKNOWN (no result received).", ""]
            continue
        for line in result.get("metrics", []):
            out.append(f"- {line}")
        out += ["", "**Role checks**", ""]
        out += [f"- {line}" for line in result.get("checks", [])]
        if result.get("collection_unknown", True):
            out += ["- Collection: UNKNOWN (one or more checks unavailable)."]
        out += ["", "**Local filesystems**", "", '~~~text']
        for line, source, kind, pct in disks(result.get("disks", [])):
            if shared(source, kind):
                shared_usage.setdefault(source, []).append(pct)
            else:
                out.append(line)
        out += ['~~~', ""]
        for key, label in (("efi_disks", "EFI"), ("virtual_disks", "Virtual filesystems")):
            entries = list(disks(result.get(key, [])))
            if entries:
                out += [f"**{label} (excluded from alerts)**", "", '~~~text']
                out.extend(line for line, *_ in entries)
                out += ['~~~', ""]
    out += ["## Shared storage (deduplicated by source)", ""]
    if not shared_usage:
        out.append("No shared filesystems reported.")
    for source, values in sorted(shared_usage.items()):
        maximum = max(values)
        state = "WARN" if maximum >= THRESHOLD else "PASS"
        out.append(f"- {source} — {state} (highest observed use: {maximum}%; {len(values)} mounts)")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(render(json.load(sys.stdin)), end="")

