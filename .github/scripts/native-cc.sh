#!/bin/sh
set -eu
prefix=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/zxing
for argument do
    case "$argument" in
        -c|-S|-E|-fsyntax-only) exec clang -I"$prefix/include" "$@" ;;
    esac
done
exec clang -I"$prefix/include" -fuse-ld=lld "$@"
