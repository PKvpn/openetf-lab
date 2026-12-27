# Data contract · schema 1

Input is UTF-8 JSON. Duplicate object keys are invalid. Monetary values and share counts are JSON decimal strings or null. A missing metric is equivalent to null. Decimal zero is a disclosed zero. The reference dataset is available via `openetf_lab.synthetic()`.

| Root field | Meaning |
|---|---|
| schema | Integer 1 |
| synthetic | Boolean sample designation |
| units | Mapping of metric to unit using the table below |
| calendar | Sorted unique economic trading sessions in YYYY-MM-DD form |
| members | Historical listing-to-pool and index assignments |
| observations | Versioned point-in-time disclosures |

A member has text fields `exchange`, `fund`, `pool`, `index` and `name` plus `style` of `passive` or `enhanced`. The inclusive `start` date and optional exclusive `end` date define effective membership. Only supply membership history that the research consumer can use at the chosen cutoff. Membership revisions have no separate ingestion timestamps in schema 1.

Each observation identifies `exchange`, `fund`, `day`, `source` and a positive integer `revision`. The `available`, `acquired` and `downloaded` fields are ISO timestamps with an explicit offset, in chronological order. `action` marks a corporate action. Revision numbers increase independently within each source and listing/session.

| Metric | Unit | Meaning |
|---|---|---|
| shares | shares | End-of-session total shares |
| nav | CNY/share | Same-session unit NAV |
| aum | CNY | Same-session directly reported net asset value |
| turnover | CNY | Session turnover |
| close | CNY/share | Session close |
| share_factor | ratio | Units after action per equivalent unit before action |

The archive identifier hashes the original bytes. The report identifies selected rows by canonical JSON SHA-256. JSON outputs encode Decimals as exact strings. CSV has one row per pool with the same exact decimal values and formula-safe text. The HTML uses CNY 100 million as its overview unit and retains exact CNY strings in the embedded data.
