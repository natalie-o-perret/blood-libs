# blood-libs

Blood libraries.

Companion to [go-libs](https://github.com/natalie-o-perret/go-libs) and
[roc-libs](https://github.com/natalie-o-perret/roc-libs).

## Packages

Each directory with a `package.blood` is its own Blood package.

| Directory | Namespace | Scope |
| --- | --- | --- |
| [`data`](data) | `data.pointer`, `data.path` | RFC 6901 JSON Pointer decoding, lookup and immutable replacement |

The first port is the JSON Pointer layer from `roc-libs/data`.
Other packages and the rest of the data collection are not ported yet.
Blood's existing JSON types and codecs are reused rather than duplicated.

## Use

From an existing Blood package:

```sh
blood pkg add github:natalie-o-perret/blood-libs --branch main --path data --name data
```

## Development

Needs [Blood 0.0.19](https://github.com/anomalyco/blood/releases/tag/v0.0.19), also pinned in CI,
and Clang 16 or newer for native tests.
The root `workspace.blood` links all packages.

```sh
blood check
blood test
blood lint
```

The same commands work from an individual package directory.

## Licence

MIT.
