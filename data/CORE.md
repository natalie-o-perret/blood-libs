# Data core

All operations use `std.json.Value`. Number tokens stay exact. Object traversal
and canonical output use sorted UTF-8 keys and last-member-wins lookup. Identity
queries keep Blood's original object order and duplicate members.

## APIs and sources

| Blood API | Source modules | Behaviour |
| --- | --- | --- |
| `data.walk.run(value, path, state, visit)` | Roc `DataWalk`, Go `data.Walk` | Pre-order walk with caller-owned state |
| `data.transform.run(value, path, change)` | Roc `DataTransform`, Go `data.Transform` | Post-order copy, transformed children reach the callback |
| `data.query.compile(text)`, `apply(program, value)`, `select(value, text)` | Roc `DataQuery`, `QueryCompile`, `QueryPath`, `QuerySyntax`, `QueryEval`, `QueryBuiltin` | Reusable selectors and bounded result streams |
| `data.schema_example.request(root, schema)` | Roc `SchemaExample`, `ExampleSchema`, `ExampleBuild`, `ExampleNormalise`, `ExampleScalar` | Request examples, not schema validation |
| `data.pretty.render`, `tree`, `table`, `csv`, `gron`, `ndjson`, `lines` | Roc `Pretty`, `PrettyTree`, `PrettyTable`, `PrettyCsv`, `PrettyGron`, `PrettyRecords`, `PrettyText` | Pure text output |

Query compilation returns an opaque `data.query.Program`. Applying/selecting a
query and generating a schema example return `std.json.Value`. Formatters and
`data.core.encode` return `str`.

Paths are `Vec<data.Segment>`, with `Key { key: str }` and
`Index { index: u64 }`. The supplied path is a prefix, an empty prefix names the
root. Walk callbacks take `(path, value, state)` and return the next state.
Transform callbacks take `(path, value)` and return a replacement. Both support
`fails E` and forward caller errors unchanged. They also fail with
`data.traversal.Error.TooDeep`.

Queries support identity, fields, quoted keys, signed indexes, iteration,
pipelines, `map`, truthy `select`, collection, projections, JSON literals, and
`length`, `keys`, `values`, `first`, `last`, `reverse`, `type`, `tostring`,
`tonumber`, `not`. Empty streams become null, one result stays that value, and
multiple results become an array. This is not full jq. Arithmetic, comparisons,
slices, recursive descent, assignments, functions and modules are unsupported.

Schema examples prefer `example`, first `examples`, `const`, `default`, then
first `enum`. They normalise scalar candidates, resolve local references against
root, omit read-only fields and redact secret names and password formats.
Compositions and external references are unsupported, as in Roc.

`render` chooses Markdown tables for flat record arrays, otherwise trees.
Explicit tables accept nested JSON cells. CSV accepts records or record arrays,
sorts the union of columns and uses LF terminators. NDJSON quotes strings.
`lines` writes raw strings or JSON scalars and rejects nested rows. Rendered text
is not a terminal-safety boundary.

## Bounds and errors

- Every public walk, transform, query application, schema request, pretty
  formatter and `data.core.encode` checks the entire input tree before copying
  a subtree or invoking callbacks. The bound is `data.core.MAX_DEPTH`, 128
  nested containers. Scalars below the 128th container are allowed.
- The preflight borrows values and uses at most 129 nested recursive calls. It
  checks every stored object value, including shadowed duplicates and values
  without a matching key. Deep ignored fields are rejected too.
- This explicit input bound is stricter than Roc's unbounded walk/transform and
  some formatting cases that discarded outer containers. It also bounds query
  intermediate and final values. Transform callback inputs and replacements must
  fit the same limit. Rejected owned replacements are disposed of iteratively.
- Traversals use `data.traversal.Error.TooDeep`. Queries and schema requests use
  their own `Error.TooDeep`. Formatters and canonical encoding use
  `data.core.EncodingError.TooDeep`. Validation happens before callback errors
  can occur. Callback errors on accepted inputs retain their original type and
  payload.
- Query text is limited to 65,536 bytes, syntax nesting to 64, path steps to 128
  and result streams to 100,000 values. Query errors are `InvalidQuery`,
  `TooDeep`, `QueryTypeError` and `TooManyResults`.
- Schema expansion is additionally limited to 32 levels and 4,096 generated
  nodes. Other schema errors are `InvalidSchema`, `UnsupportedSchema`,
  `MissingReference` and `TooLarge`.
- Formatters also report `EncodingError.InvalidNumber { token }`.
  `data.pretty.Error.ExpectedRows` applies to tables/CSV and `ExpectedScalars`
  to lines.

`data.core.check_depth(value)` exposes the non-copying preflight.
`data.core.discard(move value)` disposes of arbitrarily deep owned values
iteratively, including caller-owned trees rejected by preflight.

The public copying helpers also fail with `data.traversal.Error.TooDeep`:

- `data.core.field(value, key)` checks only the selected subtree before copying
  it. Missing keys and non-object inputs return null. Unselected deep values
  are not copied. The returned subtree may contain at most 128 containers.
- `data.core.list(items)` and `object(fields)` check every child before any
  copy. Their new outer container counts towards the 128-container limit.
  Object construction checks duplicate members too, since all stored values
  would otherwise be copied. Arguments remain borrowed on failure.

Blood's `priv` functions are namespace-private, not package-private. These
shared helpers stay public for cross-namespace callers. Recursive hot paths use
small private copying helpers only after their public input preflight, without
revalidating the whole tree at every node. The shallow helpers `keys`, `kind`,
`truthy` and `number` do not recursively copy value subtrees.
