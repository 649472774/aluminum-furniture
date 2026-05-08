# Aluminum Furniture / 铝型材家具设计

参数化设计 2020 EU 铝型材家具的 monorepo。
基于 **OpenSCAD + NopSCADlib + Python** 流水线：改一个数 → 自动出渲染图、BOM、切割单、受力分析。

## 项目索引

| 项目 | 说明 | 状态 |
|------|------|------|
| [tote-bin-cabinet](./projects/tote-bin-cabinet/) | 5 抽屉立式小柜，用塑料周转箱当抽屉 | ✅ 可下料 |

## 技术栈

- **OpenSCAD** — 参数化 3D 建模
- **[NopSCADlib](https://github.com/nophead/NopSCADlib)** — 真实零件库（铝型材、角件、螺丝、T 螺母）
- **Python** — 生成 SCAD、计算 BOM、优化下料、出渲染
- **2020 EU 标准 1.4mm 壁厚 6063-T5 铝型材** 为基础规格

## 目录结构

```
.
├── README.md             ← 本文件 (项目索引)
├── AGENTS.md             ← 给 AI agent 看的环境/惯例
├── common/               ← 跨项目复用代码 (待抽取)
└── projects/
    └── tote-bin-cabinet/ ← 每个家具一个文件夹
        ├── design.py     ← 主参数化脚本
        ├── cabinet.scad  ← 自动生成
        ├── render_iso.png
        ├── bom.csv
        ├── bom_aluminum.txt   ← 直接发店家询价
        ├── cut_list.txt
        └── README.md
```

## 新建一个家具项目

```powershell
Copy-Item projects\tote-bin-cabinet projects\my-new-furniture -Recurse
# 改 design.py 里的尺寸常量，重新跑
cd projects\my-new-furniture
python design.py
```

## 通用前置（一次性）

- 安装 OpenSCAD（带到 PATH）
- 安装 NopSCADlib 到 `~/Documents/OpenSCAD/libraries/NopSCADlib`
  （参考 `projects/tote-bin-cabinet/setup_home.ps1`）
- Python 3.10+，无第三方依赖

## License

个人非商业使用。
