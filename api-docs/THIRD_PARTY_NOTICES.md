# Third-party notices

The page generators integrate with these browser projects:

- Scalar API Reference, MIT licence: <https://github.com/scalar/scalar>
- Swagger UI, Apache-2.0 licence: <https://github.com/swagger-api/swagger-ui>

The original Go checkout's browser bundles are copied byte-for-byte into `assets/` for offline use.
The pure Roc-style page defaults can still reference pinned CDN distributions.

The upstream licence headers and accompanying files are preserved:

- Scalar: [`assets/LICENSES/Scalar-MIT.txt`](assets/LICENSES/Scalar-MIT.txt)
- Swagger UI: [`assets/LICENSES/Apache-2.0.txt`](assets/LICENSES/Apache-2.0.txt) and [`assets/NOTICE`](assets/NOTICE)
- Swagger bundle and standalone preset: their original `*.js.LICENSE.txt` sidecars in `assets/swagger/`

[`assets/SHA256SUMS`](assets/SHA256SUMS) records the copied bytes.
The bundle versions are the local source snapshot, not inferred from its vendor Makefile's default version values.

The Blood code adapts the MIT-licensed Go and Roc API-docs packages by Natalie O. Perret.
See [LICENSE](LICENSE).
