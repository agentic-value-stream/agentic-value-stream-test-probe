# Contributing to agentic-value-stream-test-probe

Contributions to this repository follow the governance workflow of the
[`agentic-value-stream`](https://github.com/agentic-value-stream) organisation.

## Workflow

```text
Finding   : candidate hypothesis
   |
   v
ADR       : governed decision (in agentic-value-stream-governance)
   |
   v
CR        : implementable change (in agentic-value-stream-governance)
   |
   v
PR        : pull request against this repository
   |
   v
CI        : conformance + schema validation
   |
   v
Release   : semantic version tag
```

## Pull request process

1. Fork the repository.
2. Create a branch: `git checkout -b feature/<short-description>`.
3. Commit atomically, one logical change per commit, using the message format
   `<type>: <imperative description>`.
4. Run the local conformance check before pushing.
5. Push and open a pull request, referencing the Finding, ADR, or CR that
   authorizes the change.
6. A maintainer reviews. Expect at least one round of revision for any
   non-trivial change.

## Local conformance

```bash
python3 agentic-value-stream-test-probe/tools/validate.py \
  --source agentic-value-stream
```

A failing harness is a blocker. Fix the source, not the harness.

## Style and language

- Normative documents use spec tone: no first-person narration.
- En-dash and em-dash do not appear in newly authored content. Use colons and
  semicolons consistently.
- Every concept carries: `id`, `canonical_name`, `definition`, `status`,
  `version`, `provenance`. `relationships`, `aliases`, `classifications`, and
  `mappings` where applicable.

## Authorship and approval

All commits are authored by
[@emmanuel-a-otchere](https://github.com/Emmanuel A. Otchere). Proposing agents may prepare
changes; the human is the approver.

## Licence

By contributing, your contributions are licensed under the Apache License 2.0.
