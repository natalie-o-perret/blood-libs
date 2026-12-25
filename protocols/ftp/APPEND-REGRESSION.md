# APPE regression evidence

Verified locally on Linux with Blood v0.0.19. Permission checks ran as uid 1000,
not root. All network traffic used numeric loopback endpoints.

## Producer and consumer trace

- Go `server/session.go` routes APPE through `Filesystem.AppendFile`
- Go `server/fs/fs.go:158-165` opens with
  `os.O_APPEND|os.O_CREATE|os.O_WRONLY`, then copies into that descriptor
- Blood `Session.transfer` fully buffers and validates the transfer, then calls
  `fs.Backend.put(user, path, data, true, modified)`
- `fs.DiskBackend` forwards to `Disk.put`, which scopes the user home and pins the
  parent with no-follow `DirFd` traversal
- APPE now opens that parent's leaf with write-only, create, append, no-follow,
  close-on-exec and non-blocking flags. No old-file read or rename is involved
- `std.sys.SystemFs.write_all` calls `std.os.write_all`, then
  `std.os.write_raw_all`, which retries interrupted and short writes. Every write
  uses the same append descriptor. No seek-based offset or truncating rollback
  is introduced
- `std.sys.SystemFs.lock` forwards to `std.os.flock`. The non-blocking exclusive
  lock belongs to the opened descriptor and lasts through the size check and
  all chunks until close. Independent FTP processes follow the same contract.
  External writers need the same advisory lock for a strict shared size limit

STOR retains sibling staging and rename. Memory-store append remains private
state protected by its mutex. Neither needs the disk append path.

## Before and after

The before executable was built before editing `disk.blood`.
Temporary binary paths are normalised below:

```sh
mkdir -p target
blood build ftpd.main -o target/ftpd-append-before
python3 protocols/ftp/append_e2e.py target/ftpd-append-before --case preopened --case write-only
```

Observed exit 1:

```text
FAIL preopened: AssertionError: pre-opened writer lost: b'seed|one|two|'
FAIL write-only: error_perm: 552 Storage unavailable or transfer exceeds limits
```

The pre-opened external append descriptor writes after two independent daemons
have each completed APPE. Its `external|` bytes disappear from the visible path
under the old replacement implementation. The write-only case uses mode 0200,
first proves reads are denied, and removes parent-directory write permission.

After the patch, the same focused command with the rebuilt executable passed:

```sh
blood build ftpd.main -o target/ftpd-append-after
python3 protocols/ftp/append_e2e.py target/ftpd-append-after --case preopened --case write-only
```

```text
PASS preopened (uid=1000)
PASS write-only (uid=1000)
```

The full `python3 protocols/ftp/append_e2e.py target/ftpd-append-after`
also passed `independent`, `failures`, `limit-race` and `cancellation`.
Those cases check two concurrent daemon processes, exact record preservation,
private creation, busy locks, denied files, symlinks, missing parents, transfer
and file limits, a racing file limit, and SIGTERM during a buffered APPE while an
external descriptor appends. Failed operations never truncate concurrent bytes.

Native tests inject a partial write followed by EIO, cancel before writing, and
cancel after the first 16 KiB chunk while another descriptor appends. They assert
the retained partial bytes and external bytes, with a trap if rollback tries to
truncate. Run them with:

```sh
blood test protocols/ftp -k APPE --engine native
```

The partial-EIO test failed before the patch because the two bytes went into a
temporary inode instead of the append destination. All three native APPE tests
pass after the patch. Partial append is intentional, not atomic rollback. See
[README.md](README.md#rooted-disk-and-supervision) for limits and retry semantics.
