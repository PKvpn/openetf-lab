# OpenETF Lab v0.1.0 本地验收

验收日期 2026-12-27。候选版本使用 2 个虚构指数、6 个交易所挂牌产品、5 个独立资产池、6 个交易日和 37 条披露记录。

| 工单 | 结果与证据 |
|---|---|
| OSS-01 | 独立 Git 根已建立，发布候选接续公开仓库历史。生成物和本地环境受忽略规则保护。 |
| OSS-02 | 通用公式依据工单独立实现。来源审阅底稿存于本地忽略目录。第三方构建和浏览器工具待公开前按最终锁定版本复核。 |
| OSS-03 | 英文数据契约、中文快速入门和随包确定性合成生成器。含跨年、缺净值、拆分、重复池和迟到修订。 |
| OSS-04 | Atlas 被动组 2 个资产池，规模 4.00 亿元，估算流入及流出各 0.20 亿元，净额为零。缺件日规模覆盖 1/2，完整合计为空。 |
| OSS-05 | 原始输入按摘要归档，可得与首次取得时间共同约束重放。测试覆盖重复导入、冲突、过期与迟到修订。 |
| OSS-06 | 支持日周月季年、3/5/10/20/100 个交易日及自然周年窗口。回归涵盖跨年、节假日、闰年、缺日和开放周期。 |
| OSS-07 | 本机无头 Chrome 运行三轮，每轮 1240px 与 390px 各一遍。涵盖查询、筛选、排序、历史导航、链接、布局及 CSV 数据对账。截图在忽略目录。 |
| OSS-08 | 本地 wheel 和 sdist。使用 Python 3.12.4 在干净虚拟环境从 wheel 离线安装，从源码目录外执行 demo、validate、report 和回归。 |
| OSS-09 | GitHub CI 定义包含 Windows 和 Linux 核心矩阵及独立浏览器任务。Windows 本地核心用例 10 通过、1 跳过。远端 CI 与 Playwright 用例待运行。 |
| OSS-10 | 双语入口、方法、变更日志、贡献及安全文档已就绪。当前采用 AGPL-3.0-only，源码公开、发行和申请待所有者审核。 |

## 复跑

```powershell
python -m build --no-isolation
python -m pip install --no-index dist/openetf_lab-0.1.0-py3-none-any.whl
python -m unittest discover -s tests -v
openetf demo --output reports/demo
```

本机 `craw` 实际为 Python 3.9.23，发行候选最低支持 Python 3.11。验证使用 Python 3.12.4。当前 Windows 权限拒绝创建符号链接，路径隔离的实物链接测试由 CI 中支持链接的执行器覆盖。浏览器本地验收使用已安装 Chrome 和独立临时用户目录，CI 采用 Playwright。CDP 冒烟脚本位于本地忽略目录 `reports/browser_smoke.py`。

主要限制见[计算方法](methodology.md)与[发布审核](release-review.md)。第三方工具、商标与命名、公开渠道和申请均在总控确认后处理。

## PUB-01 至 PUB-03 发布候选

| 工单 | 结果 |
|---|---|
| PUB-01 | 只读核验公开 `main`，基线 `b0d6b8b`。候选分支 `release/v0.1.0-rc1` 接续该历史，保留原有源码和本地验证产物。 |
| PUB-02 | 保留远端 LICENSE，忽略换行排版后与 GNU 正文一致。原创代码标记 AGPL-3.0-only，两个发行格式包含 LICENSE 和 NOTICE。贡献审核和另行授权规则见[权利记录](rights-record.md)。 |
| PUB-03 | 使用 Python 3.12.4 验证两个发行格式。候选包使用 setuptools 80.9.0 构建，核心库运行时只依赖标准库。wheel 与 sdist 分别在干净环境离线安装，源码目录外的三个 CLI 命令均通过。两次核心回归各 10 项通过、1 项因 Windows 链接权限跳过。Playwright 本地通过桌面和 390 像素两个视口，独立 Chrome 从安装包演示另通过三轮双视口。Git、候选包和生成报告的隐私检查及发行摘要另附本地审核记录。 |

```powershell
python -m build --no-isolation --outdir dist/pub-rc1
python tools/verify_distribution.py dist/pub-rc1
```

PyPI 的 `openetf-lab` 项目查询返回 HTTP 404。发布前应重新核对名称。本机无可用的 WSL Linux 环境。Linux 符号链接回归与 GitHub CI 留待可用执行器。源码公开、发行和 OpenAI 申请待所有者批准。未来商业许可取决于逐文件权利及授权证据。
