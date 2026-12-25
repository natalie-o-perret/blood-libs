# Public test identity

These are deliberately public, deterministic test keys, not secrets to deploy.
The P-256 CA key is 32 bytes of `01`, and the server key is 32 bytes of `02`.
The leaf covers `example.test`, with validity from 2026-01-01 to 2036-01-01.

Created with Blood v0.0.19's `tls.cert_ca_p256`, `tls.cert_leaf_p256`,
`tls.cert_pem` and `tls.p256_pkcs8_pem`. The leaf includes an authority key
identifier and works with Python/OpenSSL's strict certificate-verification profile.
The e2e test keeps certificate-chain and hostname verification enabled.
