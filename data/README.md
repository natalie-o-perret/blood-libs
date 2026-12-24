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

Array indexes must be decimal digits without leading zeroes, except `0` itself.
Empty indexes, `-`, negative numbers and values beyond `u64` are invalid.
Replacement never inserts missing keys, creates parents or appends array elements.
Inputs and replacements are not modified.

Duplicate object keys follow Blood's `std.json.Value.get`: the last member wins.
Replacement preserves member order and changes only that last member.
Number tokens are not converted to floating point.

Failures use `data.Error`: `InvalidPointer`, `TooDeep`, `MissingKey { key }`,
`IndexOutOfBounds { index }`, and `ExpectedContainer`.

## Development

From this directory or the repository root:

```sh
blood check
blood test
blood lint
```
