# smooth-ppt-animation

给已有 PowerPoint（`.pptx`）制作动画的通用 AI 工具包，**三种风格任选**：仅平滑、平滑+动画、随机切换+全元素动画。沉淀自多份真实演示文稿的踩坑经验，把配对、层级、图片引用、时序、元素识别这些容易出错的地方都做成了可复用脚本与校验项。

可被任何具备文件读写与脚本执行能力的 AI 助手调用；支持 `SKILL.md` 约定的工具会自动把它当技能加载。

## 三种动画风格

| 模式 | 换片 | 效果 | 依赖 |
|---|---|---|---|
| `smooth` 仅平滑 | Morph 平滑 | 所有元素在页面间平滑移动，无页内动画 | `!!` 命名，无需 tpl |
| `morph` 平滑+动画（原始） | Morph 平滑 | 大元素平滑、细节文字分批进入 | `!!` 命名 + tpl |
| `random` 随机+全动画 | 随机切换 | 每页所有元素自动进入，含弹跳/屏外飞入 | 无额外依赖 |

三种都是**自动播放**，不用单击换页内动画。开工前先问用户选哪种，选定后不要中途换。

## 能做什么

- 类名元素做跨页平滑移动（同名 `!!` 配对）
- 下一页元素复制到上一页屏外实现"平滑飞入"，当前页大元素复制到下一页屏外实现"平滑飞出"
- 说明文字、评级字用淡入/缩放/上浮/展开，节奏可统一、顺序、波浪、接力
- 随机切换模式下每页所有元素依次自动进入，重点元素用弹跳或远距离屏外飞入
- 元素前后识别：按视觉行聚类排序、前景/背景智能区分，解决两栏页面动画乱序和前景大卡片误删
- 自动修复跨页图片 `r:embed`/`r:link` 等全部关系引用，防止大图在平滑中变成错误形状
- 自动对齐 z-order，避免重叠元素在切换中间帧闪烁
- 幂等重做：用户改过文字字体后可基于最新版重新上动画，不覆盖原文件
- 自动校验：文字一致性、图片引用、动画数量、首动画延迟、总时长、层级冲突

## 安装

无需构建。任选其一：

1. 把目录放进 AI 工具支持的技能目录（支持 `SKILL.md` 的会自动识别）。
2. 克隆/下载仓库，直接调用 `scripts/` 下的脚本。
3. 解压发布包 `smooth-ppt-animation.zip` 后按上面放置。

## 使用

对 AI 说：

> 调用 `smooth-ppt-animation` skill，给这份 PPT 加上动画。

AI 会先问你要哪种风格，然后走完整流程：

```text
输入 → 备份只读基准 → 检查与命名 →（模式2才需 tpl）→ 按模式构建 → 图片/z-order/层级修复 → 校验 → 输出新版本
```

## 命令行用法

统一入口 `scripts/build.py`，`--mode` 选风格：

```bash
# 模式 1 仅平滑
python scripts/build.py --src deck.pptx --out deck_anim.pptx --mode smooth

# 模式 2 平滑+动画：先备 tpl，再构建
python scripts/apply_naming.py deck.pptx named.pptx
python scripts/inspect_deck.py named.pptx --page 4
python scripts/prepare_templates.py --src named.pptx --out tpl.pptx --donors donor.pptx
python scripts/build.py --src named.pptx --out deck_anim.pptx --mode morph --tpl tpl.pptx

# 模式 3 随机+全动画
python scripts/build.py --src deck.pptx --out deck_anim.pptx --mode random --accent mixed
```

`--mode random` 的额外参数：`--accent mixed|fly|bounce|none`、`--max N`（每页最多元素）、`--step MS`（错峰）、`--dur MS`（时长）。参数会透传给对应引擎脚本。

## 目录结构

```text
smooth-ppt-animation/
├── SKILL.md                       入口说明与完整工作流（含模式选择）
├── README.md                      本文件
├── scripts/
│   ├── build.py                   统一入口，--mode 选模式
│   ├── build_morph_anim.py        模式 1/2 引擎（--profile smooth|morph）
│   ├── build_random_anim.py       模式 3 引擎（随机切换+全元素动画）
│   ├── anim_presets.py            自包含动画效果库（淡入/缩放/上浮/展开/飞入/弹跳）
│   ├── apply_naming.py            为未命名稿建立 !! 配对名
│   ├── prepare_templates.py       （模式2）提取/合成真实动画模板
│   ├── inspect_deck.py            构建前结构检查
│   ├── verify.py                  完整性/一致性/视觉行为校验
│   ├── validate_openxml.py        Office 严格 OOXML 校验
│   └── check_powerpoint_open.py   PowerPoint 实机打开检测
└── references/
    ├── concepts.md                Morph 原理、命名、动画 presetID、时序
    ├── modes.md                   三种模式的选择、XML 特征、参数
    ├── animation-presets.md       动画类型表与何时用弹跳/飞入
    ├── pitfalls.md                常见失败案例与精确修复
    └── config.md                  参数配置参考
```

## 已编码的关键规则

- 跨页配对只可靠依赖 `!!name`；无 `!!` 的元素会被 PowerPoint 智能配错
- `r:embed`/`r:link` 是页本地关系，复制图片到别的页必须重映射并保留 Type/TargetMode
- 第一个动画延迟必须为 0，否则平滑结束后会"等一下才出字"
- 动画预设必须带真实视觉效果；只改 `presetID` 不改效果块会让文字"突然出现"
- 所有动画时长归一化到 400ms（弹跳 520ms），避免 donor 稿里的过短效果
- 同名配对元素形状要合适、z-order 百分位也要接近
- 大面积色块即便外形不完全一样也可参与跨页平滑；小装饰页唯一化避免误配
- random 模式靠 `onBegin` 自动播放，结构里不能有 `clickPar`
- 元素识别按视觉行聚类 + 前景/背景智能区分，避免动画乱序和前景大卡片被当背景删掉
- 绝不覆盖用户可能编辑过的文件，始终输出新版本
- 源文件和输出文件必须是两个不同的绝对路径

## 说明

本工具包来自实战经验沉淀。`!!` 命名是 PowerPoint Morph 官方特性：
https://support.microsoft.com/en-us/office/morph-transition-tips-and-tricks
