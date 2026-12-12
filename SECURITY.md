# Security policy

## Reporting a vulnerability

Please do not report a vulnerability in a public issue, pull request or discussion.

E-mail it to [security@brutor.ai](mailto:security@brutor.ai).

Include the version or commit, how you run it, what an attacker can do and what they need
first, and the steps to reproduce it. Never send real secrets or personal data.

## What happens next

- We acknowledge your report within 3 working days.
- We tell you whether we can reproduce it and how serious we judge it to be, and we keep you
  informed while we work on it.
- We fix it in private, release the fix, and then publish a security advisory. We credit you
  in the advisory unless you ask us not to.
- Please give us reasonable time to release a fix before you publish details.

## Scope

This repository is a sample weather MCP server, a companion of
[Brutor Agent Control](https://github.com/brutor-ai/brutor-agent-control). In scope: the
server script and the dependency versions `uv.lock` pins. Only the latest commit on `main`
is supported.

The server has no authentication by design: anyone who can reach its port can call its tool.
That is documented behaviour, not a vulnerability; run it on a private network or behind a
gateway, never exposed directly to the internet.

A vulnerability in Brutor Agent Control itself is reported to that repository, by the same
means. Vulnerabilities in third-party packages are reported to their maintainers; tell us if
`uv.lock` pins an affected version. The Nominatim and Open-Meteo services the tool calls are
run by their own operators.
