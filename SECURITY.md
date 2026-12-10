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
