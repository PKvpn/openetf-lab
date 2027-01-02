# OpenETF Lab

**Public source, unreleased v0.1.0 candidate.** OpenETF Lab is a Python toolkit for reproducible ETF research from dated disclosures. Installable project releases are not published yet.

The complete offline demonstration uses fictional ETF disclosures. On 2025-01-02, the Fictional Atlas passive group has two independent asset pools, CNY 400 million in AUM, estimated inflows and outflows of CNY 20 million each, and estimated net flow of zero. The dashboard distinguishes complete totals from covered subtotals and keeps source timing with each calculation.

![OpenETF Lab synthetic offline dashboard on desktop](docs/assets/synthetic-demo-desktop.png)

The mobile layout uses the same synthetic report.

![OpenETF Lab synthetic offline dashboard on mobile](docs/assets/synthetic-demo-mobile.png)

## Try the synthetic example

Use Python 3.11 or newer. In a checkout, build the local candidate and install the wheel. Build outputs stay under `dist`.

```sh
python -m pip install build
python -m build --outdir dist/local-candidate
python -m pip install --no-index --no-deps dist/local-candidate/openetf_lab-0.1.0-py3-none-any.whl
openetf demo --output reports/demo
```

Open `reports/demo/index.html`. The report folder includes exact-value JSON, CSV, and the hashed synthetic input archive.

```sh
openetf validate sample.json
openetf report sample.json --day 2025-01-02 --cutoff 2025-01-02T20:00:00Z --output reports/replay
```

```python
from openetf_lab import report, synthetic

result = report(synthetic(), "2025-01-02", "2025-01-02T20:00:00Z")
```

See the [Chinese quick start](README.zh-CN.md), [data contract](docs/data-contract.md), [methodology](docs/methodology.md), [security policy](SECURITY.md), and [release status](docs/status.md).

## License

OpenETF Lab is licensed under [AGPL-3.0-only](LICENSE). Commercial use is permitted under its terms. Distribution and remote interaction with a modified version can carry corresponding source obligations. The matching source distribution accompanies the wheel. The project may offer separate commercial terms in the future for material it has authority to relicense. See [contribution rights](docs/rights-record.md).
