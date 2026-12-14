# CogSci 2027 · 共同成本与风险选择

研究单轮阈值任务中，语言模型的选择随名义储备还是结算储备改变。计划的正式样本为 3 个同系列模型，每个 2,256 次。工程试点不计入这些数量。

- [工程试点报告](reports/tech-20261214-01/report.md)　·　[逐题数据](reports/tech-20261214-01/scored.csv)
- [当前状态与下一步](docs/STATUS.md)
- [v1.3 研究方案](docs/protocol_v1.3.md)　·　[v1.2 原稿](docs/archive/cogsc2027_protocol_v1.2.md)
- [理论配对表](results/design-v1.3/pairs.csv)　·　[校准答案](results/design-v1.3/calibration.csv)　·　[校验记录](results/design-v1.3/manifest.json)
- [项目记忆与协作方式](AGENTS.md)　·　[正式模型候选清单](config/candidates.json)

## 复现

基础校验与统计只用 Python 3.12 标准库。在项目根目录执行以下命令。材料生成过程不调用模型。

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python src/check.py
python src/summarize.py tech-20261214-01
```

如需重新采集工程试点，Linux x86-64 环境可取回经校验的 llama.cpp 引擎和 Qwen 模型。指定一个从未使用的编号。默认工作目录为项目同级的 work/，包括约 700 MB 引擎压缩包与模型权重，以及本地日志。不会向模型服务发送提示词。权重无需提交到 Git。

```bash
bash scripts/setup_tech.sh
python src/pilot.py --run tech-replication-01
python src/summarize.py tech-replication-01
```

每次运行只在本机回环地址临时启动推理服务，退出时关闭。不同硬件上的浮点差异可能影响采样。所有模型提示保存于 results/design-v1.3/pilot.jsonl，原始响应以 id 和 seed 对齐。通过元数据的源提交、材料哈希与引擎指纹追溯配置。results/ 下按 run_id 保存原始记录，reports/ 下为可重新生成的统计。

## 版本与恢复

使用 `git tag --list` 查找方案、材料、冻结或试点标签，使用 `git log --oneline --decorate` 查看变更。要复核旧版本，在新目录中检出相应标签，例如 `git worktree add --detach ../review-v13 protocol-v1.3`。修改使用新提交，不覆写原始响应。

当目标私有仓库已建且 GitHub 授权可写时，在干净的 main 分支执行 `bash scripts/sync_private.sh`。该脚本核实账号、仓库归属、私有属性、写权限与远端 URL，原子推送 main 及标签，核对提交。不启用强制推送。

## 数据解释

选择指标按“波动”选项编码，字面标签、呈现顺序均已平衡。理论表中的 best 是按达标概率计算的最优选择，不能当成模型输出。试点仅用于技术核查。正文需单独声明生成式 AI 在研究流程中的实际用途。

## 备份与恢复

每个里程碑提交后运行 `bash scripts/backup.sh`，在项目同级的 backups/ 生成带提交号的 Git bundle。该文件包含 main 的历史、已提交原始数据和版本标签，未包含模型、账户或密钥。校验后可在空位置运行 `git clone -b main <备份文件路径> <新目录>` 还原。云电脑同机备份只解决误改和回滚，独立副本需等待 GitHub 权限。
