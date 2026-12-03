# Agentic Value Stream conformance harness

Keeps the authority repository honest. The harness is the mechanical gate: a
record that does not validate does not land.

## What it checks

| Check | What it protects against |
|---|---|
| Schema conformance | A record missing required structure |
| Identifier uniqueness | An identifier resolving to two different meanings |
| Reference integrity | A dangling reference to a concept that does not exist |
| Mapping integrity | A mapping that names no source or no target |
| Lifecycle validity | An invalid lifecycle state or a non-semver version |
| Invariant completeness | A record missing invariants, values, exclusions, or materiality criteria |
| Catalog binding validity | A binding that omits a required overlay field |
| Registry consistency | A registry that disagrees with the record |

## Running it

```bash
python3 tools/validate.py --source ../agentic-value-stream
```

Exit code 0 means the record conforms. Non-zero prints every failure.

## A note on identifier uniqueness

An identifier may legitimately appear more than once when one occurrence is a
definition and another is a summary of it. The maturity model declares L0 to L5
once as full definitions and once as a schema summary. The harness therefore
tests that each identifier resolves to a single meaning, not that each
identifier string appears once.

## In CI

The workflow runs the harness on every push and pull request against `main`.
