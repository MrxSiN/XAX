# The release signature check, as an XAX program (ADR-533, issue #354)

`xax_signed.xax` is an XAX build request store. It says whether a release record carries the signature that
[`SECURITY.md`](../../../SECURITY.md#release-signatures) describes (ADR-491). It needs no `ssh-keygen`.

```text
xaxc resolve xax_signed.xax tool.snapshot     # xax_signed_windows.xax with the Windows seed
xaxc build tool.snapshot xax_signed tool.provenance
xax_signed <bootstrap directory> <allowed signers file> [<held record>]
```

It reads `<bootstrap directory>/RELEASES`, the signers file and `<bootstrap directory>/signing/<release>.sig`. It
prints nothing; the answer is the exit status.

| Status | Meaning |
|---|---|
| 0 | the last validated release's signature verifies |
| 1 | rejected: a signature that does not verify, a malformed signature or record, or no validated release with a signature |
| 2 | the last validated release has no signature file; the newest one that has a file verifies |
| 3 | not two or three arguments, a file that cannot be read, an empty held record, or an input over its limit |
| 4 | the signature verifies, but `RELEASES` does not start with the held record: it is older or has another history |

Status 2 is the state between a release merge and the owner's signature. It says nothing about the unsigned release:
its `candidate`, `confirmed` and `validated` lines and its seed hashes are not authenticated. A caller decides
whether to accept it, and says so when it does. `sh ../seed/rotate.sh signed` returns the same status with a message
and also compares both committed seeds with the pins; `rotate.sh build` runs that check first.

The signers file is an argument. A consumer of a release passes its own copy, so that a changed checkout cannot
also change the key.

## Refusing an older release (ADR-555)

`<held record>` is the consumer's own copy of `RELEASES`, taken from the last release it accepted. `RELEASES` is
append-only, so a release that is not older holds that copy as its first bytes. Accept only status 0, then keep the new
`RELEASES` as the next held copy:

```sh
xax_signed new/compiler/bootstrap signers held && cp new/compiler/bootstrap/RELEASES held
```

- Build the tool once, with a seed that you already trust, and keep it with the signers file and the held record. A
  tool built by the seed that is being checked proves nothing about that seed.
- After status 0, compare the seeds that you use with the hashes in the signed record.
- The held record is compared only when the signature verifies. With status 1, 2 or 3 nothing is known about rollback:
  do not accept them.
- The whole held record counts, lines after the last signed one included. A consumer that holds unsigned lines that
  a release later replaced gets status 4 and has to look.

## What is checked

- A validated line is a line that starts with `validate`, as the release tool reads it. It must have the form
  `validated <release> ...`, with 1 to 32 characters of `0-9A-Za-z-` for the release. `RELEASES` ends with a newline.
- The lines are taken from the last one backwards until one has a signature file. That signature must verify: a bad
  one is never passed over for an older one.
- The signed message is `RELEASES` from its first byte through that line's newline.
- The signature is the armored OpenSSH form (`ssh-keygen -Y sign`): the exact begin and end lines, 244 base64
  characters, an `ssh-ed25519` key, namespace `xax-release`, an empty reserved field and SHA-512. Newlines inside the
  base64 text are skipped; every other byte must be as stated.
- The key is in a line of the signers file of the form `release@xax ssh-ed25519 <68 base64 characters>`, with
  anything after a space. Lines with options, other principals or other key types do not count.

This is a strict subset of what `ssh-keygen -Y verify` accepts. A change that leaves the form (CRLF line ends, for
example) is rejected.

Limits: `RELEASES` and the held record up to 256 KiB, the signers file under 64 KiB, a signature file up to 4 KiB, each path under
4,000 bytes.

## What it does not show

- The tool is built by a seed of the checkout that it checks, so it cannot expose a seed that was built to lie. The
  `ssh-keygen` recipe in `SECURITY.md` shares no code with XAX; use it when that is the question.
- Lines after the signed one are outside every signature. An unsigned release and lines that somebody else appended
  look the same (status 2). A deleted newest `.sig` also reads as status 2.
- On Windows the host layer reports every failed open alike, so a signature file that exists but cannot be opened
  reads as absent (status 2 or 1, never 0).

## How it was made

- `signed.batch` is a native batch ([`docs/09_AI_PROTOCOL.md`](../../../docs/09_AI_PROTOCOL.md) §16) on
  `../xax_compiler_driver_general.xax` at root `1882b08450d76edf8943fb6fd0f6a633c62059e908bac21b4315ee3f2b3364e1`.
  It replaces the driver's `main` and uses the driver's SHA-512 and Ed25519 verification functions unchanged. The
  file functions are those of [`../closure-tool`](../closure-tool/README.md), so the Windows host layer finds them.
- `xax_signed.xax` is `../evolution/request-tool/request.sh` on the batch's result with the Linux target, and
  `xax_signed_windows.xax` is `../windows/generator/generate.sh xax_signed.xax xax_signed_windows.xax`.
- [`held.batch`](held.batch) (ADR-555) is a second batch on that result: the third argument. `main` keeps two
  argument-copy call sites, because the Windows host layer's generator takes no more, so the second site runs twice:
  first for the held record's path, then for the signers file.
- The committed store keeps its own copy of the driver's functions. A later driver change does not reach it.
- Tests: `compiler/tests/test_xax_signed_tool.py`, with OpenSSH as the signer and keys made and discarded by the
  test.
