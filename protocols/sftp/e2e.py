"""Local pipes only: native Blood peers plus an independent v3 wire client."""

import contextlib
import os
import pathlib
import select
import struct
import subprocess
import sys
import tempfile
import threading
import time


def u32(value):
    return struct.pack(">I", value)


def string(value):
    return u32(len(value)) + value


def take_string(data):
    assert len(data) >= 4
    length = struct.unpack(">I", data[:4])[0]
    assert length <= len(data) - 4
    return data[4:4 + length], data[4 + length:]


class Peer:
    def __init__(self, server, root):
        self.process = subprocess.Popen(
            [server, os.fsdecode(root)], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.next_id = 1
        try:
            self.send(1, u32(3))
            kind, payload = self.receive()
            assert kind == 2 and payload[:4] == u32(3)
        except BaseException:
            self.abort()
            raise

    def send(self, kind, payload):
        self.process.stdin.write(u32(len(payload) + 1) + bytes([kind]) + payload)
        self.process.stdin.flush()

    def exact(self, count):
        result = bytearray()
        deadline = time.monotonic() + 10
        while len(result) < count:
            remaining = deadline - time.monotonic()
            assert remaining > 0 and select.select([self.process.stdout], [], [], remaining)[0], "peer timed out"
            chunk = os.read(self.process.stdout.fileno(), count - len(result))
            assert chunk, "unexpected peer EOF"
            result.extend(chunk)
        return bytes(result)

    def receive(self):
        length = struct.unpack(">I", self.exact(4))[0]
        assert 0 < length <= 1 << 24
        frame = self.exact(length)
        return frame[0], frame[1:]

    def request(self, kind, body):
        request_id = self.next_id
        self.next_id += 1
        self.send(kind, u32(request_id) + body)
        kind, payload = self.receive()
        assert payload[:4] == u32(request_id)
        return kind, payload[4:]

    def status(self, kind, body, expected=0):
        reply, payload = self.request(kind, body)
        assert reply == 101 and payload[:4] == u32(expected), (reply, payload)
        message, tail = take_string(payload[4:])
        language, tail = take_string(tail)
        message.decode("utf-8")
        language.decode("utf-8")
        assert not tail

    def open(self, path, flags):
        kind, payload = self.request(3, string(path) + u32(flags) + u32(0))
        if kind == 101:
            assert payload[:4] != u32(0)
            return None
        assert kind == 102
        handle, rest = take_string(payload)
        assert not rest and len(handle) <= 256
        return handle

    def close(self, handle):
        self.status(4, string(handle))

    def stop(self):
        self.process.stdin.close()
        assert self.process.wait(timeout=10) == 0, self.process.stderr.read()
        self.process.stdout.close()
        self.process.stderr.close()

    def abort(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait(timeout=10)
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            with contextlib.suppress(BrokenPipeError):
                stream.close()


@contextlib.contextmanager
def peer(server, root):
    instance = Peer(server, root)
    try:
        yield instance
        instance.stop()
    finally:
        instance.abort()


def native_loopback(server, client, root):
    server_read, client_write = os.pipe()
    client_read, server_write = os.pipe()
    processes = []
    try:
        processes.append(subprocess.Popen([server, root], stdin=server_read, stdout=server_write, stderr=subprocess.PIPE))
        processes.append(subprocess.Popen([client], stdin=client_read, stdout=client_write, stderr=subprocess.PIPE))
    except BaseException:
        for process in processes:
            process.kill()
            process.wait(timeout=10)
        raise
    finally:
        for fd in (server_read, client_write, client_read, server_write):
            os.close(fd)
    try:
        for process in reversed(processes):
            _, errors = process.communicate(timeout=20)
            assert process.returncode == 0, errors.decode(errors="replace")
            if errors:
                sys.stderr.buffer.write(errors)
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=10)


def wire_and_confinement(server, base):
    root = base / "root"
    outside = base / "outside"
    root.mkdir()
    outside.mkdir()
    canary = outside / "canary"
    canary.write_bytes(b"outside stays unchanged")
    os.symlink(outside, root / "escape")
    with peer(server, root) as p:
        p.status(3, string(b"/malformed") + u32(2 | 8), 5)
        assert not (root / "malformed").exists()
        p.status(250, b"", 8)
        p.status(13, string(b"../outside/canary"), 3)
        p.status(13, string(b"bad\0path"), 5)
        assert p.open(b"/escape/canary", 1) is None
        assert p.open(b"/escape/new", 2 | 8 | 16) is None
        p.status(14, string(b"/dir\xff") + u32(4) + u32(0o700))
        handle = p.open(b"/dir\xff/file\xfe", 1 | 2 | 8 | 32)
        assert handle is not None
        p.status(6, string(handle) + struct.pack(">Q", 0) + string(b"abc\0\xff"))
        attrs = u32(15) + struct.pack(">Q", 3) + u32(os.getuid()) + u32(os.getgid()) + u32(0o600) + u32(10) + u32(20)
        p.status(10, string(handle) + attrs)
        p.close(handle)
        unsupported = u32(0x80000001) + struct.pack(">Q", 0) + u32(0)
        p.status(9, string(b"/dir\xff/file\xfe") + unsupported, 8)
        target = os.fsencode(root) + b"/dir\xff/file\xfe"
        stat = os.stat(target)
        assert stat.st_size == 3 and stat.st_mode & 0o777 == 0o600
        assert int(stat.st_atime) == 10 and int(stat.st_mtime) == 20
        occupied = root / "occupied"
        occupied.write_bytes(b"do not replace")
        p.status(18, string(b"/dir\xff/file\xfe") + string(b"/occupied"), 4)
        assert occupied.read_bytes() == b"do not replace"
        p.status(18, string(b"/dir\xff/file\xfe") + string(b"/renamed"))
        p.status(20, string(b"/link\xff") + string(b"/renamed"))
        kind, payload = p.request(16, string(b"/link\xff"))
        assert kind == 104 and payload[:4] == u32(1)
        name, _ = take_string(payload[4:])
        assert name == b"/renamed"
        # Pin the root even when its original path is replaced with an outside link.
        pinned = base / "pinned"
        root.rename(pinned)
        os.symlink(outside, root)
        handle = p.open(b"/pinned-file", 2 | 8 | 32)
        assert handle is not None
        p.close(handle)
        assert (pinned / "pinned-file").exists()
        assert not (outside / "pinned-file").exists()
        root.unlink()
        pinned.rename(root)
        (root / "swap").mkdir()
        # Repeatedly replace a parent with an escape link during real requests.
        stop = threading.Event()
        errors = []

        def swap_parent():
            try:
                while not stop.is_set():
                    (root / "swap").rename(root / "park")
                    os.symlink(outside, root / "swap")
                    (root / "swap").unlink()
                    (root / "park").rename(root / "swap")
            except BaseException as error:
                errors.append(error)

        thread = threading.Thread(target=swap_parent)
        thread.start()
        try:
            for _ in range(200):
                handle = p.open(b"/swap/payload", 2 | 8 | 16)
                if handle is not None:
                    p.status(6, string(handle) + struct.pack(">Q", 0) + string(b"inside only"))
                    p.close(handle)
        finally:
            stop.set()
            thread.join(timeout=10)
        assert not thread.is_alive() and not errors, errors
    assert canary.read_bytes() == b"outside stays unchanged"
    assert not (outside / "payload").exists() and not (outside / "new").exists()


def concurrent_append(server, root):
    root.mkdir()
    path = root / "append"
    path.write_bytes(b"")
    errors = []

    def append(byte):
        try:
            with peer(server, root) as p:
                handle = p.open(b"/append", 2 | 4)
                assert handle is not None
                for _ in range(100):
                    p.status(6, string(handle) + struct.pack(">Q", 0) + string(byte * 32))
                p.close(handle)
        except BaseException as error:
            errors.append(error)

    threads = [threading.Thread(target=append, args=(byte,)) for byte in (b"a", b"b")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert all(not thread.is_alive() for thread in threads) and not errors, errors
    result = path.read_bytes()
    assert len(result) == 6400 and result.count(b"a") == 3200 and result.count(b"b") == 3200


def main():
    server, client = sys.argv[1:]
    with tempfile.TemporaryDirectory(prefix="blood-sftp-runtime-") as temporary:
        base = pathlib.Path(temporary)
        native_root = base / "native"
        native_root.mkdir()
        native_loopback(server, client, str(native_root))
        assert not list(native_root.iterdir())
        wire_and_confinement(server, base)
        concurrent_append(server, base / "append-root")
    print("sftp stdio e2e: native peers, independent v3, confinement races, metadata, no-replace rename, concurrent append: ok")


if __name__ == "__main__":
    main()
