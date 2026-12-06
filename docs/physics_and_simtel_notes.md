# 物理约定与 sim_telarray 核心机制笔记

本文档总结了在替代 Konrad 原版 Bash 脚本时，最容易产生困惑或踩坑的底层物理与配置细节。

---

## 1. `sim_telarray` 如何识别子阵列（如 4 LST vs 4 LST + 2 MAGIC）？

`sim_telarray` 识别子阵列采用的是 **“CORSIKA 定列表 + `sim_telarray` 按总台数查表”** 的两步联动机制：

1. **CORSIKA 端**必须严格按照 **`LST -> MST -> MAGIC`**（Paranal 为 `LST -> MST -> SST -> SCT`）的顺序输出 `TELESCOPE` 行；
2. **`sim_telarray` 端**在预处理 `CTA-PROD6-LaPalma.cfg`（含 `CTA-PROD6-LaPalma-Array.cfg`）时，依赖 **`-DNUM_TELESCOPES=<N>`** 宏进行查表：
   - `NUM_TELESCOPES == 1` → `1 LST` (LST-1 mono)
   - `NUM_TELESCOPES == 3` → `1 LST + 2 MAGIC`
   - `NUM_TELESCOPES == 4` → `4 LST` (LST subarray only)
   - `NUM_TELESCOPES == 6` → `4 LST + 2 MAGIC`
   - `NUM_TELESCOPES == 13` → `4 LST + 9 MST` (Alpha)
   - `NUM_TELESCOPES == 15` → 若带 `-DMST_ONLY` 则为 `15 MST`，否则为 `4 LST + 9 MST + 2 MAGIC` (Alpha+)
   - `NUM_TELESCOPES == 19 / 21` → `Baseline` (`4 LST + 15 MST`) / `Baseline+` (`+ 2 MAGIC`)
   - `NUM_TELESCOPES == 30 / 32` → `Hyper` (`4 LST + 26 MST`) / `Hyper+` (`+ 2 MAGIC`)
3. 查出 `(NUM_LSTS, NUM_MSTS, NUM_MAGIC)` 后，`CTA-PROD6-LaPalma.cfg` 自动拼接阵列触发文件名：
   `array_trigger_prod6_lapalma_$(NUM_LSTS)_$(NUM_MSTS)_$(NUM_MAGIC).dat`

### 已知上游坑与 `iactsim` 的处理

- **La Palma `Alpha+` (`4_9_2`) 缺失触发文件**：上游 `sim_telarray/cfg/CTA/` 中实际没有 `array_trigger_prod6_lapalma_4_9_2.dat`。`iactsim check` 会在提交前主动检查触发 `.dat` 文件是否存在，避免作业跑到 `sim_telarray` 才崩溃。
- **任意自定义子阵列**（如仅选 `["LSTN-01", "LSTN-02", "MAGIC-1", "MAGIC-2"]`）：当配置不在官方查表内时，`iactsim` 自动生成一份 `generated/custom_array.cfg`（依然通过 `-I` 复用官方单台望远镜光学/相机 `.cfg`），无需修改 `../simulation`。注意：自定义子阵列使用通用的 `trigger_telescopes = 2` 与 `array_trigger = none`（不会继承官方 `array_trigger_*.dat` 触发矩阵）；若自定义仅选 `LSTN-01` 单台，会自动定义 `LST1_MONO` 以保留 LST-1 单台触发阈值。

---

## 2. 坐标系与地磁偏角 (`AZM`, `PHIP`, `ARRANG`)

- **天文方位角 (`AZM`)**：表示簇射**从哪个方向来**，从地理正北向东顺时针度量（`North=0°`, `East=90°`, `South=180°`, `West=270°`）。
- **CORSIKA `PHIP` 与 `ARRANG`**：CORSIKA 内部的 `PHIP` 是粒子**运动去向**相对于**地磁北**的方位角，`ARRANG` 是阵列坐标系相对地磁北的旋转角（等于地磁偏角 `declination_deg`）。
  - 换算关系：`PHIP = declination_deg + 180° - AZM`（`West` 等价写成 `declination_deg + 270°`）。
  - 例如 `North (AZM=0°)` 时 `PHIP = declination_deg + 180°`；`South (AZM=180°)` 时 `PHIP = declination_deg`。
- **对原版 Prod6 模板插值 bug 的修正**：在原版 `INPUTS_CTA_PROD6-site-LaPalma.inc` 与 `Paranal.inc` 第 69 行中，年份插值公式存在 `BFDECL2025 - BFDECL2025` 的笔误（导致自定义年份磁偏角恒定为 2020 年值）。`iactsim` 使用正确的 `2020 -> 2025` 线性插值。

---

## 3. `dark`、`halfmoon`、`fullmoon` 与 `nsb_scaling` 的区别

CORSIKA 只模拟大气簇射与切伦科夫光子，夜天背景光（NSB）完全在 `sim_telarray` 阶段注入，因此一次 CORSIKA 运行可以分流给多个变体：

| 模式 | NSB 水平（20° 基准） | 天顶角自动缩放 | LST 触发变化 |
|---|---|---|---|
| `dark`（默认） | LST-1: ~0.241 GHz<br>LST 2-4: ~0.250 GHz<br>MAGIC-1: ~0.117 GHz | 开启 `-DNSB_AUTOSCALE`<br>(`nsb_autoscale_airmass = 0.84,0.29`) | `asum_threshold = 260.7 mV` |
| `halfmoon` (`-DHALFMOON`) | 约 **5 倍**暗夜（固定值）：<br>LST-1: 1.175 GHz<br>LST 2-4: 1.211 GHz<br>MAGIC-1: 0.611 GHz | 关闭 | `asum_threshold = 319.1 mV` |
| `fullmoon` (`-DFULLMOON`) | 约 25–30 倍暗夜 | 关闭 | **LST 触发被禁用**（仅对 SST/SCT 有意义） |

- **`nsb_scaling`**：仅在 `dark` 模式下通过 `-C NSB_SCALING_FACTOR=<f>` 按倍数缩放 NSB；在 `halfmoon`/`fullmoon` 下会被 Prod6 配置忽略。此外需注意，在 `sim_telarray` 内部只有当 `nsb_scaling_factor == 1.0` 时才启用 `nsb_autoscale` 随天顶角缩放；设置非 `1.0` 的 `nsb_scaling` 时会自动以固定倍数覆盖 `nsb_autoscale`。
- **MAGIC 半月夜注意事项**：`MAGIC1.cfg` / `MAGIC2.cfg` 在 `-DHALFMOON` 下只提高 `nightsky_background`，**不会自动抬高 `discriminator_threshold`**（默认仍为 `4 mV`）。若做 MAGIC 月夜模拟，建议在 `config_overrides` 中按需手动覆盖。

---

## 4. 大气密度廓线与 `FIXHEI` / `FIXCHI`

- **顺序要求**：使用自定义大气文件时，CORSIKA 要求 `IACT ATMOFILE <fname>` **必须写在** `ATMOSPHERE 99 Y` **之前**，`iactsim` 已严格保证该顺序。
- **`fix_height` vs `fix_depth`**：
  - `fix_height`（对应 `FIXHEI`）支持带单位字符串 `"30km"`、`"30000m"`、`"3e6cm"`；不带单位的纯数字沿用 `prod6_run` 约定（`<100` 视为 km，`<50000` 视为 m，否则 cm）。建议始终显式写单位。
  - `fix_depth`（对应 `FIXCHI`）单位为 `g/cm^2`。两者不可同时设置。

---

## 5. 随机种子、栈限制与 `zstd`

- **随机种子复现**：`generated/corsika_template.input` 中的 `SEED` 只是占位符。每次运行时 `corsika_autoinputs` 会生成 4 组独立随机种子写入 `work/runXXXXXX/input`；运行完成后 `iactsim` 会将该真实 `input` 归档至 `logs/corsika/runXXXXXX.input`。
- **栈限制 (`ulimit -S -s 12000`)**：大阵列在 `sim_telarray` 阶段容易触及默认 8 MB 栈上限，`runner` 与 PJM 脚本均会自动尝试提升至 12 MB。
- **`zstd` 路径**：`libhessio.so` 读写 `.zst` 文件时通过 `popen("zstd ...")` 调用外部 `zstd`。在提交 PJM 作业时请配置 `[pjm].conda_activate` / `conda_env`，确保计算节点 `PATH` 中存在 `zstd`。
