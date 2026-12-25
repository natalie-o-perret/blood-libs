# FTP and FTPS

Package and namespace: `ftp`. Ports the Roc wire helpers and Go FTP runtime.
Includes a real non-blocking client, passive/active server, rooted disk and
in-memory backends, bounded supervision and the `ftpd` TOML-configured executable.

> Blood's `tls` and `tls.io` are pre-alpha and unaudited. FTPS here uses their
> certificate-validated TLS 1.3 only, not Go's broader TLS version support.
> TLS 1.2-only peers are unsupported and fail closed. FTPS is experimental and
> not production-ready. Session reuse is a separate unavailable native feature.
> Plain FTP exposes passwords and data. The server refuses cleartext passwords
> by default. Local plaintext tests explicitly opt in.

## Dependencies and authority

The manifest declares `.Net`, `.Clock`, `.Random`, `.Fs`, `.Scheduler`, test `.Env`,
and `ffi: Ffi {}`. Dependencies:

```blood
Dep { name: "tls", source: .Blood, caps: [.Fs] }
Dep { name: "tls.io", source: .Blood, caps: [.Fs, .Net] }
```

The small `io.socket_address` bridge uses Blood's existing `std.os.Libc`
getpeername/getsockname bindings and sockaddr decoder. It adds no C code or new
extern declarations. Server roots provide `std.os.Libc` alongside `std.sys.Host`.
Consumers must permit FFI on their dependency edge:

```blood
Dep { name: "ftp", source: .Path { path: "../protocols/ftp" },
      caps: [.Net, .Clock, .Random, .Fs, .Scheduler], allow_ffi: true }
```

## Wire API

- `Command { name, arg }`, `parse(line)`, `Command.format()` and `is_prefix(names)`
- `Reply { code, lines }`, `Reply.new(code, text)`, `format()`, `text()`, `kind()`,
  `positive()` and `permanent()`
- `read(bytes)` returns `Read { reply, consumed }`, preserving bytes after the
  first reply. Multiline replies permit RFC 959's unprefixed interior lines
- `passive.parse_pasv(reply)`, `parse_epsv(reply)`, `format_port(host, port)`,
  `format_eprt(host, port)`, `parse_port(text)` and `parse_eprt(text)`

Control lines are capped at 512 bytes including framing. Replies have at most
128 lines. Writers reject control characters and command injection. PASV/PORT
validate every octet and port. EPSV accepts arbitrary printable delimiters.
Wire readers retain the sources' LF tolerance. Writers always emit CRLF.
Incomplete reads do not return a partial result.

## Client

`client.connect(SocketAddr, timeout_ms = 30000)` reads and validates the greeting.
`client.connect_tls(address, tls.ClientConfig, timeout_ms = 30000)` does implicit
FTPS. Supply the intended server name and trusted anchors explicitly. There is
no certificate-verification bypass.

`Client` methods:

- `send_command(name, arg)`, `read_reply()` and `execute(name, arg)`
- `login(user, password, account = "")`, `feat()` and `supports(feature)`
- `pwd()`, `cwd(path)`, `cdup()`, `mkd(path)`, `rmd(path)`, `dele(path)`,
  `rename(from, to)`, `size(path)`, `mdtm(path)`, `rest(offset)`, `noop()`,
  `representation(value)` and `opts(feature, value)`
- `pasv()`, `epsv()`, `port(host, port)` and `eprt(host, port)`
- `auth_tls(config)` upgrades an existing connection, then `protect(true)` sends
  PBSZ 0 and PROT P. `protect(false)` explicitly selects clear data over TLS control
- `retr(path, max_bytes)` and `list(path, max_bytes)` return bounded raw bytes
- `stor(path, bytes)` completes a bounded-by-caller upload
- `close()` consumes the client and releases its socket. Send QUIT explicitly
  with `execute` when the server should observe a protocol-level shutdown

Downloads and uploads negotiate EPSV, fall back to PASV on 500/502, connect data
before the transfer command, check 125/150, transfer, close data and check 226/250.
PASV always uses the control peer's host, not an untrusted advertised host.
Protected data gets its own authenticated TLS handshake and close_notify.
Transfer failures poison the high-level client rather than reusing a desynchronised
control channel. A lost final reply makes upload acceptance uncertain.
Set `Client.disable_epsv = true` to force PASV for servers with broken EPSV.

`io.Stream` exposes owned plain/TLS transport, timed bounded reads, writes,
TLS upgrades, graceful data shutdown and explicit close for callers driving
active-mode transfers themselves. Timeouts must be 1..86400000 ms.

## Server and store

```blood
provide { std.sys.Host, std.os.Libc } {
    let listener = ftp.server.listen(std.sys.SocketAddr.localhost(2121))?
    defer std.sys.Net.close_quiet(move listener)
    let config = ftp.server.Config {
        accounts: [ftp.server.Account { name: "alice", password: "local-test-password" }],
        allow_cleartext_password: true,
    }
    defer config.close()
    let files = ftp.store.Store.new(16777216)
    ftp.server.serve_one(listener, config, mut files)?
}
```

This plaintext example is for a trusted local test only. For FTPS, construct a
`tls.TlsServer` with your identity and put it in `Config.tls_server`.
Set `implicit_tls: true` for TLS on accept, otherwise AUTH TLS upgrades explicitly.
`Config.close()` consumes and wipes the TLS identity through the native library.

`serve_one` preserves the simple memory-store API and accepts one session.
`serve_backend` uses caller-provided `fs.Backend`, `server.Auth` and `server.Tls`
services. `serve_connection` accepts an already owned socket for custom hosts.
Each accept/control/data operation has a deadline. Idle sessions cannot grow
buffers without bound. There are no remote connections in the tests.

The server implements USER/PASS, QUIT, NOOP, SYST, FEAT, PWD/CWD/CDUP, TYPE I/A,
OPTS UTF8 ON, PASV/EPSV, PORT/EPRT, LIST/NLST, RETR/STOR/APPE, DELE/RMD/MKD,
RNFR/RNTO, REST, SIZE/MDTM, AUTH TLS, PBSZ 0 and PROT C/P.
Active destinations must match the control peer and use an unprivileged port.
Passive data peers must also match the control peer. Each endpoint is single-use.
TYPE A converts local LF to NVT CRLF and literal CR to CR NUL, and reverses this
on upload. Invalid NVT sequences and high-bit ASCII content fail. REST requires
TYPE I because representation offsets are otherwise ambiguous.

`store.Store.new(capacity = 16777216)` provides `stat`, `list`, `mkdir`, `put`,
`remove` and `rename`. `resolve(cwd, arg)` stays in a virtual root with no OS
paths or symlinks. Stores cap entries at 1024, paths at 4096 bytes and aggregate
file bytes at the chosen capacity. `put` and `mkdir` accept an optional timestamp,
and server writes use the wall clock for MDTM and LIST metadata.
Memory-store failures leave existing files intact. Disk APPE has the partial-write
semantics described below. RMD only
removes empty directories. Accounts can specify a relative `home` within the
backend root. `server.Auth` can resolve another identity or home through a custom
layer. Every `fs.Backend` call receives `fs.User { name, home }`, so authentication
and storage hooks do not depend on process-global cwd or a global current user.

## Rooted disk and supervision

`fs.Disk.open(root, limit)` pins a native directory and verifies its identity
against the directory opened through the provided `std.sys.Fs` authority.
Layers denying native child mutation are refused before any native path access.
`fs.DiskBackend` takes `Shared<Mutex<Disk>>` and implements `fs.Backend`.
`fs.MemoryBackend` similarly takes `Shared<Mutex<store.Store>>`.

Disk operations walk each untrusted component with native `DirFd` no-follow
opens. Reads open the leaf with O_NOFOLLOW and O_NONBLOCK, then require a regular
file. Listings stream through `DirCursor` and stop at 1024 entries. No path is
realpath-checked and then reopened. Final or intermediate symlinks are not
followed, even when they point inside the root. This is intentionally stricter
than the Go backend's path-string join and symlink behaviour.

Uploads are completely received and validated before disk mutation. STOR writes
a private sibling temporary and publishes by descriptor-relative rename. A failed
STOR before rename leaves the previous file intact. STOR is replacement, not an
append-writer transaction. Hosts must coordinate concurrent STOR, rename, unlink
and external replacement of the same path.

APPE instead opens the pinned parent's leaf with `O_WRONLY|O_CREAT|O_APPEND`,
`O_NOFOLLOW`, `O_CLOEXEC` and `O_NONBLOCK`, then requires a regular file. It never
reads or replaces the old file. Independent roots/processes and pre-opened append
descriptors keep writing the same inode. Write-only files work without write
permission on the parent directory. Existing permission bits are not changed.
New files use 0600, further restricted by umask. APPE uses the OS write timestamp,
not an explicit mtime change that would need file ownership.

A non-blocking exclusive `flock` covers APPE's size check and writes, including
across independent FTP processes. Lock contention fails before writing, reported
as 552 by the server, rather than blocking shutdown. The lock is released by
closing the descriptor. This is advisory: external writers ignoring the lock
can exceed the file limit, but their append bytes are not erased. These guarantees
require a filesystem with native append and locking semantics, not an emulated
network-filesystem append protocol.

The wire transfer must fit `Config.max_transfer`. The resulting file must fit
`Disk.limit` at the locked size check. `ftpd` sets both to `max_transfer`.
Cancellation is checked before opening and between 16 KiB append chunks, not
inside an OS write. A disk error or cancellation after writing can leave a
partial append. Already-written bytes and concurrent data are retained, never
truncated to roll back. A newly created empty file can remain after a failure.
552 alone does not distinguish a pre-write refusal from a partial failure, so
blindly retrying an arbitrary failed APPE can duplicate data. A lost final 226
also leaves acceptance uncertain. Bodies rejected during transfer, including
TLS truncation, never reach the backend.

Recursive MKD uses the same no-follow component walk. RMD removes empty
directories, never a user's root. See [APPEND-REGRESSION.md](APPEND-REGRESSION.md)
for the source trace, focused regressions and captured before/after results.

`server.serve(move listener, move config, stop_token, max_connections = 32,
max_sessions = 0)` owns and closes its listener/configuration. It uses a fixed
worker count, capped at 256, rather than one task per incoming connection.
`Report { completed, failed }` reports its outcome. Cancellation interrupts
readiness waits in at most 100 ms and drains the worker scope. `max_sessions`
provides a finite service mode. `serve_shared` supports hosts that move supervision
to another task. The shared TLS factory only retains the listener identity while
creating independent handshakes, not shared session traffic keys.

Budget memory as approximately `max_connections * max_transfer`, plus backend
buffers and TLS state. Disk limits and CLI transfer limits are capped at 64 MiB.

## ftpd executable and configuration

Add both `protocols/ftp` and `protocols/ftp/ftpd` as workspace members.
The child package is `ftpd`, with entry `ftpd.main`. It depends on this `ftp`,
first-party `toml` with no capabilities and first-party `tls` with `.Fs`.
Its capabilities additionally include `.Env`, `.Stdio` and `.Process` for CLI
arguments, diagnostics and graceful SIGINT/SIGTERM handling.

```sh
blood build ftpd.main -o ./ftpd
./ftpd -config protocols/ftp/ftpd/ftpd.example.toml -addr 127.0.0.1:2121 -root ./files
```

`-config FILE`, `-addr HOST:PORT` and `-root DIR` match the Go flags. CLI address
and root override TOML. `-once` serves one connection then exits. The readiness
line reports the actual bound port, including when port 0 was requested.

The source-compatible CLI defaults are `:21`, root `.`, and anonymous plaintext
access when no users are configured. These legacy CLI defaults are not safe for
an untrusted network. The library's `server.Config` still rejects plaintext
passwords and anonymous login by default. See
[ftpd.example.toml](ftpd/ftpd.example.toml) for an explicit local-test profile.

TOML supports root, server name/listen/banner/welcome_message, passive port range,
users with name/password/home, connection/transfer/time limits and optional PEM
certificate/key plus implicit_tls. Set `allow_cleartext_password=false` for FTPS.
Unknown keys, duplicate users, unsafe homes, wrong types and oversized config
files fail rather than silently falling back to anonymous defaults. Errors never
echo configuration text or passwords. Configuration is capped at 64 KiB.

## Native loopback e2e and CI

From the repository workspace:

```sh
blood check protocols/ftp
blood test protocols/ftp --engine native
blood lint protocols/ftp
```

The native tests include real ephemeral IPv4/IPv6 listeners, a separate scripted fake
server, binary multi-record transfers, file operations, REST consumption, passive
fallback/order, control-peer pinning, PORT/EPRT, explicit and implicit protected
FTPS, certificate-name rejection, truncated-upload rollback and greeting timeout.
They use only local sockets. No public FTP service or external fixture download
is needed. These are native runtime tests, not success-shaped codec stubs.

The independent Python/OpenSSL client e2e additionally tests executable flags,
TOML/auth, per-user disk isolation, symlink refusal, atomic upload limits, ASCII,
connection bounds, shutdown during an active session and protected FTPS with
strict certificate-chain and hostname verification:

```sh
mkdir -p target
blood build ftpd.main -o target/ftpd
python3 protocols/ftp/e2e.py target/ftpd
python3 protocols/ftp/append_e2e.py target/ftpd
```

It uses Python's standard library only. Its deliberately public test identity
is described in [fixtures/README.md](fixtures/README.md).
The append regressions require an unprivileged uid and POSIX `fcntl` locks.
They cover two independent daemon processes, pre-opened external writers,
write-only files, a racing file limit, busy locks, failures and cancellation.
The FTPS e2e additionally rejects TLS 1.2-only control and protected data channels,
wrong hostnames and untrusted chains without disabling verification.

## Remaining gaps

- TLS session reuse is blocked by the native TLS API. See
  [NATIVE-GAPS.md](NATIVE-GAPS.md) for the actual compiler probe and native ticket
  handling evidence. Servers requiring control-session reuse remain unsupported
- MLST/MLSD, ABOR, ACCT server flow and CCC are not implemented by the provided
  Go server either. No NAT address advertisement or separate logging hook is added
- High-level transfers buffer whole files within explicit limits. Streaming
  callers can use `io.Stream`, but there is no Go io.Reader/io.Writer adapter
- TLS is 1.3 only. TLS 1.2 interoperability is a protocol-profile limit, separate
  from session reuse and unaudited status. See [NATIVE-GAPS.md](NATIVE-GAPS.md).
  Independent Python/OpenSSL loopback interoperability is verified, not broad
  third-party server compatibility or production hardening. The POSIX bridge and
  native tests were checked on Linux, not Windows or macOS
