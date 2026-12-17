# Contributing

Keep the skill focused on local macOS Claude environment cleanup. Explain which user request a change improves and whether it changes deletion scope or permissions. Preserve the layered human entry point, agent routing, exact automation limits, and same-object verification.

## Test a change

```bash
python3 -m pip install -r requirements-dev.txt
python3 -B tools/validate.py
python3 -B -m unittest discover -s tests -v
```

Use synthetic temporary profiles. Do not run destructive tests against your real account, call a live logout in CI, or commit generated reports. A new deletion target needs a scoped allowlist, meaningful preservation tests, and matching coverage documentation. A documentation-only change does not need a new test that asserts wording.

Keep runtime helpers standard-library-only. Development validation uses PyYAML. Actions run with read-only repository permissions and pinned action revisions. Update README.md and README.zh-CN.md together when public behavior changes. Operational instructions are maintained in Chinese, and helper output keys are English.

## Report a bug

Use the issue template with your OS, Python version, app version if relevant, expected behavior, and a minimal synthetic reproduction. Remove local account names, profile identities, credentials, tokens, full emails, billing details, and private paths. Report security issues privately as described in SECURITY.md.

Contributions are provided under the repository's MIT license. This project makes no subscription-success, account-recovery, or cross-client certification claims.
