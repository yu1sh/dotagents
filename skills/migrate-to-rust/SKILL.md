---
name: migrate-to-rust
metadata:
  version: "1.0.1"
  publisher: google
  category: ApplicationDevelopment
description: >-
  Use only for explicitly requested performance measurements or migration reports for a Rust port. Use rust-port for ordinary migrations.
---

# Rust migration measurements and reports

Use rust-port for the migration itself. For an existing port, work from the
available artifacts. Choose only the sections requested below. For newly acquired external code, follow the
[execution checks in rust-port](../rust-port/SKILL.md#外部コードの実行前に) before installing dependencies, building or running it.

## Performance measurements

Compare equivalent workloads on the same hardware and document the build
profiles, inputs, repetitions and variance. Verify output parity before
interpreting speedups. Use the project's numerical tolerances and test
requirements. Report missing baselines and unexplained differences.

Only implement optimizations within the requested scope. For requested PGO
work, use the LLVM commands in the
[PGO guide](references/pgo_and_telemetry_guide.md), then repeat parity
checks and benchmark on representative inputs separate from training.

## Migration report

Use the requested format. Summarize compatibility, checks, unresolved
differences and any measured results. Do not invent measurements or run
extra benchmarks solely to fill a template.

For requested telemetry or HTML output, consult the relevant command examples
in the [telemetry guide](references/pgo_and_telemetry_guide.md). Check
`python3 scripts/telemetry.py --help` from the skill directory. Initialize
the ledger before collecting events. For HTML, use `render-infographic`
with the [template](references/infographic_template.html) and check the
rendered output against the ledger.
