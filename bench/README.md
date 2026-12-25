# Benchmarks

Run the release-mode benchmarks with Blood's native harness:

```sh
blood bench --samples 5 --warmup-ms 10 --min-ms 10
```

CI runs the same command after checking, testing and linting the workspace.
The job log includes median and p95 latency, throughput for byte-oriented operations, and peak RSS.
It also saves the raw report in the runner's temporary directory.

Fixtures and expected results are built before the first timed iteration.
Fallible operations must succeed, and fixture tests check sizes, bytes and same-length content changes.

## Roc reference workloads

The four `data.bench` cases match the payload construction and entry points in `roc-libs/bench/data.roc`.
Counts are fixed, black-boxed runtime values instead of adding the command-line argument count.
No size flags are needed.

| Benchmark | Timed API | Exact payload | Materialised result checked each iteration |
| --- | --- | --- | --- |
| `bench_json_reindent` | `data.json_prettifier.reindent(bytes, .Spaces(2))` | 140,000 records, 13,300,001 input bytes | All 24,220,002 output bytes |
| `bench_json_check` | `data.json.check(bytes)` | The same 13,300,001 bytes | Opaque successful validation result |
| `bench_base64_encode` | `data.base64.encode(bytes)` | 8,000,000 binary bytes | All 10,666,668 encoded bytes |
| `bench_base64_decode` | `data.base64.decode(text)` | 10,666,668 encoded input bytes | All 8,000,000 decoded bytes |

The compact JSON record is 94 bytes, plus its separator. It includes escaped quotes, numbers, arrays and nested objects.
Binary byte `i` is `(i * 31 + 7) % 256`, matching Roc rather than repeating a short text string.
The JSON input is about 12.68 MiB, not the previous 4.8 KiB fixture.
Reindentation is best effort, not canonical decode/sort/format. Fixture validation happens outside its timer.
`check` is Roc's grammar-only compatibility entry point, not versioned UTF-8 validation.
Base64 throughput uses 8,000,000 binary bytes per iteration in both directions, as the Roc reference does.

The optional `benchmarks.bench_native_json_decode`, `bench_native_json_encode` and `bench_native_pointer_lookup` cases are separate Blood-native workloads, not Roc reference measurements.
Decode/encode still use 4,096 records and 389,121 JSON bytes.
Pointer lookup still selects `/a~1b/0/id` from `{"a/b":[{"id":9007199254740993}]}` and includes encoding the selected value, as before.

Other workloads are unchanged:

| Cases | Exact workload |
| --- | --- |
| Torrent bencode decode/encode | 300,000 name/size dictionaries, 8,777,782 input bytes |
| Torrent piece store/verify | 4,194,304 bytes, 16,384-byte blocks, byte `i = (i * 131) % 256`, including SHA-1 verification and the returned data copy |
| Torrent peer frame decode | 1,000 identical piece frames, each 16,397 bytes with a 16,384-byte zero payload, 16,397,000 stream bytes |
| IRC parse/format | The original 113-byte tagged PRIVMSG fixture. Parse still includes its trailing-text accessor, format still formats a parsed message |

## Content observation and its cost

Numeric and Boolean `black_box()` are native compiler intrinsics. Inspection of emitted IR found:

```llvm
call i64 asm sideeffect "", "=r,0,~{memory}"(i64 7)
```

There is no native aggregate/slice black-box API. The benchmarks use per-iteration numeric barriers and non-inlined, content-observing sinks instead:

- Byte/string producers compare their entire output with the expected bytes through `std.bytes.eq`, then black-box the Boolean result and assert it
- JSON and bencode decoding compare the complete materialised tree, including nested fields and string/number contents, with an untimed expected tree
- IRC parsing compares all message fields, including tags and prefix, not only trailing-text length
- Peer decoding checks frame metadata and the complete payload. Piece verification checks all returned bytes after its existing hash verification
- Validation black-boxes and asserts its success result. Final lengths/counts still feed the return checksum, but they are no longer the only observations

These are **producer-plus-verification** timings, not isolated codec latency.
Every byte equality adds a full read of both equal buffers. Tree equality adds a complete borrowed traversal without another encode or tree copy.
Expected results increase the working set, and barriers, comparisons, assertions, checksum updates and result destruction are timed.
Do not subtract an assumed constant verification cost or compare these numbers directly with Roc's length-only sink.

The 5 KiB Base64 audit did not establish DCE. The original optimized loop still called `std.enc.base64_str`, whose bulk encoder contained input loads, AVX2 shuffles and output stores.
After the change, generated code retained that call plus a call to the non-inlined byte sink, and the sink called `std.bytes.eq`.
The JSON sink called the full derived `std.json.Value` equality implementation.
On one local run, unchanged 5,376-byte Base64 input measured 402 ns before and 339 ns with the full sink. Host variation prevents treating that difference as an overhead estimate or a speedup.

The larger reference-sized run completed all 13 cases with five timed samples.
Its four reference medians were 36.41 ms reindent, 22.03 ms check, 1.59 ms Base64 encode and 7.85 ms Base64 decode, including verification.
Those measurements replace the tiny-cache cases and the different canonical-format API, not an apples-to-apples speed comparison with them.

For inspection or another local run:

```sh
blood bench --samples 5 --warmup-ms 10 --min-ms 10 --save .blood/bench-reference.json
nm -A --defined-only .blood/store-main/k2-objects/*.o
objdump -dr .blood/store-main/k2-objects/*.o > .blood/bench.asm
blood test data/codecs_bench.blood bench/fixtures_tests.blood protocols/torrent/benchmarks.blood protocols/irc/benchmarks.blood
```

The native harness calibrates iteration counts. In the reference run the large cases used one iteration per timed batch, without a manually imposed repeat count.

These are measurements, not fixed timing gates.
Shared CI runners vary too much for a useful hard latency threshold.
Use the same machine and `blood bench --save NAME` / `blood bench --compare NAME` for local comparisons.
