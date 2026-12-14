# -*- coding: utf-8 -*-
"""MODE 3: random slide transition + auto-playing entrance animation on EVERY
on-screen element. No Morph. Built from the production course-deck script,
with stronger element recognition and a richer effect set via anim_presets.

What this script fixes vs. the original random-anim script:
  1. Element reading order: rows are clustered by y with tolerance, then each
     row is sorted left-to-right. This stops "front/back recognition" errors
     where a two-column page animated in a zig-zag.
  2. Background recognition: a large shape is only skipped as background if it
     is ALSO near the bottom of the shape tree (z-order) AND covers most of the
     page. Big cards/images in the foreground are no longer dropped.
  3. Effect variety: fade / zoom / float_up / expand rotate automatically, and
     1-2 accent elements per page get a far-travel fly-in or a bounce.

Usage:
  python build_random_anim.py --src <in.pptx> --out <out.pptx> \
      [--accent mixed|fly|bounce|none] [--max 30] [--step 105] [--dur 400]
"""
import zipfile, re, os, shutil, argparse, tempfile
import xml.etree.ElementTree as ET
import anim_presets as AP

P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
SHAPE_TAGS = {P+'sp', P+'pic', P+'graphicFrame', P+'cxnSp'}

RANDOM_TRANS = '<p:transition spd="med"><p:random/></p:transition>'


def parse_args():
    ap = argparse.ArgumentParser(description='Random transition + entrance animation on all elements')
    ap.add_argument('--src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--accent', choices=['mixed','fly','bounce','none'], default='mixed',
                    help='accent animation for 1-2 key elements per page (default: mixed)')
    ap.add_argument('--max', type=int, default=30, help='max animated elements per page')
    ap.add_argument('--step', type=int, default=105, help='stagger in ms between elements')
    ap.add_argument('--dur', type=int, default=400, help='effect duration in ms')
    return ap.parse_args()


def slide_size(z):
    s = z.read('ppt/presentation.xml').decode('utf-8', 'ignore')
    m = re.search(r'<p:sldSz[^>]*cx="(\d+)"[^>]*cy="(\d+)"', s)
    return (int(m.group(1)), int(m.group(2))) if m else (12192000, 6858000)


def collect_elements(slide_xml, SW, SH):
    """Return on-screen, non-background elements in visual reading order.

    Each item: dict(spid, name, cx, cy, w, h, fs, z, txt, pic)
    z = index in spTree (0-based, i.e. the paint/layer order).
    """
    root = ET.fromstring(slide_xml)
    spTree = root.find('.//' + P + 'spTree')
    items = []
    zidx = 0
    for child in spTree:
        if child.tag not in SHAPE_TAGS:
            continue
        cur_z = zidx
        zidx += 1
        cNvPr = child.find('.//' + P + 'cNvPr')
        if cNvPr is None:
            continue
        spid = cNvPr.get('id')
        name = cNvPr.get('name', '')
        xfrm = child.find('.//' + A + 'xfrm')
        if xfrm is None:
            continue
        off = xfrm.find(A + 'off')
        ext = xfrm.find(A + 'ext')
        if off is None or ext is None:
            continue
        x, y = int(off.get('x')), int(off.get('y'))
        w, h = int(ext.get('cx')), int(ext.get('cy'))
        if w <= 0 or h <= 0:
            continue
        # off-screen clone
        if x <= -300000 or y <= -300000 or x >= SW or y >= SH:
            continue
        low = name.lower()
        if 'bg' in low or 'background' in low or '渐变' in name or '光晕' in name:
            continue
        txt = ''.join(t.text or '' for t in child.iter(A + 't')).strip()
        fss = [int(r.get('sz')) / 100 for r in child.iter(A + 'rPr') if r.get('sz')]
        fs = max(fss) if fss else 0
        area_ratio = (w * h) / float(SW * SH)
        # Background = covers most of the page AND sits at the bottom of z-order.
        # A big card/image near the foreground is kept.
        if area_ratio >= 0.75 and cur_z <= 2:
            continue
        items.append(dict(spid=spid, name=name, cx=x + w / 2.0, cy=y,
                          w=w, h=h, fs=fs, z=cur_z, txt=txt, pic=child.tag == P+'pic'))
    return visual_order(items)


def visual_order(items):
    """Cluster into rows by y (tolerance), sort each row left-to-right.

    This is the 'front/back recognition' fix: a two-column page animates
    column by row instead of jumping across the page.
    """
    if not items:
        return []
    tol = max(90000, int(0.035 * 6858000))  # ~3.5% of page height
    rows = []
    for it in sorted(items, key=lambda d: d['cy']):
        placed = False
        for row in rows:
            if abs(row['y'] - it['cy']) <= tol:
                row['items'].append(it)
                row['y'] = (row['y'] * (len(row['items']) - 1) + it['cy']) / len(row['items'])
                placed = True
                break
        if not placed:
            rows.append(dict(y=it['cy'], items=[it]))
    rows.sort(key=lambda r: r['y'])
    out = []
    for row in rows:
        out.extend(sorted(row['items'], key=lambda d: (d['cx'], d['z'])))
    return out


def main():
    a = parse_args()
    assert os.path.abspath(a.src) != os.path.abspath(a.out), 'src and out must differ'
    zin = zipfile.ZipFile(a.src)
    SW, SH = slide_size(zin)
    items = {n: zin.read(n) for n in zin.namelist()}
    infos = zin.infolist()
    zin.close()
    slide_names = sorted([n for n in items if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)])
    for name in slide_names:
        x = items[name].decode('utf-8', 'ignore')
        newx, _ = run_on_slide(x, SW, SH, a)
        items[name] = newx.encode('utf-8')
    tmp = a.out + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zo:
        for info in infos:
            zo.writestr(info, items[info.filename])
    os.replace(tmp, a.out)
    report = []
    for info in infos:
        if re.fullmatch(r'ppt/slides/slide\d+\.xml', info.filename):
            x = items[info.filename].decode('utf-8', 'ignore')
            n = len(re.findall(r'<p:bldP ', x))
            report.append((info.filename, n))
    print('output:', a.out)
    print('animated elements per slide:', report)


def run_on_slide(x, SW, SH, args):
    items = collect_elements(x, SW, SH)
    spids = [d['spid'] for d in items][:args.max]
    x = re.sub(r'<mc:AlternateContent[^>]*>.*?</mc:AlternateContent>', '', x, flags=re.S)
    x = re.sub(r'<p:transition[^>]*>.*?</p:transition>', '', x, flags=re.S)
    x = x.replace('</p:cSld>', '</p:cSld>' + RANDOM_TRANS, 1)
    effects = []
    cid = 5
    n = len(spids)
    for i, d in enumerate(items[:args.max]):
        delay = i * args.step
        is_key = (i < 2 and (d['fs'] >= 18 or d['w'] * d['h'] > 0))  # first 1-2 prominent elements
        accent_kind = None
        if is_key and args.accent != 'none':
            if args.accent == 'fly':
                accent_kind = 'fly'
            elif args.accent == 'bounce':
                accent_kind = 'bounce'
            else:  # mixed: even index bounce, odd index fly
                accent_kind = 'bounce' if i % 2 == 0 else 'fly'
        if accent_kind == 'bounce':
            frag, used = AP.bounce(cid, d['spid'], delay, dur=max(args.dur, 520))
        elif accent_kind == 'fly':
            direction = ['up','right','up','left'][i % 4]
            frag, used = AP.fly_in(cid, d['spid'], delay, dur=args.dur, direction=direction)
        else:
            short = (0 < len(d['txt']) <= 2) and d['fs'] < 15
            if short:
                frag, used = AP.zoom(cid, d['spid'], delay, dur=args.dur)
            elif (0 < len(d['txt']) <= 8) and d['w'] * d['h'] < 0.12 * SW * SH:
                kind = ['float_up','expand','fade'][i % 3]
                frag, used = AP.EFFECTS[kind](cid, d['spid'], delay, dur=args.dur)
            else:
                kind = ['fade','float_up','fade','expand'][i % 4]
                frag, used = AP.EFFECTS[kind](cid, d['spid'], delay, dur=args.dur)
        effects.append(frag)
        cid += used
    timing = AP.build_timing(effects).replace('__BLD__', AP.build_list(spids))
    if '<p:timing' in x:
        x = re.sub(r'<p:timing.*?</p:timing>', timing, x, flags=re.S)
    else:
        x = x.replace('</p:sld>', timing + '</p:sld>')
    return x, len(spids)


if __name__ == '__main__':
    main()
