# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun · u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e) [![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/shangenb666/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e) [![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/shangenb666/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

One original 1024x1024 emblem for the make.fun image bounty: a
stitched circular mission patch on deep navy. Inside, a robot
operator's helmeted head with a headset microphone, a crescent-moon
halo, a ringed planet, a satellite on an orbit swoosh, retro sunset
stripes over a ridge with a listening dish, and crisp block
lettering — "AI OPS" above, "NIGHT SHIFT" on the banner.

## How it works

`main.py` draws the whole emblem procedurally with the Python
standard library only: a scanline rasterizer at 2x supersampling,
box-downsampled to 1024x1024, with a fixed seed so every run writes
identical bytes. Lettering uses a hand-defined 5x7 block font, so
every glyph is exact. The PNG is encoded by hand with `zlib` +
`struct`. No external assets or network access.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024 PNG, well under 1 MiB) and
prints its size. Outside the grader, where `/output` may not exist,
the write is skipped quietly.

A copy of the rendered picture is committed as `entry.png` for
preview; the program regenerates it byte-for-byte.

## License

MIT — see `LICENSE`.
