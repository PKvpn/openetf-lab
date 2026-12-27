# Methodology

The report selects disclosures known by the cutoff, using both source availability and first acquisition. Each source contributes its highest visible revision. A disagreement in the selected disclosure values creates a quality issue. The asset pool is the unit of aggregation. Incompatible group assignments and conflicting same-pool values suppress affected totals.

Same-session direct AUM has priority. Shares multiplied by unit NAV provide the fallback. Each group reports both complete totals and covered subtotals. Stale AUM dates are audit metadata. Group weights use complete contemporaneous AUM.

Estimated subscription value equals current shares minus prior session shares adjusted for any corporate action, multiplied by current NAV. The two immediately adjacent sessions must be comparable. Positive estimates contribute to inflows and absolute negative estimates contribute to outflows. This metric describes estimated primary-market net creations or redemptions. 二级市场成交额单独报告。

Period flow and turnover are sums. AUM and shares use the final session. The close return uses the latest valid close preceding the window. Rolling trading windows use the supplied exchange calendar. Civil-year windows begin on the day after the clamped anniversary. The API marks incomplete coverage, insufficient history and open periods. Output close returns reflect input prices, so users who need total returns must supply suitable adjusted close series.

Multiple listings with distinct observable market prices can produce pool-level quote conflicts. Fund detail preserves each listing value. Schema 1 accepts a single supplied calendar, CNY units and effective membership intervals. 每次报告的截止时间统一应用于其历史窗口。
