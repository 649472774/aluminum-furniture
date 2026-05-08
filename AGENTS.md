# Agent guide — aluminum-furniture monorepo

> 给 GitHub Copilot Coding Agent / Copilot CLI / 任何 AI agent 看的环境与约定。

## 项目目的

参数化设计 **2020 EU 铝型材家具** (1.4mm 壁厚 6063-T5)。
每个家具 = `projects/<name>/` 目录 + 一个 `design.py` 主脚本。

## 技术栈

- **OpenSCAD** (建模)
- **NopSCADlib** (真实零件库，必须用真实型号渲染，不要自己画空心方管假装是 2020)
- **Python 3.10+** (生成 SCAD / 计算 BOM / 切割优化)，**无第三方 pip 依赖**
- **平台**: Windows 主开发，理论跨平台

## 关键约定

### 设计原则
1. **角件用真实 NopSCADlib 模型** (`bracket()` from NopSCADlib)，**禁止自己画方块假装角件**
2. **角件位置在型材中心线交点**，不要放在边缘
3. **承重连接用 T 螺母 + M5×8 内六角**，不要默认用顶丝 (grub screw)
   - ⚠️ NopSCADlib 的 `extrusion_inner_corner_bracket()` **只支持画顶丝** (内部写死了 `find_screw(hs_grub, ...)`)
   - `grub_screws=false` 仅仅是**不画任何螺栓**，并不会画出 cap screw
   - 要在渲染图中看到真实的 M5×8 内六角螺栓头，必须**手动叠加 NopSCADlib 真实模型**：
     `screw(M5_cap_screw, 8)`
   - **禁止用 `cylinder()` 假装螺栓头**（违反第 1 条同样精神）
4. **底脚立柱 Z 轴必须和主体立柱 Z 轴对齐**（受力直传到 Y 杆，不悬空）
5. 所有尺寸常量集中在 `design.py` 顶部，方便用户改了重跑

### 输出文件（design.py 必须生成）
- `cabinet.scad` — SCAD 源
- `render_iso.png` — 等轴渲染（OpenSCAD 命令行）
- `bom.csv` — 完整 BOM（所有零件）
- `bom_aluminum.txt` + `bom_aluminum.csv` — **只含铝型材 + 角铝**，给加工厂询价用，按 (型号, 长度) 合并、含数量小计
- `cut_list.txt` — 4m 整料切割优化方案
- `force_analysis.txt` — 受力 / 翻倒分析
- `README.md` — 该家具的购物清单与组装顺序

### 加工容差预算（参考下料时取值）
- 切口: ±0.5mm
- 长度: ±0.3mm
- 加工: ±0.5mm
- ⇒ **角铝层板托长度比净空小 2-5mm**（如净空 360mm，下料 358mm）

### 文件锁定坑
- `bom.csv` 经常被 WPS / 金山表格锁定 → Python 写入会 PermissionError
- 重跑前提示用户关闭 WPS

### 备份命名
- 大改前: `<file>.backup_<YYYYMMDD-HHMMSS>.<ext>`
- 备份**不进 git**，已在 `.gitignore` 里排除

## 目录约定

```
projects/<furniture-name>/
  design.py         ← 唯一手写脚本，其它都是它生成的
  setup_home.ps1    ← NopSCADlib 安装/检查脚本
  *.scad *.png *.csv *.txt *.md   ← 自动生成
```

家具命名: **kebab-case 描述特征**，**不要用尺寸**（尺寸会改）
- ✅ `tote-bin-cabinet` `narrow-tote-rack` `corner-desk`
- ❌ `cabinet-25x45x70` `desk-120cm`

## 跑一遍

```powershell
cd projects\tote-bin-cabinet
$env:PYTHONIOENCODING="utf-8"
python design.py
```

成功输出长这样:
```
[1/5] Generating SCAD ...
[2/5] Rendering PNG ...
[3/5] Building BOM ...
[4/5] Optimizing cut list
[5/5] Force / tipping analysis
Done:
  [OK] render_iso.png
  [OK] bom.csv
  ...
```

## 云端 (Copilot Coding Agent / GitHub Actions)

`.github/workflows/copilot-setup-steps.yml` 会预装：
- Python 3.12
- OpenSCAD (apt) + xvfb (虚拟显示, headless 渲染需要)
- NopSCADlib → `~/.local/share/OpenSCAD/libraries/NopSCADlib`

云端跑 design.py 必须用 `xvfb-run` 包一层:
```bash
cd projects/tote-bin-cabinet
xvfb-run --auto-servernum python design.py
```

`design.py` 已跨平台 (auto-detect openscad via PATH, 用 `OPENSCADPATH` 环境变量找 NopSCADlib)，
本地 Windows 和云端 Linux 都能跑同一份代码。

## 当前 monorepo 状态

- 还没抽取 `common/` 公共代码 — 等第二个家具项目出现时再抽
- 第一个项目 `tote-bin-cabinet` 已可下料生产
