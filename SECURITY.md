# Security policy

## Reporting a vulnerability

Please **don't open a public issue** for a security problem. Report it privately through GitHub's
private vulnerability reporting: on this repository, open the **Security** tab and choose
**Report a vulnerability**. Only you and the maintainers can see the report, and the conversation about it,
including any fix and advisory, stays private until it is published.

Include what you found, how to reproduce it (a minimal repo or file is ideal), the tool and model that ran
the audit, and the plugin version or commit. We aim to acknowledge a report within 5 working days and to
agree a disclosure date with you once a fix is ready.

## What counts as a security issue here

This project is an AI skill that reads repositories it does not trust. Examples of issues we want to hear
about privately:

- Text inside an audited repository that makes the auditor follow instructions, change scores, hide
  findings, or report a server as compliant (prompt injection that defeats the "audited repo is untrusted
  data" rule in `SKILL.md`).
- A way to make the audit read, write or send files outside the audited repository and its report
  directory, or to run the audited code.
- A rule, procedure or example in the rulebook that would lead users to deploy an insecure configuration
  while scoring it as compliant.
- Problems in `scripts/install.sh` or the published plugin files (for example, writing outside the chosen
  install path).

A rule you think is too strict or too lenient, without a security impact, is an ordinary issue: use the
"Propose a rule change" template.

## Supported versions

Fixes go into the latest release. The rulebook has no long-term support branches; the
[changelog](CHANGELOG.md) says which release fixed what.

## Scope note

An audit is a readiness assessment, not a security review or certification of the audited server. A
vulnerability in a server you audited belongs to that server's maintainers, not this project. If an
audit shows a gap in a server you don't maintain, report it to its maintainers privately (see
[Responsible use](README.md#responsible-use)).

The audit is static by design: it never contacts the audited server or runs its code, and never writes
exploitation steps. A way to make it do so is a security issue to report here.
