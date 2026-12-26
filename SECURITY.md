# Security policy

XAX claims verified safety for the programs its verifier accepts. A way to break that claim is a vulnerability: please
report it privately, never in a public issue, pull request or discussion.

## Reporting a vulnerability

- Use GitHub's private vulnerability reporting: the repository's **Security** tab, then **Report a vulnerability**. The
  report becomes a draft security advisory that only the maintainers can see.
- Include the smallest store or batch that shows the problem, the `xaxc` binary (seed or candidate) and its SHA-256,
  the host, and what you expected the verifier or compiler to do.
- Examples of what counts: `xaxc verify` accepting a program that reads or writes outside live storage, a crash or
  hang of the decoder, batch parser or verifier on crafted input, a generated artifact that breaks a guarantee its
  store was verified for, or a seed that differs from what its release record says.
- What does not: a foreign function, JNI or platform call misbehaving within its own contract. XAX trusts declared
  foreign contracts; see [`docs/TRUST_BOUNDARY.md`](docs/TRUST_BOUNDARY.md).

## What happens next

- The maintainers acknowledge a report within 7 days and say whether they accept it as a vulnerability.
- The fix ships in the next release (a ledger transaction and a seed rotation). Until the advisory is published, the
  public change describes the fix by what it checks, in neutral words, with no reproduction.
- The advisory is published after the release that contains the fix, crediting the reporter unless they ask not to be
  credited.

## Supported versions

Only the latest validated release on `main` is supported: the seeds pinned in `compiler/bootstrap/` and recorded in
`compiler/bootstrap/RELEASES`. Fixes are not backported to earlier releases.

## Checking a release yourself

A release's seeds are reproducible from the repository alone (#354). On Linux x86-64, at the commit that merged the
release into `main`:

1. `sha256sum compiler/bootstrap/seed/xaxc-linux-x86_64 compiler/bootstrap/windows/xaxc-windows-x86_64.exe` must
   give the hashes in the release's `candidate` line of `compiler/bootstrap/RELEASES`.
2. `sh compiler/bootstrap/seed/rotate.sh build --dry` rebuilds both seeds with the pinned seed and fails unless both
   are byte-identical to the pins (about 10 minutes and 3 GB of memory).
3. To start from a different binary, take the previous release's seed from history
   (`git show <previous release commit>:compiler/bootstrap/seed/xaxc-linux-x86_64 > prev`, `chmod 755 prev`), and run
   `prev resolve compiler/bootstrap/seed/xax_compiler_request.xax s1.xax`, `prev build s1.xax c1 p1`, then the same
   with `c1` to make `c2`. `c2` must equal the pinned seed byte for byte; `c1` may differ when the release changed
   code generation. The release build does exactly this from the previous seed, and the confirm records
   (`compiler/bootstrap/evidence/confirm/<n>-<target>.txt`) show each new seed rebuilding itself.

### Release signatures

From release 0059 on, the owner signs each release's records with an Ed25519 key held outside the repository (ADR-491).
The public key is `compiler/bootstrap/signing/allowed_signers`. `RELEASES` is append-only, so a release's signature
covers the file from its first line through that release's `validated` line, which includes the seed hashes. To check
release 0059 (OpenSSH 8.1 or later):

```sh
sed '/^validated 0059 /q' compiler/bootstrap/RELEASES | ssh-keygen -Y verify \
  -f compiler/bootstrap/signing/allowed_signers -I release@xax -n xax-release \
  -s compiler/bootstrap/signing/0059.sig
```

It prints `Good "xax-release" signature for release@xax` with key `SHA256:46UH6I0ETYiH59i2YOmx2xguVGJpEcxHs89Z9s8QW5A`.
`sh compiler/bootstrap/seed/rotate.sh signed` makes the same check with an XAX program and no `ssh-keygen`
([`compiler/bootstrap/signature-tool`](compiler/bootstrap/signature-tool/README.md), ADR-533), for the last validated
release, and compares both committed seeds with its pins. Exit 0 means signed. Exit 2 means the release is **not
signed yet**: the owner signs after a release merges, so until then only an earlier release verifies and the newest
pins rest on git history alone. Any other status is a failure. `rotate.sh build` runs this check before it uses the
pinned seed, continues with a warning at 2 and stops at a failure. Do not accept a 2 where you need a signed release.

Get that fingerprint from somewhere other than this repository (the owner's GitHub profile or a release note) before
you trust it.

A signature does not show that a release is new: an old release still verifies. A consumer that must not go back keeps
the `RELEASES` of the release it accepted and passes it to the tool as its third argument (status 4 refuses an older or
different record; [`signature-tool`](compiler/bootstrap/signature-tool/README.md#refusing-an-older-release-adr-555),
ADR-555).

### Producer signatures of built artifacts

An artifact that XAX builds can carry its producer's signature as a detached OpenSSH signature beside it
(`<artifact>.sig`, namespace `xax-product`). The producer uses its own key and no XAX release key. The consumer keeps its
own signers file, one line `<producer name> ssh-ed25519 <key>`, and refuses the artifact when this command fails:

```sh
ssh-keygen -Y sign -f <producer key> -n xax-product app                                   # producer: writes app.sig
ssh-keygen -Y verify -f signers -I <producer name> -n xax-product -s app.sig < app        # consumer
```

The signature says who signed these bytes. It does not say that they are the newest, that they match a source program or
that they are safe. A producer whose consumers must not go back lists each artifact's SHA-256 in its own append-only
record in the `RELEASES` form (`validated <version> <hash>`), signs it as `release@xax`, and its consumers check the
record with `xax_signed` and a held copy, then the artifact's hash against it.
