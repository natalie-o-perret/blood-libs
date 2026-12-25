# typed_sql

Explicit, zero-reflection SQL row mapping, ported from Go's `sql/scan` and
`sql/query`. The folder is `sql/`, but the package and namespace are `typed_sql`
to avoid colliding with Blood's first-party `sql` package.

Blood already provides SQL values, typed conversions, database adapters and
transaction lifecycles. This package adds only the missing explicit mapper and
query behaviour. It does not wrap the database or emulate SQL with collections.

## Explicit bindings

Blood closures cannot be stored in a mapper. Implement `typed_sql.scan.Mapper`
with a named-column match instead of Go's `Column` getter closures:

```blood
namespace example

pub struct User { id: i64, name: str, note: Option<str> }

impl typed_sql.scan.Mapper for User {
    fn empty() -> User { User { id: 0, name: "", note: .None } }

    fn bind(mut dest: User, name: str, value: sql.Val) fails { sql.Error } {
        match name {
            "id" => dest.id = sql.FromVal.from_val(value)?,
            "name" => dest.name = sql.FromVal.from_val(value)?,
            "note" => dest.note = sql.FromVal.from_val(value)?,
            _ => (),
        }
    }
}
```

Each assignment fixes the decoded field type at compile time. Use the `_ => ()`
arm to discard unknown columns. Names are case-sensitive. Missing columns keep
the values from `empty()`, or the existing values when scanning into a destination.
Repeated result-column names bind in result order, so the last value wins.

`scan.scan(columns, record, mut dest)` updates an existing value.
`scan.decode<T>(columns, record)` creates a fresh value.
Both reject mismatched column/value counts with `sql.Error.Decode` before binding.
A later conversion failure can leave an existing destination partly updated.
Use `decode` when the caller must not observe a partially scanned value.

Conversions are Blood's `sql.FromVal` rules, not Go's `database/sql` coercions.
For example, text `"1"` is not an integer, and `NULL` needs an `Option<T>` field.
Custom field types can implement `sql.FromVal`.

## Queries and transactions

```blood
test "query users" {
    provide { sql.sqlite.Memory } {
        sql.exec_script("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, note TEXT);")?
        let changed = sql.exec("INSERT INTO users VALUES (?, ?, ?)", [sql.int(1), sql.text("Ada"), sql.null()])?
        assert changed == 1

        let users = typed_sql.query.query_all<example.User>("SELECT * FROM users", [])?
        assert users.len() == 1
        let found = typed_sql.query.query_one<example.User>("SELECT * FROM users WHERE id = ?", [sql.int(1)])?
        assert found is .Some(u) && u.name == "Ada"

        sql.tx(|mut tx: sql.Tx| -> () {
            provide { sql.InTx(tx.id()) } {
                let _ = sql.exec("UPDATE users SET name = ? WHERE id = ?", [sql.text("Grace"), sql.int(1)])?
                let updated = typed_sql.query.query_one<example.User>("SELECT * FROM users", [])?
                assert updated is .Some(u) && u.name == "Grace"
            }
        })?
    }
}
```

| Go API | Blood API |
| --- | --- |
| `NewMapper`, `Column` | Implement `typed_sql.scan.Mapper` with explicit bindings |
| `Mapper.Scan` | `typed_sql.scan.scan` or `typed_sql.scan.decode<T>` |
| `QueryAll` | `typed_sql.query.query_all<T>(sql, params)` returns `Vec<T>` |
| `QueryOne` | `typed_sql.query.query_one<T>(sql, params)` returns `Option<T>` |
| `Query` | `typed_sql.query.query<T>(sql, params, callback)` visits owned values |
| `Exec` | Reuse `sql.exec(sql, params)`, returning the affected row count |
| `WithTx` | Reuse `sql.tx`, `sql.tx_write` or `sql.tx_with` |
| `DB`, `Tx`, `Querier` | Reuse the `sql.Db` service and `sql.InTx(tx.id())` scope |

`query_one` returns `None` for zero rows and decodes only the first returned row,
ignoring any remaining rows. Unlike Blood's native `sql.query_opt`, it does not
reject multiple rows. `query_all` propagates every scan failure.

`query` calls an owned-value callback until it returns `false`:

```blood
typed_sql.query.query<example.User>("SELECT * FROM users ORDER BY id", [], { move user =>
    user.id < 100
})?
```

Database, scan and callback failures propagate with Blood's `fails` and `?`.
Use `try` when an explicit `Result` is useful. No functional helper dependency is
needed. SQL text and `sql.Val` parameters pass unchanged to the active adapter.
There is no SQL rewriting or string interpolation.

Transactions commit on normal return. A body failure or failed commit triggers
best-effort rollback. A rollback failure never replaces the primary body or commit
failure. After a rollback failure, do not assume changes were undone.
Use `sql.InTx` to route these same query helpers and `sql.exec` through the active
transaction. This behaviour comes from the first-party transaction helpers, which
the tests exercise directly rather than copying their lifecycle code.

## Limits

- Blood's `sql.Db.run` returns fully materialised `sql.Rows`. The callback API
  decodes on demand, but it is not a lazy database cursor or a `Seq`.
  Early stopping avoids later decoding, not database work or raw-row allocation.
  It deliberately propagates errors instead of copying Go's silent cursor errors.
- Database connections, pooling, cancellation, prepared statements and supported
  SQL syntax belong to the chosen Blood adapter. This package adds none of these.
- There is no generic `LastInsertId` result wrapper. Use your adapter's native
  support, such as `sql.sqlite.Sqlite.last_insert_rowid()` for SQLite.
- SQLite is tested here. Other `sql.Db` adapters are not tested by this port.

## Dependencies and development

Tested with Blood `0.0.19`. Production depends on first-party `sql` (`.Blood`,
`.Clock`). Tests add `sql.sqlite` (`.Clock`, `.Fs`, `.Stdio`), which uses `bsqlite`.
No C SQLite installation or external database server is needed.

In a workspace, add `"sql"` to `members` and this grant to the root `grants`:

```blood
Grant { via: ["sql.sqlite", "bsqlite"], caps: [.Clock, .Fs, .Stdio] }
```

Grants must live at the workspace root, not in this member manifest.
From the workspace root:

```sh
blood pkg lock
blood check sql/
blood test typed_sql
blood lint typed_sql
```

Tests cover explicit bindings, malformed records, strict conversions, real SQLite
queries, parameter binding, callback stopping/failures, file persistence across
reopen, transaction commit/rollback and rollback-failure precedence. Transaction
fault injection uses a test-only `sql.Db` layer, not a pretend database.
