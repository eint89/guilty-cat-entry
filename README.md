# Caught Red-Handed: The Guilty Cat

[![make.fun bounty](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/eint89/guilty-cat-entry/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/eint89/guilty-cat-entry/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

An entry for the [make.fun](https://make.fun) bounty
[Caught Red-Handed: The Guilty Cat](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d).

`main.py` is a pure-stdlib Python program (no PIL, no network) that draws one
1024x1024 PNG to `/output/entry.png`: a dramatically guilty orange cat sitting
beside a freshly knocked-over coffee mug, halo tilted, paw raised, insisting
"I WAS NOWHERE NEAR IT." — while a coffee paw-print on its chest, a paw-print
trail from the spill, and a coffee-dipped paw tell the real story.

The renderer is a small deterministic vector rasterizer (polygons, ellipses,
thick strokes, bitmap type) at 2x oversampling with a hand-written PNG
encoder. Same input, same bytes, every run, in about a second.

Run it:

```bash
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```
