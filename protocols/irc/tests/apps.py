#!/usr/bin/env python3
"""Loopback-only checks for the compiled native Blood applications."""

import collections
import json
import os
from pathlib import Path
import selectors
import socket
import subprocess
import sys
import tempfile
import threading
import time


TOKEN = "local-test-token"


class Peer:
    def __init__(self, port, tls_context=None, server_name="example.test"):
        self.socket = socket.create_connection(("127.0.0.1", port), timeout=3)
        if tls_context is not None:
            self.socket = tls_context.wrap_socket(self.socket, server_hostname=server_name)
        self.socket.settimeout(3)
        self.pending = b""
        self.lines = collections.deque()

    def send(self, *lines):
        self.socket.sendall(("\r\n".join(lines) + "\r\n").encode())

    def until(self, wanted):
        found = []
        while True:
            while self.lines:
                line = self.lines.popleft()
                found.append(line)
                if wanted(line):
                    return found
            data = self.socket.recv(65536)
            assert data, ("unexpected EOF", found)
            self.pending += data
            while b"\n" in self.pending:
                line, self.pending = self.pending.split(b"\n", 1)
                self.lines.append(line.rstrip(b"\r").decode())

    def register(self, nick, password=TOKEN):
        self.send(f"PASS {password}", f"NICK {nick}", f"USER {nick} 0 * :Name")
        return self.until(lambda line: " 376 " in line or line.startswith("ERROR"))

    def fence(self):
        self.send("PING fence")
        return self.until(lambda line: line == "PONG fence")

    def close(self):
        self.socket.close()

    def eof(self):
        while self.socket.recv(4096):
            pass


class Daemon:
    def __init__(self, binary, args, accounts=None):
        env = dict(os.environ, IRC_PASSWORD=TOKEN)
        env.pop("IRC_ACCOUNTS", None)
        if accounts is not None:
            env["IRC_ACCOUNTS"] = accounts
        self.process = subprocess.Popen(
            [str(binary), *map(str, args)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        with selectors.DefaultSelector() as selector:
            selector.register(self.process.stdout, selectors.EVENT_READ)
            assert selector.select(5), "listener did not start"
        line = self.process.stdout.readline().strip()
        assert line.startswith(("LISTEN ", "TLSLISTEN ")), (line, self.process.poll())
        self.port = int(line.split()[1])

    def close(self):
        self.process.terminate()
        try:
            self.process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.communicate(timeout=3)


def shared_server(server, client, bouncer):
    daemon = Daemon(server, [0])
    peers = []
    proxy = None
    try:
        alice = Peer(daemon.port)
        peers.append(alice)
        assert " 001 alice " in alice.register("alice")[0]
        bob = Peer(daemon.port)
        peers.append(bob)
        bob.register("bob")
        alice.send("JOIN #ROC")
        alice.fence()
        bob.send("JOIN #roc")
        bob.fence()
        bob.send("PRIVMSG #roc :hello alice")
        bob.fence()
        assert any(line == ":bob!roc@localhost PRIVMSG #roc :hello alice" for line in alice.fence())

        env = dict(os.environ, IRC_PASSWORD=TOKEN)
        env.pop("IRC_ACCOUNTS", None)
        run = subprocess.run(
            [str(client), str(daemon.port), "scripted", "JOIN #roc", "QUIT"],
            env=env, capture_output=True, text=True, timeout=5,
        )
        assert run.returncode == 0, (run.stdout, run.stderr)
        assert any(" 001 scripted " in json.loads(line) for line in run.stdout.splitlines())

        bad = Peer(daemon.port)
        peers.append(bad)
        assert bad.register("bad", "wrong-token-value")[0] == "ERROR :Access denied"
        alice.send(":admin PRIVMSG #roc :spoof")
        alice.eof()
        assert bob.fence()[-1] == "PONG fence"

        proxy = Daemon(bouncer, [0, daemon.port, "persistent"])
        time.sleep(0.1)
        front = Peer(proxy.port)
        peers.append(front)
        assert " 001 persistent " in front.register("frontend")[0]
        front.send("JOIN #roc")
        front.fence()
        front.send("QUIT :detach")
        front.eof()
        bob.send(*(f"PRIVMSG #roc offline{i}" for i in range(105)))
        bob.fence()
        time.sleep(0.1)
        resumed = Peer(proxy.port)
        peers.append(resumed)
        assert " 001 persistent " in resumed.register("other")[0]
        replay = resumed.until(lambda line: " 332 persistent " in line)
        replay.extend(resumed.fence())
        history = [line for line in replay if " PRIVMSG #roc offline" in line]
        assert len(history) == 100, len(history)
        assert history[0].endswith("offline5") and history[-1].endswith("offline104")
        assert any(" JOIN #roc" in line for line in replay)
        assert any(" 353 persistent " in line for line in replay)
        assert any(" 332 persistent " in line for line in replay)
        resumed.send("QUIT")
        resumed.eof()
        refused = Peer(proxy.port)
        peers.append(refused)
        assert refused.register("intruder", "wrong-token-value")[0] == "ERROR :Access denied"
        assert bob.fence()[-1] == "PONG fence"
    finally:
        for peer in peers:
            peer.close()
        if proxy:
            proxy.close()
        daemon.close()


def persistent_server(server):
    daemon = Daemon(server, [0], "alice=alice-test-token\nbob=bob-test-token-long")
    peers = []
    try:
        alice = Peer(daemon.port)
        bob = Peer(daemon.port)
        peers.extend([alice, bob])
        alice.register("alice", "alice:alice-test-token")
        bob.register("bob", "bob:bob-test-token-long")
        alice.send("JOIN #roc")
        alice.fence()
        bob.send("JOIN #roc")
        bob.fence()
        alice.send("QUIT")
        # A JOIN from bob may still be queued before EOF.
        while alice.socket.recv(4096):
            pass
        bob.send(*(f"PRIVMSG #roc saved{i}" for i in range(105)))
        bob.fence()
        resumed = Peer(daemon.port)
        peers.append(resumed)
        assert " 001 alice " in resumed.register("different", "alice:alice-test-token")[0]
        replay = resumed.fence()
        history = [line for line in replay if " PRIVMSG #roc saved" in line]
        assert len(history) == 100 and history[0].endswith("saved5")
        duplicate = Peer(daemon.port)
        peers.append(duplicate)
        assert duplicate.register("duplicate", "alice:alice-test-token")[0] == "ERROR :Access denied"
        resumed.send("LOGOUT")
        while resumed.socket.recv(4096):
            pass
        fresh = Peer(daemon.port)
        peers.append(fresh)
        assert " 001 fresh " in fresh.register("fresh", "alice:alice-test-token")[0]
        assert not any(" PRIVMSG " in line for line in fresh.fence())
    finally:
        for peer in peers:
            peer.close()
        daemon.close()


def xdcc_download(binary):
    payload = bytes(range(256)) * 129

    def once(destination, expected_code):
        failures = []
        with socket.socket() as irc, socket.socket() as dcc:
            irc.bind(("127.0.0.1", 0))
            dcc.bind(("127.0.0.1", 0))
            irc.listen(1)
            dcc.listen(1)
            irc.settimeout(4)
            dcc.settimeout(4)

            def serve():
                try:
                    with irc.accept()[0] as peer:
                        peer.settimeout(4)
                        stream = peer.makefile("rb")
                        while not stream.readline().startswith(b"USER "):
                            pass
                        peer.sendall(b":fake 001 downloader :Welcome\r\n:fake 376 downloader :End\r\n")
                        request = stream.readline()
                        assert request == b"PRIVMSG bot :XDCC SEND #3\r\n", request
                        offer = f":bot!u@h PRIVMSG downloader :\x01DCC SEND f.bin 2130706433 {dcc.getsockname()[1]} {len(payload)}\x01\r\n"
                        peer.sendall(offer.encode())
                        with dcc.accept()[0] as transfer:
                            transfer.settimeout(4)
                            at = 0
                            while at < len(payload):
                                end = min(at + 32768, len(payload))
                                transfer.sendall(payload[at:end])
                                acknowledged = at
                                while acknowledged < end:
                                    ack = b""
                                    while len(ack) < 4:
                                        part = transfer.recv(4 - len(ack))
                                        assert part, "EOF before ACK"
                                        ack += part
                                    acknowledged = int.from_bytes(ack, "big")
                                    assert at < acknowledged <= end, acknowledged
                                at = end
                except Exception as error:
                    failures.append(error)

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            env = dict(os.environ, IRC_PASSWORD=TOKEN)
            run = subprocess.run(
                [str(binary), str(irc.getsockname()[1]), "downloader", "bot", "3", str(destination)],
                env=env, capture_output=True, text=True, timeout=8,
            )
            thread.join(5)
            assert not thread.is_alive() and not failures, failures
            assert run.returncode == expected_code, (run.stdout, run.stderr)

    with tempfile.TemporaryDirectory(prefix="irc-app-", dir=Path.cwd()) as temp:
        destination = Path(temp) / "download.bin"
        once(destination, 0)
        assert destination.read_bytes() == payload
        destination.write_bytes(b"keep existing content")
        once(destination, 1)
        assert destination.read_bytes() == b"keep existing content"


def network_server(binary):
    daemon = Daemon(binary, [0])
    peers = []
    try:
        alice = Peer(daemon.port)
        bob = Peer(daemon.port)
        eve = Peer(daemon.port)
        peers.extend([alice, bob, eve])
        alice.register("alice")
        bob.register("bob")
        eve.register("eve")
        alice.send("JOIN #blood", "TOPIC #blood :a topic", "MODE #blood +m")
        alice.fence()
        bob.send("JOIN #blood")
        bob.fence()
        bob.send("PRIVMSG #blood muted")
        assert any(" 404 bob " in line for line in bob.fence())
        alice.send("MODE #blood +v bob")
        alice.fence()
        bob.send("PRIVMSG #blood :voiced message")
        bob.fence()
        assert any(line == ":bob!bob@localhost PRIVMSG #blood :voiced message" for line in alice.fence())
        alice.send("MODE #blood +i")
        alice.fence()
        eve.send("JOIN #blood")
        assert any(" 473 eve " in line for line in eve.fence())
        alice.send("INVITE eve #blood")
        alice.fence()
        eve.send("JOIN #blood")
        assert any(" 332 eve #blood :a topic" in line for line in eve.fence())
        eve.send("PRIVMSG alice :private message", "WHOIS alice")
        assert any(" 311 eve alice alice localhost * Name" in line for line in eve.fence())
        assert any(" PRIVMSG alice :private message" in line for line in alice.fence())
        alice.send("KICK #blood eve :testing")
        alice.fence()
        assert any(" KICK #blood eve testing" in line for line in eve.fence())
        eve.send("OPER admin secret", "KILL bob :not authorised")
        denied = eve.fence()
        assert any(" 464 eve " in line for line in denied)
        assert any(" 481 eve " in line for line in denied)
        assert bob.fence()[-1] == "PONG fence"
    finally:
        for peer in peers:
            peer.close()
        daemon.close()


def main():
    root = Path(__file__).resolve().parents[1]
    binaries = [Path(arg).resolve() for arg in sys.argv[1:]]
    if not binaries:
        binaries = [root / name for name in ("irc-server", "irc-client", "irc-bouncer")]
    assert len(binaries) in (3, 4, 5), "apps.py SERVER CLIENT BOUNCER [IRCX [IRCD]]"
    shared_server(*binaries[:3])
    persistent_server(binaries[0])
    print("PASS native apps: client, shared server, account replay/logout, bouncer replay/auth isolation")
    if len(binaries) >= 4:
        xdcc_download(binaries[3])
        print("PASS native ircx: exact payload, cumulative DCC ACKs, existing destination preserved")
    if len(binaries) == 5:
        network_server(binaries[4])
        print("PASS native ircd: multiple channels, modes, invites, private routing, queries, operator isolation")


if __name__ == "__main__":
    main()
