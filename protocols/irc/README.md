# IRC

Blood ports of the Go and Roc IRC cores, with native TCP/TLS applications.
The library uses Blood's first-party `toml`, `tls` and `tls.io` packages.
It has no new FFI declarations or dependency on `data`.
Base64, IP parsing, timestamps, crypto, sockets and files use the standard library.

Blood's cryptography and TLS are early pre-alpha and unaudited. Do not use this in production.
The [source parity table](#source-feature-parity) separates working features, native equivalents and real gaps.

## Messages and wire boundaries

```blood
let msg = irc.parse("@msgid=abc :nick!user@host PRIVMSG #blood :hello world\r\n")?
assert msg.trailing() == "hello world"
assert irc.format(msg) == "@msgid=abc :nick!user@host PRIVMSG #blood :hello world"

let outgoing = irc.line("PRIVMSG", ["#blood", "hello world"])?
assert outgoing == "PRIVMSG #blood :hello world"
```

- `irc.Message`, `Prefix`, `parse`, `format`, `parse_prefix`, `Message.param`, `Message.trailing`, `Prefix.format`
- `irc.tags.parse`, `format`, `escape`, `unescape`
- `irc.read`, `line`, `sourced`, `safe`, `input_too_long`
- `irc.key`, `valid_nick`, `valid_channel`, `upper`, `words`

The compatibility parser ignores trailing CR/LF and uppercases ASCII commands.
Tag values are unescaped, duplicate tags use the last value, and server tags are formatted before client-only tags.
Formatting is deterministic within each tag class and adds the trailing colon when needed.
Prefix formatting preserves `nick!user` even without a host.

Use `read`, not `parse`, at transport boundaries.
It rejects NUL, embedded CR/LF, malformed commands, more than 15 parameters and lines exceeding the separate 4094-byte tag and 510-byte message limits.
`line` also checks an exact parse round trip, rejecting ambiguous middle parameters.
Session outputs omit CRLF.
Do not retry a failed write on the same connection because some bytes may already have reached the peer.

## Sessions and routing

| Namespace | API and behaviour |
| --- | --- |
| `irc.client` | `Config`, `Credentials`, `State`, `Output`, `start`, `receive`, `send`, `disconnect`. Registration, PING/PONG, accepted and changed nicknames, CAP LS continuation/REQ/ACK/NAK/NEW/DEL, PLAIN/EXTERNAL/SCRAM authentication |
| `irc.server` | `State`, `AuthRequest`, `start`, `receive`, `authorise`, `authorise_sasl`, `advertise`, `reply`. Authenticated registration, CAP 302, secure PLAIN verifier requests, dynamic NEW/DEL |
| `irc.bouncer` | `State`, `Output`, `start`, `attach`, `downstream`, `authorise`, `upstream`, `detach`, `disconnect`. One upstream and one authenticated downstream, incoming replay, JOIN/PART/KICK tracking, authoritative upstream nicknames |
| `irc.room` | `State`, `Member`, `Delivery`, `add`, `receive`, `remove`, `names`, `reply`, `broadcast`, `source`. Roc-compatible local `#roc` room, 12 members, 24-byte nicknames |
| `irc.sessions` | `Owner`, `State`, `Attachment`, `attach`, `receive`, `detach`, `logout`, `replay`. Account-owned room identities separate from socket IDs |
| `irc.network` | `State`, `User`, `Channel`, `Output`, `OperRequest`, `add`, `receive`, `remove`, `find`, `source`, `matches`, `authorise_oper`, `configure`, `welcome`, `account`, `change_host`, `render`, `history_batch`, `snapshot`. Multi-channel IRCv3 routing |

The server returns `Verify(password)` without retaining the password in state.
Verify it outside the core and call `authorise`.
Set its `advertised` map to supported capabilities, or call `advertise` to update it.
REQ is atomic, LIST and LS continuation work, and CAP 302 implicitly enables cap-notify.
`VerifyPlain { authzid, user, password }` requires a secure session and negotiated SASL.
Only a trusted external verifier may call `authorise_sasl` with a canonical account name.
Payload buffers are cleared after verification requests and aborts.
Tags and client prefixes cannot become trusted forwarded server state.
Set `State.full_commands` only when dispatching into the multi-channel network core.

The network core supports JOIN/PART, private and channel PRIVMSG/NOTICE/TAGMSG, TOPIC, NAMES, NICK, AWAY, INVITE, KICK, MODE, LIST, WHO, WHOIS, WHOWAS, OPER, KILL, WALLOPS, PING/PONG and QUIT.
It also handles CHATHISTORY, MONITOR, SETNAME, USERHOST, ISON, MOTD, LUSERS, VERSION, TIME, ADMIN, INFO and STATS.
Channel creation grants operator status and enables `+nt`.
Mode checks include bans/exceptions, invitation exceptions, invite-only channels, keys, member limits, moderation and member status.
NAMES replies are split into bounded wire lines.
WHO/secret-channel visibility and user/operator privilege boundaries have focused tests.
Creation, topic setter/time, signon and idle numerics come from actual state.
Recipient capabilities control tags, extended JOIN, NAMES prefixes/userhosts, implicit NAMES, notifications, echo-message, batches and labeled responses.
Client-supplied time, msgid and account tags never become trusted server state.
OPER produces an external verification request, never a stored credential.
`authorise_oper` must only follow a trusted verifier's decision.
WHOWAS retains at most 100 nickname records.

Replay is bounded recent incoming history, not exactly-once delivery.
Account sessions retain 100 messages per account, including while detached.
The bouncer's history limit is supplied by its caller and includes private messages.
Zero disables bouncer history.
Outgoing messages enter bouncer history only when echoed by upstream.
Reattachment restores JOINs and requests fresh NAMES/TOPIC rather than caching stale channel membership.
LOGOUT releases the local account session and its history.

## Modes, history, authentication and transfers

- `irc.modes.Change`, `Formatted`, `takes_arg`, `parse`, `format`, `ModeSet.apply`, `ModeSet.format`
- `irc.history.Entry`, `Selection`, `timestamp`, `select`, `record`, `server_time`, `Stored`, `Store`, `Database`
- `irc.history.Store.append`, `entries`, `query`, `validate`, `Database.open`, `save`, `close`
- `irc.sasl.plain`, `external`, `params`, `read`, `Hash`, `Scram`, `Step`, `name`, `start`, `start_with_nonce`, `next`
- `irc.ctcp.Command`, `encode`, `decode`
- `irc.dcc.Offer`, `Mode`, `Resume`, `parse_send`, `format_send`, `parse_resume`, `format_resume`, `ack`, `read_ack`, `receive`, `send`, `download`
- `irc.xdcc.Pack`, `parse_pack`, `parse_size`, `format_size`, `request`, `Request`, `parse_request`, `Bot`, `Reservation`
- `irc.xdcc.Bot.add`, `remove`, `list_messages`, `reserve`, `finish`
- `irc.config.Credentials`, `accounts`, `from_env`, `verify`, `valid_token`, `valid_account`, `port`
- `irc.settings.parse`, `load`, `client`, `endpoint`, `address`, `resolve`, `Server`, `Client`, `Bouncer`, `Network`
- `irc.transport.Decoder.feed`, `Connection.queue`, `flush`, `receive`, `secure`, `established`, `drained`, `open`, `open_client`, `open_server`, `connect`, `listen`, `client_config`, `server_config`, `close`, `close_fd`

History selectors implement LATEST, BEFORE, AFTER, AROUND and forward/reverse BETWEEN, oldest first.
Selectors accept `msgid=` and millisecond UTC `timestamp=` references.
Unknown message IDs return an empty complete answer.
Native timestamp validation checks calendar ranges as well as shape.
Network CHATHISTORY requires channel membership or the requester's private history scope.
TARGETS, completeness tags, batches and labels use the same permission checks.

The file backend locks a stable no-follow sibling file, validates bounded snapshots, writes mode 0600, and publishes with atomic rename plus stable fsync.
Corrupt data fails closed without truncation. Limit changes retain the newest arrivals per stream and persist the new limit.
Queries sort timestamps stably, so clock rollback does not corrupt the archive.
Storage is capped at 10,000 entries per stream, 100,000 records and a 64 MiB snapshot.
Zero disables retention. Stored history is plaintext at rest, so keep its parent directory private.

Server snapshots retain public channel history and authenticated owners' own received/sent histories.
They omit anonymous private history and shared restricted-channel history because channel ACLs do not survive restart.
After restart, recreating a formerly restricted channel does not expose another account's records.
The configured bouncer deliberately shares each network identity and its history among all configured users, matching Go's `getNetwork` contract.

SASL frames use standard base64 and 400-character chunks, including the final `+` when needed.
Incoming SASL buffering is capped at 64 KiB.
SCRAM-SHA-256 and SCRAM-SHA-512 use standard SHA/HMAC helpers and RFC 8018 PBKDF2.
Production nonces use the OS CSPRNG.
Nonces, duplicate attributes, mandatory extensions, iteration bounds and server signatures are checked.
The iteration cap is 1,000,000.
Tests include the RFC 7677 SHA-256 exchange and an independent Python hashlib SHA-512 vector.
`start_with_nonce` is for deterministic interoperability tests, not nonce reuse.
Client SASL configuration requires `secure: true`, which asserts that the caller supplies a secure transport.
It does not itself create TLS. The configured applications establish and validate TLS before sending these bytes.
Blood's crypto is early pre-alpha and unaudited.

DCC supports numeric IPv4, validated IPv4/IPv6 text, quoted filenames, passive tokens and RESUME/ACCEPT records.
Malformed sizes/tokens are rejected rather than silently treated as zero.
ACKs are cumulative counts modulo 2^32, encoded as four network-order bytes.
`send` and `receive` work over an established native socket, including a reverse-DCC socket accepted by the caller.
They handle partial ACK reads and cumulative ACKs and reject premature EOF.
Their caller owns transport deadlines.
`download` owns an active connection with connect/read/ACK deadlines and an explicit memory limit.
Bot reservations enforce a global slot limit, and `finish` releases both failed and successful transfers.

## Native applications

Register both `protocols/irc` and `protocols/irc/apps` as workspace members, then build:

```sh
blood build irc.apps.server.main -o protocols/irc/irc-server
blood build irc.apps.client.main -o protocols/irc/irc-client
blood build irc.apps.bouncer.main -o protocols/irc/irc-bouncer
blood build irc.apps.ircd.main -o protocols/irc/ircd
blood build irc.apps.ircx.main -o protocols/irc/ircx
```

The original positional commands remain plaintext loopback-only tools.
Set `IRC_PASSWORD` to a private 16-128-byte token in each terminal.
The example token is public and only suitable for a disposable test:

```sh
export IRC_PASSWORD=local-test-token
protocols/irc/irc-server 6667
protocols/irc/irc-client 6667 alice 'JOIN #roc'
protocols/irc/irc-client 6667 bob 'JOIN #roc' 'PRIVMSG #roc :hello' QUIT
protocols/irc/irc-bouncer 6668 6667 persistent
protocols/irc/irc-client 6668 frontend 'JOIN #roc'
```

Servers and the bouncer print `LISTEN <port>` or `TLSLISTEN <port>` for each listener.
Port zero selects an ephemeral port.
The local server caps sockets and dormant identities at 12.
The multi-channel `ircd` entry point accepts up to 1024 sockets and uses `irc.network` instead of the persistent local room.
It refuses every OPER request because no operator verifier is configured by this shell.
Client output is JSON-quoted so received terminal control bytes are escaped.

The local server also accepts `IRC_ACCOUNTS` containing newline-separated `name=token` entries.
Each client then uses `IRC_PASSWORD=name:token`.
Names use lowercase ASCII letters, digits, `_` and `-`, at most 32 bytes.
At most 12 accounts are allowed, with distinct tokens and a combined credential length of at most 128 bytes.
An invalid `IRC_ACCOUNTS` fails startup without falling back to the shared token.
Reconnection resumes the account's original nickname, membership and recent history.
QUIT/EOF detach, while argument-free LOGOUT deletes that logical session.
Shared-token mode is transient.
The multi-channel ircd authenticates these credentials but does not retain room sessions.
Its authenticated history ownership can survive restart through the file backend.

### Configured TLS applications

Server, ircd, client and bouncer accept `--config PATH` or `-config PATH`.
Listener addresses may be explicit IPv4 or bracketed IPv6. Clients also resolve DNS names.
TLS uses certificate chain, hostname and validity-time checks, system roots or an explicit `ca_file`.
Every reconnect validates again. There is no insecure mode or plaintext fallback.
TLS is currently TLS 1.3, not Go's wider protocol-version support.

Example server configuration, using disposable test credentials:

```toml
[server]
name = "irc.example.test"
network = "LocalNet"
listen = ""
tls_listen = "127.0.0.1:6697"
tls_cert_file = "cert.pem"
tls_key_file = "key.pem"
password = "local-test-token"
history_file = "private/history.json"
history_limit = 500
```

For `irc-client --config client.toml 'JOIN #blood' QUIT`:

```toml
[client]
server = "127.0.0.1:6697"
server_name = "irc.example.test"
ca_file = "root.pem"
tls = true
nick = "alice"
user = "alice"
password = "local-test-token"
channels = ["#blood"]
caps = ["server-time", "message-tags", "batch", "draft/chathistory"]
```

Client settings also accept `sasl_user`, `sasl_pass` and `sasl_mechanism` for upstream PLAIN or SCRAM.
Server `caps`, `motd`, `max_clients`, `ping_interval` and `ping_timeout` are validated TOML settings.
`server.account` and `server.oper` require a real bcrypt backend and currently fail with `UnsupportedBcrypt`.
The app does not advertise SASL without that verifier. Embedders can use the secure PLAIN verifier core.

Example bouncer configuration:

```toml
[bouncer]
listen = ""
tls_listen = "127.0.0.1:6698"
tls_cert = "cert.pem"
tls_key = "key.pem"

[[bouncer.user]]
name = "alice"
password = "alice-private-test-token"

[[bouncer.network]]
name = "local"
server = "127.0.0.1:6697"
tls = true
server_name = "irc.example.test"
ca_file = "root.pem"
nick = "persistent"
user = "alice"
password = "local-test-token"
channels = ["#blood"]
auto_connect = true

[bouncer.history]
backend = "file"
dsn = "private/bouncer-history.json"
limit = 500
```

Authenticate downstream with `PASS alice/local:alice-private-test-token` or `PASS alice:alice-private-test-token` for the 1st network.
Tokens use constant-time comparison. Unknown users, networks and wrong tokens get the same refusal.
The full PASS must fit 128 bytes. Bcrypt-looking user passwords are rejected, never treated as literal tokens.
Up to 128 simultaneous downstreams and 32 upstream networks have independent authentication/CAP state.
Each network has one shared upstream, not one per user. `auto_connect = false` connects on the 1st authenticated attachment.
The configured bouncer keeps authenticated downstreams attached while upstream is offline.
It reconnects with a 1-30 second bounded backoff, rejoins configured/confirmed channels, removes stale visible membership and refreshes NAMES/TOPIC.
Offline commands are refused, not queued. Failed connections and their potentially partial writes are never replayed.
Incoming history is durably published before fan-out. Local CHATHISTORY remains available offline and after restart.
Clients without CHATHISTORY receive recent replay on attachment. There is no delivery cursor or exactly-once promise.

Registration is bounded to 10 seconds, idle connections to 60 seconds, and write queues to 64 KiB with a two-second total deadline.
The shells send a PING after 30 seconds idle.
Line buffering is bounded to 4608 bytes and handles split UTF-8/CRLF and coalesced reads.
Failed peers do not terminate other sessions.
Only the legacy positional bouncer exits on upstream failure. The configured runtime reconnects.
Configured upstream dials have a two-second bound and share a polling loop, so failures can briefly delay other networks.

`ircx <irc-port> <nick> <bot> <pack-number> <destination-file>` requests a pack and downloads a matching bot's active DCC offer.
It only accepts loopback DCC addresses, caps the file at 64 MiB in memory, and uses exclusive file creation after the network transfer succeeds.
It never uses the peer's filename as a local path and refuses to overwrite an existing destination.
A disk write failure can leave a newly created partial destination.

## Verification and CI entry points

```sh
blood check protocols/irc
blood test protocols/irc
bash protocols/irc/tests/run.sh
blood bench protocols/irc/benchmarks.blood --samples 5 --warmup-ms 10 --min-ms 10
blood lint
```

The native Blood tests cover wire bytes, malformed inputs, crypto vectors, history, state transitions, routing, native loopback sockets, DCC ACKs and queue/deadline limits.
`tests/run.sh` builds all five applications into a temporary directory, cleans them on exit and needs no `.git` metadata.
It runs both Python 3 standard-library-only loopback suites.
They check shared/account authentication, simultaneous bouncer users/networks, auth isolation, reconnect with live downstreams, certificate rejection, offline/durable history, routing, modes, DCC ACKs, exact bytes and non-overwrite behaviour.
The Blood tests also cover private/restricted history ownership across restart, exclusive storage locking, corrupt recovery, limit changes and clock rollback.
It uses no external server, container or network service.
The benchmarks measure the tagged PRIVMSG parse/format fixture used by the Roc benchmark with runtime-built input and checked parsing.
The nested `irc_apps` package keeps this a library, so plain `blood lint` works without unwired-export suppressions or artificial callers.
Blood 0.0.19 currently emits nine advice-level findings in upstream `tls`, not this package.

## Source feature parity

Compared with Go `71d13e4567caa8d5edbb2cd3ec5382b40a54f0f7` and Roc `1c66106f29c872c25d10ffcbcb3629b786db36bb`, under `protocols/irc`.
"Native equivalent" means working Blood behaviour, not the same Go object or CLI interface.
"Partial" is an actual remaining gap, not a claim that Blood cannot support it.

| Source feature | Status | Blood behaviour or exact gap |
| --- | --- | --- |
| Go/Roc wire messages, tags, names, modes, CTCP, DCC records and history selectors | Implemented | Stable `irc.parse`/`irc.format`, strict transport framing and focused byte-level tests |
| Roc client/server/bouncer sessions, local room and account-owned server sessions | Implemented | Original positional apps and pure cores, including detach/replay/logout |
| Go native client callbacks and runtime | Native equivalent | Pure action outputs plus native TCP/TLS command client. No callback registry. The command client is one-shot, while the configured bouncer reconnects |
| Go CAP LS/LIST/REQ/END, NEW/DEL and recipient rendering | Implemented | Atomic negotiation, continuation, CAP 302, server tags, events, echo, extended JOIN/NAMES, labels and monitor |
| Go client SASL PLAIN and SCRAM SHA-256/512 | Implemented | Real TLS in configured apps, OS nonces, standard PBKDF2/HMAC, server-signature checks |
| Go SASL EXTERNAL payload | Implemented core, blocked app | Payload codec exists. Native `tls.ClientConfig` has no client-certificate identity option |
| Go server bcrypt accounts and OPER credentials | Blocked app | `UnsupportedBcrypt` at config load. No bcrypt API in installed Blood stdlib/packages and no approved native bcrypt integration. External verifier hooks exist |
| Go server secure SASL PLAIN | Implemented core, blocked configured accounts | Requires secure state, emits `VerifyPlain`, and accepts only externally verified canonical accounts. App advertising waits for bcrypt support |
| Certificate-validating client TLS and server TLS listeners | Native equivalent | `tls`/`tls.io`, TLS 1.3, chain/name/time validation. No plaintext fallback. Client identities and TLS 1.2 are unavailable in this transport |
| Source STS configuration | Blocked app | Native `tls.ServerPeer` exposes suite/group/ALPN but not negotiated SNI. Hostname-dependent secure policy is rejected, not guessed |
| Client-certificate server verification | Native blocker | `tls.ServerPeer` explicitly validates no client certificate. No EXTERNAL success stub |
| Go channel/user routing, modes and administrative handlers | Implemented with native policy | Source command families work, including metadata numerics. Native privilege checks prevent self-granted operator state and hide private/secret channels |
| Go network CHATHISTORY and TARGETS | Implemented | Real command dispatch, membership/private ownership, batches, completeness and labels |
| Go multi-network/multi-downstream bouncer | Implemented | Shared per-network identity, independent authenticated sockets/CAP state, lazy/autoconnect and validated TLS both ways |
| Go bouncer history and reconnect | Native equivalent | Bounded reconnect with surviving downstreams, confirmed/configured rejoin, fresh state, offline history and durable-before-fan-out publication |
| History persistence | Native equivalent | Locked atomic/fsynced file backend plus memory. Go's inspected `bouncer/history/store.go` implements memory only |
| SQLite | Not implemented, not a native blocker | Go config/README mention it but the inspected source has no SQLite store. Blood's `bsqlite` exists. `backend = "sqlite"` returns `UnsupportedBackend` |
| Go TOML server/bouncer configuration | Implemented with explicit exclusions | Source field families plus client/custom CA/file history settings. bcrypt, STS and EXTERNAL configs fail closed. Port-zero and Roc positional commands remain available |
| Go DCC active transfers, resume offsets and XDCC pack/slot logic | Native equivalent, partial orchestration | Checked native send/receive/download and reservation completion. No Go-style background Manager/Session/progress/cancel facade. Callers own tasks and reverse connections |
| Go ircx pack listing and full flag CLI | Partial | Native downloader has explicit destination/non-overwrite safety. It does not expose the source's list/flag/progress UI |
| Passive DCC handshake, SASLprep, SCRAM channel binding and delivery cursors | Source limits too | Record/offset codecs exist where applicable. Inspected Go code does not orchestrate passive port-zero transfers or implement SASLprep/channel binding. No success stubs here |
| Full IRC ecosystem features | Not claimed | No server links, mature Internet rate limiting, signal-driven shutdown or production-scale event loop. These are not supplied by the inspected sources either |

The TLS blockers above come from the pinned native APIs, not from using a plaintext-only platform.
Host probes also found no `pkg-config`, `openssl` command or `crypt.h` in the usual system include locations, but that is not proof that bcrypt is impossible.
An established approved bcrypt provider is still needed. This port does not replace bcrypt, weaken TLS checks or invent an SSH transport.
