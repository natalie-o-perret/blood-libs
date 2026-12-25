# tui

Pure terminal UI building blocks ported from Roc's `tui` package. There is no
direct Go counterpart. The library leaves terminal I/O, raw mode, dimensions,
timeouts and cleanup to the application. `app/` provides a runnable demo.

```blood
let decoded = tui.keys.feed(tui.keys.empty(), std.bytes.of_str("aé🙂\u{1b}[D"))
let input = tui.editor.empty()
for key in decoded.keys { input = tui.editor.update(input, key) }
let visible = tui.editor.view(input, 40)
let frame = tui.screen.frame(
    tui.screen.Size { width: 40, height: 10 },
    [visible.text.clone()],
    .At { x: visible.cursor, y: 0 },
)?
let output = tui.screen.render(.First, frame)
```

Write `output` to the terminal. Frame construction can fail with
`tui.screen.Error.InvalidSize` or `.InvalidCursor`.

## Dependencies

`package.blood` uses Blood's `terminal` package, not its `tui` package, avoiding
the namespace collision. It reuses `terminal.Color` and
`terminal.border_glyphs(.Single)`. There is no desktop UI dependency.

```blood
Dep { name: "terminal", source: .Blood, caps: [.Env], allow_ffi: true }
```

Blood 0.0.19 resolves `terminal`, `ansi` and `ui.tokens` at commit
`2d107f137191b2c89b36998034017627a48fbf34`. `terminal` declares `.Env` and FFI,
so this package allows `.Env` too. None of this package's functions needs a
host service or invokes terminal-host FFI. There are no test dependencies.

The compatibility decoder is deliberately separate from `terminal.Decoder`.
The native decoder accepts more protocols and modifier sequences, treats
Escape followed by text as Alt, and groups malformed UTF-8 differently.
The renderer preserves Roc's exact row-diff output and one-cell scalar policy,
rather than duplicating Blood's native cell grid, host or event loop.

## API

- `tui.keys`: `Key`, `State`, `Feed`, `empty()`, `feed(state, bytes)`, `finish(state)`
- `tui.mouse`: `Event`, `Button`, `Action`, `Report`, `read(bytes)`,
  `read_report(bytes)`, `ENABLE`, `DISABLE`, `InvalidMouse`
- `tui.editor`: `State`, `View`, `empty()`, `update(state, key)`,
  `view(state, width)`, `click(state, width, column)`
- `tui.style`: `Config`, `Span`, `span(text, config)`,
  `gradient(text, (r1, g1, b1), (r2, g2, b2))`, `line(spans, width)`
- `tui.screen`: `Size`, `Cursor`, `Frame`, `Previous`, `Error`,
  `frame(size, lines, cursor)`, `styled_frame(size, lines, cursor)`,
  `render(previous, next)`, `ENTER`, `LEAVE`
- `tui.table`: `Column`, `Align`, `Error`, `view(columns, rows)`, `solid(columns, rows)`
- `tui.clicks`: `State`, `Click`, `Result`, `empty()`, `update(state, event, now_ms, interval_ms)`
- `tui.text`: `chars(text)`, `cells(text)`, `offset(text, scalar_index)`
- `tui.demo`: `State`, `Menu`, `Choice`, `Window`, `window(state)`,
  `update(mut state, key, now_ms)`, `frame(state)`

Except for the explicitly mutable demo model, inputs are borrowed and results
are new values. Keep `Feed.state` between arbitrary byte chunks. Call `finish`
only on EOF or an application-owned timeout, then reset to `keys.empty()`.
It resolves a lone Escape without guessing how long the user paused.
Oversized CSI input emits one `Unknown` and drains through its final byte.
Ctrl-C interrupts every parser state. SGR mouse coordinates are zero-based.
Reports accept a button code up to 255 and coordinates from 1 to 65535 on the wire.

The editor stores UTF-8, counts Unicode scalars and limits insertion to 4096
scalars. It filters C0, C1 and DEL. Combining sequences are not grapheme clusters.
Display replaces everything except printable ASCII and eleven narrow table
border glyphs with `?`, without changing the stored editor text.

Styles use `terminal.Color`: `.Default`, `.Ansi(index)`, `.Palette(index)` or
`.Rgb { r, g, b }`. ANSI indices use their low four bits. Named Roc colours
map to ANSI indices 0 through 7. Config also has `bold` and `underline`.
Each styled span resets SGR. Gradients interpolate per scalar, including both
endpoints, with integer rounding down. Untrusted text cannot inject escapes.

Build frames through the constructors. Their fields are private to preserve
validated dimensions, rows and cursor positions. `frame.size()`, `.rows()` and
`.cursor()` return copies. Dimensions must be 1-512 by 1-256. Missing lines are
empty, extra lines are ignored, and visible cells are clipped before styling.
Use `.First` initially or after external screen damage, then
`.After(previous_frame)` for row diffs. Resizing forces a full repaint.

Tables have ASCII or connected solid borders. Column widths exclude padding and
borders. Total width is `1 + sum(width + 3)` and cannot exceed 512. Columns must
be non-empty, each width must be positive, and each data row must match the column
count. At most 252 data rows fit the 256-row frame limit. Errors are
`.InvalidColumns`, `.InvalidRow` and `.TableTooTall`. Heading cells are bold.
Data cells keep their own style, including aligned padding.

Click classification takes monotonic milliseconds and an application-owned
double-click interval. A first press emits `Single` immediately. An identical
second press within the inclusive interval emits `Double` and clears the pair.
Movement to another cell and wheel presses cancel the pair. Zero interval
disables doubles, and a clock moving backwards cannot produce one.

`tui.demo` ports the source demo's pure navigation model and frame. It retains
100 rows, shows four, clamps Up/Down selection, supports
Tab/arrow/Enter/Edit/Cancel menus, row clicks, double-click editing, context
menus, wheel scrolling and editor click/drag. Mouse hit areas match the source's
60-column by 12-row layout. The application supplies monotonic milliseconds.

## Interactive demo

Build from the nested workspace, without changing the repository's root workspace:

```sh
(cd tui && blood build tui_demo.main -o tui-demo)
./tui/tui-demo
```

The demo needs at least 60 columns by 12 rows. Type text and press Enter to add
rows. Ctrl-C quits. Up/Down select rows, Tab opens Edit/Cancel actions, and arrows
plus Enter choose an action. Mouse reports support selection, double-click editing,
right-click actions, wheel scrolling and input click/drag.

`app/` is a separate `tui-demo` package. It depends on this library by path and
directly on Blood's `terminal` package with `.Env` and `allow_ffi: true`. Its own
empty FFI declaration permits the host's Libc service without adding application
extern symbols. The pure library's manifest and capabilities are unchanged.
`workspace.blood` and `package.lock` here make the demo independently buildable.

Blood 0.0.19 exposes `terminal.Host`, not `terminal.App`. The demo uses
`Host.open_options`, `read`, `write`, size queries, input deadlines and `close`.
The host owns reversible mouse/screen modes, raw-mode entry, descriptor flags and
signal cleanup. Keyboard negotiation and capability probes are disabled to keep
the Roc-compatible input grammar. Incomplete input resolves after an
application-owned 250 ms timeout. Resize reports are kept out of the key decoder.
Resizing repaints, or exits cleanly if the terminal becomes too small.
Handled errors close the host before printing diagnostics and returning failure.

## Checks and PTY test

From the repository root:

```sh
blood check tui
blood test tui
blood lint tui
python3 tui/tests/terminal.py
```

Tests cover source expectations, all byte-split positions in mixed input,
malformed UTF-8, parser bounds, coordinate validation, scalar editing limits,
exact VT output, native colours, gradients, maximum tables and navigation.

The Python command builds the real demo and uses only private local PTYs. It
needs Python 3's standard library, Blood and its normal native build tools, with
no terminal emulator or network service. It is suitable for Linux CI and does not
touch the caller's terminal. It exercises the Roc terminal fixture's interactions,
split Escape/UTF-8 input and Escape-menu timeout. It compares terminal attributes
and descriptor flags before/after Ctrl-C, undersized-terminal failure, read-only
output entry failure, resize failure and SIGTERM. Screen/mouse/cursor cleanup is
checked in the captured VT output. Build files are temporary and removed.

The host cannot restore state after SIGKILL or machine failure. Terminal support
for mouse modes, truecolour and one-column box glyphs remains a host assumption.
