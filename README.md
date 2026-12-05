# The World in One Day — Sunday, 6 December 2026

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/Hasanrdp/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/Hasanrdp/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

An entry for the [make.fun](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
competition **u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1**:
sum up the world's news of Sunday, 6 December 2026, in one image.

## What it is

`main.py` (Python 3, standard library only) draws a 1024x1024 broadsheet,
**The World in One Day**, and writes it to `/output/entry.png`. It reads
nothing from the network, the clock or any random source, so two runs
write byte-identical output: 30,352 bytes, sha256
`fee020d5eeeb47e3f47adac6d1f78b7bcd097b19cacb4c733d3c7756bb7f1cd9`.

The front page carries 30 stories from 10 regions, every one dated
6 December 2026 and naming its source:

- **Lead:** gunmen seize Barrick's Reko Diq copper-gold mine in
  Balochistan — eight dead, about 30 hostages held, 950 rescued.
- **Africa:** Gambians vote for president with marbles; results due
  Sunday night.
- **North America:** the Fort Hood firing-squad execution is carried
  out; Trump names Mike Waltz press secretary; a SpaceX launch slips
  to Monday.
- **Europe and the Middle East:** Russian strikes hit Kyiv; a Gaza
  stabilisation force could enter within a month; a US jet is downed
  over Hormuz and its pilot rescued.
- **Asia and Latin America:** a tunnel fire kills 26 in Guangdong;
  Trump weighs Cuba options after a leaflet drop over Havana.
- **More today:** twenty short items, from the OSCE summit to the
  Syed Mushtaq Ali Trophy final in Nagpur.

## How it is drawn

The picture is painted pixel by pixel into an RGB buffer. The letters
come from a 5x7 bitmap font drawn for this entry, the ten scenes
(mine, ballot drum, flag, White House, tunnel, Kyiv skyline, dove,
rocket, jet, island) are simple geometric drawings, and the PNG bytes
are encoded by hand with `zlib` — no imaging library, no font files,
no network.

## Run it

```sh
python3 main.py
```

That writes `entry.png` under `/output` (or under
`$MAKEFUN_OUTPUT_DIR` when set). The program checks its own output
against the pinned hash and byte count and refuses to write anything
else.
