# iact-sim (`iactsim`)

基于 **Python + TOML** 的 CORSIKA + `sim_telarray`（CTA Prod6 & MAGIC）模拟作业配置、本地运行与 PJM 批量提交工具包。

## 核心特性

- **配置声明式、强校验**：用清晰分层的 TOML 替代冗长的 Bash 参数与环境变量；在提交作业前静态拦截参数冲突、缺失的 `array_trigger_*.dat`、路径错误等问题。
- **最小只读依赖**：直接驱动 `corsika_autoinputs`、`corsika`、`multipipe_corsika` 与 `sim_telarray`，不修改 `../simulation` 内的任何文件，彻底摆脱 `prod6_run` / `generic_run.sh` 的脚本维护负担。
- **完整模式支持**：支持 `pipe`（默认管道不落盘）、`pipe_and_keep`（同时保存 `.corsika.zst`）、`corsika_only`（只跑 CORSIKA）以及 `simtel_only`（基于已有 `.corsika.zst` 离线重跑多套 NSB/触发参数）。
- **干净可复现的目录结构**：按 campaign 隔离输出，归档 `config.toml`、`resolved_config.json`、`manifest.json` 以及每次运行实际生成随机种子的 `logs/corsika/runXXXXXX.input`。
- **PJM 集群集成**：通过 `simplepjsub` 按 run 提交作业，支持 `--dry-run` 预览脚本与 `--skip-existing` 断点续交。

## 安装

```bash
cd /disk/gamma/cta/work/zhipz/useful_software/iact_simulation
pip install --no-build-isolation --no-deps -e .
```

## 快速上手

```bash
# 查看内置站点、官方阵列组合与粒子预设
iactsim presets

# 校验 TOML 配置
iactsim check examples/lapalma_lst_magic_gamma.toml

# 预览生成的 CORSIKA input card、multipipe.cfg、sim_telarray 命令及 PJM 脚本
iactsim preview examples/lapalma_lst_magic_gamma.toml

# 本地试跑单个 run
iactsim run examples/lapalma_lst_magic_gamma.toml --run-number 200

# 提交 PJM 作业（先 --dry-run 检查，再正式提交）
iactsim submit examples/lapalma_lst_magic_gamma.toml --dry-run
iactsim submit examples/lapalma_lst_magic_gamma.toml
```

## 文档与示例

- 架构设计与数据流：[docs/architecture.md](docs/architecture.md)
- TOML 配置全字段手册：[docs/config_reference.md](docs/config_reference.md)
- 物理约定与 `sim_telarray` 避坑笔记：[docs/physics_and_simtel_notes.md](docs/physics_and_simtel_notes.md)
- 常见科研场景操作指南：[docs/recipes.md](docs/recipes.md)
- 示例配置目录：[examples/](examples/)
