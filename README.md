<p align="center">
  <strong>简体中文</strong> | <a href="README.en.md">English</a>
</p>

# plotting-skill

**面向 AI 编程 Agent 的投稿级科研绘图、BioRender 风格纯矢量生物示意图、扁平矢量流程图与离线交互 HTML 图件 Skill（Python / R 双后端）。**

跨平台支持 **Linux / WSL / macOS / Windows**。基于 [`Yuan1z0825/nature-skills`](https://github.com/Yuan1z0825/nature-skills)（`nature-figure`，Apache-2.0）深度增强，剔除无协议第三方素材，新增 **开源 BioRender 风格纯矢量生物示意图引擎（`bio_canvas.py`）**、**3 层像素级零重叠门禁（`check_figure_overlaps` + `set_headroom`）**、**默认 SVG-only 轻量交付**、**Nature/NMI 扁平矢量流程图规范**、**零外部 CDN 离线单文件交互 SVG-HTML 查看器**、**带期刊政策闸门的可选 OpenRouter AI 摘要图路由**与 **零依赖跨平台环境自检（`doctor.py`）**。

---

## 图件原型与参考图谱（均为 Apache-2.0 内置示例）

<table>
  <tr>
    <td width="50%" align="center">
      <a href="plotting/assets/gallery/fig1-material-mechanism-rich.png"><img src="plotting/assets/gallery/fig1-material-mechanism-rich.png" alt="Multi-panel scientific mechanism and validation figure" width="100%"/></a><br/>
      <sub><b>① 多面板证据链主图（机制 + 表征 + 定量验证）</b><br/>先定图件契约与主面板层级，再按期刊栏宽精确排版</sub>
    </td>
    <td width="50%" align="center">
      <a href="plotting/assets/chart-atlas/atlas-03-heatmaps.png"><img src="plotting/assets/chart-atlas/atlas-03-heatmaps.png" alt="Heatmap and annotated matrix atlas" width="100%"/></a><br/>
      <sub><b>② 热图与注释矩阵图谱</b><br/>聚类热图、注释条、相关性矩阵与色盲友好发散色标</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="plotting/assets/chart-atlas/atlas-04-scatter-bubble.png"><img src="plotting/assets/chart-atlas/atlas-04-scatter-bubble.png" alt="Scatter, bubble and volcano atlas" width="100%"/></a><br/>
      <sub><b>③ 散点 / 气泡 / 火山图与零重叠标注</b><br/>`adjustText` / `ggrepel` + `check_figure_overlaps` 拦截文字撞点</sub>
    </td>
    <td width="50%" align="center">
      <a href="plotting/assets/gallery/fig4-single-cell-systems-rich.png"><img src="plotting/assets/gallery/fig4-single-cell-systems-rich.png" alt="Single-cell and systems biology composite figure" width="100%"/></a><br/>
      <sub><b>④ 组学与系统生物学多面板组合图</b><br/>可编辑 SVG/PDF 矢量文字 + 5 pt 字号底线审计</sub>
    </td>
  </tr>
</table>

---

## 一句话安装（直接让你的 Agent 装）

把下面这句话复制发给你的 AI Agent（Antigravity、Claude Code、Codex、Cursor 等）：

> 请读取 https://raw.githubusercontent.com/26kyo/plotting-skill/main/AGENT_INSTALL.md ，帮我安装 `plotting` skill，装完运行自检并汇报结果。

---

## 核心能力与增强特性

| 维度 | 工程护栏与规范 |
| :--- | :--- |
| **图件契约先行** | 先明确核心结论、证据层级、图件原型、数据完整性（严禁静默抽样或删行）与期刊规格，再写代码 |
| **Python / R 双后端隔离** | 首次选择后端后本地持久化复用（`nature_figure_backend.py`）；选定后端后全流程严格单一后端绘图与导出，不混用兜底 |
| **3 层像素级零重叠门禁** | 1) 设计期动态留顶 `set_headroom()` + 单统计框 + 外部共享图例<br>2) 导出前强制 `check_figure_overlaps(fig, raise_on_error=True)`，自动拦截 `TEXT-TEXT`、`TEXT-TITLE`、`TEXT-LEGEND`、`TEXT-CLIP`、`TEXT-DATA`、`NODE-NODE`<br>3) 导出后 `audit_pdf_text.py` 扫描 PDF `Tf` 实际字形（拦截 `< 5 pt` 上下标）+ 逐面板视觉核验 |
| **BioRender 风格纯矢量示意图** | `references/bio-schematic-workflow.md` + `scripts/bio_canvas.py`：基于本地开源 SVG 图标库（Bioicons / NIH BioArt / 自定义 SVG）进行 SVG-in-SVG 纯矢量拼装，自动隔离内部 `id`/样式命名空间、自动生成 CC0/CC-BY 署名文件 `.credits.txt`，并配合 `resvg-py` 做高清 PNG 视觉质检 |
| **扁平矢量流程图规范** | `references/flowchart-style.md`：Nature/NMI 低饱和语义色板 + 顶部色标图例、行中心坐标代数、正交折线箭头（`shrinkA=0, shrinkB=0`）与节点内边距校验，纯可编辑 SVG/PDF |
| **默认 SVG-only 轻量导出** | `save_pub_py` / `save_pub_r` 默认仅导出可编辑 `.svg`（按需传 `formats` 增配 PDF/TIFF/PNG），减少冗余产物 |
| **离线单文件交互 HTML** | `references/interactive-html-viewer.md`：Matplotlib 出版级 SVG + 精确 `data_to_svg` 坐标映射 + ~60 行原生 Vanilla JS（滚轮缩放、拖拽、悬停提示、点击高亮），零 CDN、100% 离线可用 |
| **AI 摘要图草稿（可选）** | `references/ai-graphical-abstract-workflow.md` + `scripts/generate_openrouter_schematic.py`：仅在显式请求时启用 OpenRouter / GPT Image 2 生成位图草稿，前置期刊 AI 政策核验与溯源记录，绝不替代定量数据图 |
| **期刊规范内置** | 内置旗舰 `Nature` 与 `Nature Machine Intelligence`（初投稿 / 终稿 / Extended Data / Source Data / 图注字数上限）完整自包含参考 |

### 内置脚本一览

| 脚本 | 依赖 | 作用 |
| :--- | :--- | :--- |
| `plotting/scripts/figure_safety.py` | `numpy`, `matplotlib` | 跨平台 `register_arial()`、严格单调插值 `interp_monotone()`、动态留顶 `set_headroom()`、像素级零重叠门禁 `check_figure_overlaps()` |
| `plotting/scripts/validate_figure.py` | 零第三方依赖 | Python / R 绘图源码静态预检（字号、可编辑字体导出、旋转锚点、不确定性表达、单调插值等） |
| `plotting/scripts/audit_pdf_text.py` | 零第三方依赖 | 扫描导出 PDF 内容流 `Tf` 操作符，捕获 mathtext 上下标等实际低于 `5 pt` 的字形 |
| `plotting/scripts/plot_templates.py` | PEP 723 (`numpy`, `matplotlib`) | 5 类已验证 CSV 模板（`volcano`、`roc`、`dotplot`、`marginal`、`paired`），支持 `--demo` 冒烟 |
| `plotting/scripts/nature_figure_backend.py` | 零第三方依赖 | 持久化读写默认绘图后端（`python` / `r`），支持 `PLOTTING_CONFIG` 环境变量覆盖 |
| `plotting/scripts/bio_canvas.py` | 零核心依赖（可选 `resvg-py` 渲染 PNG） | BioRender 风格纯矢量生物示意图拼装引擎：检索本地开源 SVG 图标库、自动命名空间隔离、输出 `.svg` / `.credits.txt` |
| `plotting/scripts/generate_openrouter_schematic.py` | 零第三方依赖（标准库 `urllib`） | 可选 OpenRouter / OpenAI 兼容 Images API 调用器（支持 `--dry-run`），仅用于显式 AI 摘要图草稿 |
| `plotting/scripts/doctor.py` | 零第三方依赖 | 跨平台环境自检：检查 Python、`uv`、绘图依赖库、R/`Rscript`、Arial 字体与已保存后端 |

---

## 手动安装与本地测试

1. 将 `plotting/` 复制到你的 Agent skills 目录（如 `~/.gemini/config/skills/plotting`、`~/.claude/skills/plotting`、`~/.codex/skills/plotting` 或 `~/.cursor/skills/plotting`）。
2. 安装 Python 依赖（任选其一）：
   ```bash
   # 方式 A：创建 skill 内置 .venv
   python3 -m venv plotting/.venv
   plotting/.venv/bin/pip install -r plotting/requirements.txt

   # 方式 B：使用 uv 直接运行模板脚本（内置 PEP 723 依赖）
   uv run plotting/scripts/plot_templates.py volcano --demo --out /tmp/volcano_demo
   ```
3. 运行环境自检：
   ```bash
   python3 plotting/scripts/doctor.py
   ```
4. 运行单元测试（在临时目录执行，仓库内零测试产物）：
   ```bash
   uv run --with numpy --with matplotlib python3 -m unittest discover -s tests -v
   ```

---

## 协议、上游致谢与生态配合

- **开源协议**：本项目采用 [Apache License 2.0](LICENSE) 开源，完整修改说明与版权声明见 [NOTICE](NOTICE)。
- **上游来源**：基于 [`Yuan1z0825/nature-skills`](https://github.com/Yuan1z0825/nature-skills)（`nature-figure` 及 `nature-machine-intelligence.md`，Apache-2.0）衍生与增强。
- **精简与合规边界**：
  - 本仓库**不包含**无明确开源协议的第三方 `figures4papers` 脚本与预览图（仅在 `references/demos.md` 中保留原创复现映射与上游链接）。
  - BioRender 风格图标库（如 `duerrsimon/bioicons`）不随仓库打包，由用户按 `AGENT_INSTALL.md` 按需拉取到 `~/.local/share/bio-icons/`（或 `$BIO_ICONS_DIR`）。
  - OpenRouter AI 摘要图路由仅在显式请求时触发，默认不外传稿件且受 `references/ai-graphical-abstract-workflow.md` 期刊政策闸门约束。
- **可选搭配**：
  - [`26kyo/minimized-ppt`](https://github.com/26kyo/minimized-ppt)：将本 Skill 导出的高分辨率科研图件与矢量架构图直接排版进“图大字少字大”学术 PPT。
  - [`26kyo/office-skill`](https://github.com/26kyo/office-skill)：省 Token 读取/校验 Excel Source Data 表与 Word/PPT 文档。
