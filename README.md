# blood-libs

Blood libraries.

Companion to [go-libs](https://github.com/natalie-o-perret/go-libs) and
[roc-libs](https://github.com/natalie-o-perret/roc-libs).

## Packages

Each directory with a `package.blood` is its own Blood package.

| Directory | Namespace | Scope |
| --- | --- | --- |
| [`data`](data) | `data` | Codecs, pointers, traversal, selectors, schema examples, rendering and highlighting |
| [`data/anonymize`](data/anonymize) | `anonymize` | Non-mutating identifier masking with consistent references |
| [`data/barcode`](data/barcode) | `data.barcode` | Twelve barcode readers and ten writers through native ZXing |
| [`sql`](sql) | `typed_sql` | Explicit typed row mapping and query helpers over Blood's SQL adapters |
| [`tui`](tui) | `tui` | Incremental keyboard/mouse decoding, editing, styles, screens and tables |
| [`api-docs`](api-docs) | `api_docs` | Scalar, Swagger UI, explicit OpenAPI schemas and typed HTTP routing |
| [`functionalish`](functionalish) | `functionalish` | Immutable collections, iterator adapters, validation and parallel operations |
| [`protocols/sftp`](protocols/sftp) | `sftp` | SFTP v3 framing, attributes, typed operations and stream-based clients/servers |
| [`protocols/torrent`](protocols/torrent) | `torrent` | Bencode, metainfo, trackers, peers, verified downloads and a CLI |
| [`protocols/ftp`](protocols/ftp) | `ftp` | FTP wire codecs, clients, servers and FTPS |
| [`protocols/http`](protocols/http) | `http_helpers` | Forms, Link fields, retries and OpenAPI parameter encoding |
| [`protocols/mail`](protocols/mail) | `mail` | SMTP/POP3 framing, headers, dot transparency and MIME text |
| [`protocols/irc`](protocols/irc) | `irc` | IRC framing, TLS applications, sessions, history, bouncer and DCC/XDCC |

The target is full Go and Roc parity, including their applications.
The migration is in progress. [PORTING.md](PORTING.md) tracks coverage and blockers.
Package READMEs describe implemented APIs and limits.
Blood's existing JSON types, SQL adapters and transaction helpers are reused rather than duplicated.

Blood and its cryptography/TLS are pre-alpha and unaudited.
Don't use these network applications in production.

## Use

From an existing Blood package:

```sh
blood pkg add github:natalie-o-perret/blood-libs --branch main --path data --name data
```

## Development

Needs [Blood 0.0.19](https://github.com/anomalyco/blood/releases/tag/v0.0.19), also pinned in CI,
and Clang 16 or newer plus lld for native tests.
Integration scripts also use Python 3 and Node.js.
Barcode tests also need ZXing-C++ 3.1.1 development headers and its shared library.
See [the barcode setup](data/barcode#native-dependency) for compiler search paths.
The root `workspace.blood` links all packages.

```sh
blood pkg fetch
blood check
blood test
blood lint
blood bench --samples 5 --warmup-ms 10 --min-ms 10
```

The same commands work from an individual package directory.
CI runs the workspace checks, tests, lint and [benchmarks](bench).

## Licence

MIT.
