# Go and Roc migration map

The contract is explicit Blood data, not an emulation of Go's `reflect` package.
Bodies and typed parameter access use native `std.Json`.
Native HTTP routing supplies matching, method handling, HEAD and transport framing.

| Source feature | Blood counterpart |
| --- | --- |
| Roc `ApiDocs.scalar_page`, `swagger_page` | Same facade names, plus `scalar.page` and `swagger.page` |
| Roc themes, layout, colour scheme, expansion, deep linking, try-it-out and asset URLs | Typed `Options` fields, retaining Roc defaults |
| Go `Info`, servers, tags, components and operation metadata | `Api`, `Info`, `Server`, `Tag`, `Route` and security-scheme helpers |
| Go typed route registration and struct parameter tags | `Api.register` with explicit `Binding` columns and native typed `Input` access |
| Go JSON schemas and custom `SchemaProvider` | `Schema`, `Field`, arbitrary keyword values and explicit component registration |
| Arrays, objects, maps, references and nullable types | `Schema.array`, `object`, `map`, `reference` and `nullable` |
| Go bytes, date/time and numeric schema formats | Explicit `bytes`, `date_time`, `int32`, `int64`, `float32` and `float64` helpers |
| Go body decoding and `Validator` | `Input.decode<T>` followed by ordinary application validation |
| Go request parameter decoding | Explicit scalar binding with required/presence checks and bounded native numeric parsing |
| Additional array/object parameter support | Explicit form/simple arrays and objects, repeated query arrays, deep objects, maps and arbitrary JSON content |
| Go success/error handling | Matching default statuses, typed `HttpError`, generic internal error and extra response descriptions |
| Go `OpenAPI()` and optional static `goapi-gen` output | Cached `Router.openapi()`, which can be saved using native filesystem APIs |
| Go alternate-framework path extraction | Native HTTP matching or the `Router.serve`/`handle` adapters, no dependency on Go framework objects |
| Go Scalar source selection | `with_spec_url` and `with_sources`, with last-call-wins and empty-list behaviour |
| Go Scalar boolean flags | `apply_flags`, including light-over-dark precedence |
| Go Scalar CSS and custom-theme builder | Ordered CSS accumulation, all named `CustomTheme` setters and arbitrary `var` |
| Go branding, badge, toolbar, developer tools, agent/MCP, proxy, server overrides, hidden controls and operation IDs | Typed options with JSON `extra` overrides |
| Go Swagger filtering, authorisation persistence, timing, model depth and extension options | Typed Swagger options |
| Go dark page chrome | Independent Swagger `dark_mode` override and `Options.go_defaults()` |
| Go `template.JS` and request-interceptor bodies | Explicit `TrustedJs` expressions and interceptor bodies, transported as escaped JSON |
| Go custom `html/template` | Native `page_with`/`Api.*_with` renderers returning `http.SafeHtml`, or explicit trusted contextual templates |
| Go embedded/offline assets | Original bundles and notices under `assets/`, loaded once by `Api.*_bundled` and served from memory |
| Go custom asset paths and CDN overrides | Root-relative asset/prefix overrides or unchanged explicit HTTP(S) URLs |

## Source semantics that matter

In `go-libs/api-docs/openapi/router.go`, `setField` switches only over strings, booleans, integers, unsigned integers and floats.
Its default branch returns `unsupported field type`, so Go array/object schemas do not imply Go array/object query decoding.
Blood supports those encodings explicitly and generates their corresponding OpenAPI serialization metadata.
Use JSON-content parameters for nested structures rather than guessing a reflection or delimiter convention.

Go schema constraints and security metadata are descriptive.
This port also leaves business validation and authentication to the application.
Explicit schema references and arbitrary JSON Schema keywords are caller-authored, not fetched or automatically validated.
Native JSON types keep their Blood encoding semantics, including application choices about base64 byte strings.

Custom templates are native Blood code or an explicitly trusted contextual template, not a Go syntax interpreter.
They can still perform arbitrary application-authored rendering, loops and conditionals.
Trusted JavaScript evaluation requires CSP `unsafe-eval` and must never receive request/spec values as source code.
Ordinary configuration values are never promoted to trusted code.

Bundling is a filesystem-plus-static-response path using native facilities.
The executable loads the shipped assets once at startup, rather than needing generated source literals or a separate native embedding toolchain.
After loading, requests serve in-memory bytes without filesystem access.
The checked-in loopback smoke test verifies the exact original bytes, not a placeholder asset or CDN fallback.

On Blood v0.0.19, a direct constant filesystem-load probe was rejected:

```blood
namespace api_docs.embedding_probe
pub const NOTICE: str = std.sys.Fs.read_text("api-docs/assets/NOTICE")?
```

`blood check api-docs/embedding_probe.blood` returned `service_wiring`: the call needs `std.sys.Fs`, which the constant definition does not hold.
The probe was removed from the package after checking.
The available native `Fs` and HTTP resource APIs are therefore used at startup instead of pretending that this expression embeds a file at compile time.
The offline-serving feature is working, but deployment must include the asset directory for startup loading.

Both bundled UIs rendered the local spec, operations and schemas in an isolated headless browser without external routes.
Swagger's POST operation expanded correctly, with no JavaScript exceptions or console errors in either UI.
Scalar attempted external font requests, which were blocked without preventing rendering.
Authentication, request execution and other themes remain unchecked.
The checked-in tests validate page generation, escaping, bootstrap wiring with stubs, asset bytes and HTTP behaviour without opening an external connection.
