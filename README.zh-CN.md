# OpenETF Lab

**源码已公开，v0.1.0 仍为未发行候选版。** OpenETF Lab 是一个以带日期披露数据进行可复现 ETF 研究的 Python 工具包，尚未发布可从 PyPI 安装的正式版本。

离线演示全部使用虚构 ETF 披露数据。2025-01-02，Fictional Atlas 被动组包含两个独立资产池，规模 4 亿元，估算流入和流出各 2000 万元，估算净申赎为零。看板区分完整合计与已覆盖小计，并显示每项计算的来源时间。

![OpenETF Lab 桌面端合成数据离线看板](docs/assets/synthetic-demo-desktop.png)

移动端展示同一份合成报告。

![OpenETF Lab 移动端合成数据离线看板](docs/assets/synthetic-demo-mobile.png)

## 运行合成演示

需要 Python 3.11 或更新版本。在仓库中构建并安装本地候选 wheel，构建结果保存在 `dist`。

```powershell
python -m pip install build
python -m build --outdir dist/local-candidate
python -m pip install --no-index --no-deps dist/local-candidate/openetf_lab-0.1.0-py3-none-any.whl
openetf demo --output reports/demo
```

打开 `reports/demo/index.html`。报告目录包含精确值 JSON、CSV 和按摘要归档的合成输入。

```powershell
openetf validate sample.json
openetf report sample.json --day 2025-01-02 --cutoff 2025-01-02T20:00:00Z --output reports/replay
```

参阅[数据契约](docs/data-contract.md)、[计算方法](docs/methodology.md)、[安全政策](SECURITY.md)和[发布状态](docs/status.md)。

## 许可证

项目采用 [AGPL-3.0-only](LICENSE)。遵守许可条款即可商用。对外分发以及让用户通过网络与修改版交互时，应按适用条款提供对应源码。wheel 的对应源码随源码发行包提供。未来可对具备充分再许可权利的代码另行提供商业授权。详见[贡献权利记录](docs/rights-record.md)。
