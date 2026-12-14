#!/usr/bin/env python3
"""Tests for lints/engine.py — the policy engine."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "lints" / "engine.py"


def load_engine():
    spec = importlib.util.spec_from_file_location("devops_mobile_engine", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load %s" % SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


engine = load_engine()

BASE_WORKFLOW = """\
name: mobile-release
on:
  push:
    tags: ["mobile-market/v*"]
permissions:
  contents: read
jobs:
  device-lab:
    runs-on: ubuntu-24.04
    steps:
      - name: Low/mid/high pool run
        run: scripts/device-lab gate --tiers low,mid,high
  release:
    runs-on: ubuntu-24.04
    needs: [device-lab]
    environment: mobile-release
    env:
      ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}
      BUILD_NUMBER: ${{ github.run_number }}
    steps:
      - name: Upload to TestFlight and start the phased release
        run: fastlane ios upload_to_testflight phased_release: true
"""

CLEAN = BASE_WORKFLOW

BASELINE_RULES = {
    "no-inline-secrets",
    "signing-job-isolated",
    "build-number-generated",
    "toolchain-pinned",
    "rollout-staged",
    "submit-needs-gates",
}


def findings_for(text: str) -> list:
    return engine.scan_text(text, "test.yml")


def rules_hit(text: str) -> set:
    return {f.rule for f in findings_for(text)}


class RuleTableTest(unittest.TestCase):
    def test_every_rule_has_id_section_and_fixtures(self):
        ids = [r.id for r in engine.RULES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), BASELINE_RULES)
        for rule in engine.RULES:
            self.assertTrue(rule.section.startswith("DEVOPS_MOBILE"))
            self.assertTrue(rule.summary.strip())
            for label in ("failing", "passing"):
                fixtures = REPO_ROOT / "lints" / "fixtures" / rule.id / label
                self.assertTrue(
                    fixtures.is_dir(), "%s/%s missing" % (rule.id, label)
                )

    def test_findings_carry_rule_id_path_and_line(self):
        for finding in findings_for(CLEAN):
            self.assertIn(finding.rule, BASELINE_RULES | {"yaml-parse"})
            self.assertTrue(finding.path)
            self.assertGreaterEqual(finding.line, 1)

    def test_clean_example_is_silent_under_every_rule(self):
        self.assertEqual(rules_hit(CLEAN), set())


class SecretRulesTest(unittest.TestCase):
    def test_inline_asc_key_fires_and_secret_ref_is_clean(self):
        inline = CLEAN.replace(
            "ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}",
            "ASC_KEY_P8: l0cal-literal-key",
        )
        self.assertIn("no-inline-secrets", rules_hit(inline))
        self.assertNotIn("no-inline-secrets", rules_hit(CLEAN))

    def test_play_service_account_literal_fires(self):
        inline = CLEAN.replace(
            "ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}",
            'PLAY_SERVICE_ACCOUNT_JSON: \'{"type": "service_account"}\'',
        )
        self.assertIn("no-inline-secrets", rules_hit(inline))

    def test_eas_token_literal_fires(self):
        inline = CLEAN.replace(
            "ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}",
            "EAS_TOKEN: eas_robot_token",
        )
        self.assertIn("no-inline-secrets", rules_hit(inline))

    def test_secret_reference_is_not_a_literal(self):
        value_hits = [f for f in findings_for(CLEAN) if f.rule == "no-inline-secrets"]
        self.assertEqual(value_hits, [])


class IsolationTest(unittest.TestCase):
    def test_creds_without_environment_fire(self):
        ungated = CLEAN.replace("environment: mobile-release\n    ", "")
        self.assertIn("signing-job-isolated", rules_hit(ungated))

    def test_build_job_with_creds_fires(self):
        job = (
            "  build:\n"
            "    runs-on: ubuntu-24.04\n"
            "    env:\n"
            "      PLAY_SERVICE_ACCOUNT_JSON: ${{ secrets.PLAY_SERVICE_ACCOUNT_JSON }}\n"
            "    steps:\n"
            "      - name: Build\n"
            "        run: gradle bundleRelease --no-daemon\n"
        )
        findings = findings_for(CLEAN + job)
        hits = [f for f in findings if f.rule == "signing-job-isolated" and "build" in f.message]
        self.assertTrue(hits)

    def test_release_job_in_protected_environment_is_silent(self):
        self.assertNotIn("signing-job-isolated", rules_hit(CLEAN))


class VersioningTest(unittest.TestCase):
    def test_literal_build_number_fires(self):
        literal = CLEAN.replace(
            "BUILD_NUMBER: ${{ github.run_number }}",
            "BUILD_NUMBER: 4711",
        )
        self.assertIn("build-number-generated", rules_hit(literal))

    def test_pipeline_counter_is_silent(self):
        self.assertNotIn("build-number-generated", rules_hit(CLEAN))

    def test_expression_value_is_not_a_literal(self):
        versioned = CLEAN.replace(
            "BUILD_NUMBER: ${{ github.run_number }}",
            "BUILD_NUMBER: ${{ github.run_number }}  # scaled per variant",
        )
        self.assertNotIn("build-number-generated", rules_hit(versioned))


class ToolchainTest(unittest.TestCase):
    def test_floating_runner_fires(self):
        floating = CLEAN.replace("runs-on: ubuntu-24.04", "runs-on: ubuntu-latest")
        self.assertIn("toolchain-pinned", rules_hit(floating))

    def test_pinned_macos_runner_is_silent(self):
        pinned = CLEAN.replace("runs-on: ubuntu-24.04", "runs-on: macos-26")
        self.assertNotIn("toolchain-pinned", rules_hit(pinned))

    def test_flow_seq_runner_labels_fire(self):
        floating = CLEAN.replace(
            "runs-on: ubuntu-24.04",
            "runs-on: [ubuntu-latest, self-hosted]",
        )
        self.assertIn("toolchain-pinned", rules_hit(floating))


class RolloutTest(unittest.TestCase):
    def test_full_rollout_fires(self):
        flip = CLEAN.replace(
            "phased_release: true", "userFraction: 100"
        )
        self.assertIn("rollout-staged", rules_hit(flip))

    def test_unphased_release_fires(self):
        unphased = CLEAN.replace("phased_release: true", "phased_release: false")
        self.assertIn("rollout-staged", rules_hit(unphased))

    def test_staged_fractions_are_silent(self):
        self.assertNotIn("rollout-staged", rules_hit(CLEAN))


class GatesTest(unittest.TestCase):
    def test_submission_without_needs_fires(self):
        ungated = CLEAN.replace("needs: [device-lab]\n    ", "")
        self.assertIn("submit-needs-gates", rules_hit(ungated))

    def test_release_needs_device_lab_is_silent(self):
        self.assertNotIn("submit-needs-gates", rules_hit(CLEAN))


class FullRolloutRegexTest(unittest.TestCase):
    def partial(self, snippet):
        return CLEAN.replace(
            "run: fastlane ios upload_to_testflight phased_release: true",
            "run: fastlane android upload_to_play_store track: production %s" % snippet,
        )

    def test_one_point_zero_fires(self):
        self.assertIn("rollout-staged", rules_hit(self.partial('rollout: "1.0"')))

    def test_user_fraction_one_hundred_fires(self):
        self.assertIn("rollout-staged", rules_hit(self.partial("userFraction: 1.0")))

    def test_one_hundred_percent_fires(self):
        self.assertIn("rollout-staged", rules_hit(self.partial("rollout 100%")))

    def test_staged_fractions_stay_silent(self):
        for snippet in ('rollout: "0.01"', "userFraction: 0.05", 'rollout: "0.5"'):
            self.assertNotIn("rollout-staged", rules_hit(self.partial(snippet)))


class FixtureMatrixTest(unittest.TestCase):
    """The selftest table must be green for every rule in the pack."""

    def test_selftest_table_green(self):
        lines, failures = engine.selftest(REPO_ROOT / "lints" / "fixtures")
        self.assertEqual(failures, [])
        self.assertEqual(len(lines), 2 + 2 * len(engine.RULES))

    def test_passing_fixtures_stay_clean_under_every_rule(self):
        for rule in engine.RULES:
            findings = engine.scan_path(REPO_ROOT / "lints" / "fixtures" / rule.id / "passing")
            self.assertEqual(
                [f.rule for f in findings],
                [],
                "%s passing fixture carries findings" % rule.id,
            )


class ExitCodeTest(unittest.TestCase):
    def test_main_selftest_exits_zero(self):
        self.assertEqual(engine.main(["--selftest"]), 0)

    def test_main_scan_with_findings_exits_nonzero(self):
        self.assertEqual(engine.main([str(REPO_ROOT / "lints" / "fixtures" / "no-inline-secrets" / "failing")]), 1)

    def test_main_scan_clean_exits_zero(self):
        self.assertEqual(engine.main([str(REPO_ROOT / "lints" / "fixtures" / "no-inline-secrets" / "passing")]), 0)

    def test_main_with_no_paths_is_zero(self):
        self.assertEqual(engine.main([]), 0)


class YamlParseTest(unittest.TestCase):
    def test_inline_map_seq_entries_parse_as_maps(self):
        value, _ = engine.parse_yaml("name: x\njobs:\n  release:\n    steps:\n      - name: api\n        run: fastlane upload\n")
        job = value["jobs"]["release"]["steps"][0]
        self.assertEqual(job["name"], "api")
        self.assertEqual(job["run"], "fastlane upload")

    def test_multi_doc_splitter(self):
        docs = list(engine._iter_yaml_docs("name: a\non:\n---\nname: b\n"))
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0][0], 1)
        self.assertEqual(docs[1][0], 4)

    def test_invalid_yaml_is_a_parse_finding(self):
        findings = findings_for("name: a\n b: 2\n")
        hit = [f for f in findings if f.rule == "yaml-parse"]
        self.assertTrue(hit)

    def test_clean_example_parses(self):
        value, _ = engine.parse_yaml(CLEAN)
        self.assertEqual(value["jobs"]["release"]["environment"], "mobile-release")


class EngineScanTextTest(unittest.TestCase):
    def test_engine_rules_table_is_complete(self):
        table, failures = engine.selftest(REPO_ROOT / "lints" / "fixtures")
        self.assertEqual(failures, [])
        for rule_id in BASELINE_RULES:
            self.assertTrue(any(rule_id in line.split()[0] for line in table[2:]))

    def test_rule_table_rendered(self):
        table, _ = engine.selftest(REPO_ROOT / "lints" / "fixtures")
        self.assertIn("rule", table[0])
        self.assertIn("section", table[0])


class ScanSurfaceTest(unittest.TestCase):
    """Directory scans read only policy files (the workflow YAML surface)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_non_yaml_files_are_ignored(self):
        self.write(
            "bad.yml",
            CLEAN.replace("ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}", "ASC_KEY_P8: literal"),
        )
        self.write("NOTES.md", "The runbook says `ASC_KEY_P8: literal` right here.\n")
        self.write("run.sh", "#!/bin/sh\nfastlane upload\n")
        self.write("data.json", "{}")
        self.write("eas.json", "{}")
        findings = engine.scan_path(self.root)
        self.assertCountEqual(
            [f.rule for f in findings],
            ["no-inline-secrets"],
        )

    def test_single_non_policy_file_scan_is_empty(self):
        path = self.write("README.md", "no policy surface\n")
        self.assertEqual(engine.scan_path(path), [])


class LineAnchoringTest(unittest.TestCase):
    """Findings point at the offending element's line, not the doc start."""

    def line_of(self, text, needle):
        for i, line in enumerate(text.split("\n"), 1):
            if needle in line:
                return i
        raise AssertionError("needle not found: %s" % needle)

    def test_env_entry_finding_points_at_the_env_line(self):
        text = CLEAN.replace(
            "ASC_KEY_P8: ${{ secrets.ASC_KEY_P8 }}",
            "ASC_KEY_P8: literal",
        )
        findings = engine.scan_text(text, "doc.yml")
        hits = [f for f in findings if f.rule == "no-inline-secrets"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line, self.line_of(text, "ASC_KEY_P8: literal"))

    def test_runner_finding_points_at_the_runs_on_line(self):
        text = CLEAN.replace("runs-on: ubuntu-24.04", "runs-on: ubuntu-latest")
        findings = engine.scan_text(text, "doc.yml")
        hits = [f for f in findings if f.rule == "toolchain-pinned"]
        self.assertEqual(hits[0].line, self.line_of(text, "runs-on: ubuntu-latest"))

    def test_submission_job_finding_points_at_the_job_line(self):
        text = CLEAN.replace("needs: [device-lab]\n    ", "")
        findings = engine.scan_text(text, "doc.yml")
        hits = [f for f in findings if f.rule == "submit-needs-gates"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line, self.line_of(text, "  release:"))


if __name__ == "__main__":
    unittest.main()
