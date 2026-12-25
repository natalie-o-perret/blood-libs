# data

Pure structured-data helpers for Blood.
Uses `std.json.Value`, including its exact number tokens, rather than a separate value tree.
The package has no filesystem, network or process capabilities.

## JSON pointers

Ported from [`DataPointer`](https://github.com/natalie-o-perret/roc-libs/blob/1c66106f29c872c25d10ffcbcb3629b786db36bb/data/DataPointer.roc)
and [`DataPath`](https://github.com/natalie-o-perret/roc-libs/blob/1c66106f29c872c25d10ffcbcb3629b786db36bb/data/DataPath.roc).

| Function | Behaviour |
| --- | --- |
| `data.pointer.decode(text)` | Decode an RFC 6901 pointer into path segments |
| `data.pointer.index(text)` | Parse a canonical unsigned array index |
| `data.path.get(value, pointer)` | Return an owned copy of an existing node |
| `data.path.set(value, pointer, replacement)` | Replace an existing node in a new tree |

```blood
test "replace a JSON node" {
    let value = std.json.decode<std.json.Value>(r#"{"items":["old"]}"#)?
    let replacement = std.json.Value.Str { value: "new" }
    let changed = data.path.set(value, "/items/0", replacement)?
    assert data.path.get(changed, "/items/0")? == replacement
    assert data.path.get(value, "/items/0")? == std.json.Value.Str { value: "old" }
}
```

An empty pointer selects the root, and `/` selects an empty object key.
`~0` decodes to `~`, and `~1` to `/`.
URI fragments such as `#/items/0` are not accepted, and percent escapes stay literal.
Pointers support at most 128 segments.

`get` checks only the selected subtree immediately before copying it, with a limit of 128 nested containers.
Unselected branches are neither scanned nor copied, so unrelated deep values do not prevent a scalar lookup.
An empty pointer selects and checks the whole tree.
`set` checks the whole input and replacement before copying, and limits the result to 128 nested containers.
Excess depth, including replacement growth, reports `data.Error.TooDeep`. Rejected result trees are discarded iteratively.
This tree-safety bound is separate from the pointer segment limit.
Rejected inputs remain borrowed. Use `data.core.discard(move value)` for stack-safe cleanup of manually built deep trees.

Array indexes must be decimal digits without leading zeroes, except `0` itself.
Empty indexes, `-`, negative numbers and values beyond `u64` are invalid.
Replacement never inserts missing keys, creates parents or appends array elements.
Inputs and replacements are not modified.

Duplicate object keys follow Blood's `std.json.Value.get`: the last member wins.
Replacement preserves member order and changes only that last member.
Number tokens are not converted to floating point.

Failures use `data.Error`: `InvalidPointer`, `TooDeep`, `MissingKey { key }`,
`IndexOutOfBounds { index }`, and `ExpectedContainer`.

## Traversal, queries and output

| Namespace | Scope |
| --- | --- |
| `data.walk` | Pre-order traversal with typed key/index paths and caller-owned state |
| `data.transform` | Post-order immutable transformations |
| `data.query` | Compiled selectors using Roc's documented query subset, not full jq |
| `data.schema_example` | Bounded request examples from supported schema shapes and local references |
| `data.pretty` | Trees, Markdown tables, CSV, gron, newline-delimited JSON and record output |
| `data.core` | Validated canonical JSON and shared value helpers |

See [CORE.md](CORE.md) for APIs, source mappings and limits.
Traversal and canonical output use sorted, last-member-wins object semantics.
Pointer replacement keeps its original member-order-preserving behaviour.

[Identifier masking](anonymize) is a separate package with a random capability.
[Barcode encoding and decoding](barcode) is a separate native ZXing binding.

## Codecs and highlighting

`data.json`, `data.jsonc`, `data.toml`, `data.yaml` and `data.xml` provide the Roc codec profiles.
`data.base64` handles binary Base64, and `data.json_prettifier` handles byte/string reindentation.
`data.xml_go` provides the Go formatter's two-space markup layout while preserving mixed content and lexical namespace prefixes.
The format-specific `*_highlight` namespaces produce tokens.
Use `data.highlight.render` before writing them to a terminal.
Raw source tokens are not sanitised terminal output.

See [CODECS.md](CODECS.md) for version profiles, errors and native equivalents.

## Development

From this directory or the repository root:

```sh
blood check
blood test
blood lint
```
