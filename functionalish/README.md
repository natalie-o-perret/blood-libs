# functionalish

A Blood port of the Go `functionalish` package, not its Rust counterpart.
Uses native `Option`, `Result`, tuples, `Vec`, and scoped tasks.
No external dependencies.

Tested with Blood 0.0.19, compiler `5e13f0cd`, std store `c0ae8ad1`.
Source: `go-libs` revision `71d13e4567caa8d5edbb2cd3ec5382b40a54f0f7`, directory `functionalish/`.
The [source mapping guide](PARITY.md) and [per-export inventory](API_MATRIX.md) distinguish
implemented forms, native equivalents, eager adaptations, and blocked exports.
This is not a claim of complete lazy or I/O-sequence parity.

## Use

Add this folder as a workspace member, then depend on it:

```blood
Dep {
    name: "functionalish"
    source: .Path { path: "../functionalish" }
    caps: [.Scheduler]
}
```

The package allows only `.Scheduler`. Parallel calls need `std.tasks.Tasks`.
Provide `std.tasks.PoolTasks` at the application root, or `std.tasks.Tasks.Deterministic` in tests.
There is no package lockfile because the package has no fetched dependencies.

```blood
let xs: Vec<i64> = [1, 2, 3, 4]
let original = functionalish.list.List.from_vec(xs)
let changed = original.filter { n => n % 2 == 0 }.map { n => "$n" }
assert changed.to_vec() == ["2", "4"]
assert original.to_vec() == xs

let states = functionalish.vec.scan(xs, 0i64) { sum, n => sum + n }
assert states == [0i64, 1, 3, 6, 10]
```

## Namespaces

| Namespace | Purpose |
| --- | --- |
| `functionalish.list` | Immutable `List<T>` with private owned storage |
| `functionalish.set` | Immutable `Set<T>` and full set algebra |
| `functionalish.vec` | Eager operations missing from native `Vec` |
| `functionalish.option` | Native-option zip and conversion to `Vec` |
| `functionalish.result` | Native-result zip, fail-fast sequence and traverse |
| `functionalish.validation` | Accumulation over `Result<T, Vec<E>>`, including map2 through map5 |
| `functionalish.kv`, `functionalish.kv.lazy` | Explicit eager helpers and real lazy tuple pipelines, preserving duplicate keys |
| `functionalish.pipe` | Immediate pipe2 through pipe8, tap, and function-object compose2 |
| `functionalish.seq` | Streaming and first-pull-buffered single-pass `std.Iter` adapters, plus consuming terminals |
| `functionalish.pseq` | Scoped parallel operations, explicit worker Options, and a deferred-source PSeq with persistent options |
| `functionalish.taskseq` | Pure fallible pull adapters, partial results, cancellation checks and cleanup errors |

Do not wrap native equivalents just to recreate Go names.
Use `Vec.map`, `Vec.filter`, `Vec.fold`, `std.slice.any/all`, `Option.and_then`,
`Result.map/map_err/and_then`, native tuple expressions, and `std.tasks.par_map/par_for/all_n` directly.

## Lazy is not eager

`functionalish.vec` and the original `functionalish.kv` vector helpers run immediately.
Use `functionalish.kv.lazy` and tuple cursors for deferred pair pipelines.
`functionalish.seq` stores concrete iterator and function-object structs. It does not store closures.
Only pulling an item executes a stored transform or predicate.
These are consumed cursors, not restartable Go `iter.Seq` factories.
Windows, chunks, scan, edits, distinct, concatenation and separators pull only what the next output
needs. Sort, reverse, scan_back, permutation and splitting buffer on first pull, not construction.
Transpose buffers input rows once and prepares only the next requested owned column.
Consuming group/count/partition terminals operate directly on pulls, without an input snapshot.
Map sources currently need an owned-entry buffer on first pull because of a reproduced generic-key
ownership restriction. This is not advertised as constant-memory map traversal.

```blood
struct Double {}
impl functionalish.seq.Transform<i64, i64> for Double {
    fn apply(mut s: Self, move n: i64) -> i64 { n * 2 }
}
test "lazy example" {
    let source = functionalish.seq.range_step(1, 1000000000, 1)
    let mapped = functionalish.seq.map(move source, Double {})
    let taken = functionalish.seq.take(move mapped, 3)
    let result: Vec<i64> = functionalish.seq.to_vec(move taken)
    assert result == [2i64, 4, 6]
}
```

Blood traits cannot declare capabilities. Trait-based stored task transforms therefore cannot do host I/O or sleep.
`taskseq.map_fallible` and `filter_fallible` deliberately do not use the Go `Async` names.
Inline terminal callbacks can use capabilities supplied by their caller, as tested with `Tasks.width()`.
For effectful concurrent operations, use native scoped `fork`, `all`, `race`, or `all_n` instead.
For genuinely lazy sequential I/O, the [concrete service/layer example](repros/README.md) is tested
with per-pull MemFs reads, partial failure, cleanup precedence and cancellation. It is not generic
TaskSeq parity: generic service parameters and stored captured functions remain compiler blockers.

## Verification

From a workspace containing this member:

```sh
blood check
blood test functionalish
blood lint functionalish
```

If CI needs native release mode for other packages, keep the deterministic case in a separate run:

```sh
blood test --release --skip-tag vm_only
blood test functionalish -k "parallel operations with deterministic tasks" --exact --engine vm
python3 functionalish/repros/run.py
```

The exact VM selector runs one test. Both commands are necessary, not a silent skip of interleaving tests.
The standalone repro runner verifies expected compiler refusals and three working service-iteration tests.

The tests cover native equivalents as well as added APIs.
Generic iterator structs are intentionally not implicitly `Copy`. Blood's `unmarked_copy` advice
does not block lint, and does not justify restricting owning iterators to copyable inputs.

## Explicit workers, without Go option closures

```blood
struct Twice {}
impl functionalish.pseq.Transform<i64, i64> for Twice {
    fn transform(s: Self, n: i64) -> i64 { n * 2 }
}
test "bounded map" {
    provide { std.tasks.PoolTasks } {
        let xs: Vec<i64> = [1, 2, 3]
        let options = functionalish.pseq.with_workers(2)
        let ys: Vec<i64> = functionalish.pseq.map_with_workers(xs, options, Twice {})
        assert ys == [2i64, 4, 6]
    }
}
```

`Options { workers: 0 }` uses native Tasks.width. `with_workers` accepts signed counts and treats
nonpositive values as the default. Native scoped dispatch caps concurrency at 64 and preserves
result order. Matching `*_with_workers` helpers cover the other parallel operations.
`pseq.of(source, options)` keeps a pure source unconsumed and retains options across consuming
PSeq methods. Call `with_options` before a step to override them.

For inline callbacks that need shareable capabilities, use `pseq.for_n(count, options, callback)`
and index the input inside the callback. `try_for_n` and pure-object `try_map_with_workers` expose
native fail-fast errors, sibling cancellation and joining. No scheduler is emulated.
Tests measure two overlapping jobs, verify one/two-worker limits and output order, and check that
failure joins an already-blocked sibling before returning.

Blood may need explicit type arguments or a typed result when an iterator's item/key type appears
only in trait bounds. The source tests include working examples of both forms.
