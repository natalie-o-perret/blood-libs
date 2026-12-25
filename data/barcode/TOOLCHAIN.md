# Blood 0.0.19 native test linking

Verified on NixOS with Clang 21 and Ubuntu 24.04 with Clang 18. Both used Blood
0.0.19 and shared ZXing 3.1.1. The native Zint backend and legacy writers both
passed. The Ubuntu run started without host caches.

## Minimal package reproducer

`tls_repro_tests.blood` contains only this roundtrip:

```blood
namespace data.barcode

test "minimal native roundtrip TLS reproducer" {
    provide { ZXing } {
        assert decode(encode("x", .QRCode, 64, 64)?)?.text == "x"
    }
}
```

With the dependency search paths from the README and a Clang wrapper adding the
ZXing include directory, run:

```sh
blood test data.barcode -k 'minimal native roundtrip TLS reproducer' --show-output
```

The Blood command exits with status 2. Captured GNU bfd diagnostic from the clean Ubuntu run:

```text
/usr/bin/ld: __blood_heap_allocs: TLS definition in .blood/store-main/k2-objects/od12f7113170f1716a2f45f85c877719e673da45284fe7e40ad6b43fc92c5739a.o section .tbss.__blood_heap_allocs mismatches non-TLS reference in /tmp/.blood-std-archive.blood-tmp-29-9147112686094080625/libblood_std-0111281bbffa469ca083beb63f5b79b44358fb58da8f65ddaf6cc8bbad909556.a(fn_12.o)
```

On the NixOS run, `readelf -sW` showed `__blood_heap_allocs` as `TLS GLOBAL HIDDEN`
in the runtime object and `NOTYPE GLOBAL HIDDEN UND` in archive member `fn_12.o`.
The diagnostic concerns Blood's runtime and standard archive, not a ZXing symbol.
A standalone FFI identity test passed, so this is not a claim that every FFI test
is affected.

## Smallest verified workaround

Use the installed LLD linker without changing the test lane. For example, a CI
compiler wrapper for a ZXing installation under `/opt/zxing` can contain:

```sh
#!/bin/sh
for argument do
    case "$argument" in
        -c|-S|-E|-fsyntax-only) exec clang -I/opt/zxing/include "$@" ;;
    esac
done
exec clang -I/opt/zxing/include -fuse-ld=lld "$@"
```

Set `BLOOD_CC` to that wrapper and repeat the same test command. Captured result:

```text
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
```

The full package then passed all 10 tests in the default lane and release lane
on both systems. Host ASan and UBSan runs also passed. The standalone C boundary
tests passed with ASan, UBSan and leak detection on both systems.

## Other options checked

These were tested against the source-roundtrip test on NixOS, restoring the
normal std store before each attempt:

| Change from the bfd baseline | Observed result |
| --- | --- |
| `BLOOD_STD_STORE=0`, with and without `--frozen` | Load refusal: `[load] rejected unbound_name: Eq` |
| `BLOOD_TEST_COHORT=0` | Same TLS linker diagnostic |
| `BLOOD_TEST_CC=clang`, alone or with cohorting off | Same TLS linker diagnostic |
| `BLOOD_TEST_CC=libllvm` | Same TLS linker diagnostic |
| `BLOOD_OBJ_CACHE=0 BLOOD_RT_NOCACHE=1` | Same TLS linker diagnostic |
| `BLOOD_THREADS=0` | Same TLS linker diagnostic |
| `--guard` | Same TLS linker diagnostic |
| `--release` | Passed, including on clean Ubuntu |
| Compiler wrapper adding `-fuse-ld=lld` | Default lane passed on both systems |

No error-suppression flags, symbol rewriting, compiler rebuild or host
configuration changes were used.

The linker flag is added only when linking.
Passing it with `-c` fails strict C builds that use `-Werror`, including the SFTP bridge.
The workspace's [CI wrapper](../../.github/scripts/native-cc.sh) handles both compilation and linking.
