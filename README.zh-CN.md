# OpenETF Lab 中文快速入门

OpenETF Lab 按披露可得时间重放 ETF 规模、估算净申赎、行情与质量审计。v0.1.0 候选版自带合成样本，运行时仅需 Python 3.11 或更新版本。

```powershell
python -m pip install --no-index dist/openetf_lab-0.1.0-py3-none-any.whl
openetf demo --output reports/demo
```

打开 `reports/demo/index.html`。用筛选器查看 Fictional Atlas 的被动组，组规模为 4.00 亿元，估算流入和流出各 0.20 亿元。搜索 Fictional A2 可将规模小计筛选到 A 资产池的 2.20 亿元，清空搜索恢复全量列表。展开资产池查看披露时间、输入摘要和研究窗口。

`openetf validate sample.json` 检查输入。用 `openetf report --help` 查看按日期和截止时间生成报告的参数。观测日期、单位和来源字段见[数据契约](docs/data-contract.md)。
## 许可证

项目采用 [AGPL-3.0-only](LICENSE)。遵守许可条款即可商用。对外分发以及让用户通过网络与修改版交互时，应按适用条款提供对应源码。wheel 的对应源码随源码发行包提供。未来可对具备充分再许可权利的代码另行提供商业授权。详见[贡献权利记录](docs/rights-record.md)。
