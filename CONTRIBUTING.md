# Contributing

Use Python 3.11 or newer and install the checkout in an isolated environment with `python -m pip install -e .`. Run `python -m unittest discover -s tests -v` and `openetf demo`.

For browser changes install the browser extra, install Chromium with `python -m playwright install chromium` and run `python -m unittest discover -s tests/browser -v` after creating `reports`.

Starter tasks include adding a synthetic anniversary case, documenting a data contract example, and adding keyboard tests for dashboard filter history. Include the input, expected result and a command to reproduce changes. Use synthetic fixtures for submissions.

Identify all third-party material, its author, upstream source and license before review. Maintainers record the file list and provenance before accepting a contribution. Ordinary PR submission, a DCO sign-off and attribution do not establish separate relicensing rights. Where separate licensing is intended, obtain sufficient written authorization before acceptance or explicitly isolate the contribution for exclusion from any separately licensed edition. Keep personal information and executed agreements in the private evidence record.
