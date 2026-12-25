# Native API evidence and remaining limits

Checked with Blood 0.0.19 on Linux 6.18.46. No SSH command or connection was used.

## Why there is a small C bridge

Blood already has pinned directory descriptors, raw dirent cursors, descriptor
stat/read/write/truncate, and byte paths. The package uses them directly.

```sh
blood show std.os.DirFd.rename_at_bytes --sig
```

The signature is:

```text
pub fn std.os.DirFd.rename_at_bytes(old_dir: std.os.DirFd, old_rel: [u8], new_dir: std.os.DirFd, new_rel: [u8]) needs { std.os.Libc } fails { std.os.Errno }
```

There is no no-replace flag. `std.sys.Fs.rename_os` replaces a destination.
Checking existence before either call cannot safely implement v3 RENAME.
The native bridge calls Linux `renameat2` with `RENAME_NOREPLACE` instead.
ENOSYS, ENOTSUP and unsupported-flag EINVAL produce OP_UNSUPPORTED, not a
check-then-replace fallback. Real tests retain a pre-existing destination.

The public Blood API has no `openat2` wrapper. Plain `DirFd.open_at_bytes` can
follow intermediate links outside a root. The bridge therefore applies
`RESOLVE_IN_ROOT | RESOLVE_NO_MAGICLINKS` in the kernel for each lookup. Missing
`openat2` or a blocked syscall fails initialisation. It never falls back to
prefix checks, `resolve` followed by `open`, or host-absolute paths.

`std.sys.CStat` and its `std.sys.stat_uid`, `stat_gid`, `stat_atime` and
`stat_mtime` accessors provide native metadata omitted by `std.sys.Stat`.
`std.os.DirFd.list_dir` explicitly skips non-UTF-8 names, so this backend uses
`std.os.DirCursor.next` and raw byte coordinates instead.

Metadata-only changes use Linux empty-path descriptor operations. Linux 6.6
added AT_EMPTY_PATH support needed by chmod/timestamp calls on O_PATH fds.
Missing syscall/header support or unsupported empty-path flags return
OP_UNSUPPORTED. There is no path-based retry that could act on a swapped file.
Filesystem permission errors remain permission errors. Changes can partially
succeed, just like separate native metadata syscalls.

`openat2` returns a descriptor, not a created/existing indicator. O_CREAT|O_EXCL
also refuses a final symbolic link. If an existing-file retry finds a dangling
link and extra creation size/owner/time attributes were requested, the backend
returns OP_UNSUPPORTED before creation. Mode-only creation can safely use the
kernel's O_CREAT semantics. A real filesystem test confirms no target is left
behind by the unsupported case.

## Extended attributes

The following query produced no matching definitions (`skipped=0`):

```sh
blood map --sig 'std.os.*xattr*' 'std.sys.Fs.*xattr*'
```

More importantly, arbitrary v3 extended attribute pairs are vendor-defined,
not an agreed mapping onto Linux xattr names. No mapping is invented. They are
preserved by codecs and explicitly unsupported by the filesystem backends.
A custom `Backend` can implement an established vendor contract.

## SSH transport

`blood map --sig 'ssh.*'` produced no matching definitions (`skipped=0`).
Blood's shipped package catalogue has no SSH transport, and this package has no
SSH dependency. The Go source relies on `golang.org/x/crypto/ssh`, which is not a
native Blood transport. The runnable stdio subsystem and local pipe tests do
not replace authentication, encryption or SSH subsystem negotiation. Those
remain a genuine integration blocker. No unaudited SSH implementation is added.

## Real runtime evidence

```sh
sh protocols/sftp/e2e.sh
```

Observed result:

```text
sftp native client/server pipes: ok
sftp stdio e2e: native peers, independent v3, confinement races, metadata, no-replace rename, concurrent append: ok
```

The harness uses only local child processes and pipes. An independent Python
encoder drives the built server and races parent-directory replacements while
checking an outside canary. Two separate server processes append concurrently
to the same file. All file data remains in disposable local directories.
