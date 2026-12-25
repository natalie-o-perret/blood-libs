# data.barcode

Barcode encoding and decoding through the native ZXing-C++ C API. No barcode
algorithms are implemented here. Images are tightly packed grayscale bytes, so
callers can convert pixels without depending on Blood's image package.

## Native dependency

Use the shared ZXing-C++ 3.1.1 library with readers, writers and the C API enabled.
Both its legacy built-in writers and its Zint backend are supported. A source
archive without submodules can use
`-DBUILD_SHARED_LIBS=ON -DZXING_READERS=ON -DZXING_WRITERS=OLD -DZXING_C_API=ON`.
This covers all ten writable formats without downloading Zint.

The compiler needs `ZXing/ZXingC.h` in its include search path and `libZXing` in
its library search path. For a non-system installation:

```sh
export CPATH="$ZXING_PREFIX/include${CPATH:+:$CPATH}"
export LIBRARY_PATH="$ZXING_PREFIX/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
export LD_LIBRARY_PATH="$ZXING_PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
blood check data.barcode
blood test data.barcode --release
blood lint data.barcode
```

On macOS, use `DYLD_LIBRARY_PATH` instead of `LD_LIBRARY_PATH`. If the Blood
toolchain strips `CPATH` when spawning its C compiler, set `BLOOD_CC` to a local
compiler wrapper that passes `-I"$ZXING_PREFIX/include"` explicitly. The wrapper
must also work for linking. No machine-specific paths are stored in the manifest.

With Blood 0.0.19, GNU bfd rejects TLS metadata while linking the default test
lane. Adding `-fuse-ld=lld` to the compiler wrapper makes default tests pass.
Only add that flag when linking, not for `-c` or other compile-only invocations.
`--release` also works with bfd. See [the reproducer and captured evidence](TOOLCHAIN.md).

## Use

Add this package with `Dep { name: "data.barcode", allow_ffi: true }`, then wire
the native service at the application or test root:

```blood
provide { data.barcode.ZXing } {
    let image = data.barcode.encode("hello", .QRCode, 160, 160)?
    let decoded = data.barcode.decode(image)?
    assert decoded.text == "hello"
}
```

- Read: Aztec, Codabar, Code39, Code93, Code128, DataMatrix, EAN8, EAN13, ITF,
  QRCode, RSS14 and UPCA.
- Write: all of those except Aztec and RSS14, matching the Go package.
- `Format.name()` returns the Go-style name. `Format.dimension()` returns 1 or 2.
- `Image { width, height, pixels }` has one byte per pixel, 0 black and 255 white.
  Decode rejects any length other than exactly `width * height`.
- Dimensions must be positive, no larger than 16384 per axis and no more than
  16777216 pixels in total. Encode grows small requests to fit the symbol, keeps
  matrix modules square, and includes quiet zones.
- Contents are limited to 65536 UTF-8 bytes. Native writers validate format
  contents. Odd-length ITF and incorrect EAN/UPC lengths are rejected explicitly.
- A blank image returns `Error.NotFound`. Invalid sizes, pixels, contents and
  unsupported writes have separate errors. Native failures return `NativeError`.
- Every native resource is freed within its C call. A sizing pass precedes the
  copy pass. Neither native handles nor unsafe pointers cross the Blood API.

## Differences from the Go wrapper

ZXing chooses the first symbol when several are visible. Its ordering and
rendered pixels need not match Go's readers and writers. UPC-A is preferred over
a leading-zero EAN-13, Codabar guards are retained, and RSS14 text omits the GS1
`01` application identifier, matching the source wrapper.

`Decoded.bytes` contains ZXing's decoded payload, not gozxing's sometimes absent
raw symbol codewords. `Decoded.text` is native plain UTF-8 text. The C API exposes
text without a length. Decode therefore returns `Error.NulPayload` for payloads
containing any NUL byte, rather than silently returning truncated text. This
conservative check also rejects NUL bytes within other character encodings.
Encoding NUL is length-aware and remains supported.

## Tests

Blood tests cover all ten source roundtrips, independent native-rendered Aztec
and RSS14 fixtures, blank images, invalid contents, malicious dimensions,
ownership across repeated calls, Unicode and explicit NUL-payload failures.

The C boundary checks can also run independently, including under sanitizers:

```sh
cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined \
  data/barcode/barcode.c data/barcode/shim_tests.c -lZXing -o barcode-shim-tests
ASAN_OPTIONS=detect_leaks=1 ./barcode-shim-tests
```
