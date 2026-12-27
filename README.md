# OpenETF Lab

OpenETF Lab is a local ETF research toolkit for dated disclosures. The v0.1.0 candidate bundles synthetic data, a Python API, and an offline dashboard.

## Quick start

Use Python 3.11 or newer. For a prepared checkout, build a wheel with `python -m build --no-isolation`. Install the candidate wheel and run the demo from any directory.

```sh
python -m pip install --no-index dist/openetf_lab-0.1.0-py3-none-any.whl
openetf demo --output reports/demo
```

Open `reports/demo/index.html`. The directory also contains exact-value JSON and CSV, plus the archived input. Validate or replay another file with the same contract.

```sh
openetf validate sample.json
openetf report sample.json --day 2025-01-02 --cutoff 2025-01-02T20:00:00Z --output reports/replay
```

```python
from openetf_lab import report, synthetic

result = report(synthetic(), "2025-01-02", "2025-01-02T20:00:00Z")
```

See [Chinese quick start](README.zh-CN.md), [data contract](docs/data-contract.md), [methodology](docs/methodology.md), and [local acceptance](docs/status.md).

The candidate uses synthetic disclosures and a caller-supplied calendar.

## License

OpenETF Lab is licensed under [AGPL-3.0-only](LICENSE). Commercial use is permitted under its terms. Distribution and remote interaction with a modified version can carry corresponding source obligations. The matching source distribution accompanies the wheel. The project may offer separate commercial terms in the future for material it has authority to relicense. See [contribution rights](docs/rights-record.md).
