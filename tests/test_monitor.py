import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("render_report", ROOT / "scripts/render_report.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

MOCK = '''#!/bin/sh
case "$1" in
  info) [ "$SCENARIO" != denied ]; exit $? ;;
  container)
    if [ "$SCENARIO" = missing ] && [ "$5" = unbound ]; then
      echo 'No such container' >&2; exit 1
    fi
    if [ "$SCENARIO" = nohealth ]; then echo 'running|no-healthcheck'; else echo 'running|healthy'; fi ;;
  exec)
    case "$SCENARIO" in
      missingdig) exit 125 ;;
      timeout) exit 9 ;;
      execerror) exit 1 ;;
      empty) exit 0 ;;
      badanswer) echo '999.1.2.3' ;;
      *) echo '192.0.2.1' ;;
    esac ;;
esac
'''


class ProbeTests(unittest.TestCase):
    def run_probe(self, scenario):
        with tempfile.TemporaryDirectory() as tmp:
            docker = Path(tmp) / "docker"
            docker.write_text(MOCK)
            docker.chmod(0o755)
            env = dict(os.environ, PATH=tmp + ":" + os.environ["PATH"], SCENARIO=scenario)
            return subprocess.check_output(["sh", str(ROOT / "scripts/dns-probe.sh")], env=env, text=True)

    def test_healthy(self):
        self.assertIn("unbound-dns=PASS", self.run_probe("healthy"))

    def test_timeout(self):
        self.assertIn("pihole-dns=FAIL (no reply)", self.run_probe("timeout"))

    def test_missing_tool(self):
        self.assertIn("pihole-dns=UNKNOWN", self.run_probe("missingdig"))

    def test_exec_error(self):
        self.assertIn("pihole-dns=UNKNOWN", self.run_probe("execerror"))

    def test_invalid_answer(self):
        self.assertIn("pihole-dns=FAIL", self.run_probe("badanswer"))

    def test_empty_answer(self):
        self.assertIn("pihole-dns=FAIL", self.run_probe("empty"))

    def test_denied(self):
        self.assertIn("docker=UNKNOWN", self.run_probe("denied"))

    def test_missing_container(self):
        self.assertIn("unbound-container=FAIL", self.run_probe("missing"))

    def test_missing_healthcheck(self):
        self.assertIn("pihole-container=WARN", self.run_probe("nohealth"))


class ReportTests(unittest.TestCase):
    def test_fixture_statuses(self):
        fixture = json.loads((ROOT / "examples/fictional-results.json").read_text())
        output = report.render(fixture)
        for host, state in [("example-pve", "PASS"), ("example-pbs", "WARN"),
                            ("example-dns", "FAIL"), ("example-unreachable", "UNKNOWN")]:
            self.assertIn(f"## {host} — {state}", output)

    def test_unknown_does_not_hide_failure(self):
        self.assertEqual(report.status({"checks": ["a=UNKNOWN", "b=FAIL"], "collection_unknown": True}), "FAIL")

    def test_no_hosts(self):
        self.assertIn("UNKNOWN", report.render({}))

    def test_shared_storage_deduplicated(self):
        base = {"checks": ["a=PASS"], "collection_unknown": False,
                "disks": ["storage.example.invalid:/data nfs 100 90 10 90% /mnt/data"]}
        output = report.render({"one": base, "two": base})
        self.assertEqual(output.count("storage.example.invalid:/data"), 1)
        self.assertIn("90%; 2 mounts", output)
        self.assertEqual(report.status(base), "PASS")

    def test_unknown_is_not_pass(self):
        self.assertEqual(report.status({"checks": ["a=UNKNOWN"], "collection_unknown": False}), "UNKNOWN")


if __name__ == "__main__":
    unittest.main()

