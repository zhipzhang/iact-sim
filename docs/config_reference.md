# TOML 配置参考手册

本文档列出 `iactsim` 支持的所有 TOML 区块、字段、类型、物理单位、默认值与校验规则。  
为防止拼写错误被静默忽略，**所有未知字段都会在加载时直接报错**。

---

## 1. `[campaign]`

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `output_root` | string (path) | 是 | — | 所有输出目录的根目录 |
| `name` | string | 否 | 自动生成 | Campaign 子目录名；允许字符 `[A-Za-z0-9._-]`。留空时自动生成 `{site}_{array_tag}_{primary}_za{za}_az{az}` |
| `mode` | string | 否 | `"pipe"` | `"pipe"` \| `"pipe_and_keep"` \| `"corsika_only"` \| `"simtel_only"` |
| `cleanup_work` | bool | 否 | `true` | 运行成功后是否清理 `work/runXXXXXX/` 临时软链目录（失败时始终保留以便排错；真实 `input` 与 `log` 会先归档到 `logs/corsika/`） |
| `filename_template` | string | 否 | `null` | 自定义 `sim_telarray` 文件名模板，支持占位符 `{primary}`, `{za}`, `{az}`, `{run}`, `{run_number}`, `{site}`, `{array}`, `{variant}` |

---

## 2. `[paths]`

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|
| `simulation_root` | string (path) | 否 | `$IACT_SIMULATION_ROOT` 或 `../simulation` | `../simulation` 根目录，要求内部存在所需二进制与 `sim_telarray/cfg/` |
| `custom_cfg_dirs` | list[string] | 否 | `[]` | 额外 `sim_telarray` 配置目录列表，按顺序作为最高优先级 `-I` 传入 |

---

## 3. `[array]`

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `site` | string | `"LaPalma"` | `"LaPalma"`（2156 m）或 `"Paranal"`（2147 m） |
| `layout` | string | `"baseline"` | `"alpha"` \| `"baseline"` \| `"hyper"` |
| `include_lst` | bool | `true` | 是否包含 LST（4 台；LaPalma 可配合 `lst1_only`） |
| `lst1_only` | bool | `false` | 仅包含 LST-1（仅 LaPalma 支持） |
| `include_mst` | bool | `true` | 是否包含当前 `layout` 下的 MST |
| `include_sst` | bool | `true` | 是否包含 SST（仅 Paranal 有效） |
| `include_magic` | bool | `false` | 是否包含 MAGIC-1/2（仅 LaPalma 支持） |
| `mst_camera` | string | `null` | `"nectarcam"` 或 `"flashcam"`；默认 LaPalma 用 `nectarcam`，Paranal 用 `flashcam` |
| `custom_telescope_ids` | list[string] | `null` | 显式指定望远镜列表（如 `["LSTN-01", "LSTN-02", "MAGIC-1", "MAGIC-2"]`），自动生成自定义 `.cfg` |
| `stereo_trigger` | bool | `true` | 是否启用阵列立体触发；设为 `false` 时传 `-DNO_STEREO_TRIGGER` |

---

## 4. `[atmosphere]`

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `profile` | string | `"winter"` | `"winter"` \| `"summer"` \| `"intermediate"`（仅 LaPalma）\| `"old"` |
| `custom_atmofile` | string | `null` | 自定义大气密度文件名（使用 `IACT ATMOFILE` + `ATMOSPHERE 99 Y`） |
| `custom_atmosphere_number` | int | `null` | 自定义 CORSIKA 内置大气编号（使用 `ATMOSPHERE <n> Y`，与 `custom_atmofile` 互斥） |
| `year` | float | `2025.0` | 用于插值 IGRF 地磁场强度与磁偏角 |
| `align_b_field` | bool | `false` | 设为 `true` 时忽略磁偏角（`ARRANG = 0`） |

---

## 5. `[shower]`（`mode = "simtel_only"` 时可省略）

| 字段 | 别名 | 类型 | 默认值 | 单位 / 说明 |
|---|---|---|---|---|
| `primary` | — | string | `"gamma"` | `gamma`, `gamma-diffuse`, `electron`, `proton`, `helium`, `nitrogen`, `silicon`, `iron`, `muon`, `muon+` |
| `pointing` | — | string \| float | `"North"` | `"North"`, `"South"`, `"East"`, `"West"` 或天文方位角 [deg]（北=0, 东=90） |
| `zenith_deg` | `zenith` | float | `20.0` | 天顶角 [deg]，范围 `[0, 90)` |
| `emin_tev` | `emin` | float | 随粒子预设 | 最小能量 **[TeV]**（必须 `> 0` 且 `<= emax`） |
| `emax_tev` | `emax` | float | 随粒子预设 | 最大能量 **[TeV]** |
| `eslope` | — | float | `-2.0` | 能谱幂律指数 |
| `viewcone_deg` | `viewcone` | float | 随粒子预设 | 漫射张角半径 [deg]（点源 `gamma` 默认 `0.0`） |
| `nshow` | — | int | 随粒子预设 | 每个 run 模拟的簇射数 |
| `nscat` | — | int | 随粒子预设 | 核心重用次数 |
| `cscat_m` | `cscat` | float | 随粒子预设 | 核心撒点半径 **[m]** |
| `cersiz` | — | float | `5.0` | 切伦科夫光子束上限 |
| `fix_height` | — | string \| float | `null` | 固定起始高度（如 `"30km"`, `"30000m"`, `"3e6cm"`；与 `fix_depth` 互斥） |
| `fix_depth_g_cm2` | `fix_depth` | float | `null` | 固定起始大气深度 **[g/cm²]** |
| `store_emitter` | — | bool | `null` | 是否开启 `IACT store-emitter 0/1` |
| `store_particles` | — | bool | `null` | 是否开启 `IACT store-particles 0/1` |
| `extra_cards` | — | list[string] | `[]` | 额外附加到 CORSIKA input 末尾的原样指令行 |

---

## 6. `[runs]`

| 字段 | 别名 | 类型 | 默认值 | 说明 |
|---|---|---|---|---|
| `start` | — | int | `1` | 起始 run 号（与 `list`/`run_numbers` 互斥） |
| `count` | — | int | `1` | 连续 run 数量 |
| `run_numbers` | `list` | list[int] | `null` | 显式指定的 run 号列表，如 `[200, 205, 210]` |
| `rn_format` | — | string | `"%06d"` | run 号格式化字符串（默认产出 `run000200`） |

---

## 7. `[[simtel.variants]]`

可配置一个或多个变体表，由 `multipipe_corsika` 在单次作业内并行分流：

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `name` | string | `"dark"`（未配置任何变体时） | 变体名，同时用作 `simtel/<name>/` 目录名和输出文件名后缀；若写了多个变体表但省略 `name`，默认依次为 `variant1`, `variant2`, ... |
| `moonlight` | string | `"dark"` | `"dark"` \| `"halfmoon"` \| `"fullmoon"` |
| `nsb_autoscale` | bool | `true` | 仅 `dark` 且未设非 1.0 的 `nsb_scaling` 时有效：开启 `-DNSB_AUTOSCALE` 随天顶角自动缩放 NSB |
| `nsb_scaling` | float | `null` | 仅 `dark` 有效（必须 `> 0`）：传入 `-C NSB_SCALING_FACTOR=<f>`；注意当值不为 `1.0` 时，手动缩放会覆盖 `nsb_autoscale` |
| `offset_deg` | float | `0.0` | 望远镜指向相对簇射方向的偏角 [deg] |
| `ring_offset` | bool | `false` | 为 `true` 时使用 `-C random_viewing_ring=<offset>,<offset>` |
| `defines` | list[string] | `[]` | 额外传给 `sim_telarray` 的 `-D` 宏 |
| `config_overrides` | table | `{}` | 额外 `-C key=value` 覆盖参数，如 `{ asum_threshold = 290.0 }` |
| `power_law_index` | float | `null` | 覆盖 `sim_telarray` 直方图加权用的 `power_law` |

---

## 8. `[simtel_only]`（仅 `mode = "simtel_only"` 时使用）

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `from_campaign` | string (path) | `null` | 指向前序 campaign 目录，自动扫描其 `corsika/*.corsika*` 并继承 `[paths]` 与 `[array]` |
| `corsika_files` | string \| list[string] | `null` | 文件路径列表、目录路径或通配符 glob（如 `"/path/*.corsika.zst"`） |

---

## 9. `[pjm]`

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `enabled` | bool | `true` | 控制 `iactsim preview` 是否展示 PJM 脚本示例 |
| `rscgrp` | string | `"gamma"` | PJM 资源组/队列 |
| `vnode` | int | `1` | 虚拟节点数 |
| `vnode_core` | int | `1` | 每节点核数（若同时开启多个 `[[simtel.variants]]`，CORSIKA 与各路 `sim_telarray` 并行运行，建议相应调大核数） |
| `elapse` | string | `"03:00:00"` | 运行时限 |
| `job_name_prefix` | string | `campaign.name` | PJM 作业名前缀（总长度自动截断至 63 字符内） |
| `conda_activate` | string (path) | `null` | Conda `activate` 脚本路径，确保计算节点具备 Python 与 `zstd` |
| `conda_env` | string | `null` | 要激活的 Conda 环境名（如 `"base"`） |
| `extra_setup_cmds` | list[string] | `[]` | 作业脚本前部追加的自定义 shell 命令 |
| `extra_pjm_options` | table | `{}` | 直接透传给 `simplepjsub.PJM(...)` 的额外参数 |

---

## 10. 统一文件命名规范

默认文件名保证固定 6 位 run 补零与字典序友好：

- **CORSIKA**：`{primary}_za{za}_az{az}_run{run:06d}.corsika.zst`
- **sim_telarray**：`{primary}_za{za}_az{az}_run{run:06d}_{site}_{array_tag}_{variant}.{simtel.zst|hdata.zst|log.gz}`
  - 示例：`gamma_za70_az0_run000200_LaPalma_4LST2MAGIC_dark.simtel.zst`
