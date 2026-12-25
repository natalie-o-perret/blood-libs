# Native FTPS profile and gaps

Verified against Blood v0.0.19 and its matching first-party `tls`/`tls.io` packages.
These are three separate limits: protocol-version interoperability, missing
session reuse, and pre-alpha/unaudited status. No additional TLS provider is used.

## TLS 1.3-only interoperability profile

Both native `tls` and `tls.io` implement TLS 1.3, not TLS 1.2. This applies to
explicit AUTH TLS, implicit FTPS, and every protected data connection, for both
the client and server. Go's broader TLS version support is not reproduced here.
TLS 1.2-only peers cannot connect. There is no version downgrade, alternate
provider, certificate-verification bypass or automatic plaintext retry.

The native client emits `supported_versions = 0x0304`. In
`handshake/wire.blood`, `hs_read_hello` requires that version in ServerHello.
Missing selection fails `VersionDowngrade`, and another selection fails
`IllegalParameter`. In `handshake/server_wire.blood`, `srv_read_client_hello`
rejects an absent TLS 1.3 offer with `VersionDowngrade`, mapped to the
`protocol_version` alert. TLS records' legacy `0x0303` header does not mean
TLS 1.2 was negotiated.

The matching native defaults in `types.blood` are:

- Suites: AES-128-GCM/SHA-256, AES-256-GCM/SHA-384 and ChaCha20-Poly1305/SHA-256
- Key-exchange groups: X25519 and secp256r1
- Handshake signature schemes: ECDSA P-256/SHA-256, ECDSA P-384/SHA-384, Ed25519,
  RSA-PSS-RSAE and RSA-PSS-PSS with SHA-256/384/512

`ftpd` does not expose a TLS version or custom suite/group setting. Native
`ServerConfig` can restrict suites/groups, but cannot enable TLS 1.2.
`ClientConfig` also has no protocol-version setting.

Reproduce the local checks with:

```sh
blood test protocols/ftp -k 'TLS 1.2' --engine native
mkdir -p target
blood build ftpd.main -o target/ftpd
python3 protocols/ftp/e2e.py target/ftpd
```

The native test sends a minimal TLS 1.2-only ServerHello from a loopback fake
peer. The FTP client reports `VersionDowngrade`, poisons the connection and
refuses a subsequent NOOP instead of sending it in plaintext.
Python/OpenSSL verifies the positive TLS 1.3 connection, with chain and hostname
verification enabled. Its TLS 1.2-only control handshake fails with
`TLSV1_ALERT_PROTOCOL_VERSION`. A TLS 1.2-only protected data handshake over an
already established TLS 1.3 control connection fails with the same alert and
FTP 426, leaving the destination unchanged. Wrong names and an untrusted chain
also fail certificate verification. Captured e2e output:

```text
ok: TLS 1.2-only client rejected with protocol_version, no plaintext fallback
ok: TLS 1.2-only data channel rejected with 426, destination unchanged
ok: FTPS rejects wrong hostname and untrusted chain with strict verification
```

`allow_cleartext_password=false` rejects a plaintext PASS with 534 before any
upgrade. Plain FTP and explicit PROT C are separate opt-in profiles, not fallback
from a failed TLS handshake. Failed upgrades close the TLS transport.

## Session reuse is unavailable

FTP data channels can establish independent authenticated TLS 1.3 sessions.
They cannot require reuse of the control channel's TLS session with this API.

`blood show tls.ClientConfig tls.hs_read_ticket` exposes only these client fields:

```text
server_name, roots, alpn, sig_schemes
```

The native ticket parser explicitly documents:

```text
NewSessionTicket (§4.6.1). Parse but never cache it.
```

The matching client record handler also documents that parsed tickets are dropped
and nothing is resumed. There is no exported resumption/session-cache input or
ticket export to connect a later data handshake to the control session.
The server's shared identity/handshake factory is configuration sharing, not
session resumption or traffic-key reuse.

The tiny source probe is [tls_reuse_probe.blood.txt](tls_reuse_probe.blood.txt).
Putting it into the FTP package as `tls_reuse_probe.blood` and running
`blood check protocols/ftp/tls_reuse_probe.blood` produced:

```text
[check] rejected unknown_field: no `session_cache` field on tls.ClientConfig: it has `server_name`, `roots`, `alpn`, ... (4 fields)
error: 1 definition(s) refused
```

The probe has a `.txt` suffix so it does not break normal builds. No established
session secrets are copied, no native private field is bypassed, and no server
policy requiring reuse is silently downgraded. Such servers remain unsupported
until the native TLS library exposes a supported resumption contract.

## Pre-alpha and unaudited

Blood's native TLS packages remain pre-alpha and unaudited. Passing the local
interoperability and rejection checks is not a security audit or production
readiness claim. No external servers were contacted. Windows, macOS and broad
third-party FTPS interoperability were not tested.
