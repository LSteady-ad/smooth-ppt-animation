---
name: smooth-ppt-animation
description: 为已有 PowerPoint（.pptx）添加动画，提供三种可选风格——①仅平滑（所有元素 Morph 平滑移动）②平滑+动画（大元素平滑、细节文字页内动画，原始做法）③随机切换+全元素动画（换片随机、每页所有元素自动进入，含弹跳/屏外飞入等大幅动作）。还具备同名元素配对、跨页屏外飞入飞出、z-order 层级修正、元素前后/阅读顺序识别与自动校验。当用户提出"给 PPT 加动画 / 平滑切换 / Morph / 炫酷切换 / 元素飞入飞出 / 随机切换 / 每页精美动画 / 弹跳动画 / 自动播放 / 基于最新版重新上动画"等需求时使用。
agent_created: true
---

# PPT Animation Toolkit（三模式）

## Overview

给一份已有的 `.pptx` 上动画。核心是**先问用户要哪种风格**，再走对应流程。三种风格共用一套底层能力：确定性 `!!` 配对、跨页屏外副本飞入飞出、z-order 层级对齐、元素前后识别修正、写新文件不覆盖原件。

| 模式 | 换片 | 元素怎么动 | 页内文字动画 | 典型场景 |
|---|---|---|---|---|
| `smooth` 仅平滑 | Morph 平滑 | 所有元素跨页平滑移动 | 无 | 想要"元素在页面间流动"的极简高级感 |
| `morph` 平滑+动画（原始） | Morph 平滑 | 大内容平滑、细节文字页内进入 | 有 | 经典高级感，主次分明 |
| `random` 随机+全动画 | 随机切换 | 每页所有元素自动依次进入，含弹跳/屏外飞入 | 有（全部） | 元素多、内容并列、要热闹和丰富动作 |

三种都**自动播放**，不需要单击。

## When to Use

- 用户说"给 PPT 加动画 / 加平滑 / 上动画 / 炫酷切换 / 高级感 / 元素飞入飞出 / 自动播放 / 弹跳 / 随机切换"等
- 用户编辑过动画稿，要求"基于最新版重新上动画"（幂等）
- 用户没说要哪种风格时——**必须先问**，见 Step 1

## Step 1 — 开工前必须先问：选哪种模式（MANDATORY）

如果用户的表述没有明确指向某一种，用一句话给出三个选项让他选：

> 这份 PPT 想用哪种动画风格？
> 1. **仅平滑**：所有元素在页面间平滑流动，不加页内动画（最简洁）
> 2. **平滑+动画**：大元素平滑、细节文字分批出现（经典高级感）
> 3. **随机切换+全动画**：换片随机、每页所有元素依次自动出现，含弹跳和屏外飞入（最丰富）

判断捷径：
- 用户提到"随机 / 全部元素 / 每个元素都动 / 弹跳 / 飞出 / 热闹 / 丰富" → `random`
- 用户提到"都要平滑 / 所有元素平滑 / 不要页内动画 / 极简" → `smooth`
- 用户提到"高级感 / 平滑+动画 / 主次 / 经典"或直接沿用默认 → `morph`

用户选定后全程用该模式，不要中途换。

## Step 0 — 保护用户文件（MANDATORY）

绝不覆盖用户可能手改过的文件：

1. 先把输入稿复制成只读基准 `_source_latest.pptx`。
2. 确认 `SRC` 和 `OUT` 是两个不同的绝对路径（脚本已 assert）。
3. 永远输出到新版本文件（`_animated_v2.pptx` 等）。
4. 用户确认效果之前，不要覆盖正式文件名。

## Step 2 — 用统一入口构建

`scripts/build.py` 是唯一入口，`--mode` 选风格，其余参数透传给对应构建脚本：

```bash
# 模式 1：仅平滑（无需 tpl）
python scripts/build.py --src deck.pptx --out deck_animated.pptx --mode smooth

# 模式 2：平滑+动画（需要 tpl 模板稿）
python scripts/build.py --src named.pptx --out deck_animated.pptx --mode morph --tpl tpl.pptx

# 模式 3：随机切换+全动画（无需 tpl）
python scripts/build.py --src deck.pptx --out deck_animated.pptx --mode random --accent mixed
```

对应关系：

- `smooth` / `morph` → `build_morph_anim.py`（`--profile smooth|morph`）
- `random` → `build_random_anim.py`

模式 2 若源稿没有 presetID 10/53 的真实动画效果，先按 Step 2b 生成 tpl。模式 1、3 都不需要 tpl。

### Step 2a — 检查与命名

1. `scripts/inspect_deck.py <input.pptx>` 看每页元素数、几何、字号、命名、现有动画。
2. 若 `!!named=0`，先 `scripts/apply_naming.py <baseline.pptx> <named.pptx>` 建立确定性 `!!` 名，用 named 稿作 `SRC`。这一步对 `smooth`/`morph` 很关键（决定 Morph 配对）；`random` 模式不依赖 `!!` 名也能跑。
3. 若用户改过动画稿要重做，`build_morph_anim.py` 的 strip 会清掉旧 `<p:timing>` 和旧屏外副本，保留屏内的手改内容。用 `--ref` 指向改动画前的干净稿可精确区分原始屏外元素和生成副本。

### Step 2b —（仅模式 2）生成动画模板 tpl

```bash
python scripts/prepare_templates.py --src named.pptx --out tpl.pptx --donors donor1.pptx donor2.pptx ...
```

donor 可以是机器上任何含淡入/缩放/飞入效果的 PPTX。工具按真实视觉行为（`animEffect` / `animScale` / `animMotion`）分类，缺真实 Zoom 时会合成真的 `p:animScale`，而不是改个 presetID 骗数。

## 三种模式的实现要点

### 模式 1 `smooth`（仅平滑）

`build_morph_anim.py --profile smooth`：所有页面补上 Morph（p159），skip 页内动画阶段。跨页飞入/飞出副本照常生成，所以每个元素都在页面间平滑移动。校验时**不要求**页内动画存在。

### 模式 2 `morph`（平滑+动画，原始）

`build_morph_anim.py --profile morph`。构建 pass：

| Pass | 作用 | 防止的缺陷 |
|---|---|---|
| -1 | 剥离旧 timing 和旧屏外副本，保留屏内手改 | 重做时重复/叠加 |
| 0 | 面积分级命名：大色块保留同名、小装饰页唯一化 | 小装饰跨页乱配 |
| rels | 重映射复制 `<p:pic>` 的 `r:embed` 等全部关系 | 图片配错、形状变形 |
| 1 | 飞入：把下一页非三级元素复制到上一页屏外同名 | 元素凭空出现 |
| 2 | 飞出：把当前页大元素复制到下一页屏外 | 椭圆↔矩形强制变形 |
| 3 | 页内动画：三级文字按 5 种节奏进入，首延迟 0，时长 400ms，真实视觉效果 | 单调、文字早于卡片、假缩放 |
| 4 | z-order 对齐：同名配对元素层级百分位靠近 | 切换中点闪烁 |
| 5 | 锚定字层级：压在色块上的字始终在色块之上 | 白字被盖住 |

### 模式 3 `random`（随机+全动画）

`build_random_anim.py`，从实际汇报演示稿的打磨中沉淀出来的生产脚本，不依赖 tpl：

- 换片：`<p:transition spd="med"><p:random/></p:transition>`，**无 Morph**
- 每页所有屏内元素都加进入动画，自动播放（`onBegin` 触发主序列，无 `clickPar`）
- 元素前后识别：先按 y 容差聚成行、行内按 x 排序（两栏页面不再左右横跳）；z-order 底部的近整页大图才当背景跳过，前景大卡片保留
- 动画类型（`scripts/anim_presets.py`，全部带真实视觉行为）：
  - `fade` 淡入、`zoom` 缩放、`float_up` 上浮、`expand` 展开 — 常规元素轮换
  - `fly_in` 屏外飞入（移动很远，方向可上/下/左/右）— 重点元素
  - `bounce` 弹跳（放大+多段回弹位移）— 最重要的 1~2 个元素
  - `--accent mixed|fly|bounce|none` 控制重点元素用哪种大幅动作，`none` 则全部只用常规动画
- 每页最多 `--max` 个元素（默认 30），错峰 `--step`（默认 105ms），单效果时长 `--dur`（默认 400ms）

## Step 3 — 校验（MANDATORY）

按模式选校验项：

1. **通用**：zip 完整、所有 slide XML 能解析、屏内文字与源稿逐字一致、无重复 `cNvPr id`/`name`、图片跨页引用目标一致。
2. `smooth`/`morph`：`scripts/verify.py <out.pptx> --src <baseline.pptx>`；`scripts/validate_openxml.py`（需 `pip install pythonnet` + 装有 Office）；`scripts/check_powerpoint_open.py` 用真 PowerPoint 打开查修复提示。要求：同名配对 z-order 百分位差 ≤ 0.25、动画结束 ≤ 4s、相邻页无 rect↔ellipse 冲突。**不要求**页内动画数量（smooth 模式为 0 是正常的）。
3. `random`：每页 `<p:random/>` 存在、无 `p159:morph`、动画元素数 > 0、含 `onBegin` 自动播放、无 `nodeType="clickPar"`、效果块里至少有 `animEffect`/`animScale`/`animMotion` 之一。动画总时长（最大 delay + dur）建议 < 6s。

注意：部分编辑器 SDK 在 Morph 页上报告 `anim_count=0`，不可信，要在 XML 层验证。ElementTree 重序列化会破坏 `mc/p14/p159` 前缀，编辑 slide XML 只能用字符串/正则。

## Step 4 — 交付

`present_files` 打开新输出，告诉用户这是哪个版本、用的哪种模式。请用户在具体几页确认视觉效果（本环境无法真实渲染播放）。用户明确确认后才覆盖正式文件名。

## 重做用户改过的稿

1. 把用户改后的稿复制成 `_source_latest.pptx` 只读基准。
2. `SRC` 指向基准，`OUT` 指向新版本。
3. `smooth`/`morph` 的 strip pass 会清旧动画和旧屏外副本、保留屏内手改；`random` 直接替换每页 timing 和 transition。
4. 校验文字与基准一致后交付。**绝不**从最初的原稿重新生成，也绝不覆盖用户手改文件。

## 资源

- `scripts/build.py` — 统一入口，`--mode smooth|morph|random`
- `scripts/build_morph_anim.py` — 模式 1/2 引擎（`--profile smooth|morph`），全部 morph pass
- `scripts/build_random_anim.py` — 模式 3 引擎，随机切换+全元素动画+元素识别增强
- `scripts/anim_presets.py` — 自包含动画效果库（淡入/缩放/上浮/展开/飞入/弹跳 + 自动播放 timing）
- `scripts/apply_naming.py` — 为未命名稿建立确定性 `!!` 配对名
- `scripts/prepare_templates.py` —（模式 2）从 donor 稿提取/合成真实动画模板
- `scripts/inspect_deck.py` — 构建前结构检查
- `scripts/verify.py` — 完整性/一致性/视觉行为校验
- `scripts/validate_openxml.py` — Office 严格 OOXML 校验（需 pythonnet）
- `scripts/check_powerpoint_open.py` — 真 PowerPoint 打开检测（查修复提示）
- `references/concepts.md` — Morph 原理、命名、动画 presetID、时序
- `references/modes.md` — 三种模式的选择、XML 特征、参数
- `references/animation-presets.md` — 动画类型表与何时用弹跳/飞入
- `references/pitfalls.md` — 常见失败模式与精确修复
- `references/config.md` — 参数配置参考

## 兼容性备注

- Morph 用 PowerPoint 原生 MCE 结构，严格 Office/WPS 可解析；WPS 可能退化为淡入，属预期。
- 媒体/音频图片有 `r:link`/`r:id`，复制时必须全部重映射并保留 Type/TargetMode（见 `pitfalls.md` P16）。
- 只改 `presetID` 不改效果块会让文字"突然出现"，必须用真实 `animEffect`/`animScale`/`animMotion`。
- 本环境无法真实渲染播放；所有视觉结论请用户实机确认。
- `!!` 命名是官方 Morph 特性：https://support.microsoft.com/en-us/office/morph-transition-tips-and-tricks
