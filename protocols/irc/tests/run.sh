#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/blood-irc.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
cd "$root"
blood check protocols/irc
blood test protocols/irc
blood build irc.apps.server.main -o "$tmp/irc-server"
blood build irc.apps.client.main -o "$tmp/irc-client"
blood build irc.apps.bouncer.main -o "$tmp/irc-bouncer"
blood build irc.apps.ircx.main -o "$tmp/ircx"
blood build irc.apps.ircd.main -o "$tmp/ircd"
python3 protocols/irc/tests/apps.py \
    "$tmp/irc-server" "$tmp/irc-client" "$tmp/irc-bouncer" "$tmp/ircx" "$tmp/ircd"
python3 protocols/irc/tests/runtime.py "$tmp/ircd" "$tmp/irc-client" "$tmp/irc-bouncer"
