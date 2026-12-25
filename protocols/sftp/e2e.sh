#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
build=$(mktemp -d "${TMPDIR:-/tmp}/blood-sftp-e2e.XXXXXX")
trap 'rm -rf "$build"' EXIT HUP INT TERM
cd "$here"
blood build sftp_stdio.server.main --release -o "$build/server"
blood build sftp_stdio.client.main --release -o "$build/client"
python3 "$here/e2e.py" "$build/server" "$build/client"
