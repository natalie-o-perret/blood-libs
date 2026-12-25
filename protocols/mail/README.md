# Mail helpers

Package and namespace: `mail`. No dependencies or host capabilities.
This ports the Roc SMTP, POP3 and plain-text MIME wire profile. Base64 uses
`std.enc`, not a duplicate codec or a dependency on another local port.

## SMTP

`mail.smtp.Command` covers EHLO, HELO, MAIL FROM, RCPT TO, DATA, RSET, NOOP,
STARTTLS and QUIT. `command(value)` emits a validated CRLF command.
Addresses preserve case and accept unquoted ASCII dot-atoms with DNS-style
domains. MAIL FROM accepts the empty reverse path.

`read(bytes)` returns `Read { reply: Reply { code, lines }, consumed }`.
Multiline replies require the same code throughout, with at most 128 lines of
512 bytes including CRLF. `classify(reply)` distinguishes 2xx/3xx/4xx/5xx.

`data(bytes, limit)` checks 7-bit content, applies dot transparency and appends
the final dot line. Non-empty input must already end in CRLF. NUL, high-bit
bytes, bare CR/LF and lines over 1000 bytes are rejected. `read_data(bytes, limit)`
reverses this and returns `mail.dots.Block { body, consumed }`. The transparency
dot does not count towards the decoded line cap.

Wait for 354 before sending DATA and the final 250 before reporting acceptance.
A lost final reply means delivery is uncertain, not that retrying is safe.
STARTTLS only formats a command. It does not negotiate or validate TLS.

## POP3

`mail.pop3.Command` covers USER, PASS, STAT, LIST, UIDL, RETR, DELE, TOP, RSET,
NOOP, CAPA, STLS and QUIT. Use `ListAll` and `UidlAll` for no-argument forms.
Message numbers begin at 1. Commands are capped at 255 bytes and status lines
at 512 bytes, both including CRLF.

`read(bytes)` returns `Read { reply: Reply { ok, text }, consumed }`.
`read_multi(bytes, limit)` additionally returns the dot-terminated body.
A negative status consumes no following response. Bodies preserve raw octets,
including NUL and non-UTF-8 data, with a 1000-byte decoded line cap.

Only use USER/PASS over authenticated TLS. PASS output contains the password,
so do not log it. STLS does not perform TLS. DELE marks deletion and QUIT can
commit it. The library never sends these commands or changes a mailbox itself.

## Messages

`mail.message.Value { headers: Vec<(str, str)>, body: Vec<u8> }` preserves ordered,
repeated headers and raw body bytes. `read(bytes)` unfolds header continuations.
`write(value)` validates ASCII header names/values and leaves the body untouched.
Headers are capped at 64 KiB, with physical lines of at most 998 payload bytes.
Writing does not fold long values or allow CR/LF injection.

`text(headers, body)` produces UTF-8 text/plain with Base64 wrapping at 76
characters and supplies MIME-Version, Content-Type and Content-Transfer-Encoding.
Conflicting caller fields are rejected. The result is safe on a 7-bit SMTP
connection. Supply From, Date, Message-ID and recipients yourself, and remove
Bcc before transmission. Headers are not the SMTP envelope.

`decode_text(value)` accepts text/plain with UTF-8 or US-ASCII and Base64, 7bit
or 8bit transfer encoding. Duplicate critical fields fail explicitly.

```blood
let bytes = mail.message.text([("Subject", "hello")], "Bonjour é\r\n")?
assert mail.message.decode_text(mail.message.read(bytes)?)? == "Bonjour é\r\n"
```

## Limits and gaps

Buffered readers report `Error.Incomplete` without consuming a partial result.
Keep the original buffer, append input and retry. A successful `consumed` offset
selects the untouched remainder with `buffer[consumed..buffer.len()]`.
Choose a realistic body limit and enforce transport timeouts outside this package.
Message.read bounds headers, not its complete caller-supplied body.

No sockets, TLS negotiation, SMTPUTF8, quoted mailbox paths, address literals,
unqualified Postmaster, ESMTP parameters, MIME multipart, attachments,
quoted-printable, encoded-word headers, HTML, IMAP or SASL/OAuth.
These are explicit limits of the source profile, not successful no-op stubs.

```sh
blood check protocols/mail
blood test protocols/mail --engine native
blood lint protocols/mail
```
