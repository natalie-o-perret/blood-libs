# Port status

The target is full Go and Roc library and application coverage.
That target is not met yet. Native equivalents, documented adaptations and missing behaviour are separate things.

Reference snapshots:

- [roc-libs](https://github.com/natalie-o-perret/roc-libs/tree/1c66106f29c872c25d10ffcbcb3629b786db36bb)
- [go-libs](https://github.com/natalie-o-perret/go-libs/tree/71d13e4567caa8d5edbb2cd3ec5382b40a54f0f7)

## Coverage

| Area | Available | Remaining work or differences |
| --- | --- | --- |
| Data core | Pointers, bounded traversal/transforms, selectors, request examples and output formats | JSON values replace Go reflection and cyclic runtime values. See [CORE.md](data/CORE.md) |
| Codecs | Roc JSON/JSONC, TOML, XML, YAML, Base64 and highlighting APIs, Go XML formatting, typed adapters and tested native streams | Roc TOML/YAML profiles are deliberately subsets. Wider native APIs and remaining Go differences are mapped in [CODECS.md](data/CODECS.md) |
| Identifier masking | Consistent key/value masking, exact integer handling, failure propagation | Uses JSON values and pinned Unicode 15.0.0 categories, not Go runtime numeric types |
| Barcodes | Twelve readers, ten writers and checked native ownership | NUL-bearing payloads fail explicitly. Payload bytes and symbol selection can differ from gozxing |
| Functional helpers | Immutable collections, streaming/deferred iterators, validation and bounded parallel operations | Captured factories and generic effectful TaskSeq remain blocked. Map sources buffer on first pull. See [the full inventory](functionalish/PARITY.md) |
| SQL | Explicit typed bindings, queries and native transactions, tested on SQLite | Native adapters materialise raw rows. Other adapters are not verified |
| API docs | Safe/offline Scalar and Swagger pages, explicit OpenAPI schemas, structured bindings and a runnable HTTP example | No Go source analyser or implicit reflection. Assets must be present at startup. Both UIs render offline, with fallback fonts |
| Terminal UI | Keys, mouse, editor, styles, frames, tables and runnable demo | Five private-PTY scenarios pass. Non-Linux hosts are not checked |
| FTP | Wire codecs, client/server, confined disk backend, TOML configuration, ftpd and pinned concurrent append | Native TLS is TLS 1.3-only, unaudited and lacks session reuse. Failed appends can leave partial bytes. Strict size limits require cooperating external writers |
| HTTP helpers | Forms, Link fields, retries and OpenAPI parameter encoding | Kept separate from native `http`, under `http_helpers` |
| Mail | SMTP/POP3 framing, commands, headers, dot transparency and MIME text | Protocol helpers, matching Roc's scope, not mail transport daemons |
| IRC | Wire codecs, sessions, routing, DCC/XDCC, validated TLS, TOML configuration, durable history and reconnecting multi-network bouncer | bcrypt accounts, client certificates and STS are unavailable. DCC orchestration and the ircx flag/list UI remain partial. See [source parity](protocols/irc/README.md#source-feature-parity) |
| SFTP | V3 wire types, clients, channels, confined disk backend and real stdio client/server | No bundled SSH transport. Full native metadata needs Linux 6.6+, other platforms are not checked |
| BitTorrent | Bencode, exact info hashing, trackers, peers, verified downloads and atomic CLI output | Fourteen loopback scenarios pass, including cancellation and publication races. External trackers/TLS are not checked |

## Verification

CI fetches the checked-in dependency lock, checks types, runs tests and lint, exercises local integrations and runs release-mode benchmarks.
Network tests use local fake peers and services, not public infrastructure or real downloads.
Native barcode C boundaries are checked with sanitizers.
The 13 benchmarks include Roc-sized data workloads and full-content result checks.
Timings include verification overhead and are measurements, not fixed speed gates. See [bench/README.md](bench/README.md).

Package READMEs describe exact commands and limits.
Passing these checks does not make Blood's pre-alpha cryptography, TLS or compiler production-ready.

## Newer toolchain investigation

Blood 0.0.23 was checked in an isolated Ubuntu container against the same source snapshots as 0.0.19.
It fixes unrelated sibling traits interfering with method resolution.
It still rejects captured closure returns, capability-bearing trait methods and generic services.
The borrowed task-source reproduction still fails native lowering with `invalid_bir (rule 44)`.
Concrete lazy I/O service iteration passes on both versions.

A seven-line patch for HTTP `SizedEmpty` response matching, consumed TLS client configuration and SQLite Clock providers passed 46 focused tests in default and release modes on both SDKs, in copied snapshots only.
The newer API-docs renderer adds another migration requirement: `http.SafeHtml` and `http.HtmlBuf` are unresolved on 0.0.23.
The same frozen source passed 320 tests on 0.0.19, so the renderer failure is a real upgrade difference.
No migration repairs were applied to the active checkout.
The project remains pinned to 0.0.19. Host configuration was not changed.
