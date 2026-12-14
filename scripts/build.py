# -*- coding: utf-8 -*-
"""Unified entry point: pick one of three animation styles with --mode.

  python build.py --src in.pptx --out out.pptx --mode <style> [extra args]

Modes
-----
  smooth        MODE 1 - smooth ONLY. Every element travels across pages with
                native Morph; no in-page text animation. All pages morph.

  morph         MODE 2 - smooth + animation (the original behaviour). Big
                content morphs, tertiary text animates in page. Needs a --tpl
                deck (prepare_templates.py) unless the source already has
                presetID 10/53 effects.

  random        MODE 3 - random slide transition + auto-playing entrance
                animation on EVERY on-screen element, no Morph. Richest motion:
                fade/zoom/float/expand plus 1-2 far-travel fly-in or bounce.

Extra args are forwarded to the mode-specific builder:
  smooth/morph -> build_morph_anim.py (--tpl, --ref, --width, --height ...)
  random       -> build_random_anim.py (--accent, --max, --step, --dur)
"""
import os
import sys
import subprocess
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description='Add animation to a PPTX (three styles)')
    ap.add_argument('--src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--mode', required=True, choices=['smooth','morph','random'])
    known, extra = ap.parse_known_args()

    assert os.path.abspath(known.src) != os.path.abspath(known.out), \
        'source and output must be different absolute paths'
    assert os.path.exists(known.src), 'source not found: ' + known.src

    if known.mode in ('smooth', 'morph'):
        script = os.path.join(HERE, 'build_morph_anim.py')
        profile = 'smooth' if known.mode == 'smooth' else 'morph'
        cmd = [sys.executable, script, '--src', known.src, '--out', known.out,
               '--profile', profile] + extra
    else:
        script = os.path.join(HERE, 'build_random_anim.py')
        cmd = [sys.executable, script, '--src', known.src, '--out', known.out] + extra

    print('mode=%s -> %s' % (known.mode, os.path.basename(script)))
    print('cmd:', ' '.join('"%s"' % c if ' ' in c else c for c in cmd))
    rc = subprocess.call(cmd)
    if rc != 0:
        raise SystemExit('builder failed with code %d' % rc)
    print('done:', known.out)


if __name__ == '__main__':
    main()
