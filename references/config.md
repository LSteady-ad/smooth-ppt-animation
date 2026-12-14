# 配置参数参考

## 统一入口 `scripts/build.py`

```
--src <in.pptx>      只读输入稿（必填，不能等于 --out）
--out <out.pptx>     新输出稿（必填）
--mode <style>       smooth | morph | random（必填）
```

其余参数透传给对应引擎。

## 模式 1/2：`build_morph_anim.py`

常量在脚本顶部，Execute 前确认。

| 变量 | 含义 |
|---|---|
| `SRC` / `OUT` | 只读基准 / 新输出，必须不同绝对路径 |
| `REF` | `--ref`，改动画前的干净稿，供 strip pass 区分原始屏外元素与生成副本 |
| `TPL_SRC` | `--tpl`，含 presetID 10/42/55/2/53 动画的稿（仅 morph 模式需要） |
| `PROFILE` | `--profile smooth\|morph`，由 build.py 的 `--mode` 自动设置 |
| `WORK` | 临时解包目录，每次运行清空 |

页面尺寸自动从 presentation.xml 检测（`--width`/`--height` 可覆盖）。

方向环：

```python
RING = ['R','RD','D','LD','L','LU','U','RU']   # 顺时针
PAGE_MAIN = {1:'R',2:'U',3:'L',4:'D',5:'RU',6:'LD',7:'LU',8:'RD',...}
```

阈值：

| 常量 | 值 | 作用 |
|---|---|---|
| 大面积配对 | 0.20 × 页 | `!!NAV_ITEM_n` 面积≥20% 才保留跨页同名 |
| 色块检测 | 0.20–0.85 × 页 | 用于锚定文字的本地色块（排除全屏 BG） |
| 飞出面积 | ≥0.15 × 页 | 获得飞出副本的大元素 |
| 卡片容器 | 300≤w≤700, 40≤h≤120 | 三级文字一致性规则的同尺寸卡片行 |
| 表格单元格 | w≥150, 40≤h≤130, 空 p:sp | 评级字例外 |
| 小图形 | ≤140×90, 图片或空形状 | "小图形+短标签"二级规则 |
| 短标签 | ≤8 字，无 `，。；` | 二级短标题规则 |
| 行分组 | y 差<28pt, 间隔−10..100pt | 同行相邻元素同向飞入 |
| 描述列聚类 | x 中心差≤90pt | 按卡片列分组描述 |

三级动画（仅 morph 模式）：

| 常量 | 值 |
|---|---|
| `dur` | 400ms |
| `base`（组间错峰） | 230ms |
| 描述句组内延迟 | 90ms/元素 |
| 评级字组内延迟 | 110ms/元素 |
| `base_delay` | 0（首个动画立即开始） |
| 每组最多 | 4 组 |

节奏数组（按页轮换，index `(page-1) % len`）：

```python
RHYTHM = ['uniform','seq','reverse','wave','relay','seq','seq','reverse',
          'relay','wave','seq','uniform','reverse','relay','uniform']
```

## 模式 3：`build_random_anim.py`

| 参数 | 默认 | 作用 |
|---|---|---|
| `--accent` | `mixed` | 重点元素的大幅动作：`mixed`（一弹跳一飞入）/`fly`/`bounce`/`none` |
| `--max` | 30 | 每页最多动画元素数 |
| `--step` | 105 | 元素错峰间隔（ms） |
| `--dur` | 400 | 单效果时长（ms）；bounce 自动取 max(dur,520) |

元素识别常量（脚本内）：

| 常量 | 值 | 作用 |
|---|---|---|
| 屏外判定 | x/y ≤ −300000 或 ≥ 页尺寸(EMU) | 跳过屏外副本 |
| 行聚类容差 | max(90000, 页高 3.5%) | y 中心容差聚成视觉行 |
| 背景判定 | 面积≥页 75% 且 z-order≤2 | 才当背景跳过，前景大卡片保留 |
| 名字跳过 | 含 bg/background/渐变/光晕 | 名字启发式排除背景 |

效果分配（每页）：
1. 前 1~2 个重点元素 → `--accent` 指定的弹跳/飞入
2. 图片 / 大色块（w>2200000 且 h>900000 EMU） → `expand`
3. 短数字 / ≤4 字短标签 → `zoom`
4. 其它正文 → `fade` / `float_up` 交替

## 校验阈值

- `smooth`/`morph`：同名配对 z-order 百分位差 > 0.25 → fail；动画结束（最大 delay + 400ms）> 4000ms → fail；图片跨页 Target 不一致 → fail；屏内文字与源稿不一致 → fail
- `random`：每页需有 `<p:random/>`、无 `p159:morph`、动画元素数>0、有 `onBegin` 自动播放、无 `clickPar`、每个 presetID 效果块至少含一种真实视觉行为
- 通用：zip 完整、slide XML 能解析、无重复 `cNvPr id`/`name`

## 预设 ID

从真实 PowerPoint 文件提取（不要猜）：

| presetID | 效果 |
|---|---|
| 1 | Appear 出现 |
| 2 | Fly In 飞入 |
| 10 | Fade 淡入 |
| 42 | Float Up 上浮 |
| 47 | Float Down 下落 |
| 53 | Zoom 缩放 |
| 55 | Expand 展开 |

不要用 presetID=45（Rotate）——观感花哨，用户通常要求去掉。
