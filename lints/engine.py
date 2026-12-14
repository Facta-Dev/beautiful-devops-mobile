#!/usr/bin/env python3
"""The beautiful-devops-mobile policy engine: a stdlib-only port of the
mobile play's machine-checkable release checks (PLAYBOOK_DEVOPS_MOBILE.md).

The scan surface is the release pipeline as code: the GitHub Actions
workflows the play names as the CI standard (§1 D1, Appendix C). Each rule
restates one play requirement, carries the section it comes from, and is
exercised by fixtures under lints/fixtures/<rule>/:

    lints/fixtures/<rule>/failing   must fire the rule (a finding with its id)
    lints/fixtures/<rule>/passing   must be silent for the rule

`python3 lints/engine.py --selftest` runs the matrix and prints the
rule-by-rule table; it exits non-zero when an expected rule does not fire.
The same scanner backs scripts/check-examples.py, which validates the YAML
example blocks in the docs. Every rule maps 1:1 to a play section and can be
ported to other CI policy engines; the Python harness is the gate that proves
the rules fire.

What the engine deliberately does NOT see (enforced by the skills and the
review skill instead): OTA compatibility (the eas.json surface is JSON,
outside the scan), entitlement and privacy diffs, device-lab results, and
evidence bundles. Play sections like §7.5, §8, and §11 need a reader, not a
regex.

Stdlib only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple

ENGINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = ENGINE_DIR.parent


def _load_check_skill():
    """Import scripts/check-skill.py by path to reuse its YAML subset parser."""
    if _load_check_skill.module is not None:
        return _load_check_skill.module
    script = REPO_ROOT / "scripts" / "check-skill.py"
    spec = importlib.util.spec_from_file_location("check_skill", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load %s" % script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    _load_check_skill.module = module
    return module


_load_check_skill.module = None


_ENTRY_RE = re.compile(r"^([^:{}\s\"'][^:]*?)\s*:(\s|$)")


def parse_yaml(text: str) -> Tuple[Any, Dict[Tuple[str, ...], int]]:
    """Parse one YAML document, tolerating inline map sequence entries.

    The workflow surface writes lists like `steps:` as `- name: x` items with
    sibling keys on deeper lines. The skill checker's subset parser reads
    those items as bare scalars, so the engine parses with a subclass whose
    sequence branch treats such an item as the first entry of a map and
    consumes the deeper sibling keys with it.
    """
    module = _load_check_skill()
    return _parser_class(module)(text).parse()


def _parser_class(module):
    YamlParser = module.YamlParser

    class Patched(YamlParser):
        def _parse_seq(self, indent, path):
            items: List[Any] = []
            index = 0
            while True:
                self._skip_empty()
                if self.i >= len(self.lines):
                    break
                line = self.lines[self.i]
                ind = self._indent(line)
                if ind < indent:
                    break
                if ind != indent:
                    raise module.YamlError(self.i + 1, "unexpected indent")
                content = line[ind:]
                if not (content.startswith("- ") or content == "-"):
                    break
                line_no = self.i + 1
                self.i += 1
                item_path = path + (str(index),)
                self.locs[item_path] = line_no
                rest = "" if content == "-" else content[2:].strip()
                if rest == "":
                    self._skip_empty()
                    if self.i < len(self.lines) and self._indent(self.lines[self.i]) > indent:
                        items.append(self._parse_value(self._indent(self.lines[self.i]), item_path))
                    else:
                        items.append(None)
                elif _ENTRY_RE.match(rest):
                    items.append(_parse_inline_map_item(self, rest, indent, item_path))
                else:
                    items.append(self._parse_scalar(rest, line_no))
                index += 1
            return items

    return Patched


def _parse_inline_map_item(parser, rest, seq_indent, path):
    """One sequence item `- key: value` plus its deeper sibling keys."""
    line_no = parser.i  # the sequence loop has already advanced past the line
    key, tail = parser._split_key(rest, line_no)
    result: Dict[str, Any] = {}
    parser.locs[path + (key,)] = line_no
    tail = tail.strip()

    def deeper_keys():
        # Comment (and blank) lines between sibling keys must not end the map:
        # skip them before peeking, or the remaining deeper keys never parse.
        parser._skip_empty()
        if parser.i < len(parser.lines) and not parser._is_empty(parser.lines[parser.i]):
            indent = parser._indent(parser.lines[parser.i])
            if indent > seq_indent:
                result.update(parser._parse_map(indent, path))
                return True
        return False

    if tail in ("|", "|-", "|+", ">", ">-", ">+"):
        result[key] = parser._parse_block(seq_indent, tail)
    elif tail:
        result[key] = parser._parse_scalar(tail, line_no)
        deeper_keys()
    else:
        parser._skip_empty()
        if parser.i < len(parser.lines) and not parser._is_empty(parser.lines[parser.i]) and parser._indent(parser.lines[parser.i]) > seq_indent:
            result[key] = parser._parse_value(parser._indent(parser.lines[parser.i]), path + (key,))
            deeper_keys()
        else:
            result[key] = None
    return result


@dataclass(frozen=True)
class Finding:
    rule: str          # the rule id this finding belongs to
    message: str       # what failed
    path: str          # the file the finding came from
    line: int          # 1-based line, 1 when not tied to a line


@dataclass
class Rule:
    """One play requirement the engine enforces."""

    id: str                      # stable rule id, e.g. "rollout-staged"
    section: str                 # the play section it restates
    summary: str                 # one line for the rule table


# Credential-name surfaces. The names trace to the credential inventory of
# PLAYBOOK_DEVOPS_MOBILE.md §2.3 and the fastlane sketches in Appendix A
# (ASC_KEY_P8 / ASC_ISSUER_ID / PLAY_SERVICE_ACCOUNT_JSON; the EAS robot
# token; the upload keystore and its passwords).
SECRET_NAME_RE = re.compile(
    r"(?i)(?:^|[_-])(?:passwo?rds?|passwd|secrets?|tokens?|api[_-]?keys?|"
    r"private[_-]?keys?|keystores?|key[_-]?p8|p8|"
    r"service[_-]?accounts?|credentials?|client[_-]?secrets?)(?:[_-]|$)"
)
STORE_CRED_NAME_RE = re.compile(
    r"(?i)(?:asc[_-]|play[_-]|eas[_-]|keystore|upload[_-]?key|service[_-]?account)"
)
BUILD_NUMBER_NAME_RE = re.compile(r"(?i)^(?:build[_-]?number|buildnumber)$")
FULL_ROLLOUT_RE = re.compile(
    r"(?i)\b(?:rollout|user_?fraction)\b\s*[:='\"\s(]*\s*"
    r"(?:1(?:\.0+)?|100(?:\.0+)?)\s*(?:%|['\"`,)]|$)"
)
UNPHASED_RELEASE_RE = re.compile(r"(?i)phased[_-]release\s*[:=]\s*false")
SUBMIT_RE = re.compile(
    r"(?i)\bupload_to_(?:play_store|testflight)\b|\beas\s+submit\b|"
    r"\bsubmit_for_review\b|\bdeliver\s*\("
)


def _is_secret_ref(value: str) -> bool:
    """A workflow expression that resolves a managed secret, not a literal."""
    return "${{" in value and "secrets." in value


def _element_line(
    locs: Dict[Tuple[str, ...], int],
    doc_start: int,
    *path: Any,
) -> int:
    """The parser locs line for an element, falling back to the doc start."""
    line_num = locs.get(tuple(str(part) for part in path), 0)
    return line_num + doc_start - 1 if line_num else doc_start


def _walk_strings(value: Any, path: Tuple[Any, ...]):
    """Yield (path, scalar) for every string inside the value."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_strings(item, path + (str(index),))
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _walk_strings(item, path + (str(key),))


def _walk_env_entries(value: Any, path: Tuple[Any, ...]):
    """Yield (path, name, value) for every env mapping entry at any depth.

    The yielded path is the locs key of the env entry itself:
    (<container path>, "env", <name>).
    """
    if isinstance(value, dict):
        env = value.get("env")
        if isinstance(env, dict):
            for name, item in env.items():
                yield path + ("env", str(name)), str(name), item
        for key, item in value.items():
            yield from _walk_env_entries(item, path + (str(key),))


def _job_env_names(job: Any) -> List[str]:
    """Env variable names a job sees (job-level and step-level env)."""
    names: List[str] = []
    for _, name, _ in _walk_env_entries(job, ()):
        if name and name not in names:
            names.append(name)
    return names


def _no_inline_secrets(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§2.3 No credentials in repositories: pipeline env carries no literal
    store or signing credentials; they come from environment secrets."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return
    for path, name, value in _walk_env_entries(doc, ()):
        if not SECRET_NAME_RE.search(name):
            continue
        line = _element_line(locs, doc_start, *path)
        if isinstance(value, str) and value and not _is_secret_ref(value):
            findings.append(
                Finding(rule_id, "env %s holds an inline credential; reference the environment secret instead" % name, rel, line)
            )


def _signing_job_isolated(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§4.1/§13 release and signing jobs run in protected environments;
    build jobs have no store credentials."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return
    for name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        creds = [n for n in _job_env_names(job) if STORE_CRED_NAME_RE.search(n)]
        if not creds:
            continue
        if job.get("environment") is None:
            findings.append(
                Finding(rule_id, "job %r uses store credentials (%s) outside a protected environment; signing and submission run only in the approval-gated release job" % (name, ", ".join(creds)), rel, _element_line(locs, doc_start, "jobs", name))
            )


def _build_number_generated(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§4.3/D8 Versioning: build numbers come from the pipeline counter,
    monotonic and never reused — never typed by hand."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return
    for path, name, value in _walk_env_entries(doc, ()):
        if not BUILD_NUMBER_NAME_RE.search(name):
            continue
        line = _element_line(locs, doc_start, *path)
        if isinstance(value, int):
            findings.append(
                Finding(rule_id, "env %s is literally %d; the build number comes from the pipeline counter" % (name, value), rel, line)
            )
        elif isinstance(value, str) and value.strip() and not _is_secret_ref(value) and value.strip().isdigit():
            findings.append(
                Finding(rule_id, "env %s is literally %s; the build number comes from the pipeline counter" % (name, value.strip()), rel, line)
            )


def _toolchain_pinned(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§4.1 Runners: iOS builds on pinned Apple-silicon macOS runners,
    Android on pinned Linux runners — a floating -latest label is not a pin.
    Checks both `runs-on: <label>` and `runs-on: [<label>, ...]` (the label
    items of a flow sequence share the runs-on path prefix)."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return
    for path, value in _walk_strings(doc, ()):
        if len(path) < 1:
            continue
        under_runs_on = (
            str(path[-1]) == "runs-on"
            or (len(path) >= 2 and str(path[-2]) == "runs-on")
        )
        if not under_runs_on:
            continue
        if isinstance(value, str) and value.endswith("-latest"):
            findings.append(
                Finding(rule_id, "runs-on %r is a floating runner; the release pipeline pins the runner (and Xcode/macOS) version" % value, rel, _element_line(locs, doc_start, *path))
            )


def _walk_scalars(value: Any, path: Tuple[Any, ...]):
    """Yield (path, value) for every scalar inside the value."""
    if isinstance(value, (str, int, float)) or value is None:
        yield path, value
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_scalars(item, path + (str(index),))
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _walk_scalars(item, path + (str(key),))


def _rollout_staged(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§7.1/§7.2 Staged rollout: production starts at 1–5% and grows with
    gates (Android userFraction; iOS phased release); a 100% flip at once
    leaves no containment."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return
    for path, value in _walk_strings(doc, ()):
        if not value:
            continue
        match = FULL_ROLLOUT_RE.search(value)
        if match:
            findings.append(
                Finding(rule_id, "a production rollout goes straight to %r; staged rollout starts at 1%%–5%% and grows with gates" % match.group(0).strip(), rel, _element_line(locs, doc_start, *path))
            )
        elif UNPHASED_RELEASE_RE.search(value):
            findings.append(
                Finding(rule_id, "phased_release is set false; the App Store release goes out phased so gates can pause it", rel, _element_line(locs, doc_start, *path))
            )


def _submit_needs_gates(rule_id: str, doc, locs, doc_start, rel: str, findings: List[Finding]) -> None:
    """§5/Appendix C: a store submission runs only after the quality gates;
    the release job depends on the device-lab / gate job."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return
    for name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        submits = [v for _, v in _walk_strings(job, ()) if SUBMIT_RE.search(v)]
        if not submits:
            continue
        needs = job.get("needs")
        if needs in (None, "", []) or needs is True:
            findings.append(
                Finding(rule_id, "submission job %r has no needs on a gates job; store submissions run only after the device-lab and health gates pass" % name, rel, _element_line(locs, doc_start, "jobs", name))
            )


DOCUMENT_CHECKS: List[Tuple[str, Callable[[str, Any, Any, int, str, List[Finding]], None]]] = [
    ("no-inline-secrets", _no_inline_secrets),
    ("signing-job-isolated", _signing_job_isolated),
    ("build-number-generated", _build_number_generated),
    ("toolchain-pinned", _toolchain_pinned),
    ("rollout-staged", _rollout_staged),
    ("submit-needs-gates", _submit_needs_gates),
]


def _iter_yaml_docs(text: str) -> Iterator[Tuple[int, str]]:
    """Split a multi-document YAML file into (start line, body) pairs."""
    lines = text.splitlines()
    start: Optional[int] = None
    body: List[str] = []
    for number, line in enumerate(lines, 1):
        if re.fullmatch(r"---\s*", line) or re.fullmatch(r"\.\.\.\s*", line):
            if start is not None:
                yield start, "\n".join(body)
            start, body = None, []
            continue
        if start is None:
            if not line.strip():
                continue
            start = number
        body.append(line)
    if start is not None:
        yield start, "\n".join(body)


def _parse_yaml_doc(text: str) -> Tuple[Any, Dict[Tuple[str, ...], int]]:
    return parse_yaml(text)


def _yaml_docs(text: str, rel: str) -> Tuple[List[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]], List[Finding]]:
    """Parse one file's YAML documents into (rel, start, value, locs) rows."""
    docs: List[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]] = []
    parse_errors: List[Finding] = []
    for doc_start, body in _iter_yaml_docs(text):
        if not body.strip():
            continue
        try:
            value, locs = _parse_yaml_doc(body)
        except Exception as exc:
            parse_errors.append(
                Finding("yaml-parse", "YAML: %s" % (getattr(exc, "message", str(exc))), rel, doc_start)
            )
            continue
        docs.append((rel, doc_start, value, locs))
    return docs, parse_errors


def _check_docs(
    docs: Sequence[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]],
) -> List[Finding]:
    findings: List[Finding] = []
    for rel, doc_start, doc, locs in docs:
        for rule_id, check in DOCUMENT_CHECKS:
            check(rule_id, doc, locs, doc_start, rel, findings)
    return findings


def scan_text(text: str, rel: str) -> List[Finding]:
    """Scan YAML text (one fixture file or one example block)."""
    docs, findings = _yaml_docs(text, rel)
    findings.extend(_check_docs(docs))
    return findings


RULES = [
    Rule(
        id="no-inline-secrets",
        section="DEVOPS_MOBILE §2.3",
        summary="pipeline env carries no literal store or signing credentials; values come from environment secrets",
    ),
    Rule(
        id="signing-job-isolated",
        section="DEVOPS_MOBILE §4.1",
        summary="jobs that touch store credentials run in a protected environment; build jobs have no store credentials",
    ),
    Rule(
        id="build-number-generated",
        section="DEVOPS_MOBILE §4.3",
        summary="build numbers come from the pipeline counter, monotonic and never set by hand",
    ),
    Rule(
        id="toolchain-pinned",
        section="DEVOPS_MOBILE §4.1",
        summary="release runners and toolchains are version-pinned; a floating -latest label is not a pin",
    ),
    Rule(
        id="rollout-staged",
        section="DEVOPS_MOBILE §7.1",
        summary="production starts staged (1–5% and up, phased on iOS); never a 100% flip at once",
    ),
    Rule(
        id="submit-needs-gates",
        section="DEVOPS_MOBILE §5",
        summary="a store submission job depends on the device-lab and health gates",
    ),
]

RULE_BY_ID: Dict[str, Rule] = {rule.id: rule for rule in RULES}


def _fixture_rel(label: str, path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return "%s/%s" % (label, path.name)


# Only these file types carry policy surface; everything else (.md, .sh,
# .json, generated state, editor noise) is ignored in directory scans.
YAML_SUFFIXES = (".yaml", ".yml")


def _policy_file(path: Path) -> bool:
    return path.suffix in YAML_SUFFIXES


def scan_paths(paths: Sequence[Path], rel_label: str = "scan") -> List[Finding]:
    """Scan one tree: per-document rules across every parsed YAML doc."""
    docs: List[Tuple[str, int, Any, Dict[Tuple[str, ...], int]]] = []
    findings: List[Finding] = []
    for path in sorted(paths):
        if not path.is_file():
            continue
        rel = _fixture_rel(rel_label, path)
        text = path.read_text(encoding="utf-8")
        file_docs, parse_errors = _yaml_docs(text, rel)
        docs.extend(file_docs)
        findings.extend(parse_errors)
    findings.extend(_check_docs(docs))
    return findings


def scan_path(path: Path, rel_label: str = "scan") -> List[Finding]:
    """Scan a file or directory. Directories only read policy files."""
    if path.is_dir():
        return scan_paths([p for p in sorted(path.rglob("*")) if _policy_file(p)], rel_label)
    if not _policy_file(path):
        return []
    return scan_paths([path], rel_label)


def selftest(fixtures_root: Path) -> Tuple[List[str], List[str]]:
    """Run the fixture matrix. Return (table lines, failure messages)."""
    rows: List[Dict[str, str]] = []
    failures: List[str] = []
    for rule in RULES:
        for label, must_fire in (("failing", True), ("passing", False)):
            directory = fixtures_root / rule.id / label
            if not directory.is_dir():
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "MISSING"})
                failures.append("%s/%s: fixtures missing" % (rule.id, label))
                continue
            findings = scan_path(directory, rule.id)
            bad = [f for f in findings if f.rule == "yaml-parse"]
            for f in bad:
                failures.append("%s/%s: %s" % (rule.id, label, format_finding(f)))
            hit = any(f.rule == rule.id for f in findings)
            if must_fire and not hit:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "MISSING"})
                failures.append("%s/%s: rule did not fire" % (rule.id, label))
            elif not must_fire and hit:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "FIRED ON PASSING"})
                failures.append("%s/%s: rule fired on the passing fixture" % (rule.id, label))
            else:
                rows.append({"rule": rule.id, "section": rule.section, "fixture": label, "status": "ok"})
    w_rule = max([10] + [len(r["rule"]) for r in rows])
    w_section = max([7] + [len(r["section"]) for r in rows])
    w_fixture = max([7] + [len(r["fixture"]) for r in rows])
    lines = [
        "%s  %s  %s  status" % ("rule".ljust(w_rule), "section".ljust(w_section), "fixture".ljust(w_fixture)),
        "%s  %s  %s  ------" % ("-" * w_rule, "-" * w_section, "-" * w_fixture),
    ]
    lines.extend(
        "%s  %s  %s  %s" % (r["rule"].ljust(w_rule), r["section"].ljust(w_section), r["fixture"].ljust(w_fixture), r["status"])
        for r in rows
    )
    return lines, failures


def format_finding(f: Finding) -> str:
    return "%s:%d: [%s] %s" % (f.path, f.line or 1, f.rule, f.message)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="beautiful-devops-mobile policy engine")
    parser.add_argument("paths", nargs="*", type=Path, help="files or directories to scan")
    parser.add_argument("--selftest", action="store_true", help="run the fixture matrix")
    args = parser.parse_args(argv)
    if args.selftest:
        lines, failures = selftest(REPO_ROOT / "lints" / "fixtures")
        sys.stdout.write("\n".join(lines) + "\n")
        if failures:
            for failure in failures:
                sys.stderr.write("check-lints: %s\n" % failure)
            return 1
        sys.stdout.write("\n%d rules fire on failing and stay silent on passing\n" % len(RULES))
        return 0
    findings: List[Finding] = []
    files: List[Path] = []
    for path in args.paths:
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file()))
        else:
            files.append(path)
    for path in files:
        findings.extend(scan_path(path))
    for f in findings:
        sys.stdout.write(format_finding(f) + "\n")
    sys.stdout.write("\n%d findings across %d files\n" % (len(findings), len(files)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
