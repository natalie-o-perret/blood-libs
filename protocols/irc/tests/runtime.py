#!/usr/bin/env python3
"""Configured native TLS, history and reconnect checks. No external traffic."""

import json
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import time

from apps import Daemon, Peer, TOKEN


CAPS = "server-time message-tags batch draft/chathistory echo-message labeled-response cap-notify"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


class CapPeer(Peer):
    caps = CAPS

    def register(self, nick, password=TOKEN):
        self.send("CAP LS 302")
        self.until(lambda line: " CAP " in line and " LS " in line and " LS * " not in line)
        self.send("CAP REQ :" + self.caps)
        self.until(lambda line: " CAP " in line and " ACK " in line)
        self.send(f"PASS {password}", f"NICK {nick}", f"USER {nick} 0 * :Name", "CAP END")
        return self.until(lambda line: " 376 " in line or line.startswith("ERROR"))

    def fence(self):
        self.send("PING fence")
        return self.until(lambda line: line.endswith("PONG fence"))


def write_config(path, section, values):
    lines = [f"[{section}]"]
    for key, value in values.items():
        lines.append(f"{key} = {json.dumps(value)}")
    path.write_text("\n".join(lines) + "\n")


def configured_server(server, client):
    context = ssl.create_default_context(cafile=str(FIXTURES / "root.pem"))
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    with tempfile.TemporaryDirectory(prefix="irc-runtime-", dir=Path.cwd()) as temp:
        temp = Path(temp)
        config = temp / "server.toml"
        history = temp / "history.json"
        write_config(config, "server", {
            "name": "irc.test", "network": "Fixture", "listen": "",
            "tls_listen": "127.0.0.1:0", "tls_cert_file": str(FIXTURES / "cert.pem"),
            "tls_key_file": str(FIXTURES / "key.pem"), "password": TOKEN,
            "history_file": str(history), "history_limit": 3, "motd": "TLS fixture",
        })
        daemon = Daemon(server, ["--config", config])
        peers = []
        try:
            alice = CapPeer(daemon.port, context)
            bob = CapPeer(daemon.port, context)
            peers.extend([alice, bob])
            assert any(" 005 alice " in line for line in alice.register("alice"))
            bob.register("bob")
            alice.send("JOIN #room")
            alice.fence()
            bob.send("JOIN #room")
            bob.fence()
            for i in range(4):
                alice.send(f"PRIVMSG #room durable-{i}")
            alice.fence()
            bob.fence()
            bob.send("@label=replay CHATHISTORY LATEST #room * 50")
            replay = bob.until(lambda line: " BATCH -" in line)
            messages = [line for line in replay if " PRIVMSG #room durable-" in line]
            assert len(messages) == 3 and messages[0].endswith("durable-1"), replay
            assert any("label=replay" in line and " BATCH +" in line for line in replay)
            assert history.exists() and history.stat().st_mode & 0o077 == 0

            client_config = temp / "client.toml"
            client_values = {
                "server": f"127.0.0.1:{daemon.port}", "server_name": "example.test", "tls": True,
                "ca_file": str(FIXTURES / "root.pem"), "nick": "native", "user": "native",
                "password": TOKEN, "caps": ["server-time", "message-tags"],
            }
            write_config(client_config, "client", client_values)
            run = subprocess.run([str(client), "--config", str(client_config), "QUIT"], capture_output=True, text=True, timeout=8)
            assert run.returncode == 0 and " 001 native " in run.stdout, (run.stdout, run.stderr)
            client_values["server_name"] = "wrong.example"
            write_config(client_config, "client", client_values)
            refused = subprocess.run([str(client), "--config", str(client_config), "QUIT"], capture_output=True, text=True, timeout=8)
            assert refused.returncode != 0 and " 001 " not in refused.stdout
            with socket.create_connection(("127.0.0.1", daemon.port), timeout=3) as plain:
                plain.settimeout(3)
                plain.sendall(f"PASS {TOKEN}\r\nNICK plaintext\r\nUSER p 0 * :Name\r\n".encode())
                try:
                    result = plain.recv(4096)
                except ConnectionResetError:
                    result = b""
                assert b"001 plaintext" not in result

            # Stop with sockets still attached, after a protocol fence proved durable publication.
            daemon.close()
            daemon = Daemon(server, ["--config", config])
            reader = CapPeer(daemon.port, context)
            peers.append(reader)
            reader.register("reader")
            reader.send("JOIN #room")
            reader.fence()
            reader.send("CHATHISTORY LATEST #room * 50")
            restored = reader.until(lambda line: " BATCH -" in line)
            messages = [line for line in restored if " PRIVMSG #room durable-" in line]
            assert len(messages) == 3 and messages[-1].endswith("durable-3"), restored
        finally:
            daemon.close()
            for peer in peers:
                peer.close()
    print("PASS configured TLS server/client: certificate checks, no plaintext fallback, CAP/history, durable restart")


class BouncerPeer(CapPeer):
    caps = "server-time message-tags batch draft/chathistory multi-prefix away-notify extended-join setname cap-notify invite-notify"


def configured_bouncer(server, client, bouncer):
    context = ssl.create_default_context(cafile=str(FIXTURES / "root.pem"))
    with tempfile.TemporaryDirectory(prefix="irc-proxy-", dir=Path.cwd()) as temp:
        temp = Path(temp)
        with socket.socket() as available:
            available.bind(("127.0.0.1", 0))
            port = available.getsockname()[1]
        upstream_config = temp / "upstream.toml"
        server_values = {
            "name": "upstream.test", "listen": "", "tls_listen": f"127.0.0.1:{port}",
            "tls_cert_file": str(FIXTURES / "cert.pem"), "tls_key_file": str(FIXTURES / "key.pem"),
            "password": TOKEN, "history_limit": 0,
        }
        write_config(upstream_config, "server", server_values)
        upstream = Daemon(server, ["--config", upstream_config])
        second_config = temp / "second.toml"
        server_values["tls_listen"] = "127.0.0.1:0"
        write_config(second_config, "server", server_values)
        second = Daemon(server, ["--config", second_config])
        history_file = temp / "bouncer-history.json"
        config = temp / "bouncer.toml"
        write_config(config, "bouncer", {
            "listen": "", "tls_listen": "127.0.0.1:0", "tls_cert": str(FIXTURES / "cert.pem"),
            "tls_key": str(FIXTURES / "key.pem"),
        })
        with config.open("a") as out:
            for name in ("alice", "bob"):
                out.write(f'\n[[bouncer.user]]\nname={json.dumps(name)}\npassword={json.dumps(name + "-private-test-token")}\n')
            for name, endpoint, hostname, auto in (
                ("primary", port, "example.test", True),
                ("second", second.port, "example.test", False),
                ("untrusted", port, "wrong.example", False),
            ):
                values = {
                    "name": name, "server": f"127.0.0.1:{endpoint}", "tls": True,
                    "server_name": hostname, "ca_file": str(FIXTURES / "root.pem"), "password": TOKEN,
                    "nick": "proxy" + name, "user": "proxy", "channels": ["#shared"], "auto_connect": auto,
                }
                out.write("\n[[bouncer.network]]\n")
                out.writelines(f"{key}={json.dumps(value)}\n" for key, value in values.items())
            out.write(f'\n[bouncer.history]\nbackend="file"\ndsn={json.dumps(str(history_file))}\nlimit=3\n')
        daemon = Daemon(bouncer, ["--config", config])
        peers = []

        def attach(nick, password):
            peer = BouncerPeer(daemon.port, context)
            peers.append(peer)
            registration = peer.register(nick, password)
            assert any(" 001 " in line for line in registration), registration
            return peer

        def writer(target, nick):
            peer = CapPeer(target.port, context)
            peers.append(peer)
            peer.register(nick)
            peer.send("JOIN #shared")
            peer.fence()
            return peer

        def joined(peer, channel="#shared"):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                peer.send("NAMES " + channel)
                lines = peer.fence()
                if any(" 366 " in line and channel in line for line in lines):
                    return
                time.sleep(0.05)
            raise AssertionError("upstream did not join")

        def replay(peer):
            peer.fence()
            peer.send("CHATHISTORY LATEST #shared * 50")
            return peer.until(lambda line: " BATCH -" in line)

        try:
            alice = attach("frontend", "alice:alice-private-test-token")
            bob = attach("phone", "bob/primary:bob-private-test-token")
            isolated = attach("other", "alice/second:alice-private-test-token")
            untrusted = attach("blocked", "alice/untrusted:alice-private-test-token")
            joined(alice)
            joined(bob)
            joined(isolated)
            source = writer(upstream, "writer")
            source2 = writer(second, "writer2")
            alice.send("JOIN #confirmed")
            alice.until(lambda line: " JOIN #confirmed" in line)
            for password in ("missing/primary:alice-private-test-token", "alice/primary:wrong-test-password", "alice/missing:alice-private-test-token"):
                refused = BouncerPeer(daemon.port, context)
                peers.append(refused)
                lines = refused.register("intruder", password)
                assert lines[-1] == "ERROR :Access denied" and not any(" 001 " in line or " PRIVMSG " in line for line in lines), lines

            for i in range(4):
                source.send(f"PRIVMSG #shared primary-{i}")
            source.fence()
            alice.until(lambda line: line.endswith("primary-3"))
            bob.until(lambda line: line.endswith("primary-3"))
            source2.send("PRIVMSG #shared second-only")
            source2.fence()
            isolated.until(lambda line: line.endswith("second-only"))
            restored = replay(alice)
            messages = [line for line in restored if " PRIVMSG #shared " in line]
            assert len(messages) == 3 and messages[0].endswith("primary-1") and messages[-1].endswith("primary-3"), restored
            assert not any("primary-" in line for line in replay(isolated))
            assert history_file.stat().st_mode & 0o077 == 0
            untrusted.send("PRIVMSG #shared should-not-send")
            offline = untrusted.fence()
            assert any("Upstream is offline" in line for line in offline), offline
            source.send("ISON proxyuntrusted")
            assert any(" 303 writer :" in line for line in source.fence())

            upstream.close()
            alice.until(lambda line: " PART #shared " in line)
            bob.until(lambda line: " PART #shared " in line)
            alice.send("PRIVMSG #shared must-not-replay")
            assert any("Command not queued" in line for line in alice.fence())
            assert any(line.endswith("primary-3") for line in replay(bob))
            upstream = Daemon(server, ["--config", upstream_config])
            joined(alice)
            joined(bob)
            joined(alice, "#confirmed")
            source = writer(upstream, "newwriter")
            source.send("PRIVMSG #shared after-reconnect")
            source.fence()
            alice.until(lambda line: line.endswith("after-reconnect"))
            bob.until(lambda line: line.endswith("after-reconnect"))
            assert not any("must-not-replay" in line for line in source.fence())

            client_config = temp / "client.toml"
            write_config(client_config, "client", {
                "server": f"127.0.0.1:{daemon.port}", "server_name": "example.test", "tls": True,
                "ca_file": str(FIXTURES / "root.pem"), "nick": "native", "user": "native",
                "password": "alice/primary:alice-private-test-token",
            })
            run = subprocess.run([str(client), "--config", str(client_config), "QUIT"], capture_output=True, text=True, timeout=8)
            assert run.returncode == 0 and " 001 proxyprimary " in run.stdout, (run.stdout, run.stderr)

            daemon.close()
            daemon = Daemon(bouncer, ["--config", config])
            reader = attach("reader", "bob/primary:bob-private-test-token")
            persisted = replay(reader)
            assert any(line.endswith("after-reconnect") for line in persisted), persisted
            assert not any("second-only" in line for line in persisted), persisted
        finally:
            daemon.close()
            upstream.close()
            second.close()
            for peer in peers:
                peer.close()
    print("PASS configured TLS bouncer: shared networks, simultaneous users, auth isolation, fail-closed TLS, reconnect, offline/durable history")


def main():
    assert len(sys.argv) >= 3, "runtime.py SERVER CLIENT [BOUNCER]"
    configured_server(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
    if len(sys.argv) > 3:
        configured_bouncer(*(Path(arg).resolve() for arg in (sys.argv[1], sys.argv[2], sys.argv[3])))


if __name__ == "__main__":
    main()
