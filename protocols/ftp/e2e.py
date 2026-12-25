#!/usr/bin/env python3
"""Exercise the built ftpd with Python's independent FTP client, using loopback only."""

import argparse
import contextlib
import ftplib
import io
import pathlib
import re
import selectors
import signal
import socket
import ssl
import subprocess
import tempfile


def expect_rejection(call, code=None):
    try:
        call()
    except ftplib.error_perm as error:
        if code is not None:
            assert str(error).startswith(str(code)), str(error)
    else:
        raise AssertionError("operation unexpectedly succeeded")


def identity_fixture(directory):
    fixtures = pathlib.Path(__file__).with_name("fixtures")
    certificate = directory / "certificate.pem"
    key = directory / "key.pem"
    certificate.write_text((fixtures / "server.pem").read_text())
    key.write_text((fixtures / "server-key.pem").read_text())
    key.chmod(0o600)
    return certificate, key, (fixtures / "ca.pem").read_text()


@contextlib.contextmanager
def daemon(binary, config, root, once=False, expected_exit=0):
    command = [str(binary), "-config", str(config), "-addr", "127.0.0.1:0", "-root", str(root)]
    if once:
        command.append("-once")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            assert selector.select(10), "ftpd did not announce readiness"
        line = process.stdout.readline().strip()
        match = re.fullmatch(r"ftpd listening on 127\.0\.0\.1:(\d+)", line)
        assert match, f"unexpected startup output: {line!r}"
        yield process, int(match[1])
        if process.poll() is None and not once:
            process.send_signal(signal.SIGTERM)
        output, error = process.communicate(timeout=10)
        assert process.returncode == expected_exit, (process.returncode, output, error)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=5)


def configure(path, certificate=None, key=None):
    tls = ""
    if certificate:
        tls = f"certificate='{certificate}'\nkey='{key}'\nallow_cleartext_password=false\n"
    path.write_text(
        "root='overridden-root'\n[server]\nname='test'\nlisten='127.0.0.2:1'\n"
        "welcome_message='configured greeting'\nmax_connections=2\nmax_transfer=4096\n"
        "timeout_ms=5000\n" + tls +
        "[[users]]\nname='alice'\npassword='local-test-secret'\nhome='one'\n"
        "[[users]]\nname='bob'\npassword='other-test-secret'\nhome='two'\n"
    )


def disk_exchange(client, root):
    expect_rejection(lambda: client.login("alice", "wrong-password"), 530)
    assert "configured greeting" in client.login("alice", "local-test-secret")
    body = bytes(range(256)) * 8
    client.storbinary("STOR binary", io.BytesIO(body))
    downloaded = bytearray()
    client.retrbinary("RETR binary", downloaded.extend)
    assert bytes(downloaded) == body
    assert (root / "one" / "binary").read_bytes() == body
    assert client.size("binary") == len(body)
    expect_rejection(lambda: client.retrbinary("RETR link/secret", lambda _: None), 550)
    expect_rejection(lambda: client.retrbinary("RETR leaf", lambda _: None), 550)
    client.cwd("../..")
    assert client.pwd() == "/"
    client.storlines("STOR text", io.BytesIO(b"one\ntwo\n"))
    assert (root / "one" / "text").read_bytes() == b"one\ntwo\n"
    lines = []
    client.retrlines("RETR text", lines.append)
    assert lines == ["one", "two"]
    expect_rejection(lambda: client.storbinary("STOR binary", io.BytesIO(b"x" * 5000)), 552)
    assert (root / "one" / "binary").read_bytes() == body
    assert "binary" in client.nlst()
    client.rename("binary", "renamed")
    client.delete("renamed")
    client.login("bob", "other-test-secret")
    expect_rejection(lambda: client.retrbinary("RETR text", lambda _: None), 550)
    client.storbinary("STOR bob-file", io.BytesIO(b"bob"))
    assert (root / "two" / "bob-file").read_bytes() == b"bob"
    assert not (root / "one" / "bob-file").exists()
    client.quit()


def tls_profile(binary, config, root, root_pem):
    context = ssl.create_default_context(cadata=root_pem)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.maximum_version = ssl.TLSVersion.TLSv1_2
    with daemon(binary, config, root, once=True, expected_exit=1) as (_, port):
        connection = ftplib.FTP_TLS(context=context, timeout=5)
        try:
            connection.connect("127.0.0.1", port)
            connection.host = "example.test"
            expect_rejection(lambda: connection.login("alice", "local-test-secret", secure=False), 534)
            try:
                connection.auth()
            except ssl.SSLError as error:
                assert error.reason == "TLSV1_ALERT_PROTOCOL_VERSION", error
            else:
                raise AssertionError("TLS 1.2-only handshake unexpectedly succeeded")
            assert connection.sock is None or connection.sock.fileno() == -1, "failed upgrade left a usable plaintext socket"
        finally:
            connection.close()
    print("ok: TLS 1.2-only client rejected with protocol_version, no plaintext fallback")

    path = root / "one" / "tls-data"
    path.write_bytes(b"unchanged")
    with daemon(binary, config, root, once=True) as (_, port):
        connection = ftplib.FTP_TLS(context=ssl.create_default_context(cadata=root_pem), timeout=5)
        try:
            connection.connect("127.0.0.1", port)
            connection.host = "example.test"
            connection.login("alice", "local-test-secret")
            connection.prot_p()
            connection.context = context
            try:
                connection.storbinary("APPE tls-data", io.BytesIO(b"rejected"))
            except ssl.SSLError as error:
                assert error.reason == "TLSV1_ALERT_PROTOCOL_VERSION", error
            else:
                raise AssertionError("TLS 1.2-only data handshake unexpectedly succeeded")
            try:
                connection.voidresp()
            except ftplib.error_temp as error:
                assert str(error).startswith("426"), error
            else:
                raise AssertionError("failed protected transfer reported success")
            assert path.read_bytes() == b"unchanged"
            connection.quit()
        finally:
            connection.close()
    print("ok: TLS 1.2-only data channel rejected with 426, destination unchanged")

    for hostname, trusted in [("wrong.test", True), ("example.test", False)]:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        if trusted:
            context.load_verify_locations(cadata=root_pem)
        with daemon(binary, config, root, once=True, expected_exit=1) as (_, port):
            connection = ftplib.FTP_TLS(context=context, timeout=5)
            try:
                connection.connect("127.0.0.1", port)
                connection.host = hostname
                try:
                    connection.auth()
                except ssl.SSLCertVerificationError as error:
                    assert error.verify_code == (62 if trusted else 20), error
                else:
                    raise AssertionError("invalid certificate/name unexpectedly accepted")
            finally:
                connection.close()
    print("ok: FTPS rejects wrong hostname and untrusted chain with strict verification")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=pathlib.Path)
    binary = parser.parse_args().binary.resolve()
    with tempfile.TemporaryDirectory(prefix="ftp-e2e-") as temporary:
        directory = pathlib.Path(temporary)
        root = directory / "root"
        (root / "one").mkdir(parents=True)
        (root / "two").mkdir()
        outside = directory / "outside"
        outside.mkdir()
        (outside / "secret").write_bytes(b"outside unchanged")
        (root / "one" / "link").symlink_to(outside, target_is_directory=True)
        (root / "one" / "leaf").symlink_to(outside / "secret")
        config = directory / "ftpd.toml"
        configure(config)
        with daemon(binary, config, root, once=True) as (_, port):
            client = ftplib.FTP(timeout=5)
            client.connect("127.0.0.1", port)
            disk_exchange(client, root)
        assert (outside / "secret").read_bytes() == b"outside unchanged"

        with daemon(binary, config, root) as (_, port):
            first, second = ftplib.FTP(timeout=5), ftplib.FTP(timeout=5)
            first.connect("127.0.0.1", port)
            second.connect("127.0.0.1", port)
            with socket.create_connection(("127.0.0.1", port), timeout=5) as queued:
                queued.settimeout(0.2)
                try:
                    received = queued.recv(1)
                except socket.timeout:
                    pass
                else:
                    raise AssertionError(f"connection bound was not enforced: {received!r}")
                first.quit()
                queued.settimeout(5)
                with queued.makefile("rb") as stream:
                    assert stream.readline().startswith(b"220 ")
                    queued.sendall(b"QUIT\r\n")
                    assert stream.readline().startswith(b"221 ")
            second.quit()

        with daemon(binary, config, root, once=True) as (process, port):
            idle = ftplib.FTP(timeout=5)
            idle.connect("127.0.0.1", port)
            process.send_signal(signal.SIGTERM)
            process.wait(timeout=2)
            idle.close()

        certificate, key, root_pem = identity_fixture(directory)
        configure(config, certificate, key)
        context = ssl.create_default_context(cadata=root_pem)
        with daemon(binary, config, root, once=True) as (_, port):
            client = ftplib.FTP_TLS(context=context, timeout=5)
            client.connect("127.0.0.1", port)
            assert "AUTH TLS" in client.sendcmd("FEAT")
            # Only TLS SNI changes. TCP control/data endpoints remain numeric loopback addresses.
            client.host = "example.test"
            client.login("alice", "local-test-secret")
            assert client.sock.version() == "TLSv1.3"
            client.prot_p()
            client.storbinary("STOR encrypted", io.BytesIO(b"encrypted disk bytes"))
            received = bytearray()
            client.retrbinary("RETR encrypted", received.extend)
            assert bytes(received) == b"encrypted disk bytes"
            assert (root / "one" / "encrypted").read_bytes() == bytes(received)
            client.quit()

        tls_profile(binary, config, root, root_pem)

        config.write_text("[server]\nunknown='local-test-secret'\n")
        rejected = subprocess.run([str(binary), "-config", str(config)], capture_output=True, text=True, timeout=10)
        assert rejected.returncode == 1
        assert "invalid configuration" in rejected.stderr
        assert "local-test-secret" not in rejected.stdout + rejected.stderr
    print("ok: ftpd config/auth, rooted disk I/O, ASCII, bounds, shutdown and protected FTPS (loopback only)")


if __name__ == "__main__":
    main()
