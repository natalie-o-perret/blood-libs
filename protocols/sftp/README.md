# sftp

SFTP v3 wire codecs, a stream client/server, and filesystem backends in Blood.
No external Blood package dependencies. The Linux rooted backend uses a small C
bridge to confinement primitives missing from the Blood API. There is no SSH or
network transport setup.

The wire contract is draft-ietf-secsh-filexfer-02, matching the Roc package.
This does not reproduce the Go source's inconsistent packet numbers, split
timestamp flags or missing NAME count.

## Wire API

```blood
let hello = sftp.encode_version(sftp.Version {}, 1)?
let bytes = sftp.encode(hello)?
assert bytes == b"\x00\x00\x00\x05\x01\x00\x00\x00\x03"
let frame = sftp.decode(bytes)?
assert frame.consumed == 9
assert sftp.decode_version(frame.packet)?.version == 3
```

- `encode` / `decode`: length-prefixed `Packet { kind, payload }`. Unknown types
  survive unchanged. `Frame.consumed` identifies the next frame's start.
- `encode_version` / `decode_version`: INIT (1) and VERSION (2), preserving
  ordered binary extension pairs, including duplicates.
- `encode_attributes` / `decode_attributes`: all v3 flags. Decode returns
  `(attrs, consumed)`, since attributes can prefix another field.
- `encode_request` / `decode_request`: `Request { id, body }` covers OPEN, CLOSE,
  READ, WRITE, LSTAT, FSTAT, SETSTAT, FSETSTAT, OPENDIR, READDIR, REMOVE, MKDIR,
  RMDIR, REALPATH, STAT, RENAME, READLINK, SYMLINK and EXTENDED.
- `encode_response` / `decode_response`: STATUS, HANDLE, DATA, NAME, ATTRS and
  EXTENDED_REPLY. STATUS retains unknown codes, messages and language tags.

Paths, handles, filenames, longnames and vendor payloads are bytes. Only STATUS
message/language fields require UTF-8. SYMLINK uses the draft's `linkpath` then
`targetpath` ordering, not OpenSSH's historical reversed convention.

Attributes use `Option`, so present zero and an explicitly empty extension list
are distinct from absent fields. Access and modification times share flag 8,
with access time first. Unknown attribute flags fail.

Frames include the type byte in their length and are capped at 16 MiB. Invalid
lengths fail before a stream body is read. Handles are capped at 256 bytes.
READ sizes are capped at `MAX_DATA`, the largest frameable DATA reply. Unknown
OPEN bits fail, and truncate/exclusive require create.

Only buffer-level `decode` reports `Error.Incomplete`. A truncated typed packet
is malformed. Typed decoders reject trailing bytes, except opaque vendor data.
Counts and string lengths are checked before copying or iterating.

## Client and server

`Channel` has bounded `read(max)` and complete `write(bytes)` operations.
The caller supplies an established reliable stream and implements its deadlines,
cancellation and authentication. `FdChannel(input, output)` borrows filesystem
descriptors for local files or pipes. It does not own or close them.

`Client.connect()` negotiates v3 through the provided `Channel`. Its methods
cover open/create/append, close_handle, read/write, stat/lstat/fstat,
setstat/fsetstat, mkdir/rmdir/remove, rename, symlink/readlink/realpath,
opendir/readdir/read_dir and explicit `posix_rename` replacement.
`open_file` accepts the full flags and attributes. `File.read/write/close` take
the client explicitly and maintain a file offset. EOF is `None`, distinct from
empty DATA. Non-success statuses become `StatusError` in high-level methods.

The convenience driver is sequential, not goroutine-safe. Multiplexed drivers
use `Client.new`, `negotiate`, `prepare`, `accept` and `cancel`. Pending state
stores only reply expectations, not file data. Replies can arrive out of order.
Unknown, duplicate and cancelled ids fail. Ids never wrap or get reused.
Unexpected reply families and oversized DATA fail. A stream failure closes
local session state and clears pending ids. `Client.close` only closes local
state. The caller still owns stream shutdown and remote handle cleanup.

`Server.handle` negotiates once, validates requests, dispatches to `Backend`,
matches reply families and preserves ids. Malformed requests with a readable id
receive BAD_MESSAGE. Unknown types receive OP_UNSUPPORTED. Packets without a
readable id fail the session. `serve` drives a `Channel` and always closes the
backend on EOF, malformed input or I/O failure.

Implement `Backend.extensions`, `execute` and `close` for another filesystem or
access policy. Backend failures carry a complete `Status`. No unsupported
operation reports success.

## Rooted native filesystem backend

`provide { sftp.RootBackend(root) }` takes a binary `std.path.OsPath` and pins it
with `std.os.DirFd`. It needs `std.os.Libc` and `sftp.NativeFs`. External users
grant `allow_ffi: true` on the dependency. The stdio server always uses this
backend and requires an explicit root.

Every pathname lookup uses Linux `openat2(RESOLVE_IN_ROOT | RESOLVE_NO_MAGICLINKS)`.
There is no resolve-then-open security check or unconfined fallback. Absolute
paths and absolute symlink targets refer to the virtual root. Explicit `..`
components and NUL bytes in request paths fail. A renamed or replaced root path
does not change the pinned root. Parent descriptors are confined before
descriptor-relative mkdir, unlink, symlink and rename operations.

This is stronger than the Go source's string-prefix root joining, which can
escape through parent traversal or symlinks. Hostile local mutation still needs
appropriate OS ownership and policy. Files moved after a lookup remain the same
pinned objects, as with other descriptor-relative filesystem APIs. Pre-existing
hardlinks and bind mounts inside a root are part of the authority granted by its
owner, not separate object-ownership sandboxes.

The rooted backend supports:

- Binary paths and filenames throughout, including directory listing, symlinks,
  readlink and realpath. `std.os.DirCursor` preserves non-UTF-8 dirents.
- Native OPEN flags, exclusive creation, truncation and `O_APPEND`, including
  concurrent appenders in separate server processes.
- STAT/LSTAT/FSTAT size, uid/gid, mode and paired access/modification timestamps.
  Times outside v3's unsigned 32-bit range are omitted rather than truncated.
- SETSTAT/FSETSTAT size, owner, permissions and timestamps on pinned descriptors.
  Metadata-only updates work even when read permission is absent.
- Atomic strict RENAME via `renameat2(RENAME_NOREPLACE)`. Existing destinations
  are preserved. The advertised POSIX extension explicitly allows replacement.
- Typed handles, directory snapshots, EOF and cleanup on session failure.

MKDIR creates one directory and RMDIR removes only an empty directory, following
v3 rather than the Go backend's recursive `MkdirAll` / `RemoveAll`. This avoids
unexpected recursive deletion. Metadata updates are not transactions and can
partially succeed if a later syscall fails. Extended attribute pairs have no
implemented vendor contract and return OP_UNSUPPORTED before any size mutation.
Creating through a dangling symlink supports mode bits but rejects extra initial
size/owner/time attributes before creating the target. An atomic created/existing
indicator is unavailable for that case. Existing-file OPEN attributes are ignored.
Applications still own authentication, authorisation and resource quotas.

Linux 5.6+ is needed for `openat2`. Descriptor-only chmod and timestamp changes
need Linux 6.6+ and suitable build headers. Unsupported kernel/filesystem
operations fail explicitly, without weakening confinement or no-replace rename.
Other platforms cannot initialise `RootBackend`. REALPATH uses procfs only to
display an already-confined descriptor, never to authorise an operation.
See [native limits and API evidence](native-limits.md).

## Portable filesystem provider

`provide { sftp.FsBackend }` uses the caller's `std.sys.Fs` authority. It supports
real and in-memory filesystems, descriptor-based file I/O, exclusive creation,
truncation, access-mode checks, typed file/directory handles, paginated directory
snapshots, size/time updates and symbolic links. Closing a session releases all
handles. Explicit close failures are reported. Deferred cleanup is best effort.

This is not a chroot. It does not prepend a root path or sandbox hostile paths.
Use a properly confined filesystem provider or process for untrusted clients.
Do not expose unrestricted host filesystem authority to them. Handle/resource
quotas and protection from hostile concurrent local filesystem mutation also
belong to the embedding application.

These limits apply to `FsBackend`, not the rooted native backend:

- Strict v3 RENAME returns OP_UNSUPPORTED. `std.sys.Fs` has no atomic no-replace
  rename, and a check followed by a replacing rename could destroy another file.
  The backend advertises `posix-rename@openssh.com` version 1 instead.
  `Client.posix_rename` checks that advertisement and explicitly permits replacing
  an existing destination, matching the Go backend's rename behaviour.
- Owner/chmod/extended-attribute updates return OP_UNSUPPORTED, before any size
  update. Creation permissions, size updates and timestamp updates are supported.
- Returned metadata includes size and native mode when available. It omits
  owner/times because `std.sys.Stat` lacks uid/gid/access time. It does not invent
  an access time to encode the paired v3 timestamps.
- File operations preserve binary paths. Directory opening, link operations and
  canonicalisation need UTF-8 paths because those stdlib calls take text.
  Directory entries with binary names are preserved on host filesystems.
- Append is serialised within one backend instance. External concurrent appenders
  need a backend with atomic native append support.
- OPEN rejects non-regular files. Creation through dangling symbolic links is not
  implemented by this backend.
- Directory snapshots are held in memory and sent in batches of at most 64 entries,
  also bounded by frame size. Metadata changes can partially succeed if a later
  filesystem operation fails. These are not filesystem transactions.

There is no established native SSH integration here. Authentication, encryption,
subsystem negotiation, an SSH daemon/CLI and interoperability with an SSH peer
remain runtime blockers, not successful no-op handlers. No SSH commands or
connections are used by the package or its tests.

## Verification

From a workspace containing `protocols/sftp` and `protocols/sftp/stdio`:

```sh
blood check
blood test protocols/sftp
blood lint protocols/sftp
sh protocols/sftp/e2e.sh
```

Tests cover exact independent fixtures, every attribute flag combination, every
typed message, truncation/trailing bytes, framing limits, malformed counts,
UTF-8, ids, reply lengths, EOF, handle access/lifetime, directory pagination,
local fragmented streams, failure cleanup and real filesystem descriptor I/O.
Unit tests do not start a subprocess or contact an external service.

`e2e.sh` builds `sftp_stdio.server.main` and `sftp_stdio.client.main`, connects
their real `FdChannel`s with two local OS pipes, then runs an independent Python
v3 client. It checks metadata, opaque names, strict no-replace rename, a pinned
root, parent/symlink replacement races and concurrent appenders. Every child has
bounded waits and is reaped on success or failure. It needs a C compiler and
Python 3, not an SSH executable. For manual embedding:

```sh
blood build sftp_stdio.server.main --release -o ./sftp-server
./sftp-server /path/to/served-root
```

The executable speaks binary SFTP on stdin/stdout. Diagnostics use stderr. It
does not listen on a socket, authenticate a peer or establish an SSH subsystem.
