# Agent instructions

This repository is a public plugin marketplace, `samiashi-plugins`, for Claude Code and Codex. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the layout and release process; this file adds the rules agents tend to get wrong.

## Before you change anything

- `main` only accepts pull requests that pass the `CI passed` check, with a linear history. Work on a branch in a worktree and open a pull request; never push to `main`.
- The owner's main checkout is live: Claude Code loads these plugins straight from that working tree. Don't switch its branch or leave edits in it. Use a worktree instead.
- Treat everything in this repository as public. Don't add company names, internal hostnames, PR or ticket content, personal data, tokens or credentials, including in tests, fixtures, changelogs and commit messages.

## Plugin rules

- **Versions:** any change to a plugin's shipped files (everything except its `README.md` and `CHANGELOG.md`) needs a version bump in **both** `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`, and a `## [x.y.z] - YYYY-MM-DD` section in its `CHANGELOG.md`. Users only receive a change when its version changes. CI enforces this against the base branch.
- **No version in the catalogs:** never set `version` in a catalog entry; the manifests are the only source of truth.
- **Two catalogs:** `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json` must list the same plugins at the same `./plugins/<name>` paths. Codex entries also need `policy` and `category`.
- **Names are permanent:** don't rename the marketplace or a plugin. The install id `<plugin>@samiashi-plugins` is in users' settings and data-folder paths, and a rename breaks every install.
- **Generated Codex skills:** `plugins/*/codex-skills/` is generated from `skills/` by the plugin's `scripts/build_codex_skills.py`. Edit `skills/`, run `make codex-skills`, and commit both. Never edit `codex-skills/` by hand.
  - The build replaces Claude-only text with exact string matches. If you edit a sentence the build replaces, update the matching string in the build script too, or the build fails.
  - The build also fails on the Claude-only names in the script's `LEFTOVERS` pattern, and says what it found. Write those instructions in neutral terms. When a skill needs to avoid a name the pattern doesn't cover, add it there.
  - Claude Code fills in `${…}` variables only in `SKILL.md`, so keep them out of a skill's other files. The build enforces this for the Markdown files it renders.
- **Codex ignores `agents/*.md`:** an instruction a subagent must follow has to be in the skill text, which reaches Codex, as well as in the agent file.

## Code rules

- **Python:** plugin scripts run on the user's `python3` and support only Pythons that upstream still maintains, currently 3.11 and later. Use the standard library only; ruff targets `py311`. Each plugin script exits with a clear message on an older Python, such as macOS's built-in 3.9. Keep that guard before any code that needs a newer Python, and write the file in syntax that 3.9 can still parse. CI's "Old Pythons get a clear error" step runs every plugin script on real 3.9 and 3.10 to prove it. Repo tooling under `scripts/` and the tests also need 3.11+, but carry no guard: run them through uv (`make` does), which enforces `requires-python`.
- **Tests:** they live in `tests/`, use `unittest`, never touch the network or real `gh`/`git` remotes, and must fail under a realistic regression. When a test exposes a bug you aren't fixing, mark it `@unittest.expectedFailure` with a comment rather than deleting it.
- **Workflows:**
  - pin every action to a full commit SHA, with the version in a comment;
  - set `permissions` per job, starting from `permissions: {}`;
  - use `persist-credentials: false` on checkout;
  - pass `${{ }}` values to scripts through `env`, not inline.

  zizmor and actionlint must stay clean.
- **Dependencies:** keep every dependency on its latest major version, and only adopt a release at least 6 days after it was published. CI enforces the release age for the versions a lockfile adds and for `.nvmrc`; check the rest yourself. When it blocks an upgrade, wait: don't shorten the window or add exclusions. Dependabot security updates fail that check by design; an admin merges those through the ruleset bypass.
- **Pins nothing updates for you:** Dependabot covers GitHub Actions, npm and uv only. Before you bump any other pin, or add or drop a Python version, follow [Maintain dependencies and pins](CONTRIBUTING.md#maintain-dependencies-and-pins).

## Check your work

```bash
make check
```

This runs ruff, the plugin checks, the release-age check, zizmor, the unit tests and `claude plugin validate`, all against the committed `uv.lock`. CI also:
- runs actionlint;
- runs zizmor online, including its known-vulnerable-actions audit;
- runs every plugin script on Python 3.9 and 3.10, to check that it refuses them with a clear message;
- runs the unit tests on every supported Python, 3.11 to 3.15.

When you change how deep-review finds defects, handles missing evidence or decides a verdict, also run the comparison in [tests/deep_review/review_quality](tests/deep_review/review_quality/README.md).

Commit messages follow Conventional Commits, for example `feat(deep-review): …`, `fix: …`, `ci: …` or `docs: …`.
