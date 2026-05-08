# Agent guide — aluminum-furniture monorepo

> 给 GitHub Copilot Coding Agent / Copilot CLI / 任何 AI agent 看的环境与约定。
> **任何对仓库的修改前都要读完这份文件**。

---

## TL;DR (必读)

1. 这是参数化 **2020 EU 铝型材家具** 设计仓库 (1.4mm 壁厚 6063-T5)。
2. 每个家具 = `projects/<kebab-case-name>/` 一个目录，里面**只有 `design.py` 是手写的**，其它全是它生成的。
3. **角件、螺栓、T 螺母、型材必须用 NopSCADlib 真实模型**渲染，**禁止用 `cube()` / `cylinder()` 自己画几何体假装成零件**。
4. 不要为了省事走"补丁式绕过"。先**诊断根因**（看 NopSCADlib 源码、复现），再选最规范的修法。详见 §反面教训。
5. 改完一定**本地 / 云端跑一遍 `python design.py`** 确认能出图，再 commit。

---

## 项目目的

参数化设计 **2020 EU 铝型材家具** (1.4mm 壁厚 6063-T5)。
每个家具 = `projects/<name>/` 目录 + 一个 `design.py` 主脚本。

## 技术栈

- **OpenSCAD** 2024+ (建模)
- **[NopSCADlib](https://github.com/nophead/NopSCADlib)** (真实零件库，必须用真实型号渲染，不要自己画空心方管假装是 2020)
- **Python 3.10+** (生成 SCAD / 计算 BOM / 切割优化)，**无第三方 pip 依赖**（标准库 only：`os/sys/csv/math/subprocess/textwrap/pathlib/shutil`）
- **平台**：Windows 主开发，Linux 云端 CI 跑同一份代码

---

## 关键约定

### 设计原则

1. **角件 / 螺栓 / T 螺母 / 型材都用真实 NopSCADlib 模型**，**禁止用 `cube()` / `cylinder()` 假装成零件**。
   - 例外：本项目自定义的"加强钢板"(40x40x4 plate) 是真实零件 (淘宝可买)，用 `cube()` 画基体可以；但其上的螺栓头**仍必须**用 `screw(M5_cap_screw, 8)` 真实模型。
2. **角件位置在型材中心线交点**，不要放在边缘。
3. **承重连接默认用外部 L 角码 + T 螺母 + M5×8 内六角** (`extrusion_corner_bracket_assembly`)。
   - ⚠️ NopSCADlib 的 `extrusion_inner_corner_bracket()` (内嵌暗藏角码) **只支持画顶丝** (内部第 45 行写死 `find_screw(hs_grub, ...)`)，`grub_screws=false` 仅仅是**不画任何螺栓**。
   - **禁止** "内嵌角码 + 自己再叠 cap screw" — 现实里同一个接头不可能同时有内嵌顶丝和外露内六角，会造成视觉冲突 + BOM 与渲染不一致 (见 §反面教训 案例 2)。
   - **简单方框统一一种连接件即可，不要混用**。如果一定要用内嵌暗藏角码 (例如外观要求 "零外露")，就**整套全用内嵌 + 顶丝**，BOM 也得是顶丝。
   - 复杂多杆汇聚节点 (3 杆 / 4 杆) 用 `extrusion_corner_bracket_3D_2020` 等真实模型，**未来工作**，目前未实现。
   - **禁止用 `cylinder()` 假装螺栓头**（违反第 1 条同样精神）。
4. **底脚立柱 Z 轴必须和主体立柱 Z 轴对齐**（受力直传到 Y 杆，不悬空）。
5. **所有尺寸常量集中在 `design.py` 顶部**（`W / D / HB / DC / P / ...`），方便用户改了重跑。
6. **Y 杆延伸过立柱接缝**（"post-on-beam"），让承重沿 Y 杆传递，不集中在角件螺栓上。
7. **加工容差预算**：见 §加工容差预算 — 角铝层板托等内嵌件**比净空小 2-5mm**。

### 已知 NopSCADlib 真实零件 (项目里用过)

| 用途 | NopSCADlib 类型 | 备注 |
|------|------------------|------|
| 2020 EU 型材 | `extrusion(E2020, length)` | `<NopSCADlib/vitamins/extrusions.scad>` |
| **外部 L 角码 (默认)** | `extrusion_corner_bracket_assembly(E20_corner_bracket_M5)` | 含 sliding T-nut + M5 cap screw 一体渲染。**项目重定义** `E20_corner_bracket_M5` 把 NopSCADlib 默认的 M4 改成 M5 |
| 内角件 (慎用) | `extrusion_inner_corner_bracket(E20_inner_corner_bracket, ...)` | 只支持顶丝渲染，见原则 #3；**不要再和 cap screw 叠用** |
| 三向 / 多杆角连接器 | `extrusion_corner_bracket_3D_2020` | **保留给未来复杂节点** (3+ 杆汇聚)，目前 tote-bin-cabinet 没用到 |
| 内六角螺栓 | `screw(M5_cap_screw, length)` | head_dia ≈ 8.5mm, head_height ≈ 5mm |
| 顶丝 | `screw(M5_grub_screw, length)` | 通常**不用**，本项目用 cap screw |
| T 螺母 | `sliding_t_nut(M5_sliding_t_nut)` | 角铝/层托用 |

新加任何零件**先去 `~/.local/share/OpenSCAD/libraries/NopSCADlib/vitamins/` (Linux) 或 `Documents\OpenSCAD\libraries\NopSCADlib\vitamins\` (Windows OneDrive) 找现成的**，找不到再考虑自定义。

### 输出文件 (design.py 必须生成)

| 文件 | 内容 | 用途 |
|------|------|------|
| `cabinet.scad` | OpenSCAD 源 | 在 GUI 里 F5 实时改 |
| `render_iso.png` | 等轴渲染 (orthogonal) | README / commit / 视觉确认 |
| `bom.csv` | 完整 BOM (所有零件) | 总览 |
| `bom_aluminum.txt` + `bom_aluminum.csv` | **只含铝型材 + 角铝**，按 (型号, 长度) 合并、含数量小计、总长度 | **直接发加工厂询价** |
| `cut_list.txt` | 4m 整料切割优化方案 | 给加工厂的下料指导 |
| `force_analysis.txt` | 受力 / 翻倒分析 | 验证设计安全 |
| `README.md` | 该家具的购物清单 + 组装顺序 | 给装配者 |

可选 (手动从 GUI 导出，**不要写进 design.py 自动生成**)：
- `cabinet.stl` / `cabinet.3mf` — 给 3D 打印 / 模型分享用，文件大 (MB 级)，git 里只放最新一份

### 渲染约定 (OpenSCAD CLI)

```
openscad -o render_iso.png \
  --imgsize=<W>,<H> \
  --camera=<eye_xyz>,<center_xyz>,<distance> \
  --colorscheme=Tomorrow \
  --projection=orthogonal
```

- 主渲染 `render_iso.png` **必须 orthogonal**（等轴投影，便于读尺寸）
- 临时 zoom 渲染 (debug 用) 可以 perspective，但**不入库**
- `colorscheme=Tomorrow` 是项目统一色调

### 加工容差预算 (参考下料时取值)

- 切口: ±0.5mm
- 长度: ±0.3mm
- 加工: ±0.5mm
- ⇒ **角铝层板托长度比净空小 2-5mm**（如净空 360mm，下料 358mm；保守用 355mm）

### 文件锁定坑

- `bom.csv` 经常被 WPS / 金山表格锁定 → Python 写入会 PermissionError
- 重跑前**提示用户关闭 WPS**
- 检测命令: `try { [io.file]::OpenWrite("bom.csv").Close(); "writable" } catch { "LOCKED" }`

### 备份命名

- 大改前: `<file>.backup_<YYYYMMDD-HHMMSS>.<ext>`
- 备份**不进 git**，已在 `.gitignore` 里排除 (`*.backup_*`)

### 依赖纪律

- **Python 不许 pip 装第三方包**。`design.py` 全用标准库实现 (`csv` 写 BOM、`subprocess` 调 openscad、`textwrap` 处理多行字符串)。
- **不要改 NopSCADlib 库本身** (在用户的 `~/.local/share/OpenSCAD/libraries/NopSCADlib/` 或 `Documents\OpenSCAD\libraries\NopSCADlib\`)，那是上游库。
- **不要改 BOM 行 schema** (`{"item":..., "qty":..., "length_mm":..., "note":...}`)，下游 `write_outputs()` 会断；要加新字段先 grep 所有引用。

---

## 目录约定

```
projects/<furniture-name>/
  design.py         ← 唯一手写脚本，其它都是它生成的
  setup_home.ps1    ← (可选) NopSCADlib 安装/检查脚本
  *.scad *.png *.csv *.txt *.md   ← 自动生成
common/             ← 公共代码 (目前空，第 2 个家具出现时再抽)
```

家具命名: **kebab-case 描述特征**，**不要用尺寸**（尺寸会改）
- ✅ `tote-bin-cabinet` `narrow-tote-rack` `corner-desk`
- ❌ `cabinet-25x45x70` `desk-120cm`

---

## 跑一遍

### 本地 (Windows)

```powershell
cd projects\tote-bin-cabinet
$env:PYTHONIOENCODING="utf-8"
python design.py
```

### 云端 (GitHub Actions / Copilot Coding Agent)

```bash
cd projects/tote-bin-cabinet
xvfb-run --auto-servernum python3 design.py
```

(必须 `xvfb-run` 包一层，apt 装的 OpenSCAD 即使 headless 渲染也要虚拟显示。)

成功输出长这样:

```
[1/5] Generating SCAD ...
[2/5] Rendering PNG ...
[3/5] Building BOM ...
[4/5] Optimizing cut list
[5/5] Force / tipping analysis
Done:
  [OK] render_iso.png         (~130 KB)
  [OK] bom.csv
  [OK] bom_aluminum.txt
  [OK] bom_aluminum.csv
  [OK] cut_list.txt
  [OK] force_analysis.txt
  [OK] README.md
  [OK] cabinet.scad
```

如果某一步失败，**先看是不是 NopSCADlib 没装** (`OPENSCADPATH` 找不到 `lib.scad`)。

---

## 云端环境

`.github/workflows/copilot-setup-steps.yml` 在 GitHub Actions runner 启动时预装：

- Python 3.12
- OpenSCAD (apt) + xvfb
- NopSCADlib → `~/.local/share/OpenSCAD/libraries/NopSCADlib`
- 自动跑 `python design.py` 做 smoke test

`design.py` 已跨平台 (auto-detect openscad via PATH 或 `$OPENSCAD_BIN`，用 `OPENSCADPATH` 找 NopSCADlib)，本地 Windows 和云端 Linux 跑同一份代码。

---

## 给 AI agent 的工作流约定

### 接到任务后

1. **读完 AGENTS.md**（这份文件）。
2. **复现现象** — 跑一次 `python design.py`，看输出 / 渲染图 / BOM，确认理解用户描述的问题。
3. **诊断根因** — 不要凭印象猜：
   - NopSCADlib 行为不对 → **去看库源码** (`~/.local/share/OpenSCAD/libraries/NopSCADlib/vitamins/`)，**不要猜**。
   - design.py 行为不对 → 加 print / 写最小复现脚本。
4. **写出诊断报告** — commit message 或 PR description 里说明 "现象 → 根因 → 选这种修法的原因"。
5. **修** — 优先级见下。
6. **重跑 `python design.py` 验证** — 看 render_iso.png 视觉确认 + 看 BOM/cut_list 数据正确。
7. **commit + push**。

### 修 bug 的优先级排序 (high → low)

1. **从根因修** (改 design.py 让逻辑对)
2. **用 NopSCADlib 内置替代方案** (换一个支持目标行为的函数)
3. **叠加 NopSCADlib 真实零件模型** (像 `screw(M5_cap_screw, 8)` 那样)
4. **(只有上面 3 条都不行才考虑)** 自定义几何体，且必须 commit 注明"为什么不能用 NopSCADlib"
5. **❌ 严禁** 用 `cube()` / `cylinder()` 当 cosmetic 装饰来掩盖根因没修

### Commit / PR 约定

- Commit 第一行 50 字符以内，conventional commits 格式：`fix:`, `feat:`, `docs:`, `ci:`, `refactor:`
- Body 必须说清 **what + why + how** (不只 what)
- 改 design.py 一定 **同步重新生成** cabinet.scad / render_iso.png / bom*.* 一起 commit (这些不是源码但是设计交付物)
- 末尾加 trailer：

  ```
  Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>
  ```

---

## 反面教训 (供未来 agent 引以为戒)

### 案例 1：grub_screws bug → cylinder 补丁绕过 (2026-05-08)

**任务**: 用户说 "`grub_screws=false` 配置上了，但渲染图里看不到真实螺栓头，请检查"。

**第一个 cloud agent 的做法 (❌ 错)**:
- **没诊断** NopSCADlib 内部行为
- 在角件旁边 `cylinder(h=3, r=4.2)` 画了两个圆柱当螺栓头装饰
- PR commit message 只写"fix render"，没说为啥这么干

**问题**:
1. 用户问的是"为什么没渲染"，agent 没回答这个根本问题。
2. cylinder 不是真实零件，违反 §设计原则 #1 (禁止假装几何体)。
3. 用户后续看到 BOM 写"M5x8 cap screw"但渲染图是无意义圆柱，**视觉与 BOM 不一致**，未来判断连接强度会出错。

**正确做法 (commit 6510e7b)**:
1. 看 `extrusion_bracket.scad` 第 32-85 行源码，发现 `screw = find_screw(hs_grub, ...)` **写死了顶丝**，`grub_screws` 参数只控制"画/不画"顶丝，根本无法切到 cap screw。
2. 修 design.py：保持 `grub_screws=false` (不画顶丝)，**手动叠加** `screw(M5_cap_screw, 8)` 真实模型在同样的螺孔位置。
3. Commit message 写清"根因 → 修法 → 为什么不能用更简单办法"。
4. 把 AGENTS.md 里之前那条错误描述 ("grub_screws=false 才会渲染真实螺栓头") 改对。

**教训**:
- 用户说"请检查" = 要诊断报告，**不是只交差**。
- NopSCADlib 行为不对 → **看源码**，10 分钟能搞清楚的事，不要猜。
- 任何"画个 cube/cylinder 装饰一下"的想法，触发反思：**是不是在掩盖没修对的根因？**
- 派任务给 cloud agent 时，用户最好明写"禁止补丁式绕过、必须看 NopSCADlib 源码做根因分析"，能减少这类事故。

### 案例 2：内嵌角码 + 外露 cap screw 同时画 (2026-05-09)

**任务**: 用户反馈"螺丝虽然成功加上了，但是原本的内嵌连接器还在 — 内嵌顶丝角码和内六角螺丝按理说不应该同时出现"。

**之前的做法 (案例 1 修复) (❌ 不彻底)**:
- 案例 1 解决了 "用 cylinder 假装螺栓头" 的问题，改成叠加真实 `screw(M5_cap_screw, 8)`。
- 但**仍然保留了内嵌的 `extrusion_inner_corner_bracket()`**，等于在同一个接头上画了两套互斥的紧固件 (内嵌顶丝 + 外露内六角)。
- **现实根本装不出来**：内嵌角码是塞进型材槽里、靠顶丝顶死；外部 L 角码是贴在型材外面、靠 T 螺母 + cap screw 拉住。一个接头只能选一种。

**正确做法 (本次)**:
1. 看 NopSCADlib 源码，发现库里有现成的 `extrusion_corner_bracket_assembly(type)` (`extrusion_bracket.scad:145`) — 自带 sliding T-nut + 自动选 cap screw + 钻孔，整套一体。
2. 项目里**重定义** `E20_corner_bracket_M5` 把 NopSCADlib 默认的 M4 sliding T-nut 改成 M5，让 assembly 自动选 M5 cap screw。
3. 把 `mybracket()` 里 body / base 分支改成只调 `extrusion_corner_bracket_assembly(E20_corner_bracket_M5)`，**删掉**之前内嵌角码 + 手叠 cap screw 那一坨。
4. body-base 接头是平行 Y 杆 (不是垂直角)，外部 L 装不上 → 保留自定义 40x40x4 加强钢板 + 4 颗 M5 cap screw (这是真实零件，淘宝可买，符合原则 #1 例外条款)。
5. 更新 BOM 描述: "M5 inner corner bracket" → "M5 external L corner bracket (E20)"。

**教训**:
- 要给一个接头加紧固件之前，**先确认这个角件本身是不是已经自带紧固件模型**。两套紧固件同时出现在同一接头 = 视觉与现实不一致 = BOM 也不可信。
- "在原方案上叠加补救" 不一定是最少改动 — 有时**整体换更合适的零件型号**更省事。本次 30+ 个接头，从 `extrusion_inner_corner_bracket` + 叠 cap screw → 直接 `extrusion_corner_bracket_assembly`，反而更短更对。
- **简单家具不要混用多种连接件型号**。混用只在以下两种情况合理：① 几何上必须 (如本项目的 body-base 平行 Y 杆位置只能用平钢板)；② 真实加工厂会按图区分发料。否则统一一种型号最省事、装配最不容易出错、BOM 也最干净。
- "复杂多杆节点用 3D 角连接器" 是**未来工作**，不是 abandoned — 等第一个有 3+ 杆汇聚的家具项目出现时启用 `extrusion_corner_bracket_3D_2020`。

---

如果用 `/delegate` 或 GitHub Issue 派 cloud agent，**任务描述里建议显式包含**：

```
现象：<观察到的具体行为>
期望：<应该是什么样>

要求：
1. 必须先做根因诊断 (看 NopSCADlib 源码 / 复现 / 加 print)，写在 PR description 里
2. 禁止用 cube/cylinder 假装几何体绕过根因
3. 修复方案优先级：根因修 > NopSCADlib 内置替代 > 叠加真实零件模型 > (最后才) 自定义几何
4. 改完必须本地跑 `python design.py` 验证 render_iso.png 视觉无误
5. commit message 说明 what/why/how
```

否则 agent 容易走捷径 (见 §反面教训 案例 1)。

---

## 当前 monorepo 状态

- 还没抽取 `common/` 公共代码 — 等第二个家具项目出现时再抽
- 第一个项目 `tote-bin-cabinet` 已可下料生产
- AGENTS.md 已记录的反面教训：2 例 (案例 1, 案例 2)

## 未来工作 / 已延后 (deferred, **不是** abandoned)

- **复杂多杆汇聚节点的 3D 角连接器**: NopSCADlib 提供 `extrusion_corner_bracket_3D_2020` 等真实模型，专门给 3 杆 / 4 杆汇聚的立方角点用 (例如完整 3D cube frame、桌腿与横梁交点)。tote-bin-cabinet 是简单 2D 框架堆叠，所有接头都是 2 杆 90°，外部 L 角码足够。未来出现需要 3+ 杆汇聚的家具 (如 corner-desk、3D 工作台) 时启用，并把这条挪到 §设计原则。
- 复杂节点可能需要打孔攻丝 → 由加工厂处理 (BOM 里需要新增一栏标注哪些型材端面要攻丝)。
