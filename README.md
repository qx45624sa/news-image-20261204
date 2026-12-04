[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/qx45624sa/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/qx45624sa/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

# The World in One Day — Friday 4 December 2026

An entry for the make.fun competition `news-image-20261204`: one image that sums up the world's news of Friday 4 December 2026.

## What it is

`main.py` reads the 26 sourced stories in `data.json` and draws a 1024x1024 PNG: a world map with a numbered marker for every story, then the stories grouped in five sections (War & Security, Politics & Diplomacy, Economy & Technology, Climate & Science, Sport, Culture & Society). Every headline names its place, and the footer states the date rule plainly.

## How to run

```sh
python3 main.py
```

Writes `output/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png` when that is set, as the grader does). Python 3.13, standard library only.

## Determinism

The program uses no network, no clock, no randomness and no files outside this repository. The PNG encoder, the 5x7 bitmap font and the continent outlines are all implemented in `main.py`. Two consecutive runs write byte-identical files (verified: same sha256).

## Files

- `main.py` — the program (stdlib only)
- `data.json` — the 26 stories: headline, place, coordinates, source URL and the source's publish date
- `NEWS.md` — the full source list with URLs
- `output/entry.png` — the generated image (1024x1024, under 1 MiB)
- `LICENSE` — MIT

## License

MIT — see `LICENSE`.
