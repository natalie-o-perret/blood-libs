# anonymize

Identifier masking from `go-libs/data/anonymize`, adapted to `std.json.Value`.
This is a separate package so the pure `data` package needs no random capability.

```blood
provide { std.sys.Host } {
    let input = std.json.decode<std.json.Value>(r#"{"id":"instance-7"}"#)?
    let masked = anonymize.identifiers(input)?
}
```

Add with `blood pkg add github:natalie-o-perret/blood-libs --branch main --path data/anonymize --name anonymize --caps Random`.

The function copies the input and maintains one replacement map per call.
UUIDs, hexadecimal strings of at least 16 characters, and values below identifier-named fields are replaced.
Equal strings keep equal replacements, including when used as object keys.
Arrays inherit their containing field name.
Other strings, booleans, nulls and fractional numbers are preserved.
Integral numbers use exact decimal arithmetic, including exponent notation.
Blood JSON values have no Go numeric runtime types to preserve.
Character categories use Go's Unicode 15.0.0 tables, including lowercase letters without an uppercase mapping.
The checked-in generator verifies every scalar and needs Go only when regenerating those tables.
The Go table data retains its upstream licence in [GO-LICENSE](GO-LICENSE).

The OS supplies random bytes through `std.sys.Random`.
Tests can provide their own layer.
Failures propagate, key collisions are rejected, and traversal stops beyond 128 levels.
Numeric identifiers are limited to 10,000 decimal digits.
Pathological random sources fail instead of looping forever.

This masks identifiers, not all personal information.
It does not guarantee distinct replacements for different original values.
Review output before sharing it.
