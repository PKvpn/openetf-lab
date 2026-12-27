# OpenETF Lab public repository status

Last reviewed on 2026-12-27.

## Public source

PR #1 merged into public `main` at `8995056580ef49164507de22f8ada22af8c12716`. The merged tree matched candidate `3f390df`. GitHub Actions run 52077140261 completed successfully on this main commit with four Windows/Linux Python 3.11/3.13 core jobs and one browser job. No GitHub Release or package index release has been made.

The local repair branch `fix/asset-pool-membership` starts from `8995056`. A synthetic regression reproduced an ambiguous listing assignment increasing Fictional Atlas passive-group coverage from 2 to 3 asset pools, AUM from CNY 400 million to CNY 580 million, and estimated net flow from CNY 0 to CNY -20 million. The candidate now rejects overlapping effective membership intervals for the same exchange and fund in both the Python report API and the CLI. The documented reproduction is `python -m unittest discover -s tests -p test_research.py -k membership_conflict -v`.

Exact duplicate member rows remain allowed and count once. Adjacent, non-overlapping intervals are accepted. A fund code may recur on another exchange. Separate exchange listings assigned to the same asset pool remain visible and aggregate once.

## Verification

- Windows Python 3.12.4 regression ran 18 tests, with 17 passing and the Windows symlink privilege case skipped. This ran once from the source checkout and again from each clean wheel and sdist installation. Membership tests include exact duplicate, same-pool and cross-pool overlap, open end, adjacent intervals, reverse order, cross-exchange reuse, multiple listings, API and CLI.
- Linux and Windows GitHub Actions are configured to test built wheel installations and verify the imported site-packages path. Existing five-job success predates this fix. The fix branch has not run on hosted Linux yet. The local host has no Linux container or WSL distribution.
- The candidate build uses a fresh output directory and a new Python 3.12.4 build environment. Wheel and sdist checks verify license metadata, included notices and exact package version. The sdist includes the screenshot files used by README. Each format installed from its explicit path into its own clean environment.
- Installation verification reports the imported module path and rejects imports from the checkout.
- Playwright browser regression passed from the installed candidate wheel on desktop and 390-pixel mobile viewports. Desktop and mobile screenshots show only the bundled fictional report.
- The public GitHub account API returned no visible profile email. The prior public candidate commit uses a nonpersonal placeholder author email. No private local Git email is copied into source or documentation. GitHub private vulnerability reporting was checked on 2026-12-27 and is disabled. See [Security](../SECURITY.md) for the currently usable reporting instructions.

## Rights and next gate

The repository uses AGPL-3.0-only. The file-level [rights record](rights-record.md) identifies the outstanding evidence needed before any separate commercial license is granted. No owner or author authority is assumed from repository access alone.

This is a public-source repair candidate. Formal GitHub Release and PyPI publication remain pending owner review. The owner may review the local candidate commit before deciding whether to push this repair branch.
