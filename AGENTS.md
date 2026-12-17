# Working in this repository

This repository publishes a standalone Agent Skill for macOS. Runtime code lives in `skills/claude-environment-cleanup/scripts`; instructions and references ship with the skill. Repository-only tests and tooling stay outside the installed skill.

Validate with `python3 -B tools/validate.py` after installing `requirements-dev.txt`, and run `python3 -B -m unittest discover -s tests -v`. Tests must use temporary synthetic data. Do not invoke `--apply` against real user data while developing or verifying this repository.

Keep `SKILL.md` concise and route conditional detail into references. Its YAML name must match its directory. Keep metadata, invocation examples, English/Chinese READMEs, supported paths, and actual script behavior consistent.

Never add personal histories, authentication artifacts, local user paths, generated operational reports, or raw app databases. Do not expand deletion targets or direct browser-database editing without a concrete use case, scoped implementation, and preservation tests. Preserve user authorization, unrelated OAuth, user content, and network boundaries.
