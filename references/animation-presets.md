# 动画效果库（anim_presets.py）

自包含，不依赖 donor 稿。每个 builder 返回 `(xml_fragment, ids_used)`，fragment 是真正的 PowerPoint OOXML，含强制的可见性 `<p:set>` 和真实视觉行为块。

## 效果一览

| 函数 | presetID | 视觉行为 | 时长 | 什么时候用 |
|---|---|---|---|---|
| `fade` | 10 | `animEffect filter="fade"` | 400ms | 普通正文、默认最安全 |
| `zoom` | 53 | `animScale` 78%→100% | 400ms | 数字、评分、短标签 |
| `float_up` | 42 | `animMotion` 上浮 8% | 400ms | 正文，比淡入多一点呼吸感 |
| `expand` | 55 | `animScale` 0%→100% | 400ms | 图片、卡片、色块 |
| `fly_in` | 2 | `animMotion` 屏外飞入（55%/65% 位移） | 400ms | 重点元素，移动很远、冲击强 |
| `bounce` | 2 | `animScale` 55%→100% + 多段回弹 `animMotion` | ≥520ms | 全页最重要的 1~2 个元素 |

`fly_in` 方向：`up`（从下升入）、`down`（从上落入）、`left`（从右飞入）、`right`（从左飞入）。
`bounce` 路径 `M 0 0.22 L 0 -0.04 L 0 0.02 L 0 -0.01 L 0 0`：先弹起、再小幅回弹两次、落稳。

## 为什么不用"改个 presetID"

`presetID` 只是标签，视觉效果由 `childTnLst` 里的 `animEffect`/`animScale`/`animMotion` 决定。把淡入块的 `presetID` 从 10 改成 53，播放时还是淡入——文字看起来就是"啪一下出现"。所以本库每个效果都写真实的视觉块。

## 自动播放 timing

`build_timing(effects)` 把所有效果包进主序列，关键是：

```xml
<p:cond delay="indefinite"/>
<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>
```

- `onBegin` 让整组动画在切到本页时自动开始，不需要单击
- 没有 `nodeType="clickPar"`，所以不会卡在"点一下才出字"
- 效果之间靠各自 `<p:cond delay="i*step"/>` 错峰

`build_list(spids)` 生成 `<p:bldLst>`，把 `__BLD__` 占位符替换掉。

## 自定义组合

想换风格时，改 `build_random_anim.py` 的 `run_on_slide()` 里那段分配逻辑即可。例如全部只要淡入：把整段改成统一调用 `AP.fade(...)`；或者让某个特定名字的元素弹跳：匹配 `d['name']` 再调用 `AP.bounce(...)`。
