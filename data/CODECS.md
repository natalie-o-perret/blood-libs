# Data codecs

There are two deliberately different interfaces:

- `data.*` ports Roc's pure, versioned value-tree codecs and highlighting
- Native `std.json`, `toml`, `yaml` and `xml` APIs cover typed JSON, wider TOML/YAML syntax and token streams

All codec functions are pure. Reading, writing and propagating stream I/O errors belong to the caller. A value tree is `std.json.Value`, with exact `Number.text` tokens. XML has its own ordered document tree.

## Public codec APIs

Unless stated otherwise, these functions fail with `data.codec.Error`. `V` below means `std.json.Value`.

| Namespace | API |
| --- | --- |
| `data.json` | `decode(str) -> V`, `encode(V) -> str`, `compact(str) -> str`, `format(str) -> str` |
| `data.json` | `validate(str, Version)`, `check_version([u8], Version)`, compatibility `check([u8])`, `is_valid([u8]) -> bool` |
| `data.jsonc` | `strip(str) -> str`, `decode(str) -> V` |
| `data.toml` | `decode(str) -> V`, `decode_version(str, Version) -> V`, `validate(str, Version)`, `encode(V) -> str`, `format(str) -> str`, `format_version(str, Version) -> str` |
| `data.yaml` | TOML's APIs plus `encode_version(V, Version) -> str` |
| `data.xml` | `decode(str) -> Document`, `decode_version(str, Version) -> Document`, `validate(str, Version)`, `encode(Document) -> str`, `encode_version(Document, Version) -> str`, `format(str) -> str`, `format_version(str, Version) -> str` |
| `data.xml_go` | `format(str) -> str`, `valid([u8]) -> bool`, Go-style layout with strict XML validation |
| `data.base64` | `encode([u8]) -> str`, `decode(str) -> Vec<u8>` |
| `data.json_prettifier` | `reindent([u8], Indent) -> Vec<u8>`, `reindent_str(str, Indent) -> str`, neither validates JSON |

`Indent` is `.Tab` or `.Spaces { count: u8 }`. Reindentation is best effort, even for malformed input. It has no output budget. Use it with trusted layout settings, or use native `std.json.format_pretty_with` with `PrettyOptions.max_output` for budgeted formatting.

Typed adapters are available for both `data.toml` and `data.yaml`:

- `decode_as<T: std.Json>(str) -> T`
- `decode_as_version<T: std.Json>(str, Version) -> T`
- `encode_as<T: std.Json>(T) -> str`
- YAML also has `encode_as_version<T: std.Json>(T, Version) -> str`

These retain the **Roc subset**, not the native full-format grammar. Decoding also fails with `std.json.Bad` for field/type mismatches. Encoding writes the same layout as the value-tree codec. It does not imitate Go's TOML table layout or YAML block layout. Derive `std.Json` on the record. JSON itself already has native `std.json.decode<T>` and `std.json.encode<T>`, so no duplicate adapter is added.

`std.Json.to_json` is infallible. The native JSON encoder writes non-finite `f64` values as `null`. Typed TOML/YAML adapters inherit that conversion, so pass finite, JSON-representable values. They cannot reproduce Go's failing custom marshal hooks or special-float/date-time type binding. An unsupported Blood type fails the `std.Json` constraint at compile time, rather than a Go `any` runtime check.

### Values, versions and layout

- JSON objects decode last-member-wins and encode with UTF-8 lexical key order through `data.core.encode`. Number spelling stays exact, including `-0`, large integers and huge exponents. `compact` preserves source member order and duplicates. `format` sorts keys, uses two spaces and adds a newline
- JSONC replaces comments and trailing commas with spaces, keeping byte offsets and line endings. It does not add JSON5 syntax
- TOML requires an object root when encoding. It rejects null, unsupported numbers and integers outside signed 64-bit range. Keys are sorted, nested tables are inline, output ends with a newline
- YAML encodes sorted JSON-style flow YAML with a newline. Version 1.1 adjusts exponent spelling to retain numeric interpretation. Non-printable characters and non-ASCII line breaks are escaped
- XML formatting is compact and does not add whitespace or a final newline. This preserves mixed content. `Attribute` has `name` and `value`. `Node` has `Element { name, attributes, children }`, `Text`, `Comment` and `Instruction { target, data }`. `Document` has `declaration`, `before`, `root` and `after`
- Base64 uses the standard alphabet with terminal `=` padding. Like Roc, it accepts non-zero unused tail bits. It rejects whitespace, missing padding and interior padding

| Codec | `Version` | Default | Scope and limits |
| --- | --- | --- | --- |
| JSON | `.Rfc4627`, `.Rfc7159`, `.Rfc8259` | RFC 8259 | 128 containers in decoded/encoded trees, 10,000 in validation, compaction and highlighting. RFC 4627 requires an object/array root |
| TOML | `.V1_0`, `.V1_1` | 1.0 | 128 containers. Comments, dotted keys, ordinary tables, single-line strings, arrays and inline tables. Multiline strings, dates/times, special floats and arrays of tables are unsupported |
| YAML | `.V1_1`, `.V1_2` | 1.2 core | 128 containers. One document, string keys, block/flow collections and single-line scalars. No anchors, aliases, tags, multiline scalars/flow collections or complex keys |
| XML | `.V1_0`, `.V1_1` | 1.0 Fifth Edition | 128 elements. No DTDs, custom entities, standalone declaration metadata, non-UTF-8 declarations or namespace expansion |

The native TOML parser stops at 64 levels. The Roc adapter uses a separately tested bounded subset reader when needed to preserve its 128-container contract. YAML also applies native budgets of 256 MiB input, 64 MiB decoded text and 1,000,000 nodes, returning `TooLarge`.

YAML 1.1 resolves legacy booleans, octal, binary, underscores and base-60 numbers. Version 1.2 leaves legacy booleans and timestamps as strings. Base-prefixed numbers are bounded to signed 64-bit, base-60 magnitude to unsigned 64-bit. YAML directives must match the selected version.

XML declarations must match the selected version. An absent declaration means 1.0, so XML 1.1 requires one. XML 1.1 allows restricted controls only through character references and normalises its additional line endings. The five predefined entities and valid numeric references are decoded. External resources are never fetched.

### Errors and positions

- `InvalidJson`, `InvalidJsonC`, `InvalidUtf8`, `InvalidToml` and `UnsupportedToml` carry zero-based UTF-8 byte offsets
- JSON Unicode decoding errors point at the opening quote. Syntax validation accepts escaped lone surrogates, while tree decoding rejects them. `check_version` validates UTF-8, the compatibility `check` is grammar-only
- `InvalidBase64.at` identifies the offending four-character group
- `InvalidXml` and `UnsupportedXml` count bytes after XML line-ending normalisation, including an initial BOM
- `InvalidYaml` and `UnsupportedYaml` carry one-based physical lines. The native YAML package exposes no node spans, so repeated-scalar diagnostics use the first occurrence and some unsupported-node errors report line 1
- Typed field/type failures are `std.json.Bad` positions in the generated JSON projection, not the original TOML/YAML. Use `Bad.format`, `format_in`, `offset`, `path` or `location` when handling native JSON errors
- `InvalidNumber` retains the bad token. `InvalidTomlValue` and `InvalidXmlValue` describe constructed values, not source positions
- Version failures are `XmlVersionMismatch`, `YamlVersionMismatch`, `UnsupportedXmlVersion` and `UnsupportedYamlVersion`. Mismatches carry expected/declared strings
- `TooDeep` and `TooLarge` are resource limits, not syntax errors. `Unsupported*` means the subset did not validate the input, not that the full format is invalid

Native parser diagnostics are preserved by direct native calls. Some TOML/YAML diagnostic choices differ from Roc. Constructed malformed JSON object buffers can report `InvalidJson(0)` without a source position.

## Highlighting and terminal trust

`data.json_highlight`, `data.toml_highlight`, `data.yaml_highlight` and `data.xml_highlight` expose `tokens(source) -> Vec<data.highlight.Token>` and `render(source, colour) -> str`. All validate the complete source first. TOML/YAML/XML also expose `tokens_version(source, version)` and `render_version(source, version, colour)`. Defaults match their codecs.

`Token` has `kind` and exact source `text`. `Kind` is `Key`, `String`, `Number`, `Boolean`, `Null`, `Comment`, `Punctuation`, `Tag`, `Attribute` or `Plain`.

**Raw tokens are unsanitised. Never print untrusted `Token.text` directly.** `data.highlight.render(tokens, colour)` and `layout(str)` escape C0, DEL and C1 terminal controls, retaining document tabs and line endings. This happens even with colour disabled. Display escapes can change TOML/YAML literal strings or XML text, so rendered output is not a machine-readable round trip. Keep the original source for that.

`data.terminal_color.enabled(Mode, Context) -> bool` is pure policy. `Mode` is `.Auto`, `.Always` or `.Never`. `Context` has `is_terminal`, `no_color` and `term`. Auto requires a terminal output stream, an empty `NO_COLOR` value and `TERM != "dumb"`. The caller supplies terminal status for the actual output stream.

Low-level public helpers used by the scanners are `data.json.canonical`, `skip_space`, `number_end`, `string_end`, `is_number`, `data.codec.number`, `data.yaml.scalar`, `quoted`, and `data.highlight.token`, `until`, `starts`. Offset-taking helpers expect valid slice/UTF-8 boundaries and, for quoted readers, an opening quote. They are not substitutes for complete-document validation.

## Go, Roc and native parity

These are the exact top-level exports in the Go codec packages. Go `Encoder`/`Decoder` aliases also expose their upstream methods. Blood does not recreate those mutable option/reflection APIs just to rename native functionality.

| Go exports | Roc adapter | Native Blood equivalent and tested boundary |
| --- | --- | --- |
| JSON `Marshal`, `Unmarshal`, `Encoder`, `Decoder`, `NewEncoder`, `NewDecoder` | `data.json.encode/decode` for unknown shape | `std.json.encode<T>`, `decode<T>`, `decode_bytes<T>`, `Pull`, `Writer`, `Framer`. Typed records, HTML characters, concatenated values, newline output and split input are tested |
| JSON `Valid`, `Compact`, `Format` | `is_valid`, `compact`, `format` | Native `std.json.format_pretty_with` offers output budgets, but is not the sorted-key Roc formatter. Native typed JSON replaces lone surrogate escapes, Roc tree decoding rejects them |
| TOML `Marshal`, `Unmarshal`, `Encoder`, `Decoder`, `NewEncoder`, `NewDecoder` | `encode_as/decode_as` bind JSON-shaped records in the subset | Full grammar uses `toml.parse_with(text, Spec) -> toml.Value`, `get_*`, `Value.query`, CSTs and editing. Date-times, multiline strings and arrays of tables are tested. The native package has no generic TOML derive or arbitrary `Value -> TOML` writer. Its decoder reads the whole input, as Go's TOML decoder does |
| TOML `Valid`, `Format` | `validate`, `format` are subset-only | `toml.check_with`, `format_with`, `FmtOptions`, `set_value_with` and `set_string_with` cover wider syntax. Native formatting retains comments/scalar spelling, unlike Go's comment-dropping value formatter. Native values use binary64 floats, so use CST spans or the exact subset when number tokens matter |
| YAML `Marshal`, `Unmarshal`, `Encoder`, `Decoder`, `NewEncoder`, `NewDecoder` | Typed subset adapters above | `yaml.Doc.parse_all*`, `doc_root`, `get`, `as_*`, `resolve*` and `yaml.emit_with`. Multiple documents and anchors/aliases are tested. JSON-shaped records can use `yaml.Doc.parse(data.yaml.encode_as(record)?)` followed by `yaml.emit_with(doc, EmitOptions { indent: 2 })` for block output |
| YAML `Valid`, `Format` | Subset `validate/format` are not full-stream equivalents | `Doc.parse_all_with(text, Options { validate_aliases: true })` plus `doc_count() > 0` matches the tested Go `Valid` cases, including duplicates and recursive aliases. `emit_with` handles streams, tags, aliases and multiline values, but does not retain comments or original quote styles. There is no incremental YAML parser, so Go `Unmarshal` accepting the first document while ignoring a malformed later one is not reproduced |
| XML `Marshal`, `Unmarshal`, `Encoder`, `Decoder`, `NewEncoder`, `NewDecoder` | Ordered `Document` codecs, not Go struct reflection | `xml.Scanner` has `try_push`, `next`, `finish`, `Step`, `Token`, qualified/local name and attribute accessors. Chunked multi-root fragment streams and qualified selection are tested. It is a lexical scanner, not a matching-tag or namespace-binding validator. There is no native XML derive or typed object writer |
| XML `Valid`, `Format` | `data.xml_go.valid/format` preserve lexical prefixes, comments, instructions and opaque DTD tokens, indent markup by two spaces and add a final newline | See [XML_GO.md](XML_GO.md) for Go test coverage and deliberately stricter malformed-input handling. No external entities are fetched. `xml.decode` is permissive and must not be used as well-formedness validation |

Native TOML defaults to **1.1**, unlike the adapter's 1.0 default. Use `toml.Spec.V1_0` explicitly for Go TOML 1.0 cases. Native YAML targets **1.2.2**, not the adapter's selectable 1.1 legacy resolution.

### Tested native usage

Typed JSON and TOML/YAML records use `@derive(std.Json)` and matching JSON field names. Full native TOML retains its own richer value types:

```blood
let source = "offset=1979-05-27T07:32:00Z\n[[products]]\nname='hammer'"
let doc = toml.parse_with(source, .V1_0)?
let date = doc.get_datetime("offset")
let products = doc.get_array("products")
let formatted = toml.format_with(source, toml.FmtOptions { spec: .V1_0, sort_keys: true })?
```

For JSON streams, call `Pull.next_doc()` then `Pull.decode<T>()` until `.None`. For split byte chunks, use `Framer.feed`/`feed_eof`, consume `Value { span, consumed }`, and decode `framer.value(chunk, span)` before the next feed. Set `FramerOptions.max_value_bytes` at untrusted stream boundaries. `Writer.value(value)` followed by `Writer.newline()` reproduces Go's newline-delimited encoding without wrapping an I/O object.

For XML chunks, call `Scanner.try_push(chunk)`, drain `next()` until `NeedMore`, and call `finish()` at EOF before draining to `Eof`. Token slices refer to `scanner.buffer()` and must be consumed before another push. Default limits are 16 MiB per pending token and 65,536 attributes. Qualified names retain prefixes, but callers must resolve namespace URIs themselves. The strict document codec performs the additional matching-tag, character-reference and root checks for its supported grammar.

Native YAML defaults allow duplicate keys and do not validate alias targets. Choose `Options` explicitly when those policies matter. Its default depth is 128 and input/node/decoded-text budgets match the limits above. Native TOML permits 64 containers below the root. Native JSON typed decoding is bounded to 128 containers. Do not silently substitute one profile for another.

`native_codec_tests.blood` ports the relevant Go source cases and asserts the remaining semantic differences. `codec_tests.blood`, `toml_deep_tests.blood`, `yaml_codec_tests.blood`, `xml_codec_tests.blood` and `highlight_tests.blood` exercise Roc parity and safety edges. `codecs_bench.blood` benchmarks Base64 encode/decode and JSON pretty/validate.
