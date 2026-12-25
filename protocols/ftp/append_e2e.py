#!/usr/bin/env python3
"""Real-filesystem APPE regressions. Requires an unprivileged uid and loopback only."""

import argparse
import collections
import concurrent.futures
import contextlib
import fcntl
import ftplib
import io
import os
import pathlib
import signal
import sys
import tempfile
import threading
import time

sys.dont_write_bytecode = True

from e2e import configure, daemon, expect_rejection


@contextlib.contextmanager
def client(port):
    connection = ftplib.FTP(timeout=5)
    try:
        connection.connect("127.0.0.1", port)
        connection.login("alice", "local-test-secret")
        yield connection
        connection.quit()
    finally:
        connection.close()


def append(connection, name, data):
    return connection.storbinary("APPE " + name, io.BytesIO(data))


def preopened(binary, config, root):
    path = root / "one" / "preopened"
    path.write_bytes(b"seed|")
    inode = path.stat().st_ino
    fd = os.open(path, os.O_WRONLY | os.O_APPEND)
    try:
        with daemon(binary, config, root) as (_, first), daemon(binary, config, root) as (_, second):
            with client(first) as one, client(second) as two:
                append(one, path.name, b"one|")
                append(two, path.name, b"two|")
                assert os.write(fd, b"external|") == 9
        actual = path.read_bytes()
        assert actual == b"seed|one|two|external|", f"pre-opened writer lost: {actual!r}"
        assert path.stat().st_ino == inode, "APPE replaced the destination inode"
    finally:
        os.close(fd)


def write_only(binary, config, root):
    path = root / "one" / "write-only"
    path.write_bytes(b"seed|")
    inode = path.stat().st_ino
    path.chmod(0o200)
    path.parent.chmod(0o500)
    try:
        try:
            path.read_bytes()
        except PermissionError:
            pass
        else:
            raise AssertionError("permission test must run unprivileged: read unexpectedly allowed")
        with daemon(binary, config, root) as (_, first), daemon(binary, config, root) as (_, second):
            with client(first) as one, client(second) as two:
                append(one, path.name, b"one|")
                append(two, path.name, b"two|")
        assert path.stat().st_mode & 0o777 == 0o200
        assert path.stat().st_ino == inode
    finally:
        path.parent.chmod(0o700)
        path.chmod(0o600)
    assert path.read_bytes() == b"seed|one|two|"


def independent(binary, config, root):
    path = root / "one" / "concurrent"
    path.write_bytes(b"")
    barrier = threading.Barrier(2)

    def writer(port, label):
        with client(port) as connection:
            for index in range(24):
                body = f"{label}:{index:02d}\n".encode()
                barrier.wait(timeout=5)
                # This fixture only races valid small appends. A busy flock fails before writing.
                for attempt in range(100):
                    try:
                        append(connection, path.name, body)
                        break
                    except ftplib.error_perm as error:
                        if not str(error).startswith("552") or attempt == 99:
                            raise
                        time.sleep(0.01)

    with daemon(binary, config, root) as (_, first), daemon(binary, config, root) as (_, second):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(writer, first, "one"), pool.submit(writer, second, "two")]
            for job in jobs:
                job.result(timeout=30)
    expected = collections.Counter(f"{label}:{index:02d}".encode() for label in ("one", "two") for index in range(24))
    assert collections.Counter(path.read_bytes().splitlines()) == expected, "independent appenders lost or duplicated records"


def failures(binary, config, root):
    path = root / "one" / "limits"
    path.write_bytes(b"x" * 4090)
    inode = path.stat().st_ino
    locked = root / "one" / "locked"
    locked.write_bytes(b"seed|")
    fd = os.open(locked, os.O_WRONLY | os.O_APPEND)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with daemon(binary, config, root) as (_, first), daemon(binary, config, root) as (_, second):
            with client(first) as one, client(second) as two:
                append(one, "created", b"new|")
                created = root / "one" / "created"
                assert created.read_bytes() == b"new|"
                assert created.stat().st_mode & 0o777 == 0o600
                expect_rejection(lambda: append(one, locked.name, b"rejected|"), 552)
                assert os.write(fd, b"external|") == 9
                fcntl.flock(fd, fcntl.LOCK_UN)
                append(two, locked.name, b"accepted|")
                assert locked.read_bytes() == b"seed|external|accepted|"
                append(one, path.name, b"123456")
                expect_rejection(lambda: append(two, path.name, b"overflow"), 552)
                expect_rejection(lambda: append(two, path.name, b"x" * 5000), 552)
                assert path.read_bytes() == b"x" * 4090 + b"123456"
                assert path.stat().st_ino == inode
                denied = root / "one" / "denied"
                denied.write_bytes(b"unchanged")
                denied.chmod(0o400)
                expect_rejection(lambda: append(one, denied.name, b"bad"), 552)
                assert denied.read_bytes() == b"unchanged"
                target = root / "one" / "link"
                target.symlink_to(locked)
                expect_rejection(lambda: append(one, target.name, b"bad"), 552)
                expect_rejection(lambda: append(one, "missing/child", b"bad"), 552)
                expect_rejection(lambda: append(one, "/", b"bad"), 552)
                assert locked.read_bytes() == b"seed|external|accepted|"
                assert not list((root / "one").glob(".ftp-*"))
    finally:
        os.close(fd)


def limit_race(binary, config, root):
    path = root / "one" / "limit-race"
    path.write_bytes(b"x" * 4090)
    barrier = threading.Barrier(2)

    def writer(port, body):
        with client(port) as connection:
            barrier.wait(timeout=5)
            try:
                append(connection, path.name, body)
                return True
            except ftplib.error_perm as error:
                assert str(error).startswith("552"), error
                return False

    with daemon(binary, config, root) as (_, first), daemon(binary, config, root) as (_, second):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(writer, first, b"111111"), pool.submit(writer, second, b"222222")]
            assert sum(job.result(timeout=10) for job in jobs) == 1
    assert path.read_bytes() in (b"x" * 4090 + b"111111", b"x" * 4090 + b"222222")


def cancellation(binary, config, root):
    path = root / "one" / "cancelled"
    path.write_bytes(b"seed|")
    inode = path.stat().st_ino
    fd = os.open(path, os.O_WRONLY | os.O_APPEND)
    connection = ftplib.FTP(timeout=5)
    try:
        with daemon(binary, config, root) as (process, port):
            connection.connect("127.0.0.1", port)
            connection.login("alice", "local-test-secret")
            connection.voidcmd("TYPE I")
            with connection.transfercmd("APPE " + path.name) as data:
                data.sendall(b"not-committed|")
                assert os.write(fd, b"external|") == 9
                process.send_signal(signal.SIGTERM)
                process.wait(timeout=2)
        assert path.read_bytes() == b"seed|external|", "cancelled upload altered the file or erased another writer"
        assert path.stat().st_ino == inode
    finally:
        connection.close()
        os.close(fd)


CASES = {"preopened": preopened, "write-only": write_only, "independent": independent, "failures": failures, "limit-race": limit_race, "cancellation": cancellation}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=pathlib.Path)
    parser.add_argument("--case", choices=CASES, action="append")
    args = parser.parse_args()
    assert os.geteuid() != 0, "run APPE permission regressions as an unprivileged user"
    failed = 0
    for name in args.case or CASES:
        with tempfile.TemporaryDirectory(prefix="ftp-append-") as temporary:
            directory = pathlib.Path(temporary)
            root = directory / "root"
            (root / "one").mkdir(parents=True)
            (root / "two").mkdir()
            config = directory / "ftpd.toml"
            configure(config)
            try:
                CASES[name](args.binary.resolve(), config, root)
            except Exception as error:
                failed += 1
                print(f"FAIL {name}: {type(error).__name__}: {error}", flush=True)
            else:
                print(f"PASS {name} (uid={os.geteuid()})", flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
