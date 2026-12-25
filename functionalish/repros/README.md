# Compiler reproductions and the service alternative

Run from the repository root:

```sh
python3 functionalish/repros/run.py
```

Actually run on Blood 0.0.19, compiler `5e13f0cd`, std store `c0ae8ad1`.
[EXPECTED.log](EXPECTED.log) contains the exact commands, exit codes, and full captured diagnostics.
Output is JSON-escaped so punctuation such as the compiler's Unicode dash is preserved unambiguously.
The runner checks each expected exit code and diagnostic substring. An unexpected compiler success
is a changed reproduction and fails the runner, not a purported successful library operation.

## Isolation

The `*.blood.txt` fixtures are complete source files, deliberately not `.blood` files.
They are not workspace members and cannot break normal check/test discovery.
For each fixture the runner creates a fresh package in the system temporary directory (honouring `TMPDIR`), runs Blood there,
and removes that temporary package afterwards. It does not change the compiler or host configuration.
There are no dependencies and no downloads.

Every isolated package uses this complete manifest:

```blood
Package { name: "repro", caps: [.Scheduler] }
```

The positive service-iteration fixture instead allows `[.Scheduler, .Fs]`.
The runner copies the chosen fixture to `src/repro.blood`.
To reproduce manually, create that manifest and source in an otherwise empty directory, then run
the exact command in the table below from that directory.

## Blocked forms

| Complete source | Command | Actual result |
| --- | --- | --- |
| [stored_closure.blood.txt](stored_closure.blood.txt) | `blood --color never check` | Exit 1, `[check] unsupported closure: a closure is second-class:` at `src/repro.blood:4:5` |
| [task_trait.blood.txt](task_trait.blood.txt) | `blood --color never check` | Exit 1, `[load] rejected old_syntax: trait method apply cannot declare needs`, full quoted diagnostic in EXPECTED.log |
| [borrowed_source.blood.txt](borrowed_source.blood.txt) | `blood --color never check`, then `blood --color never test --engine native` | Check exits 0. Test exits 2 with `[lower] unsupported construct: invalid_bir (rule 44) (repro:repro.Source_for_Rows) (in src/repro.blood:7:1)` |
| [generic_service.blood.txt](generic_service.blood.txt) | `blood --color never check` | Exit 1, `[load] rejected syntax_error: expected {, found <`, full quoted diagnostic in EXPECTED.log |
| [map_key.blood.txt](map_key.blood.txt) | `blood --color never check` | Exit 1, `[access] rejected moved_read_param: cannot move out of read parameter s`, full quoted diagnostic in EXPECTED.log |

These are narrow observations, not proof that all function objects or all service iteration fail.
The stored-closure fixture returns a captured function.
The task trait declares `needs { std.tasks.Tasks }` on its transform method.
The rule-44 fixture is only 18 lines: a pure source object borrows an Atomic and increments it per pull.
The generic-service fixture isolates the separate parser restriction on service type parameters.
The generic-key fixture tries to return `keys_view()[0].clone()` as an owned, Storable key from a
pure trait method. It is rejected despite the Clone/Storable bounds. The lazy map source therefore
defers native into_entries until first pull instead of stealing private map fields, using unsafe
access, or advertising a constant-memory generic key cursor that does not compile.
These observations were rerun with the installed 0.0.19 compiler. They are not claims about v23.

## A working concrete service pipeline

[service_iteration.blood.txt](service_iteration.blood.txt) is a complete positive alternative.
It declares a concrete `Numbers` service and a `Counter` layer using Tasks and Fs.
The Counter reads MemFs only when pulled. The wrapping `Doubled` layer maps each item on demand.
Neither layer precomputes the source or stores a closure.

The actual commands and results are:

```text
blood --color never check
ok: check
blood --color never test --engine native
ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0
```

The three tests prove:

- Wiring the pipeline performs no source pulls, and stopping after two items performs only two reads
- A third read failure preserves `[2, 4]` and reports `source:3` before `cleanup:3`
- Cancellation before consumption performs no I/O and still closes the source

This closes the blanket claim that Blood cannot do lazy I/O iteration.
It does not close the generic Go TaskSeq API: service types and each mapping layer are concrete,
services cannot take type parameters, and the original stored context-aware closure factory is absent.
Pure named-function-object adapters in the library remain a different, explicitly limited API.

## Inventory audit

```sh
python3 functionalish/repros/api_matrix.py /path/to/go-libs/functionalish
```

This prints [API_MATRIX.md](../API_MATRIX.md) from the read-only Go source and the explanatory
groups in [PARITY.md](../PARITY.md). It checks every receiver-qualified export against its package's
mapping, includes public types and fields, and rejects missing statuses.
Its parser self-checks include generic receivers with multiple type arguments.
The documented Go revision contains 517 exported declarations, including 479 functions/methods.
