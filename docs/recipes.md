# 常见场景操作指南 (Recipes)

## 1. 本地检查、预览与小样本验证

在批量提交 PJM 之前，建议先走一遍 `check -> preview -> run` 三步：

```bash
# 1. 静态检查配置、触发文件、路径和警告
iactsim check examples/lapalma_lst_magic_gamma.toml

# 2. 预览生成的 CORSIKA input card、multipipe.cfg、sim_telarray 命令和 PJM 脚本
iactsim preview examples/lapalma_lst_magic_gamma.toml

# 3. 本地试跑一个 run（建议把示例里的 nshow 临时改小测试，或使用 --no-cleanup 保留工作目录）
iactsim run examples/lapalma_lst_magic_gamma.toml --run-number 200
```

---

## 2. 提交 PJM 批量作业与断点续交

```bash
# 先 dry-run：生成所有 PJM 脚本到 <campaign>/generated/pjm_scripts/ 但不提交
iactsim submit examples/lapalma_lst_magic_gamma.toml --dry-run

# 正式提交所有 run
iactsim submit examples/lapalma_lst_magic_gamma.toml

# 查看当前完成进度与失败日志位置
iactsim status /disk/gamma/cta/work/zhipz/mc_data/lapalma_lst_magic_gamma_za70_north

# 如果部分作业因超墙钟时间或节点故障失败，修复后仅补交未完成的 run：
iactsim submit examples/lapalma_lst_magic_gamma.toml --skip-existing
```

---

## 3. 保留 CORSIKA 输出并离线重跑 `sim_telarray`

1. 第一阶段在 TOML 中设置 `mode = "pipe_and_keep"`（例如 [lapalma_lst_magic_muon_fixhei.toml](../examples/lapalma_lst_magic_muon_fixhei.toml)），一边产出 `simtel/dark/`，一边将光子束保存在 `<campaign>/corsika/*.corsika.zst`。
2. 第二阶段新建一份 `mode = "simtel_only"` 的配置（例如 [offline_simtel_reprocess.toml](../examples/offline_simtel_reprocess.toml)），通过 `from_campaign` 直接衔接前序目录，调整 `nsb_scaling` 或 `config_overrides` 后提交：

```bash
iactsim check examples/offline_simtel_reprocess.toml
iactsim submit examples/offline_simtel_reprocess.toml
```

---

## 4. 一次运行同时产出 `dark` 与 `halfmoon`（或多 NSB）

只需在 TOML 中追加 `[[simtel.variants]]` 块：

```toml
[[simtel.variants]]
name = "dark"
moonlight = "dark"
nsb_autoscale = true

[[simtel.variants]]
name = "halfmoon"
moonlight = "halfmoon"

[[simtel.variants]]
name = "nsb2x"
moonlight = "dark"
nsb_autoscale = true
nsb_scaling = 2.0
```

`multipipe_corsika` 会将同一份 CORSIKA 光子流并行送往 3 个 `sim_telarray` 进程，输出分别存放在 `simtel/dark/`、`simtel/halfmoon/` 与 `simtel/nsb2x/` 下。

---

## 5. 自定义非标准子阵列 & 外部 `-I` 配置覆盖

如果你想模拟官方查表之外的望远镜组合（如仅 `LSTN-01`, `LSTN-02` + `MAGIC-1`, `MAGIC-2`）：

```toml
[paths]
simulation_root = "/disk/gamma/cta/work/zhipz/useful_software/simulation"
custom_cfg_dirs = ["./my_custom_cfg"]  # 可选：优先于官方 cfg/ 目录查找

[array]
site = "LaPalma"
custom_telescope_ids = ["LSTN-01", "LSTN-02", "MAGIC-1", "MAGIC-2"]
```

`iactsim` 会自动生成 `generated/custom_array.cfg` 来精确映射每台望远镜编号，同时复用官方的光学和相机子配置文件。
