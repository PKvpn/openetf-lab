# Release review

The repository has public source merged to `main` at `8995056`. PR #1 is merged. The earlier GitHub Actions run reported five successful jobs. The pre-fix run does not prove the membership fix. The pushed repair commit `6e1ac5b` was separately checked by Actions run `52081408227`, with all five jobs successful.

## Asset-pool membership correction

The failure was reproduced with synthetic data by adding a second active pool assignment for the same exchange and fund. The report then counted 3 pools, CNY 580 million AUM, and CNY -20 million estimated net flow. The fix rejects partially overlapping effective membership intervals. It permits exact duplicate member records and deduplicates their research rows. Membership intervals are half-open, with `start` inclusive and `end` exclusive. Adjacent intervals are accepted. Listing identity uses exchange plus fund. Multiple exchange listings in the same asset pool remain supported.

Tests cover full duplicates, same-pool and cross-pool overlaps, open-ended ranges, adjacent intervals, reversed input ordering, cross-exchange symbol reuse, multiple listings in one pool, API, and CLI validation.

## Artifact verification

Build into a new output folder for each candidate. Install the exact wheel path and run `tools/verify_installation.py` to confirm that Python imported the installed distribution, read its metadata and found its license files. The CI build uses a new `dist/ci-rc` folder and installs an explicit wheel filename.

- Recheck the sdist and wheel with `tools/verify_distribution.py`.
- Run tests in the cleanly installed wheel environment.
- Record the Python version, test outcomes, package hashes and browser screenshots.
- Verify the installed module path is outside the checkout and inside site-packages.
- Re-run the Linux symlink test on the hosted Ubuntu runner. The Windows local environment may skip it when symlink creation is denied.
- Inspect the complete Git tree and artifacts for sensitive information and local machine paths.
- Keep public release and package index publication pending separate approval. The repair branch is public. No PR has been opened, and `main` remains unchanged after `8995056`.

## Contribution and separate licensing

The project uses AGPL-3.0-only. Commercial use is permitted under the license terms. A separate license for any code requires sufficient documented rights from the relevant contributors and rights holders. The [rights record](rights-record.md) lists files and unresolved evidence. Existing public history is preserved. Do not rewrite public commits to alter the candidate placeholder email.

## Codex for Open Source evidence

Use the actual public repository and maintainer profile. Cite the merged PR and actual Actions run, then add the repair branch CI after it has run. Describe the local artifacts as candidate verification. Record real issue review, release work and external contributions as they happen. Do not claim adoption or usage without public evidence. Check the application form at submission time.
