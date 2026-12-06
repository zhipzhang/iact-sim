# 架构设计与数据流

`iact-sim`（命令行工具 `iactsim`）旨在用 **TOML 配置 + Python 包** 取代难以维护的 Bash 包装脚本（如 `prod6_run`、`prod6_muon_lst_magic_run`、`examples_common.sh`、`run_sim_cta` 和 `generic_run.sh`），同时**只读复用** `../simulation` 中已经编译好的核心物理引擎与官方配置表。

---

## 1. 端到端数据流

```text
  config.toml
       │
       ▼  iactsim (Python 3.11+)
  ┌────────────────────────────────────────────────────────┐
  │ 1. 解析 & 校验配置 (config.py)                          │
  │ 2. 解析站点/阵列/粒子预设 (presets/)                    │
  │ 3. 生成 CORSIKA 输入模板 + multipipe.cfg                │
  └───────────────┬────────────────────────────────────────┘
                  │
      ┌───────────┴───────────┐
      │ mode != simtel_only   │ mode == simtel_only
      ▼                       ▼
  corsika_autoinputs       multipipe_corsika -c multipipe.cfg <file.corsika.zst>
  (分配 RUNNR / SEED / 软链)
      │
      ▼
  corsika (7.7500)
      │
      ├─ mode == corsika_only ──► <campaign>/corsika/*.corsika.zst
      │
      └─ mode == pipe / pipe_and_keep
             │  TELFIL | multipipe_corsika -c multipipe.cfg
             ▼
       multipipe_corsika (按变体并行分流，注入 CORSIKA_* 环境变量)
             ├──► simtel_worker (--variant dark) ──► sim_telarray ──► simtel/dark/
             ├──► simtel_worker (--variant halfmoon) ──► sim_telarray ──► simtel/halfmoon/
             └──► (仅 pipe_and_keep) --archive-corsika ──► corsika/*.corsika.zst
```

---

## 2. 与 `../simulation` 的最小只读依赖边界

`iact-sim` **绝不修改** `simulation_root` 目录内的任何文件，也不调用 `prod6_run` 等 Bash 脚本。它只以只读方式依赖以下 4 类静态资产：

| 类别 | 路径（相对于 `simulation_root`） | 用途 |
|---|---|---|
| 核心二进制 | `corsika-run/corsika` | 空气簇射模拟主程序 |
| 核心二进制 | `sim_telarray/bin/corsika_autoinputs` | 管理 `RUNNR`、随机 `SEED` 和运行目录软链 |
| 核心二进制 | `sim_telarray/bin/multipipe_corsika` | 实时分流 CORSIKA 输出或离线重放 `.corsika.zst` |
| 核心二进制 | `sim_telarray/bin/sim_telarray` | 望远镜光学与电子学响应模拟 |
| 动态链接库 | `hessioxxx/lib`, `stdtools/lib` | 运行期 `LD_LIBRARY_PATH` |
| 仪器配置库 | `sim_telarray/cfg/` | 官方 CTA Prod6 / MAGIC `.cfg` 与 `.dat` 表 |
| CORSIKA 表 | `corsika-run/` 下强子/大气数据表 | 由 `corsika_autoinputs` 自动软链进 `work/runXXXXXX/` |

此外，环境工具需要 `zstd`（处理 `.zst` 压缩输入输出）与 `pjsub`（仅 PJM 提交时需要）。

---

## 3. 四种执行模式 (`campaign.mode`)

| 模式 | CORSIKA | `sim_telarray` | 保留 `.corsika.zst` | 适用场景 |
|---|---|---|---|---|
| `pipe`（默认） | 运行 | 运行 | 否 | 常规大批量生产，最省硬盘 |
| `pipe_and_keep` | 运行 | 运行 | **是** | 希望保留光子束以便日后调参重跑 |
| `corsika_only` | 运行 | 不运行 | **是** | 先统一生成空气簇射库 |
| `simtel_only` | 不运行 | 运行 | 读取已有文件 | 对已保存的 `.corsika.zst` 修改 NSB/触发阈值离线重跑 |

---

## 4. Campaign 输出目录结构

每个任务在 `<output_root>/<campaign_name>/` 下完全自包含：

```text
<output_root>/<campaign_name>/
├── config.toml                  # 原始 TOML 快照
├── resolved_config.json         # 解析后的完整配置快照
├── manifest.json                # 每次 submit 的作业记录（Job ID、时间、脚本路径）
├── generated/
│   ├── corsika_template.input   # 生成的 CORSIKA input 模板
│   ├── multipipe.cfg            # 生成的 multipipe_corsika 分流配置
│   ├── custom_array.cfg         # 仅自定义非标准子阵列时生成
│   └── pjm_scripts/             # 生成的 PJM 脚本（dry-run 可直接检查）
├── corsika/                     # pipe_and_keep / corsika_only 产出的 .corsika.zst
├── simtel/<variant>/
│   ├── data/                    # *.simtel.zst（可直接喂给 ctapipe/lstchain）
│   ├── hist/                    # *.hdata.zst
│   └── log/                     # *.log.gz
├── logs/
│   ├── pjm/                     # PJM 标准输出与错误日志
│   ├── corsika/                 # 归档的每 run 真实 input（含实际 SEED）与 run log
│   └── status/                  # 每 run 的 JSON 状态标记（支持 status 与 --skip-existing）
└── work/                        # corsika_autoinputs 运行目录（cleanup_work=true 时成功后自动清理）
```
