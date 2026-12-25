# api-docs

Scalar and Swagger UI pages, explicit JSON schemas, typed parameter bindings and an OpenAPI 3.1 router for Blood.
Ports the Roc page generators and the Go `api-docs` package using Blood's native `http`, `std.json` and service layers.
There is no Go reflection or source analyser hidden behind the API.

## Run the example

Add `api-docs/examples/tasks` as a workspace member, then run from the workspace root:

```sh
blood run api_docs_example.main
```

The example loads the bundled assets at startup and listens on `127.0.0.1:8080`:

- `GET /openapi.json`: generated OpenAPI 3.1 document
- `GET /reference`: Scalar
- `GET /swagger`: Swagger UI
- `POST /tasks`: typed JSON input with application validation
- `GET /tasks/{id}`: typed path input

See [examples/tasks/main.blood](examples/tasks/main.blood) for the complete, tested server.
It returns example data, not a persistent task store.
`API_DOCS_PORT=0` selects an unused loopback port and prints it on startup.
`API_DOCS_ASSETS` overrides the bundled asset directory, which defaults to `api-docs/assets`.

## Dependency

The package name is `api_docs` and its only direct dependency is Blood's `http` package.
Add `api-docs` to the workspace members and depend on it by name from another member.
For a path dependency, copy the explicit capability edge from [the example manifest](examples/tasks/package.blood).

The workspace root needs the native HTTP grants:

```blood
grants: [
    Grant { via: ["http", "schedule"], caps: [.Clock] }
    Grant { via: ["http", "tls"], caps: [.Fs] }
    Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
]
```

Run `blood pkg lock` after adding the member.
The direct HTTP edge declares `.Clock`, `.Fs`, `.Net`, `.Process`, `.Random` and `.Scheduler`, as required by that package.
Schema generation, HTML generation and in-memory dispatch perform no I/O.
Applications still choose the host services they provide when starting a server.

## Declare the contract

```blood
let api = api_docs.Api.new(api_docs.Info { title: "Tasks API", version: "1.0.0" })
let title = api_docs.Schema.string().with("minLength", std.json.Value.from_u64(1))?
api.schema("Task", api_docs.Schema.object([
    api_docs.Field { name: "id", schema: api_docs.Schema.integer() },
    api_docs.Field { name: "title", schema: title.clone() },
])?)?
api.register(api_docs.Route {
    method: .Post,
    path: "/tasks/{id}",
    operation_id: "createTask",
    summary: "Create a task",
    bindings: [
        api_docs.Binding { name: "id", location: .Path, kind: .Integer },
        api_docs.Binding { name: "notify", location: .Query, kind: .Bool },
        api_docs.Binding { name: "X-Trace", location: .Header, required: true },
    ],
    body: .Some(api_docs.Schema.object([api_docs.Field { name: "title", schema: title }])?),
    output: .Some(api_docs.Schema.reference("Task")),
})
api.scalar("/reference", api_docs.scalar.Options {})?
let router = api.compile()?
let spec_json = router.openapi()
```

`Api.compile` snapshots the registrations and rejects duplicate operation IDs, missing path bindings, invalid methods, body/status mismatches, undefined security schemes and native route conflicts.
Register once before serving requests.
The compiled router and cached specification are immutable.
Docs, assets and the specification itself are not included as API operations.

`Api.info`, `Api.servers`, `Api.tags` and `Api.spec_path` are configurable before compilation.
`Api.schema` adds named components.
`Api.security_scheme` accepts an OpenAPI security-scheme object.
Helpers include `bearer_auth`, `basic_auth`, `api_key_header` and `api_key_query`.

Routes support summary, description, tags, security requirements with scopes, deprecation, additional responses and a success-status override.
`Route.responses` maps status strings to `ResponseSpec` values with descriptions and optional content schemas.
The default body limit is 1 MiB per route.

## Bind and handle requests

A `Binding` is an explicit parameter column shared by runtime decoding and the generated document:

| Field | Values |
| --- | --- |
| `location` | `.Path`, `.Query`, `.Header` |
| `kind` | `.String`, `.Bool`, `.Integer` (`i64`), `.Unsigned` (`u64`), `.Number` (`f64`) |
| `required` | Query/header presence, always true for path parameters |
| `schema` | Optional schema with formats, constraints and examples |
| `shape` | `.Scalar`, `.Array`, `.Object { fields }`, `.Map` or `.Json` |
| `explode` | Repeated query arrays, form object fields or simple `key=value` object members |
| `deep_object` | Namespaced query objects such as `filter[name]=Alice` |

`Input.path`, `Input.query`, `Input.headers` and `Input.body` are separate `std.json.Value` objects.
Headers use their registered spelling in `Input.headers`, with case-insensitive HTTP lookup.
Absent optional parameters are omitted.
Empty string parameters count as present.
Repeated query parameters use the 1st value.
Exploded arrays use every repeated value instead.
Path `+` stays a plus, while query `+` becomes a space.
Bad escapes, numeric overflow and non-finite numeric values are rejected.

Arrays use the binding's primitive `kind` for their items.
Maps use it for their values.
Objects declare `ParameterField { name, kind, required }` fields with independent primitive types.
Non-exploded arrays and objects use comma-separated `simple` path/header or `form` query encoding.
Delimiter splitting happens before percent decoding, so `%2C` remains data within one value.
Deep objects use OpenAPI `deepObject` with exploded namespaced query keys.
Unknown declared-object fields, duplicate object keys and missing required object fields are rejected.
Use `.Json` with an explicit schema for arbitrarily nested array/object parameters.
Those parameters use OpenAPI's `content: { "application/json": ... }` representation, not an incompatible string schema.
The Go source's `setField` only decodes scalar parameters, so the composite encodings are explicit Blood support rather than pretend Go reflection.

Use `input.parameter<T>(location, name)` and `input.decode<T>()` with ordinary `@derive(std.Json)` types.
These fail with `HttpError`, so the handler can use `try { ... }` to return a `Result`.
Body JSON cannot overwrite path/query/header parameters.
Only POST, PUT and PATCH accept JSON body bindings.
Bodies must contain exactly one complete JSON value.
Set `body_required: false` to allow a missing body, represented as JSON null.

Provide an `api_docs.Handlers` layer with:

```blood
fn handle(operation: str, input: api_docs.Input) -> Result<std.json.Value, api_docs.HttpError>
```

Wire `api_docs.App(router)` and your handlers into `http.App`, then use `http.serve`, `http.call` or the other native HTTP entry points.
For other adapters, `router.handle(request, handler)` accepts a native `http.Request`.
`router.serve(wire_request, bytes, handler)` accepts parsed request spans and their backing bytes.
The inline callback has the same signature as the handler service.
`router.endpoints()` exposes the native HTTP table, including its body limits.

POST returns 201 when an output schema is declared.
Other body-bearing successes return 200.
No output schema, including the usual DELETE route, returns 204.
An explicit 204 or 205 must not have an output schema.
HEAD follows native GET routing and keeps the response body available for accurate length calculation.
The native HTTP server, or `http.write_response` with `.HeadOnly`, suppresses the wire body.
Wrong methods return 405 with `Allow`.
Unknown paths return 404, not a catch-all docs page.

`bad_request`, `not_found` and `unauthorized` build explicit HTTP errors.
`HttpError.Internal` produces a generic 500 without exposing application details.
`HttpError.Status` supports other deliberate 4xx/5xx responses.

Schema constraints and security requirements describe the contract, just as in the Go package.
They do not enforce business validation, JSON Schema constraints or authentication.
Validate in the handler and authorise in your application or surrounding HTTP layers.

## Schemas and static export

- `Schema.string`, `integer`, `number`, `boolean` and `typed` build primitive schemas
- `Schema.object` takes `Field { name, schema, required }` columns
- `Schema.array`, `reference` and `nullable` support arrays, recursive components and OpenAPI 3.1 null unions
- `Schema.map` describes typed object values with `additionalProperties`
- `Schema.bytes`, `date_time`, `int32`, `int64`, `float32` and `float64` provide the Go schema formats explicitly
- `Schema.any` is the boolean `true` schema
- `Schema.parse` and `Schema.from_value` accept explicit object or boolean schemas
- `schema.with(keyword, value)` supports every JSON Schema keyword and OpenAPI annotation as a native JSON value

For Go constraint-tag parity, use `format`, `pattern`, `minLength`, `maxLength`, `minimum`, `maximum`, `minItems`, `maxItems`, `enum`, `example`, `readOnly` and `writeOnly` with `with`.
No numeric conversion is imposed on manually supplied schema values.
Unknown keywords and external references are preserved, not fetched or validated.
Local component references must be registered by the caller.

`router.openapi()` returns deterministic, pretty-printed JSON and can be saved with `std.sys.write_text`.
This replaces Go's optional `goapi-gen` workflow without analysing source code or executing runtime schema providers.
The explicit schema is the provider.

## Documentation pages

`scalar.page(options)` and `swagger.page(options)` return standalone HTML.
The `api_docs.scalar_page` and `api_docs.swagger_page` aliases match the Roc facade.
Both options default to `/openapi.json` and the page title `API Reference`.

Scalar retains the Roc defaults: default theme, modern layout and light mode.
It supports all 11 themes, both layouts, multiple spec sources, custom CSS, toolbar/developer-tool visibility, agent/MCP toggles, proxy/server overrides, hidden UI controls and operation IDs.
Set `dark_mode: true` for the Go wrapper's default appearance.
When sources are supplied, they replace the single spec URL.
`Options.with_spec_url` and `with_sources` implement Go's last-call-wins selection, including an empty source list.
`Options.apply_flags` applies the Go boolean flags, with light mode winning when both modes are selected.
`Options.add_custom_css` and `add_custom_theme` preserve CSS call order.
`CustomTheme` includes every named source setter plus `var` for arbitrary CSS variables.
Its values are trusted CSS configuration, transported as script-safe JSON rather than raw HTML.

Swagger retains Roc's system colour scheme, list expansion, deep linking and disabled try-it-out default.
It also supports filtering, persisted authorisation, request duration, model depths, operation IDs and extension visibility.
`colour_scheme` is `.System`, `.Light` or `.Dark`.
The independent `dark_mode: Option<bool>` overrides only the page chrome, matching Go without forcing the Roc UI colour scheme.
Override `dist_url` or the individual `js_url`, `preset_url` and `css_url` values.
`request_headers` safely adds fixed headers through a generated interceptor.

Both renderers support `Branding`, an environment badge and an `extra` map of JSON configuration values.
Extra values override typed defaults.
`Options.go_defaults()` selects the Go wrapper's dark page defaults and local asset URLs.
Swagger's mount selector remains fixed, while explicit plugin/preset options are preserved.

### Trusted JavaScript and custom templates

Ordinary `extra` values are always JSON data and never evaluated as JavaScript.
For application-authored executable configuration, use `trusted_options: Map<str, TrustedJs>`.
Each value must be constructed with `TrustedJs.from_trusted(expression)`.
Swagger also accepts `request_interceptor: Some(TrustedJs.function_body("request", body))`.
The source is still HTML/script-safe JSON, including literal closing-script tags.
The browser evaluates only those explicitly trusted expressions with `new Function`.
Using this feature requires the corresponding CSP `unsafe-eval` permission.
Never wrap request values, fetched specs or other untrusted text in `TrustedJs`.

For custom markup, `template: Some(TrustedTemplate.from_trusted(source))` accepts contextual slots:

- `{{head_html}}`: generated doctype, opening HTML/head, metadata, styles and favicon
- `{{body_html}}`: escaped branding and the UI mount
- `{{scripts_html}}`: safe configuration blocks, asset tags and bootstrap scripts
- `{{title_html}}`, `{{js_url_html}}`, `{{preset_url_html}}`, `{{css_url_html}}`: escaped text/attribute values
- `{{config_json}}`: script-safe JSON, for a JSON data block

Slots expand once, so slot-like text in a title cannot become template instructions.
The template author owns the markup and must use each slot in its documented context.
Unknown or unclosed slots fail rather than silently dropping content.
Do not construct a trusted template from request data.

`scalar.page_with` and `swagger.page_with` instead take a native `PageData -> http.SafeHtml` renderer.
`Api.scalar_with` and `Api.swagger_with` mount these renderers directly.
This is the Blood counterpart to Go's executable `html/template`: use ordinary Blood loops and conditionals, with native `http.HtmlBuf` for escaped output.
`PageData` contains the title, branding, environment, asset URLs, config, chrome mode and a safe default page.
Raw HTML still requires the native explicit `http.SafeHtml.raw_trusted` constructor.

HTML text and attributes are escaped separately from script data.
Configuration lives in a script-safe JSON data block and is parsed with `JSON.parse`, including arbitrary keys such as `__proto__`.
`<`, `>`, `&`, control characters and JS line separators cannot break out of that block.
Script, stylesheet, logo and favicon URLs reject executable schemes, protocol-relative URLs, backslashes and control/whitespace bytes.
HTTP(S), root-relative and ordinary relative asset URLs are supported.
Asset URLs and configuration still need to come from trusted application settings.
Escaping does not make an attacker-controlled remote script trustworthy.

## Browser assets and limits

By default, the generated pages reference pinned CDN assets, matching Roc:

- Scalar API Reference 1.52.6
- Swagger UI 5.36.0

The original local Go checkout's vendored browser bundles are included byte-for-byte under `assets/`.
They are not re-minified, regenerated, fetched or uploaded.
The source's upstream licences, notices and bundle sidecars are preserved alongside them.
`assets/SHA256SUMS` records the exact snapshot, independently of CDN versions or Makefile defaults.

Use `Api.scalar_bundled(path, options, directory)` and `Api.swagger_bundled(path, options, directory)` for offline serving.
They replace the default CDN URLs with local root-relative URLs and load the bundle through native `std.sys.Fs` at startup.
Explicit external HTTP(S) overrides stay external and are not loaded from disk.
Local URL overrides and Swagger's distribution prefix are honoured.
The compiled router owns immutable in-memory resources, so later requests need no filesystem provider.
Missing files fail startup before partially registering a docs page.
Assets return the correct content type, `nosniff` and immutable cache headers.
Use a versioned URL prefix when upgrading a deployed bundle.

This uses native filesystem loading and HTTP response resources, not a generated megabyte-sized Blood string literal or a custom C embedding stack.
Ship the `assets/` directory with the executable for startup loading.
The example does this automatically.
`Api.resource` and existing static-file handlers remain available for other deployment layouts.
See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The port deliberately uses explicit schemas and bindings instead of automatic type reflection, Go struct tags or framework-specific path extractors.
Path parameters occupy whole `{name}` segments, with native HTTP's strict percent-encoding rules.
There is no catch-all OpenAPI path syntax.
The router buffers JSON bodies within their configured limit rather than implementing a separate streaming stack.
Both bundled UIs were also checked in a fresh headless browser with no external network routes.
They fetched the local spec and rendered operations and schemas without JavaScript errors.
Scalar's external font requests were blocked, and fallback fonts worked.
This browser check is separate from the Blood test suite and does not cover authentication or request execution.

## Checks

```sh
blood check
blood test api-docs
blood lint api-docs
python3 api-docs/tests/http_smoke.py --require-node
```

Tests cover malicious HTML/script values, trusted configuration boundaries, source options, templates, composite parameters, docs routes, local assets, HEAD/405 behaviour, typed bindings, body shadowing, validation, errors, route conflicts and generated OpenAPI output.
The smoke script builds the example, uses an unused loopback port, verifies all vendored hashes and four served asset bodies, and checks the inline JavaScript with Node using stubs rather than executing the browser bundles.
It never downloads assets or opens an external connection.
See [PARITY.md](PARITY.md) for the source-to-Blood mapping.
