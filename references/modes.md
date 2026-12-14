# 三种模式：选择、XML 特征与参数

开工前先让用户选模式。三种模式互斥，选定后全程不变。

## 怎么选

| 用户这样说 | 模式 | 命令 `--mode` |
|---|---|---|
| "所有元素都平滑 / 都要平滑 / 极简 / 不要页内动画" | 仅平滑 | `smooth` |
| "高级感 / 平滑加动画 / 大元素动、小字慢慢出 / 经典" | 平滑+动画（默认） | `morph` |
| "随机切换 / 每个元素都动 / 全部元素 / 弹跳 / 热闹 / 丰富 / 自动播放" | 随机+全动画 | `random` |

用户没明确说 → 把三条列出来让他选，别默认替他决定。

## 模式 1 `smooth`（仅平滑）

- 引擎：`build_morph_anim.py --profile smooth`
- 换片：每页 `<p159:morph option="byObject"/>`（MCE 包装，fallback fade）
- 动画：只有跨页的飞入/飞出屏外副本，靠 Morph 产生运动；**没有任何 `<p:timing>` 页内动画**
- 依赖：`!!` 命名（建议先 `apply_naming.py`）；**不需要** tpl
- 校验重点：morph 页数 ≈ N-1；页内动画块数 = 0（正常，不是失败）

## 模式 2 `morph`（平滑+动画，原始）

- 引擎：`build_morph_anim.py --profile morph`
- 换片：Morph（同上）
- 动画：大元素靠 Morph 跨页移动；三级文字用 `<p:timing>` 页内进入（淡入 10 / 缩放 53，5 种节奏轮换，首延迟 0，400ms）
- 依赖：`!!` 命名 + tpl（源稿无 presetID 10/53 时先 `prepare_templates.py`）
- 校验重点：同名配对 z-order 差 ≤ 0.25、动画结束 ≤ 4s、相邻页无 rect↔ellipse 冲突

## 模式 3 `random`（随机+全动画）

- 引擎：`build_random_anim.py`
- 换片：每页 `<p:transition spd="med"><p:random/></p:transition>`，**无 p159:morph**
- 动画：每页所有屏内元素进入动画，自动播放：
  - 自动播放靠主序列里的 `<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>`
  - 结构里没有 `nodeType="clickPar"`（否则要点一下才动）
  - `<p:bldLst>` 里每个元素一个 `<p:bldP spid="..." grpId="0"/>`
- 效果分布（ajustable）：
  - 每页前 1~2 个重点元素：`bounce` 或 `fly_in`（由 `--accent` 决定）
  - 图片/大色块：`expand`
  - 短数字/短标签：`zoom`
  - 其它正文：`fade` / `float_up` 交替
- 参数：
  - `--accent mixed|fly|bounce|none`（默认 mixed：一个弹跳 + 一个飞入）
  - `--max N` 每页最多动画元素（默认 30）
  - `--step MS` 元素错峰间隔（默认 105）
  - `--dur MS` 单效果时长（默认 400；bounce 至少 520）
- 依赖：无 `!!` 命名要求、无 tpl
- 校验重点：每页有 `<p:random/>`、无 `p159:morph`、动画元素数 > 0、有 `onBegin`、无 `clickPar`

## 元素前后识别（random 模式的修正）

用户反馈的"元素前后识别不准"在这里处理：

1. **阅读顺序**：先把屏内元素按 y 中心容差（页高 3.5%）聚成行，行内按 x 中心、再按 z-order 排序。两栏页面按行推进，不再左右横跳。
2. **前景/背景**：只有同时满足"面积 ≥ 页 75%"且"在 spTree 最底 3 层"的元素才当背景跳过。前景的大卡片、大图片保留，不会因为面积大就被误删。
3. **屏外副本**：整体在画布外的元素（x/y 越界 300000 EMU）跳过，不参与动画。

## 时长估算

- random：`(元素数-1) × step + dur`，30 个元素约 3.4s，加切换没问题
- morph：group stagger 230ms + 组内 90/110ms，脚本强制首延迟 0，整页 < 4s
