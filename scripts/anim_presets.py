# -*- coding: utf-8 -*-
"""Self-contained entrance-animation effect library (no donor deck required).

Every builder returns (xml_fragment, ids_used) where ids_used is how many
consecutive animation ids the fragment consumed.  All fragments are genuine
PowerPoint OOXML with a real visual behaviour (animEffect / animScale /
animMotion) plus the mandatory visibility <p:set>, so they never render as a
silent "pop in".

Effects here were distilled from two sources:
  * fade / zoom  - verified in production on a real course deck
  * motion/scale - the same animMotion/animScale shapes prepare_templates.py
                   synthesises for presetIDs 2/42/55

Use build_timing() to wrap the fragments into an AUTO-PLAYING timing tree
(onBegin of the main sequence, no click needed).
"""
import itertools

# presetClass / default duration live here so callers stay simple
DUR = 400


def _vis_set(cid, spid):
    return (
        f'<p:set><p:cBhvr><p:cTn id="{cid}" dur="1" fill="hold">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        '<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
        '</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
    )


def _wrap(cid, spid, preset_id, subtype, delay, inner, auto=True):
    ntype = 'withEffect' if auto else 'afterEffect'
    return (
        f'<p:par><p:cTn id="{cid}" presetID="{preset_id}" presetClass="entr" '
        f'presetSubtype="{subtype}" fill="hold" grpId="0" nodeType="{ntype}">'
        f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>'
        f'<p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par>'
    )


def fade(cid, spid, delay=0, dur=DUR):
    """淡入。最安全、最通用的进入动画。"""
    inner = _vis_set(cid + 1, spid) + (
        f'<p:animEffect transition="in" filter="fade"><p:cBhvr>'
        f'<p:cTn id="{cid+2}" dur="{dur}"/>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
    )
    return _wrap(cid, spid, 10, 0, delay, inner), 3


def zoom(cid, spid, delay=0, dur=DUR, pct=78):
    """缩放进入（小放大）。适合数字、评分、短标签。"""
    inner = _vis_set(cid + 1, spid) + (
        f'<p:animScale zoomContents="1"><p:cBhvr>'
        f'<p:cTn id="{cid+2}" dur="{dur}" fill="hold">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr>'
        f'<p:from x="{pct*1000}" y="{pct*1000}"/>'
        '<p:to x="100000" y="100000"/></p:animScale>'
    )
    return _wrap(cid, spid, 53, 0, delay, inner), 3


def float_up(cid, spid, delay=0, dur=DUR):
    """上浮进入（微位移 + 轻微放大）。比淡入更有呼吸感。"""
    inner = _vis_set(cid + 1, spid) + (
        f'<p:animMotion origin="layout" path="M 0 0.08 L 0 0" '
        'pathEditMode="relative" rAng="0">'
        f'<p:cBhvr><p:cTn id="{cid+2}" dur="{dur}" fill="hold">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        '<p:attrNameLst><p:attrName>ppt_x</p:attrName>'
        '<p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr></p:animMotion>'
    )
    return _wrap(cid, spid, 42, 0, delay, inner), 3


def expand(cid, spid, delay=0, dur=DUR):
    """展开进入（从 0 放大到原尺寸）。适合卡片、色块。"""
    inner = _vis_set(cid + 1, spid) + (
        f'<p:animScale zoomContents="1"><p:cBhvr>'
        f'<p:cTn id="{cid+2}" dur="{dur}" fill="hold">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr>'
        '<p:from x="0" y="0"/><p:to x="100000" y="100000"/></p:animScale>'
    )
    return _wrap(cid, spid, 55, 0, delay, inner), 3


def fly_in(cid, spid, delay=0, dur=DUR, direction='up'):
    """屏外飞入（大幅位移）。给关键元素用，移动距离很远，视觉冲击强。

    direction: up(从下) / down(从上) / left(从右) / right(从左)
    """
    starts = {
        'up': 'M 0 0.55 L 0 0',      # 从下方远处升入
        'down': 'M 0 -0.55 L 0 0',   # 从上方落入
        'left': 'M 0.65 0 L 0 0',    # 从右侧飞入
        'right': 'M -0.65 0 L 0 0',  # 从左侧飞入
    }
    subtype = {'up': 4, 'down': 8, 'left': 6, 'right': 2}[direction]
    path = starts.get(direction, starts['up'])
    inner = _vis_set(cid + 1, spid) + (
        f'<p:animMotion origin="layout" path="{path}" '
        'pathEditMode="relative" rAng="0">'
        f'<p:cBhvr><p:cTn id="{cid+2}" dur="{dur}" fill="hold">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        '<p:attrNameLst><p:attrName>ppt_x</p:attrName>'
        '<p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr></p:animMotion>'
    )
    return _wrap(cid, spid, 2, subtype, delay, inner), 3


def bounce(cid, spid, delay=0, dur=520):
    """弹跳进入（放大 + 多段回弹位移）。只给最重要的 1~2 个元素用。

    用 animScale 做冒出、animMotion 做上下回弹，两者作用在同一元素上，
    形成"啪一下弹出来再落稳"的效果。
    """
    inner = _vis_set(cid + 1, spid) + (
        f'<p:animScale zoomContents="1"><p:cBhvr>'
        f'<p:cTn id="{cid+2}" dur="{dur}" fill="hold">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr>'
        '<p:from x="55000" y="55000"/><p:to x="100000" y="100000"/></p:animScale>'
    ) + (
        f'<p:animMotion origin="layout" '
        'path="M 0 0.22 L 0 -0.04 L 0 0.02 L 0 -0.01 L 0 0" '
        'pathEditMode="relative" rAng="0">'
        f'<p:cBhvr><p:cTn id="{cid+3}" dur="{dur}" fill="hold">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        '<p:attrNameLst><p:attrName>ppt_x</p:attrName>'
        '<p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr></p:animMotion>'
    )
    return _wrap(cid, spid, 2, 4, delay, inner), 4


# friendly name -> builder, for config-driven selection
EFFECTS = {
    'fade': fade,
    'zoom': zoom,
    'float_up': float_up,
    'expand': expand,
    'fly_in': fly_in,
    'bounce': bounce,
}


def build_timing(effects):
    """Wrap effect fragments into an auto-playing (onBegin) timing tree.

    effects: list of XML fragments produced by the builders above.
    The <p:cond evt="onBegin" .../> makes playback start automatically when
    the slide sequence begins - the user must NOT have to click.
    """
    inner = ''.join(effects)
    return (
        '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" '
        'restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" '
        'nodeType="mainSeq"><p:childTnLst>'
        '<p:par><p:cTn id="3" fill="hold">'
        '<p:stCondLst><p:cond delay="indefinite"/>'
        '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst>'
        '<p:childTnLst><p:par><p:cTn id="4" fill="hold">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        f'<p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par>'
        '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0">'
        '<p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0">'
        '<p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        '</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst>'
        '<p:bldLst>__BLD__</p:bldLst></p:timing>'
    )


def build_list(spids):
    return ''.join(f'<p:bldP spid="{s}" grpId="0"/>' for s in spids)
