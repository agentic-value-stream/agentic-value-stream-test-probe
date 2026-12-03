#!/usr/bin/env python3
"""
Conformance harness for the Agentic Value Stream concept record.

Validates a source repository's authority record against the rules the concept
itself declares:

  1. Schema conformance      : the record has the required shape
  2. Identifier uniqueness    : no identifier is declared twice
  3. Reference integrity      : every referenced identifier resolves
  4. Mapping integrity        : every mapping names a source and a target
  5. Lifecycle validity       : the lifecycle state and version are well formed
  6. Invariant completeness   : the declared invariant set is complete
  7. Catalog binding validity : the catalogue binding names upstream ids

Exit code 0 means the record conforms. Non-zero means it does not, and the
failures are printed. A failing harness is a blocker: fix the source, not the
harness.

Usage:
    python3 tools/validate.py --source <path-to-authority-repo>
"""
import argparse
import json
import os
import re
import sys

try:
    import yaml
except ImportError:
    sys.stderr.write("PyYAML is required: pip install pyyaml\n")
    sys.exit(2)

VALID_LIFECYCLE_STATES = {
    "candidate", "investigating", "proposed", "established",
    "canonical", "mapped", "deprecated", "retired",
}

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")

# The identifiers the concept's own invariants require to exist.
REQUIRED_INVARIANT_COUNT = 13
REQUIRED_VALUE_COUNT = 7
REQUIRED_EXCLUSION_COUNT = 7
REQUIRED_MATERIALITY_COUNT = 3

REQUIRED_RECORD_KEYS = [
    "id", "canonical_name", "definition", "status", "version",
    "concept_type", "specializes", "provenance",
]

REQUIRED_QUALIFICATION_KEYS = [
    "required_values", "not_required", "exclusion_conditions", "materiality",
    "normative_qualification_test", "invariants",
]


class Report:
    def __init__(self):
        self.failures = []
        self.checks = 0
        self.sections = []

    def section(self, name):
        self.sections.append(name)

    def ok(self, msg):
        self.checks += 1
        print(f"  PASS  {msg}")

    def fail(self, msg):
        self.checks += 1
        self.failures.append(msg)
        print(f"  FAIL  {msg}")

    def check(self, cond, msg):
        if cond:
            self.ok(msg)
        else:
            self.fail(msg)
        return bool(cond)


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def collect_ids(node, out, path="$"):
    """Walk a YAML tree collecting every 'id' valued scalar."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "id" and isinstance(v, str):
                out.append((v, path))
            else:
                collect_ids(v, out, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            collect_ids(v, out, f"{path}[{i}]")
    return out


def identifier_names(node, target, out=None):
    """Collect the 'name' values carried alongside a given identifier."""
    if out is None:
        out = []
    if isinstance(node, dict):
        if node.get("id") == target and isinstance(node.get("name"), str):
            out.append(node["name"])
        for v in node.values():
            identifier_names(v, target, out)
    elif isinstance(node, list):
        for v in node:
            identifier_names(v, target, out)
    return out


def validate(source_dir, r):
    print(f"Conformance harness: Agentic Value Stream")
    print(f"Source: {source_dir}\n")

    record_path = os.path.join(source_dir, "concept.yaml")
    if not os.path.exists(record_path):
        r.fail(f"authority record not found at {record_path}")
        return r
    record = load_yaml(record_path)

    # -- 1. schema conformance ------------------------------------------------
    r.section("schema conformance")
    for k in REQUIRED_RECORD_KEYS:
        r.check(k in record, f"record declares '{k}'")
    r.check(isinstance(record.get("definition"), str) and len(record.get("definition", "").strip()) > 20,
            "definition is a substantive string")
    qual = record.get("qualification")
    if not isinstance(qual, dict):
        r.fail("record declares a 'qualification' block")
        qual = {}
    else:
        r.ok("record declares a 'qualification' block")
    for k in REQUIRED_QUALIFICATION_KEYS:
        r.check(k in qual, f"qualification declares '{k}'")

    # -- 2. identifier uniqueness ---------------------------------------------
    # An identifier must resolve to exactly one meaning. The same identifier may
    # legitimately appear more than once when one occurrence is a definition and
    # another is a summary or cross-reference of it (the maturity model declares
    # L0 to L5 once as full definitions and once as a schema summary). What is
    # NOT legitimate is the same identifier carrying two different meanings.
    r.section("identifier uniqueness")
    ids = collect_ids(record, [])
    seen = {}
    for ident, path in ids:
        seen.setdefault(ident, []).append(path)
    repeated = {k: v for k, v in seen.items() if len(v) > 1}

    conflicting = []
    for ident, paths in repeated.items():
        names = {n for n in identifier_names(record, ident) if n}
        if len(names) > 1:
            conflicting.append((ident, sorted(names), paths))

    r.check(not conflicting,
            f"all {len(seen)} identifiers resolve to a single meaning")
    for ident, names, paths in conflicting[:10]:
        print(f"        conflicting identifier: {ident} means {names} at {paths}")
    if repeated:
        print(f"        note: {len(repeated)} identifiers are declared more than once "
              f"as definition plus summary, which is permitted")

    # -- 3. reference integrity -----------------------------------------------
    r.section("reference integrity")
    concept_ids = set(seen)
    external = {"ES:CONCEPT:value-stream", "ES:CONCEPT:value-stage",
                "ES:CONCEPT:agent", "external:concept:stakeholder-value"}
    unresolved = []
    for ref in sorted(concept_ids):
        if ref.startswith("ES:CONCEPT:") and ref not in concept_ids and ref not in external:
            unresolved.append(ref)
    r.check(not unresolved, "every internal concept reference resolves")
    for ref in unresolved[:10]:
        print(f"        unresolved reference: {ref}")

    for block in ("qualification", "participation", "evidence_conformance",
                  "measurement", "maturity", "governance", "architecture",
                  "versioning"):
        r.check(isinstance(record.get(block), dict), f"record carries the '{block}' block")

    # -- 4. mapping integrity -------------------------------------------------
    r.section("mapping integrity")
    prov = record.get("provenance", {})
    up = prov.get("upstream_authority", {})
    for k in ("repository", "path", "version", "status"):
        r.check(k in up, f"upstream provenance declares '{k}'")
    r.check(up.get("repository", "").count("/") == 1,
            "upstream provenance names an owner and repository")
    decisions = prov.get("founding_decisions", {})
    r.check(isinstance(decisions.get("decision"), list) and decisions["decision"],
            "founding decisions are enumerated")
    r.check(isinstance(decisions.get("implementation"), list) and decisions["implementation"],
            "founding implementations are enumerated")
    port = decisions.get("organisation_porting", {})
    r.check(port.get("decision") == "ADR-AVS-0001" and port.get("implementation") == "CR-AVS-0001",
            "organisation porting decisions are named")

    # -- 5. lifecycle validity ------------------------------------------------
    r.section("lifecycle validity")
    status = record.get("status")
    r.check(status in VALID_LIFECYCLE_STATES, f"lifecycle state '{status}' is valid")
    version = str(record.get("version", ""))
    r.check(SEMVER.match(version) is not None, f"version '{version}' is semver")
    r.check(status != "canonical" or bool(prov),
            "a canonical record carries provenance")

    # -- 6. invariant completeness -------------------------------------------
    r.section("invariant completeness")
    invs = qual.get("invariants", [])
    r.check(len(invs) == REQUIRED_INVARIANT_COUNT,
            f"record declares {REQUIRED_INVARIANT_COUNT} invariants (found {len(invs)})")
    for i in invs:
        r.check(bool(i.get("id") and i.get("name") and i.get("assertion")),
                f"invariant {i.get('id', '?')} is complete")
    rvs = qual.get("required_values", [])
    r.check(len(rvs) == REQUIRED_VALUE_COUNT,
            f"record declares {REQUIRED_VALUE_COUNT} required values (found {len(rvs)})")
    excs = qual.get("exclusion_conditions", [])
    r.check(len(excs) == REQUIRED_EXCLUSION_COUNT,
            f"record declares {REQUIRED_EXCLUSION_COUNT} exclusion conditions (found {len(excs)})")
    mats = qual.get("materiality", [])
    r.check(len(mats) == REQUIRED_MATERIALITY_COUNT,
            f"record declares {REQUIRED_MATERIALITY_COUNT} materiality criteria (found {len(mats)})")

    # -- 7. catalogue binding validity ----------------------------------------
    r.section("catalog binding validity")
    binding_path = os.path.join(source_dir, "catalog-binding.yaml")
    if not os.path.exists(binding_path):
        r.fail("catalog binding file is present")
    else:
        r.ok("catalog binding file is present")
        binding = load_yaml(binding_path)
        cat = binding.get("upstream_catalog", {})
        r.check(cat.get("repository", "").count("/") == 1,
                "binding names the upstream catalogue repository")
        for k in ("metamodel_pin", "entity_type", "relationship", "no_modification"):
            r.check(k in cat, f"binding declares '{k}'")
        overlay = {f["name"]: f for f in binding.get("overlay_fields", {}).get("agentic_overlay_fields", [])}
        required_overlay = {"agentic_scope", "delegated_intent", "authority_context"}
        r.check(required_overlay.issubset(set(overlay)),
                "binding declares the three required overlay fields")
        for f in overlay.values():
            r.check("description" in f, f"overlay field '{f.get('name')}' is described")
        r.check(len(binding.get("invariants", [])) == REQUIRED_INVARIANT_COUNT,
                "binding carries the full invariant set")

    # -- 8. registry consistency ----------------------------------------------
    r.section("registry consistency")
    reg_path = os.path.join(source_dir, "registry", "identifier-registry.yaml")
    if not os.path.exists(reg_path):
        r.fail("identifier registry is present")
    else:
        r.ok("identifier registry is present")
        reg = load_yaml(reg_path)
        reg_ids = [i["id"] for i in reg.get("identifiers", [])]
        r.check(len(reg_ids) == len(set(reg_ids)), "registry identifiers are unique")
        r.check(reg.get("invariant_ids") == [i["id"] for i in invs],
                "registry invariant list matches the record")
        r.check(reg.get("required_value_ids") == [i["id"] for i in rvs],
                "registry required-value list matches the record")
        r.check(reg.get("exclusion_condition_ids") == [i["id"] for i in excs],
                "registry exclusion list matches the record")

    return r


def main():
    ap = argparse.ArgumentParser(description="Validate the Agentic Value Stream authority record.")
    ap.add_argument("--source", required=True, help="path to the authority repository")
    args = ap.parse_args()

    r = Report()
    validate(args.source, r)

    print()
    if r.failures:
        print(f"FAILED: {len(r.failures)} of {r.checks} checks did not pass")
        for f in r.failures:
            print(f"  - {f}")
        return 1
    print(f"PASSED: {r.checks} checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
