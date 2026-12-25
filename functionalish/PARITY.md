# Go API and source parity

Source: Go `functionalish/` at `71d13e4567caa8d5edbb2cd3ec5382b40a54f0f7`.
Only that Go package is the reference. No Rust source was used.
Every exported Go declaration, including receiver-qualified methods, types, and fields,
has its own status in [API_MATRIX.md](API_MATRIX.md). The tables below explain each mapping group.
This is a partial port, not completion of the full Go semantic target.

Status:

- **N**: native Blood equivalent or direct language expression, intentionally not wrapped
- **P**: implemented operation, with ownership and naming adapted to Blood
- **E**: finite eager adaptation only, not lazy parity
- **L**: implemented lazy adapter. Stored callbacks must be pure named function objects.
  The original captured or capability-bearing callback shape remains blocked
- **G**: blocked original API shape, with any limited alternative stated separately

Implemented does not mean exact source compatibility. Ownership differences apply throughout.
In particular, an L mapping never establishes I/O-capable or restartable sequence parity.
The [actually-run compiler reproductions](repros/README.md) include complete fixtures, commands,
and exact captured diagnostics. A separate concrete service pipeline proves that lazy I/O is possible
for fixed service types, but a generic stored TaskSeq is still blocked.

## Shared differences

- Counts and indices are `u64`. Negative Go counts and indices have no direct representation.
  Zero counts retain the documented empty or no-skip behaviour.
- Optional access and empty reductions return native `Option<T>`, not `(zero, false)`.
- Index edits on `Vec` and `List` fail `std.NotFound` rather than panicking.
- Immutable collection constructors and `to_vec` copy owned storage. Elements are cloned under
  `std.Clone`. No mutable backing storage is exposed. `view_of` lends a read-only slice.
  As elsewhere in Blood, a view-bearing element type still follows the lender's lifetime.
- Blood integers use checked arithmetic, not Go's machine-integer wraparound.
- Hash keys require `std.Eq + std.Hash`, rather than Go `comparable`.
  Native hash maps are unseeded. Do not feed attacker-chosen keys without a suitable secure map.
- The lazy adapters are single-pass cursors. Rebuilding them reruns a pipeline.
  Cloning a generic adapter is not promised to reset it to the beginning.
- Eager results preserve element order. Set order and map key order are not API guarantees.
- `.clone()` on owned collection elements may be deeper than Go's shallow slice copy.
- Sequence helpers use discardable item/state types. Linear resources still require explicit lexical ownership.

<a id="option"></a>
## `option/option.go`

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Option`, `Some`, `None`, `Empty` | N | `Option<T>`, `.Some(value)`, `.None` |
| `IsSome`, `IsNone` | N | `is_some`, `is_none` |
| `Unwrap` | N | `Option.get(move option)?`, typed `NotFound` instead of panic |
| `UnwrapOr`, `UnwrapOrElse`, `DefaultWith` | N | `Option.unwrap_or`, `Option.unwrap_or_else` |
| `Map`, `Bind`, `Filter` | N | `Option.map`, `Option.and_then`, `Option.filter` |
| `OrElse` | N | `match option { .Some(x) => .Some(move x), .None => fallback() }` |
| `Tee`, `TeeNone` | N | Match the native variant, run the side effect, return that variant |
| `ToSlice` | P | `functionalish.option.to_vec` |
| `Zip` | P | `functionalish.option.zip`, returns `Option<(T, U)>` |
| `ZipWith` | N | Map the tuple from `functionalish.option.zip` |
| `Flatten` | N | `Option.and_then(move nested) { move inner => inner }` |
| `Contains` | N | Native match with equality on `.Some` |
| `Pair`, `PairOf` | N | `(T, U)`, `(first, second)` |

<a id="result"></a>
## `result/result.go`

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Result`, `Ok`, `Err` | N | `Result<T, E>`, `.Ok(value)`, `.Err(error)` |
| `Try` | N | `try { fallible_call()? }` returns a native result |
| `IsOk`, `IsErr` | N | `is_ok`, `is_err` |
| `Unwrap`, `UnwrapErr` | N | `Result.value(result)?`, `Result.error(result)?`, typed `NotFound` instead of panic |
| `UnwrapOr`, `UnwrapOrElse` | N | Native result methods with snake_case names |
| `ToOption`, `FromOption` | N | `Result.ok(move result)`, `Option.ok_or(move option, move error)` |
| `Map`, `MapErr`, `Bind` | N | `Result.map`, `Result.map_err`, `Result.and_then`, or native `?` |
| `OrElse` | N | Match `.Err(e)` and call the fallback, keep `.Ok` unchanged |
| `Tee`, `TeeErr`, `Contains` | N | Native match and side effect or equality |
| `Flatten` | N | `Result.and_then(move nested) { move inner => inner }` |
| `Zip` | P | `functionalish.result.zip`, first argument error wins |
| `ZipWith` | N | Map the tuple from `functionalish.result.zip` |
| `Sequence`, `Traverse` | P | `functionalish.result.sequence`, `traverse`, stop at first error |

<a id="tuple"></a>
## `tuple/tuple.go`

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `T2`, `T3`, `T4`, `Pair` | N | Native two-, three-, four-element tuples |
| `Of`, `Of3`, `Of4`, `PairOf` | N | `(a, b)`, `(a, b, c)`, `(a, b, c, d)` |
| `Unpack`, `Fst`, `Snd`, `Thd`, `Fth` | N | Destructuring and `.0`, `.1`, `.2`, `.3` |
| `T2.First`, `T3.First`, `T4.First` | N | Native tuple field `.0` |
| `T2.Second`, `T3.Second`, `T4.Second` | N | Native tuple field `.1` |
| `T3.Third`, `T4.Third` | N | Native tuple field `.2` |
| `T4.Fourth` | N | Native tuple field `.3` |
| `Swap` | N | `(tuple.1, tuple.0)` |
| `Apply` on T2/T3/T4 | N | Call the function with the tuple fields |
| `MapFirst`, `MapSecond`, `MapThird`, `MapFourth`, `Map` | N | Rebuild a tuple with the transformed fields |
| `Map2`, `Map3`, `Map4` | N | Apply the same function to each field in a tuple expression |
| `Extend`, `DropFirst`, `DropSecond`, `DropThird`, `DropFourth` | N | Rebuild a tuple with the chosen fields |
| `Curry`, `Uncurry`, `FromFunc2`, `ToFunc2` | G | Returning or storing captured functions is unsupported. Use an inline callback at its call site or a named function. There are no fake function-valued wrappers |

<a id="slice"></a>
## `slice/slice.go`

`Slice<T>` becomes native `Vec<T>`, not another collection wrapper.
Prefix the added functions below with `functionalish.vec.`.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Slice`, `Of`, `FromSlice`, `ToSlice` | N | `Vec<T>`, typed vector literal, explicit `clone` or ownership move. Go slice aliasing is replaced by Blood ownership |
| `Replicate`, `Init` | N | `Vec.filled(n, move value)`, `Vec.from_fn(n) { i => ... }` |
| `Map`, `Filter`, `Fold`, `Iter` | N | `Vec.map`, `filter`, `fold`, `for_each` |
| `IsEmpty`, `Length`, `Contains` | N | `Vec.is_empty`, `len`, `contains` |
| `Head`, `TryHead`, `Item` | N | `Vec.get_cloned(0)` or `get_cloned(index)` |
| `Last`, `TryLast` | P | `last` |
| `Exists`, `ForAll` | N | `std.slice.any`, `std.slice.all` |
| `Exclude`, `Append`, `Truncate`, `Skip`, `TakeWhile`, `SkipWhile`, `Rev` | P | `exclude`, `append`, `truncate`, `skip`, `take_while`, `skip_while`, `rev` |
| `SortWith`, `SortBy`, `SortByDescending` | P | `sort_with`, `sort_by`, `sort_by_descending`, compare with `std.Ordering` |
| `Tail` | N | `functionalish.vec.skip(xs, 1)` |
| `InsertAt`, `RemoveAt`, `UpdateAt` | P | `insert_at`, `remove_at`, `update_at`, return copies and fail on bad indices |
| `Iteri`, `Mapi` | P | `iteri`, `mapi` |
| `CountBy`, `TryFind`, `TryFindBack`, `Reduce` | P | `count_by`, `find`, `find_back`, `reduce` |
| `Collect`, `Choose`, `FoldBack`, `GroupBy`, `DistinctBy`, `TryPick` | P | `collect`, `choose`, `fold_back`, `group_by`, `distinct_by`, `try_pick` |
| `Scan`, `ScanBack`, `MapFold` | P | `scan`, `scan_back`, `map_fold`. Scans include the initial state, map_fold returns a native tuple |
| `ZipWith`, `ZipWith3`, `Zip` | P | `zip_with`, `zip_with3`, `zip`, stop at shortest input |
| `Distinct`, `Except` | P | `distinct`, `except`, preserve first occurrence or all nonexcluded duplicates |

<a id="list"></a>
## `list/list.go`

Prefix methods with `functionalish.list.List.`. Methods may also use dot calls.
The same eager algorithms as the vector port are reused behind private storage.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `List`, `Of`, `FromSlice`, `Replicate`, `Init` | P | `List<T>`, `List.from_vec`, `List.replicate(value, n)`, `List.init` |
| Zero value | P | `List.new<T>()` creates empty storage |
| `All` | N | `for item in list.view_of() { ... }`, or `seq.of_vec(list.to_vec())` for an owning cursor |
| `ToSlice`, `IsEmpty`, `Length`, `Contains` | P | `to_vec`, `is_empty`, `len`, `contains` |
| `At`, `Head`, `TryHead`, `Last`, `TryLast` | P | `at`, `head`, `last`, all return native options |
| `Filter`, `Exclude`, `Append`, `Concat`, `Truncate`, `Skip`, `Tail`, `TakeWhile`, `SkipWhile`, `Rev` | P | Corresponding snake_case methods. Concat takes a `Vec<List<T>>` |
| `SortWith`, `SortBy`, `SortByDescending`, `InsertAt`, `RemoveAt`, `UpdateAt` | P | Corresponding snake_case methods, edits fail `NotFound` |
| `Iter`, `Iteri`, `CountBy`, `Exists`, `ForAll`, `TryFind`, `TryFindBack`, `Reduce` | P | `iter`, `iteri`, `count_by`, `exists`, `for_all`, `find`, `find_back`, `reduce` |
| `Map`, `Mapi`, `Collect`, `Choose`, `Fold`, `FoldBack`, `GroupBy`, `DistinctBy`, `TryPick`, `Scan`, `ScanBack`, `MapFold`, `ZipWith`, `ZipWith3` | P | Corresponding snake_case methods |
| `Zip`, `Distinct`, `Except` | P | `functionalish.list.zip`, `List.distinct`, `List.except` |

<a id="set"></a>
## `set/set.go`

Prefix with `functionalish.set.Set.` or use dot calls.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Set`, `Of`, `FromSlice`, `Empty` | P | `Set<T>`, `Set.from_vec`, `Set.new` |
| `Add`, `Remove`, `Union`, `Intersect`, `Difference`, `SymmetricDifference` | P | `add`, `remove`, `union`, `intersect`, `difference`, `symmetric_difference`, never modify the receiver |
| `Contains`, `Len`, `IsEmpty`, `IsSubset`, `IsSuperset` | P | Corresponding snake_case methods |
| `Filter`, `Exclude`, `ForAll`, `Exists`, `CountBy`, `Iter` | P | Corresponding snake_case methods |
| `Map`, `Collect`, `Choose`, `Fold`, `ToSlice` | P | `map`, `collect`, `choose`, `fold`, `to_vec` |
| `All` | N | Iterate `set.view_of()`. No extra iterator factory wrapper |

<a id="validation"></a>
## `validation/validation.go`

There is no new validation container. Use native `Result<T, Vec<E>>`.
An error variant remains a failure even if manually constructed with an empty vector.
The port's `failure` constructor requires at least one error.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Validation`, `Success` | N | `Result<T, Vec<E>>`, `.Ok(value)` |
| `Failure` | P | `functionalish.validation.failure(errors)`, nonempty contract |
| `FromResult`, `FromOption` | P | `functionalish.validation.from_result`, `from_option` |
| `IsSuccess`, `IsFailure`, `Unwrap`, `UnwrapOr`, `UnwrapOrElse`, `UnwrapErrors` | N | Native result queries, value/error access and fallback methods |
| `ToResult`, `ToOption` | N | Already a result, `Result.ok(move value)` |
| `Map`, `Bind` | N | `Result.map`, `Result.and_then`. Bind still short-circuits |
| `MapError` | P | `functionalish.validation.map_error`, maps each individual error |
| `Map2`, `Map3`, `Map4`, `Map5` | P | `functionalish.validation.map2` through `map5`, consuming native results. Error vectors concatenate in argument order, even after an earlier failure |
| `Sequence`, `Traverse` | P | `functionalish.validation.sequence`, `traverse`, visit all items and preserve error order |
| `Apply` | G | The original validation containing a captured/effectful function is blocked. Added `validation.apply` accepts a pure named `seq.Transform` object wrapped in a native Result and accumulates both operands' errors. Its pure-object variant is tested, not a claim that arbitrary Go function values work |

<a id="kv"></a>
## `kv/kv.go`

The original `functionalish.kv` vector helpers remain explicitly eager conveniences.
Lazy counterparts use native tuple cursors, `functionalish.seq`, and `functionalish.kv.lazy`.
Both forms preserve duplicate keys until map materialisation.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Seq2` | G | The captured Go function type is blocked. Pure pair pipelines use a concrete `I: std.Iter<(K, V)>`, not an eager vector substitute |
| `Of` | L | `seq.of_map(move map)` defers entry conversion to first pull. It buffers owned entries because returning a cloned generic key from keys_view is compiler-blocked, reproduced in map_key.blood.txt. It does not claim constant-memory map iteration |
| `FromSeq`, `ToSeq` | N | Native tuple cursors already have the same item representation. Passing the cursor through needs no materialisation |
| `Filter`, `Map` | L | `seq.filter` and `seq.map` with named tuple predicates/transforms. Only demanded pairs are processed |
| `MapValues`, `MapKeys`, `Keys`, `Values` | L | `kv.lazy.map_values/map_keys/keys/values`, one pair per pull. Mapping keys does not merge collisions |
| `Fold`, `ContainsKey` | N | `seq.fold` with tuple fields, or `seq.exists(mut source) { pair => pair.0 == key }`. The membership query short-circuits without consuming later pairs |
| `ToMap` | P | `seq.to_map(mut source)`, consumes pairs directly and overwrites duplicate keys in source order |

<a id="seq"></a>
## `seq/seq.go`, `seq_extra.go`, `seq_result.go`, `chunked.go`

**L** rows use `functionalish.seq`. The separate `functionalish.vec` functions remain eager.
Streaming adapters pull only what their operation needs. Whole-input operations defer buffering to
the first pull. Terminals consume when called, as their Go counterparts do.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Seq` | G | A Go restartable captured iterator factory has no corresponding stored-closure type. The port uses consuming concrete `I: std.Iter<T>` cursors instead |
| `FromIter` | P | `seq.from_iter` consumes a native `I: std.Iter<T>` unchanged. It does not convert a Go range-over-function callback |
| `OfSlice` | L | `of_vec`, snapshots and owns values. `into_iter` consumes a native vector without cloning its elements |
| `Range`, `RangeStep` | L | `range_step(start, end, step)` for `i64`, or native `std.iter.range` for `u64`. Zero step violates a contract. Stops safely when the next signed step would overflow |
| `Empty`, `Singleton` | N | Native empty/singleton vectors followed by `into_iter` |
| `Replicate` | L | `seq.replicate(value, count)` stores one value and clones only the next demanded item, not an eagerly filled vector |
| `Init`, `InitInfinite` | L | `seq.init`, `seq.init_infinite`, a named `Transform<u64, T>` runs only on a pull. Finite zero count does not invoke it. Infinite indices wrap explicitly at u64.MAX |
| `Unfold` | L | `seq.unfold(seed, generator)` with a named `Unfolder<S, T>` owns its state. None stops generation. No captured or capability-bearing generator is stored |
| `Filter`, `Map`, `Choose`, `Collect` | L | `filter`, `map`, `choose`, `collect`, using `Predicate` or `Transform` implementations. Collect materialises only each transform's returned inner vector |
| `Exclude` | L | Use a named inverse `Predicate` with lazy `filter`. The original captured/effectful predicate form remains blocked |
| `Truncate`, `Skip`, `TakeWhile`, `SkipWhile` | L | `take`, `skip`, `take_while`, `skip_while`. Take performs no extra upstream pull |
| `Tail` | N | `seq.skip(move source, 1)` |
| `Append`, `Zip` | L | `append` and `zip`, two sources at a time. Nest for more sources. Zip stops at the shorter input |
| `ZipWith`, `ZipWith3`, `Map2`, `Zip3` | N | Nest lazy zip and map with a tuple-transform object. Use native tuple fields instead of Pair/Triple fields |
| `Cycle` | L | `cycle_iter(cursor)` restarts a clone of the initial pure cursor. It supports repeating composed cloneable cursors without materialising them. `cycle(vector)` remains a snapshot convenience. Empty input terminates rather than spinning forever as the Go source does |
| `StepBy` | L | `step_by`, positive-step contract |
| `Fold` | P | `fold(move source, initial, callback)`, consumes the cursor directly |
| `TryPick` | P | `try_pick(mut source, callback)`, stops on first Some and leaves the cursor after that item |
| `Head`, `TryHead` | N | `source.next()`, returns native Option |
| `Item` | N | Skip the requested count and pull once, returns Option |
| `IsEmpty` | N | Pull once and test `.is_none()`. This consumes that item, unlike replaying a Go factory |
| `Iter` | N | Native iterator loop, or repeatedly call `next` |
| `ToSlice` | P | `to_vec(move source)` consumes the cursor directly |
| `CountBy`, `Exists`, `ForAll`, `TryFind` | P | `seq.count_by/exists/for_all/find(mut source, callback)`, process pulls directly. Quantifiers/find stop at the decisive item. Callbacks are inline rather than stored and can use caller capabilities |
| `ExactlyOne`, `TryExactlyOne` | P | `seq.exactly_one(mut source)`, pulls at most two items and returns native Option |
| `Length`, `Contains`, `Iteri` | P | `seq.length/contains/iteri(mut source)`. No snapshot is built. Contains stops at its first match |
| `Last`, `TryLast`, `TryFindBack`, `TryFindIndex`, `TryFindIndexBack` | P | `seq.last/find_back/find_index/find_index_back`. Each works directly on pulls. FindIndex stops early, back queries retain only the last matching item/index |
| `Reduce`, `ReduceBack` | P | `seq.reduce` streams with a consuming binary callback. `seq.reduce_back` buffers only when the terminal is called, then reduces right-to-left |
| `SortWith`, `SortBy`, `SortByDescending`, `Rev` | L | `seq.sort_with/sort_by/sort_by_descending/rev`. Named Comparer/Projection objects run after input buffering on the first pull. No source work is performed at construction |
| `InsertAt`, `RemoveAt`, `UpdateAt` | L | `seq.insert_at/remove_at/update_at`. These edit while streaming. Missing indices are no-ops, matching the Go seq API rather than the checked vector-edit API |
| `Permute` | L | `seq.permute` buffers and computes destinations on first pull. Invalid/duplicate destinations trap rather than creating zero-filled holes. The separate vec.permute retains its typed NotFound API |
| `Indexed` | L | `seq.indexed` pairs each pull with its u64 index without materialising |
| `Mapi` | L | Map a named tuple-transform object over `seq.indexed(source)`. The existing eager `vec.mapi` is a separate alternative |
| `Pairwise`, `Scan` | L | `seq.pairwise/scan`. Pairwise holds one preceding item. Scan yields the initial state before pulling its source and uses a named Folder thereafter |
| `ScanBack` | L | `seq.scan_back`, a named BackFolder runs after buffering on first pull, retaining all right-scan states |
| `FoldBack`, `MapFold` | P | `seq.fold_back` buffers at terminal invocation. `seq.map_fold` processes each pull once, returning mapped values and final state without an input snapshot |
| `Windowed`, `ChunkBySize` | L | `seq.windowed/chunk_by_size`. A first window needs size items, each later window needs one new item, and each chunk needs at most size items. Zero size performs no pulls |
| `SplitInto` | L | `seq.split_into` buffers on first pull to determine chunk sizes, then copies only the demanded chunk. Zero count returns empty without pulling, stronger than the Go source's unnecessary zero-count materialisation |
| `ChunkedSeq` | G | The captured function type is blocked. The pure equivalents are real `std.Iter<Vec<T>>` window/chunk/split cursors |
| `ChunkedToSeq` | N | Identity on a native `I: std.Iter<Vec<T>>`, with no eager vector conversion |
| `ChunkedSeq.ToSlice` | P | `seq.to_vec(move source)`, asks for each chunk as it is consumed |
| `ChunkedSeq.ForEach` | N | Native iterator loop, without collecting the chunk stream first |
| `Distinct`, `DistinctBy`, `Except` | L | `seq.distinct/distinct_by/except`. Distinct variants grow only a seen-key set. Except materialises the exclusion on first pull, then streams the main input |
| `GroupBy`, `CountByKey`, `Partition` | P | `seq.group_by/count_by_key/partition` are consuming terminals, as in Go. They work directly on source pulls and preserve within-group/partition order |
| `Concat`, `Interleave`, `Intersperse` | L | `seq.concat/interleave/intersperse`. Concat pulls one active inner cursor. Interleave includes one unmatched final left item. Intersperse holds at most one pending source item |
| `Unzip` | P | `seq.unzip` consumes pair pulls directly into its two output vectors |
| `AllPairs` | L | `seq.all_pairs` buffers only the right source on first pull and streams the left one item at a time. An empty right side returns immediately without scanning the left |
| `Transpose` | L | `seq.transpose_iter` turns iterator rows into real iterator columns. Input rows buffer on first pull. One owned column buffer is prepared per demanded column, and inner transforms remain deferred. `seq.transpose` is a separate vector-column convenience. Ragged rows skip missing cells |
| `Iter2`, `Exists2`, `ForAll2` | N | Zip the two sources and use a native next loop with tuple fields, stopping at the shorter source |
| `CompareWith` | P | `seq.compare_with(mut left, mut right, comparer)` stops at the first differing pair or length difference, without materialising either source |
| `OfMap` | L | `seq.of_map(move map)` defers owned-entry conversion to first pull. The generic keys_view ownership blocker currently forces an O(n) entry buffer, not claimed as constant-memory map traversal |
| `ToMap`, `ToMapBy` | P | `seq.to_map/to_map_by` consume pulls directly. Later equal keys overwrite earlier values |
| `OfOption`, `OfResult` | N | `option.to_vec` then `seq.into_iter`, using `Result.ok` for results |
| `Sum`, `SumBy` | N | `seq.fold(source, 0i64) { total, n => total + n }`, project inside the callback for SumBy |
| `Min`, `Max` | P | `seq.min/max` retain one owned best item while consuming pulls |
| `MinBy`, `MaxBy` | P | `seq.min_by/max_by` retain one best item/key, project each item once, and keep the first item on ties |
| `Average`, `AverageBy` | N | Native fold to `(sum, count)`, return None for zero count, else Some(sum.to_f64() / count.to_f64()). Choose the primitive sum type explicitly |
| `Numeric` | G | Go's numeric union constraint has no direct generic-arithmetic equivalent. Blood arithmetic is built-in on concrete numeric types |
| `Pair`, `PairOf`, `Triple` | N | Native tuples |
| `Triple.First`, `Triple.Second`, `Triple.Third` | N | Native tuple fields `.0`, `.1`, `.2` |

### `seq/fluent.go`

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Then` | N | Call the next function with the current source, or use `pipe2` |
| `FilterFn`, `ExcludeFn`, `TruncateFn`, `TakeWhileFn`, `SkipFn`, `SkipWhileFn`, `AppendFn`, `SortWithFn`, `RevFn`, `CycleFn`, `TailFn`, `MapFn`, `MapiFn`, `CollectFn`, `ChooseFn`, `SortByFn`, `SortByDescendingFn`, `DistinctFn`, `DistinctByFn`, `IndexedFn`, `PairwiseFn`, `WindowedFn`, `ChunkBySizeFn`, `ScanFn`, `FoldFn`, `GroupByFn`, `ExceptFn`, `ToSliceFn`, `LengthFn`, `SumByFn`, `MinByFn`, `MaxByFn`, `AverageByFn`, `ZipWithFn`, `ZipWith3Fn` | G | All return captured functions. Use immediate calls or inline callbacks passed directly to pipe2 through pipe8. Availability of the underlying operation is described above |

<a id="pseq"></a>
## `pseq/pseq.go`, `pseq/fluent.go`

Parallel operations are eager, as in the Go parallel package. Prefix with `functionalish.pseq`.
The PSeq constructor itself retains its source cursor and performs no pulls.
Parallel reads require Shareable inputs. Thread-crossing outputs require Portable values.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Map`, `ForEach` | P | Native par_map/par_for cover default-width inline callbacks. `map_with_workers/for_each_with_workers` accept Options and named Transform/Visitor objects. `for_n` supports inline index callbacks with caller-provided shareable capabilities |
| `Filter`, `Collect`, `Choose`, `Partition` | P | Existing inline-callback functions use default width. Corresponding *_with_workers functions accept Options and pure named predicates/transforms, preserving output order |
| `GroupBy`, `CountByKey` | P | Default functions and group_by_with_workers/count_by_key_with_workers compute keys in parallel and merge in source order |
| `Reduce` | P | `reduce` and `reduce_with_workers` accept a named Reducer. Associativity is required, not commutativity. Partial reductions merge in source order |
| `Exists`, `ForAll` | P | Default and *_with_workers functions accept a named Predicate. Atomics cooperatively suppress further predicate calls. Already-running calls may finish. Total native index dispatch still joins before returning |
| `Sum`, `SumOf` | N | Parallel reduce with a concrete numeric reducer, default an empty result to zero |
| `SumBy` | N | Native par_map projection then parallel reduce with a concrete numeric reducer |
| `Option`, `WithWorkers` | P | Explicit `Options { workers }` values and `with_workers(i64)`, not stored Go config closures. Nonpositive counts select Tasks.width. Native scoped dispatch caps actual concurrency at 64. Tests measure overlapping callbacks and verify the configured bound |
| `PSeq`, `Of`, `OfSlice`, `Seq`, `ToSlice` | P | `PSeq<I, T>`, `of(source, options)`, `of_slice(items, options)`, consuming seq/to_vec methods. Source and Options stay deferred until an operation/terminal. The cursor is single-pass, not a replayable Go factory |
| `PSeq.Map`, `PSeq.Filter`, `PSeq.Collect`, `PSeq.Choose`, `PSeq.GroupBy`, `PSeq.CountByKey`, `PSeq.ForEach`, `PSeq.Reduce`, `PSeq.Partition`, `PSeq.Exists`, `PSeq.ForAll` | P | Corresponding consuming snake_case methods retain Options. Use with_options before a step for a per-operation override. Transforms/predicates/reducers are pure shareable objects. Parallel operations themselves materialise their input, matching Go |
| `PSeq.SumBy` | N | Map a concrete numeric projection then reduce with a concrete numeric reducer. Stored Options persist across both operations |
| `MapFn`, `FilterFn`, `CollectFn`, `ChooseFn`, `ForEachFn`, `GroupByFn`, `CountByKeyFn` | G | Captured-function return values are unavailable. Use inline pipe callbacks or direct calls |

`try_map_with_workers` and `try_for_n` additionally expose native fail-fast scoped dispatch.
The first error cancels siblings and all started jobs join before return. The tests verify failure
after three calls with one worker, plus cancellation/joining of a blocked sibling with two workers.
The ordinary map/for_each paths are total even under bare parent cancellation, matching native
par_map semantics. No polling loop or scheduler is emulated in this package.

<a id="taskseq"></a>
## `taskseq/taskseq.go`

This is the largest concrete parity gap. The source Go package is lazy, sequential and I/O-capable,
not parallel. The Blood port does not present its pure pull protocol as an I/O-capable TaskSeq.

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `TaskSeq` | G | Blood cannot store a callback carrying capabilities. `taskseq.Source<T, E>` is a pure fallible pull protocol with explicit `pull` and `close`, not the same function type |
| `FromSeq` | G | The full I/O/context-aware Go factory is blocked. `taskseq.from_iter` is a tested pure consuming-cursor alternative with scope-cancellation polling |
| `MapAsync`, `FilterAsync` | G | No capability-bearing trait methods. Pure alternatives `map_fallible` and `filter_fallible` use named Transform/Predicate objects. They do not spawn tasks |
| `Take` | G | Full Go TaskSeq input is unavailable. The tested pure-source `taskseq.take` bounds pulls. Even take(0) closes the supplied owned source, unlike Go's uninvoked source callback |
| `ForEach` | G | Full Go TaskSeq/context input is unavailable. The tested `taskseq.for_each` handles pure source errors, callback errors, cleanup and scope cancellation. Inline terminal callbacks may use caller capabilities |
| `ToSlice` | G | Full Go TaskSeq/context input is unavailable. The tested pure-source `taskseq.to_vec` returns `(Vec<T>, Vec<Error<E>>)` with partial values and cleanup errors |
| Go `context.Context`, causes, deadlines | G | Scope cancellation is polled before/after operations. A `Cancelled` variant has no arbitrary Go context cause. Use native `with_timeout` for effectful scoped work, not a purported TaskSeq deadline adapter |
| Go cleanup-error joining | P | `Error.Failed { error }` and `Error.Cancelled`, operational error first, then source close errors, then cancellation if not already present. No equivalent of errors.Is/errors.As |

`repros/task_trait.blood.txt` is an actually-run rejection of a capability-bearing trait transform.
`repros/borrowed_source.blood.txt` checks successfully, then reproduces native `invalid_bir (rule 44)`.
The committed Source tests use owned state, not that unsupported borrowed form.

Lazy I/O is possible through concrete service/layer pairs. The separate `service_iteration` fixture
actually reads MemFs per pull and tests early stop, partial I/O failure followed by cleanup error,
and cancellation before I/O. It requires no materialisation and does not erase capabilities.
This is a useful fixed-type recipe, not a generic stored TaskSeq API: the compiler also rejects
`service Source<T, E>` at `<`, as reproduced in `generic_service.blood.txt`.
Each value/error type and mapping layer must be declared concretely. Pure Source.close cannot serve
as an effectful resource destructor. Real resources still need lexical ownership and `defer`.

<a id="pipe"></a>
## `pipe/pipe.go`, `pipe/helpers.go`

| Go API | Status | Blood equivalent |
| --- | --- | --- |
| `Pipe2`, `Pipe3`, `Pipe4`, `Pipe5`, `Pipe6`, `Pipe7`, `Pipe8` | P | `functionalish.pipe.pipe2` through `pipe8`, immediate inline stages, owned input, left-to-right execution |
| `Compose2` | G | The original returned captured/effectful closure is blocked. The tested `pipe.compose2` alternative returns a pure named `Composed<F, G, B>` function object, not that closure |
| `Compose3`, `Compose4` | G | Original returned closures are blocked. Nest pure compose2 objects or write a named function as an explicit alternative |
| `PipeEndoN`, `ComposeEndoN` | G | No vector of arbitrary closure values. A native loop over homogeneous function-object structs is possible, but is not this API |
| `Tap` | G | Original curried function factory is blocked. Added `pipe.tap(value, callback)` runs immediately and returns the owned value |
| `Identity`, `IsTrue`, `IsFalse`, `IsZero`, `IsNonZero`, `IsEven`, `IsOdd`, `IsPositive`, `IsNegative`, `Inc`, `Dec`, `Negate`, `Abs` | N | Native value, boolean/comparison/arithmetic expressions, and primitive `.abs()` |
| `Add`, `Sub`, `Mul`, `Div`, `Clamp`, `Not` | G | Original captured-function factories are blocked. Inline arithmetic/predicate callbacks or native std.num.clamp are direct-expression alternatives, not returned functions |
| `And`, `Or`, `Const`, `Flip`, `On`, `Partial1`, `Partial2` | G | Arbitrary captured-function factories cannot be returned. Write the direct boolean expression, reordered call, projection, or inline callback at its use site |
| `Curry2`, `Uncurry2` | G | Stored curried callback values are unavailable |
| `SignedInteger`, `UnsignedInteger`, `Integer`, `Float`, `Signed`, `Number` | G | No direct Go numeric-union constraint. Use a concrete primitive type or a method-bearing trait defined for the actual operation |

Several pipe stages cannot mutably borrow the same captured variable at once. Blood rejects that
aliasing at the call boundary even though the stages execute sequentially. Use separate state,
an explicit sequence of calls, or suitable native interior synchronisation when shared state is needed.

## Scope of verification

The 46 package tests exercise native code and the deterministic task scheduler.
They cover immutable storage, set algebra, duplicate map keys, folds/scans, ragged transpose,
checked edits/permutations, short-circuiting, native option/result/tuple recipes, validation error
ordering, actual lazy adapters, order-preserving parallel operations, and scoped sibling cancellation.
Pure source operations now have streaming, first-pull-buffered, or direct terminal routes instead
of elective eager substitutes. Tests inspect exact upstream pull counts and owned string results.
The remaining constraints are the Go captured-factory shape, effectful stored task sources, arbitrary
context causes, numeric-union constraints, and generic constant-memory map entry ownership.
They are not represented by placeholder functions.

## CI selectors, including a release-mode root

The deterministic interleaving test must run on the VM. Native release mode refuses it rather than
pretending that inline fiber execution tests interleaving. These commands were run separately:

```sh
blood test functionalish -k "parallel operations with deterministic tasks" --exact --engine vm
blood test functionalish --release --skip-tag vm_only
```

The deterministic-only test is tagged `vm_only`. A root release run can likewise use
`blood test --release --skip-tag vm_only`, followed by the exact VM selector above.
Do not silently skip the VM command. The package's default `blood test functionalish` selects the
correct engine automatically. `python3 functionalish/repros/run.py` is a separate explicit repro run,
not part of normal workspace discovery.
