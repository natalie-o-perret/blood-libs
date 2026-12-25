# Go-style XML document formatting

`data.xml_go` ports the custom Go XML `Format` and `Valid` operations. It does
not change the compact, versioned Roc codec in `data.xml`.

```blood
let formatted = data.xml_go.format("<root><child/></root>")?
assert formatted == "<root>\n  <child></child>\n</root>\n"
assert data.xml_go.valid(formatted)
```

## API and layout

- `format(str) -> str fails { data.codec.Error }` validates one XML 1.0 document
  before returning output. Markup-only parents use two-space indentation. Output
  has one final newline and empty elements become explicit start/end pairs
- `valid([u8]) -> bool` returns whether the complete UTF-8 input can be formatted
  within the limits below, including the output budget
- Mixed-content text and its whitespace are not reflowed. Whitespace-only leaves
  are preserved. Ignorable whitespace between markup is replaced by indentation
- Attribute order and lexical namespace prefixes are retained. Names are not
  expanded to namespace URIs, and namespace bindings are not validated, matching
  the Go wrapper's `RawToken` path
- Predefined and numeric references are decoded and re-escaped using Go's XML
  spelling. CDATA becomes escaped character data. Literal CR/CRLF in character
  data and attributes becomes LF. Character-reference CR remains `&#xD;`
- Comments and processing instructions retain their bodies. Leading PI whitespace
  becomes one separating space. DTD comments become one separating space, like
  Go's raw directive reader. Quoted comment-like strings remain literal
- An XML declaration must be first and declare 1.0. UTF-8 encoding and
  `standalone="yes"`/`"no"` metadata are supported

## Validation and external resources

Native `xml.Scanner` supplies bounded lexical tokens. The existing strict
`data.xml.validate` then checks a projection with the separately checked XML
declaration and DTD replaced by equal-length spaces. No non-DTD markup, text or
attributes are hidden from that validator. Matching tags, single-root structure,
duplicate attributes, Unicode characters and character references are checked
before rendering.

A single DOCTYPE may precede the root. Its name, external-ID envelope, quotes and
bracket structure are checked. The internal subset remains an opaque directive,
not a validating DTD processor, as in the Go custom formatter. It is not used to
declare defaults, resolve parameter entities or expand named entities.

These APIs have no filesystem or network effects. SYSTEM/PUBLIC identifiers and
external entity declarations are never opened. Referencing an undeclared custom
entity fails even if the DTD contains a declaration for it, matching Go's default
decoder without an entity map.

The Go raw-token/encoder combination also accepts some invalid document forms.
This port deliberately keeps the stricter checks instead: duplicate attributes,
misplaced or repeated DTDs, reserved case variants of `xml`, CDATA outside the
root, references or non-XML whitespace outside the root, and malformed XML
declarations are rejected. Like the Go wrapper, a leading UTF-8 BOM is rejected.
Error strings are not Go's strings, errors use the existing `data.codec.Error`
variants.

## Limits and verification

- 16 MiB input, 64 MiB output, 1,000,000 lexical tokens and 128 nested elements
- Native scanner limits also apply: 16 MiB per token and 65,536 attributes per tag
- Limit failures return `TooLarge` or `TooDeep`, and `valid` returns false

`xml_go_tests.blood` ports all custom-format cases from Go's `format_test.go`,
`namespace_test.go` and `valid_test.go`, including their expected output. Extra
expected layouts were captured by running the read-only Go package with Go 1.27.
Tests cover idempotence, mixed whitespace, lexical prefixes, escaping, CDATA,
declaration metadata, safe DTD retention, invalid references, UTF-8 and each limit.

Go's reflection-based generic XML marshal/unmarshal and encoder/decoder aliases
remain native feature gaps. No substitute reflection API is added here.
