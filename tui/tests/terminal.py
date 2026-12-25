#!/usr/bin/env python3
"""Build and exercise the demo on private PTYs, never the caller's terminal."""

import errno
import fcntl
import os
from pathlib import Path
import pty
import select
import signal
import struct
import subprocess
import tempfile
import termios
import time


PACKAGE = Path(__file__).resolve().parents[1]
ESC = b"\x1b"


def cursor(column):
    return ESC + f"[12;{column}H".encode() + ESC + b"[?25h"


class Terminal:
    def __init__(self, binary, cols=80, rows=24, readonly_output=False):
        self.master, self.slave = pty.openpty()
        self.resize(cols, rows)
        self.before = termios.tcgetattr(self.slave)
        self.flags = fcntl.fcntl(self.slave, fcntl.F_GETFL)
        output = os.open(os.ttyname(self.slave), os.O_RDONLY | os.O_NOCTTY) if readonly_output else self.slave
        try:
            self.process = subprocess.Popen(
                [str(binary)], stdin=self.slave, stdout=output, stderr=self.slave,
                start_new_session=True,
                env={**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor"},
            )
        except BaseException:
            os.close(self.master)
            os.close(self.slave)
            raise
        finally:
            if readonly_output:
                os.close(output)
        self.pending = bytearray()
        self.output = bytearray()

    def resize(self, cols, rows):
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def read(self, timeout):
        if not select.select([self.master], [], [], timeout)[0]:
            return False
        try:
            chunk = os.read(self.master, 65536)
        except OSError as error:
            if error.errno == errno.EIO:
                return False
            raise
        self.pending.extend(chunk)
        self.output.extend(chunk)
        assert len(self.output) <= 262144, "PTY output limit exceeded"
        return bool(chunk)

    def expect(self, marker, timeout=5):
        deadline = time.monotonic() + timeout
        while marker not in self.pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not self.read(remaining):
                raise AssertionError(f"missing {marker!r}, exit={self.process.poll()}, tail={bytes(self.output[-1200:])!r}")
        end = self.pending.index(marker) + len(marker)
        result = bytes(self.pending[:end])
        del self.pending[:end]
        return result

    def send(self, data, column):
        assert os.write(self.master, data) == len(data)
        return self.expect(cursor(column))

    def assert_raw(self):
        attrs = termios.tcgetattr(self.slave)
        assert not attrs[3] & (termios.ICANON | termios.ECHO | termios.ISIG), "raw input not enabled"
        assert not attrs[1] & termios.OPOST, "raw output not enabled"

    def finish(self, expected, modes=True):
        code = self.process.wait(timeout=5)
        while self.read(0.05):
            pass
        assert code in expected, f"unexpected exit {code}: {bytes(self.output[-1200:])!r}"
        assert termios.tcgetattr(self.slave) == self.before, "terminal attributes not restored"
        assert fcntl.fcntl(self.slave, fcntl.F_GETFL) == self.flags, "descriptor flags not restored"
        if modes:
            for mode in [b"1003", b"1006", b"1049"]:
                assert ESC + b"[?" + mode + b"h" in self.output, f"mode {mode!r} not enabled"
                assert ESC + b"[?" + mode + b"l" in self.output, f"mode {mode!r} not restored"
            assert ESC + b"[0m" in self.output and ESC + b"[?25h" in self.output
        return code

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        os.close(self.master)
        os.close(self.slave)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


def interactions(binary):
    with Terminal(binary, cols=60, rows=12) as terminal:
        initial = terminal.expect(cursor(3))
        terminal.assert_raw()
        for colour in [b"0;1;37;44m", b"0;38;5;208;49m", b"0;38;2;80;180;255;49m"]:
            assert ESC + b"[" + colour in initial
        assert ("┌" + "─" * 6 + "┬" + "─" * 51 + "┐").encode() in initial
        assert ("└" + "─" * 6 + "┴" + "─" * 51 + "┘").encode() in initial
        assert ESC + b"[0;38;2;80;180;255;49m " + ESC + b"[0m" in initial

        assert b"> ac" in terminal.send(b"ac", 5)
        terminal.send(ESC, 5)
        terminal.send(b"[D", 4)
        terminal.send(ESC + b"[C", 5)
        terminal.send(ESC + b"[D", 4)
        assert ESC + b"[0;32;49mabc" in terminal.send(b"b\r", 3)
        assert b"selected: 1" in terminal.send(ESC + b"[<0;4;6M", 3)
        assert b"mouse: 7,3" in terminal.send(ESC + b"[<35;8;4M", 3)
        assert b"> xy" in terminal.send(b"xy", 5)
        terminal.send(ESC + b"[<0;4;12M", 4)
        assert ESC + b"[0;32;49mxZy" in terminal.send(b"Z\r", 3)
        assert b"Rows: 5/100" in terminal.send(b"one\rtwo\rthree\r", 3)
        assert ESC + b"[0;32;49mabc" in terminal.send(ESC + b"[<64;4;6M", 3)
        assert ESC + b"[0;32;49mxZy" in terminal.send(ESC + b"[<65;4;6M", 3)

        assert b"selected: 5" in terminal.send(ESC + b"[A", 3)
        assert b"selected: 1" in terminal.send((ESC + b"[A") * 4, 3)
        assert b"selected: 2" in terminal.send(ESC + b"[B", 3)
        assert b"selected: 5" in terminal.send((ESC + b"[B") * 3, 3)
        assert b"> xZy" in terminal.send(ESC + b"[<0;4;6M" + ESC + b"[<0;4;6m" + ESC + b"[<0;4;6M", 6)
        os.write(terminal.master, ESC + b"[<2;4;7M")
        terminal.expect(b"Enter activates" + ESC + b"[0m")
        assert b"selected: 3" in terminal.send(ESC + b"[C\r", 6)
        os.write(terminal.master, ESC + b"[<2;4;7M")
        terminal.expect(b"Enter activates" + ESC + b"[0m")
        assert b"> one" in terminal.send(ESC + b"[<0;2;11M", 6)
        os.write(terminal.master, b"\t")
        terminal.expect(b"Enter activates" + ESC + b"[0m")
        assert b"selected: 3" in terminal.send(ESC + b"[B\r", 6)

        # A partial scalar is held between reads, not replaced or echoed as bytes.
        terminal.send(b"\xc3", 6)
        assert b"> one?" in terminal.send(b"\xa9", 7)
        assert b"> one" in terminal.send(b"\x7f", 6)
        os.write(terminal.master, b"\t")
        terminal.expect(b"Enter activates" + ESC + b"[0m")
        terminal.send(ESC, 6)
        os.write(terminal.master, b"\x03")
        assert terminal.finish({0}) == 0
    print("PTY interactions passed: solid tables, colours, gradient, split input, Unicode editing, four arrows, mouse selection, double-click editing, menus, wheel scrolling, Ctrl-C and terminal restoration")


def failures(binary):
    with Terminal(binary, cols=59, rows=11) as terminal:
        terminal.expect(b"needs a terminal at least 60 columns by 12 rows")
        terminal.finish({1})
    print("PTY handled failure passed: undersized terminal restored attributes, descriptor flags and modes (exit 1)")

    with Terminal(binary, readonly_output=True) as terminal:
        terminal.expect(b"terminal error")
        terminal.finish({1}, modes=False)
    print("PTY entry failure passed: read-only output rolled back raw mode and descriptor flags (exit 1)")

    with Terminal(binary) as terminal:
        terminal.expect(cursor(3))
        terminal.assert_raw()
        terminal.resize(59, 11)
        os.kill(terminal.process.pid, signal.SIGWINCH)
        terminal.expect(b"needs a terminal at least 60 columns by 12 rows")
        terminal.finish({1})
    print("PTY resize failure passed: SIGWINCH detected undersized terminal and restored all state (exit 1)")

    with Terminal(binary) as terminal:
        terminal.expect(cursor(3))
        terminal.assert_raw()
        os.kill(terminal.process.pid, signal.SIGTERM)
        code = terminal.finish({-signal.SIGTERM, 128 + signal.SIGTERM})
    print(f"PTY signal cleanup passed: SIGTERM restored attributes, descriptor flags and modes (exit {code})")


def main():
    subprocess.run(["blood", "pkg", "fetch"], cwd=PACKAGE, check=True)
    with tempfile.TemporaryDirectory(prefix=".pty-", dir=PACKAGE) as temporary:
        binary = Path(temporary) / "tui-demo"
        build = subprocess.run(
            ["blood", "build", "tui_demo.main", "-o", os.path.relpath(binary, PACKAGE)],
            cwd=PACKAGE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        assert build.returncode == 0, build.stdout
        print("Built tui_demo.main")
        interactions(binary)
        failures(binary)
    print("TUI PTY passed: 5 scenarios, no real terminal used")


if __name__ == "__main__":
    main()
