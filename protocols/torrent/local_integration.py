#!/usr/bin/env python3
"""Exercise the compiled CLI against generated data, a loopback tracker and fake peers."""

import hashlib
import http.server
import pathlib
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import urllib.parse


def bencode(value):
    if isinstance(value, int):
        return b"i" + str(value).encode() + b"e"
    if isinstance(value, bytes):
        return str(len(value)).encode() + b":" + value
    if isinstance(value, list):
        return b"l" + b"".join(map(bencode, value)) + b"e"
    if isinstance(value, dict):
        return b"d" + b"".join(bencode(k) + bencode(value[k]) for k in sorted(value)) + b"e"
    raise TypeError(type(value))


def exact(conn, count):
    result = bytearray()
    while len(result) < count:
        chunk = conn.recv(count - len(result))
        if not chunk:
            raise EOFError
        result.extend(chunk)
    return bytes(result)


def frame(message_id, payload=b""):
    return struct.pack(">IB", len(payload) + 1, message_id) + payload


class Peer:
    def __init__(self, data, piece_length, info_hash, mode, destination, multi):
        self.data = data
        self.piece_length = piece_length
        self.info_hash = info_hash
        self.mode = mode
        self.destination = destination
        self.multi = multi
        self.ready = threading.Event()
        self.listener = socket.socket()
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()
        self.listener.settimeout(8)
        self.port = self.listener.getsockname()[1]
        self.errors = []
        self.requests = 0
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        try:
            with self.listener.accept()[0] as conn:
                conn.settimeout(8)
                handshake = exact(conn, 68)
                assert handshake[:20] == b"\x13BitTorrent protocol"
                assert handshake[28:48] == self.info_hash
                response = handshake[:48] + b"-FA0001-localfixture"
                assert len(response) == 68
                conn.sendall(response[:3])
                conn.sendall(response[3:])
                count = (len(self.data) + self.piece_length - 1) // self.piece_length
                field = bytearray((count + 7) // 8)
                for index in range(count):
                    field[index // 8] |= 128 >> (index % 8)
                conn.sendall(frame(5, bytes(field)) + frame(1))
                if self.mode == "bad-have":
                    conn.sendall(frame(4, struct.pack(">I", count)))
                if self.mode == "oversize":
                    conn.sendall(struct.pack(">I", 4 * 1024 * 1024 + 1))
                pending = []
                choked = False
                while True:
                    length = struct.unpack(">I", exact(conn, 4))[0]
                    if not length:
                        continue
                    body = exact(conn, length)
                    if body[0] != 6:
                        assert body == b"\x02"
                        continue
                    index, begin, size = struct.unpack(">III", body[1:])
                    start = index * self.piece_length + begin
                    assert 0 < size <= 16384
                    assert start + size <= len(self.data)
                    stage = pathlib.Path(str(self.destination) + ".part")
                    assert stage.exists(), "transfer did not use staging output"
                    assert stage.stat().st_mode & 0o077 == 0, "staging output is not private"
                    if self.mode != "race" or not self.requests:
                        assert not self.destination.exists(), "partial destination visible during transfer"
                    if self.mode == "race" and not self.requests:
                        if self.multi:
                            self.destination.mkdir()
                            (self.destination / "keep").write_bytes(b"keep-race")
                        else:
                            with self.destination.open("xb") as protected:
                                protected.write(b"keep-race")
                    self.requests += 1
                    self.ready.set()
                    if self.mode == "stall":
                        continue
                    if self.mode == "choke" and not choked:
                        conn.sendall(frame(0) + frame(1))
                        choked = True
                        continue
                    payload = bytearray(self.data[start:start + size])
                    if self.mode == "corrupt" or (self.mode == "late-corrupt" and index > 0):
                        payload[0] ^= 255
                    pending.append(frame(7, struct.pack(">II", index, begin) + payload))
                    piece_size = min(self.piece_length, len(self.data) - index * self.piece_length)
                    blocks = (piece_size + 16383) // 16384
                    if len(pending) == min(blocks, 5) or begin + size == piece_size:
                        # Reordered and duplicated responses must not double-count blocks.
                        responses = list(reversed(pending))
                        conn.sendall(b"".join(responses + responses[:1]))
                        pending.clear()
        except (EOFError, ConnectionResetError, BrokenPipeError):
            pass
        except BaseException as error:
            self.errors.append(error)
        finally:
            self.listener.close()

    def join(self):
        self.thread.join(10)
        assert not self.thread.is_alive(), "fake peer did not finish"
        assert not self.errors, self.errors


def run_case(binary, root, name, modes, multi=False, status=200, expect_success=True,
             tracker_fallback=False, interrupt=None):
    destination = root / name
    data = bytes((i * 131) % 256 for i in range(60003))
    piece_length = 32768
    info = {
        b"name": b"generated.bin",
        b"piece length": piece_length,
        b"pieces": b"".join(hashlib.sha1(data[i:i + piece_length]).digest()
                            for i in range(0, len(data), piece_length)),
        b"unknown-binary-field": b"\xff\x00\x80",
    }
    if multi:
        info[b"files"] = [
            {b"length": 0, b"path": [b"empty"]},
            {b"length": 13, b"path": [b"sub", b"a"]},
            {b"length": len(data) - 13, b"path": [b"b"]},
        ]
    else:
        info[b"length"] = len(data)
    info_hash = hashlib.sha1(bencode(info)).digest()
    peers = [Peer(data, piece_length, info_hash, mode, destination, multi) for mode in modes]
    events = []
    errors = []

    class Tracker(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query,
                                             encoding="latin-1", errors="strict")
                assert query["info_hash"][0].encode("latin-1") == info_hash
                assert len(query["peer_id"][0].encode("latin-1")) == 20
                assert query["passkey"] == ["local"]
                events.append(query["event"][0])
                body = bencode({b"interval": 60, b"peers": b"".join(
                    socket.inet_aton("127.0.0.1") + struct.pack(">H", p.port) for p in peers)})
                self.send_response(503 if urllib.parse.urlsplit(self.path).path == "/fail" else status)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except BaseException as error:
                errors.append(error)
                raise

        def log_message(self, *_):
            pass

    tracker = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Tracker)
    thread = threading.Thread(target=tracker.serve_forever, daemon=True)
    thread.start()
    torrent = root / (name + ".torrent")
    base = f"http://127.0.0.1:{tracker.server_port}"
    metadata = {b"announce": f"{base}/announce?passkey=local".encode(), b"info": info}
    if tracker_fallback:
        metadata[b"announce-list"] = [[metadata[b"announce"]]]
        metadata[b"announce"] = f"{base}/fail?passkey=local".encode()
    torrent.write_bytes(bencode(metadata))
    try:
        metadata = subprocess.run([binary, "info", str(torrent)], capture_output=True, timeout=15)
        assert metadata.returncode == 0, metadata.stderr
        assert info_hash.hex().encode() in metadata.stdout
        command = [binary, "download", "-o", str(destination), str(torrent)]
        if interrupt is None:
            result = subprocess.run(command, capture_output=True, timeout=15)
        else:
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
                try:
                    assert peers[0].ready.wait(8), "fake peer never received a request"
                    assert not destination.exists()
                    process.send_signal(interrupt)
                    stdout, stderr = process.communicate(timeout=8)
                except BaseException:
                    process.kill()
                    process.communicate()
                    raise
                result = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
        assert (result.returncode == 0) == expect_success, result.stderr
        assert not pathlib.Path(str(destination) + ".part").exists(), "staging output was not cleaned up"
        if expect_success:
            if multi:
                assert (destination / "empty").read_bytes() == b""
                assert (destination / "sub/a").read_bytes() + (destination / "b").read_bytes() == data
            else:
                assert destination.read_bytes() == data
            expected_events = ["started", "started", "completed"] if tracker_fallback else ["started", "completed"]
            assert events == expected_events, events
            # Exclusive output creation must leave a completed result untouched.
            again = subprocess.run([binary, "download", "-o", str(destination), str(torrent)],
                                   capture_output=True, timeout=15)
            assert again.returncode != 0
            assert b"output already exists" in again.stderr
            assert events == expected_events
        else:
            if "race" in modes:
                protected = destination / "keep" if multi else destination
                assert protected.read_bytes() == b"keep-race", "publication replaced a concurrent destination"
                assert b"output already exists" in result.stderr
                assert events == ["started", "completed"], events
            else:
                assert not destination.exists(), "failed CLI transfer published partial output"
                if interrupt is not None:
                    assert events[0] == "started" and "completed" not in events, events
                    assert result.returncode > 0, "CLI died from the signal instead of cleaning up"
                    assert b"download cancelled" in result.stderr
                else:
                    assert events == (["started", "stopped"] if status == 200 else ["started"]), events
    finally:
        tracker.shutdown()
        tracker.server_close()
        thread.join(2)
        for peer in peers:
            peer.join()
    assert not errors, errors


def filesystem_edges(binary, root):
    torrent = root / "empty.torrent"
    torrent.write_bytes(bencode({b"info": {
        b"name": b"empty", b"length": 0, b"piece length": 1, b"pieces": b"",
    }}))
    protected = root / "protected"
    protected.write_bytes(b"keep")
    destination = root / "edge-output"
    stage = root / "edge-output.part"
    command = [binary, "download", "-o", str(destination), str(torrent)]

    destination.symlink_to(protected)
    assert subprocess.run(command, capture_output=True, timeout=8).returncode != 0
    assert destination.is_symlink() and protected.read_bytes() == b"keep"
    destination.unlink()
    destination.symlink_to(root / "missing")
    assert subprocess.run(command, capture_output=True, timeout=8).returncode != 0
    assert destination.is_symlink()
    destination.unlink()
    stage.symlink_to(protected)
    assert subprocess.run(command, capture_output=True, timeout=8).returncode != 0
    assert stage.is_symlink() and protected.read_bytes() == b"keep"
    assert not destination.exists()
    stage.unlink()
    stage.mkdir()
    (stage / "keep").write_bytes(b"pre-existing staging directory")
    assert subprocess.run(command, capture_output=True, timeout=8).returncode != 0
    assert (stage / "keep").read_bytes() == b"pre-existing staging directory"
    assert not destination.exists()
    stage.joinpath("keep").unlink()
    stage.rmdir()
    result = subprocess.run(command, capture_output=True, timeout=8)
    assert result.returncode == 0, result.stderr
    assert destination.read_bytes() == b"" and not stage.exists()


def main():
    assert len(sys.argv) == 2, "usage: local_integration.py PATH_TO_TORRENT_CLI"
    binary = str(pathlib.Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory(prefix="torrent-local-") as temporary:
        root = pathlib.Path(temporary)
        run_case(binary, root, "single", ["corrupt", "good"])
        run_case(binary, root, "multi", ["good"], multi=True)
        run_case(binary, root, "corrupt", ["corrupt"], expect_success=False)
        run_case(binary, root, "bad-have", ["bad-have"], expect_success=False)
        run_case(binary, root, "oversize", ["oversize"], expect_success=False)
        run_case(binary, root, "http-error", [], status=503, expect_success=False)
        run_case(binary, root, "choke", ["choke"])
        run_case(binary, root, "tracker-fallback", ["good"], tracker_fallback=True)
        run_case(binary, root, "late-corrupt", ["late-corrupt"], expect_success=False)
        run_case(binary, root, "multi-late-corrupt", ["late-corrupt"], multi=True, expect_success=False)
        run_case(binary, root, "publish-race", ["race"], expect_success=False)
        run_case(binary, root, "multi-publish-race", ["race"], multi=True, expect_success=False)
        run_case(binary, root, "sigterm", ["stall"], expect_success=False, interrupt=signal.SIGTERM)
        run_case(binary, root, "sigint", ["stall"], expect_success=False, interrupt=signal.SIGINT)
        filesystem_edges(binary, root)
    print("14 loopback CLI scenarios passed (plus info hashing, symlink, staging and output collision checks)")


if __name__ == "__main__":
    main()
