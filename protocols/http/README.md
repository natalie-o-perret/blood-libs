# HTTP helpers

Package and namespace: `http_helpers`. It can coexist with Blood's first-party
`http` package. There are no dependencies or host capabilities.

This ports the Roc `Http.Form`, `Links`, `Retry` and OpenAPI `Parameters` helpers.
It is not another HTTP client or server. Use Blood's `http` for transport.

## API

- `http_helpers.form.component(text)`, `encode(pairs)` and `decode(text)` preserve
  ordered, repeated fields. Decoding uses strict standard-library percent and
  UTF-8 validation. Encoding keeps RFC 3986 unreserved bytes and uses `+` for space,
  matching the source rather than the different HTML `*`/`~` encoding profile
- `http_helpers.links.parse(text)` returns ordered `Link { uri, relations }`
  values without splitting commas inside URI references or quoted parameters
- `http_helpers.retry.method(name, allow_unsafe)`, `status(code)` and
  `delay(headers, attempt, cap_ms, random)` implement deterministic retry policy
- `http_helpers.parameters.Value` is `Scalar(str)`, `Array(Vec<str>)` or
  `Object(Vec<(str, str)>)`
- `parameters.path(name, style, explode, value)` supports simple, label and matrix
- `parameters.query(name, style, explode, value)` supports form,
  spaceDelimited, pipeDelimited and deepObject. Its pairs still need form encoding
- `parameters.header(explode, value)` rejects control characters before returning
  a field value. This is intentionally stricter than the Roc source
- `parameters.cookies(name, explode, value)` returns already encoded cookie pairs
- `parameters.array(values)` normalises one comma-separated argument with
  backslash escaping, preserving already repeated arguments

```blood
let fields = http_helpers.parameters.query("tag", "form", true, .Array(["a b", "c"]))?
assert http_helpers.form.encode(fields) == "tag=a+b&tag=c"
```

`Error` distinguishes malformed percent escapes, invalid UTF-8, invalid Link
fields, invalid styles, dot segments, invalid header values and oversized input.
Form and Link parsers cap input at 64 KiB. Header output has the same cap.
Encoders take caller-owned, already validated application data.

Retry supports GET/HEAD unless unsafe retries are explicitly enabled, and statuses
408, 429, 500, 502, 503 and 504. Integer Retry-After or X-Retry-In values take
precedence over capped jittered backoff. HTTP-date Retry-After is not interpreted.
The caller owns timing budgets, randomness, sleeping, replayability, cancellation,
redirect policy, schemas and URL origins.

OpenAPI style/explode defaults must already be resolved. This is the source's
scalar/array/ordered-object profile, not a complete OpenAPI implementation.
See [UPSTREAM-LICENSE](UPSTREAM-LICENSE) for the Restish-derived parameter behaviour.

## Checks

From a workspace containing `protocols/http`:

```sh
blood check protocols/http
blood test protocols/http --engine native
blood lint protocols/http
```
