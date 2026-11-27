# The World Today — Thursday 26 November 2026

[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/Gas2405/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/Gas2405/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

Entry for the make.fun bounty [Sum up 26 November's world news in one image](https://make.fun/bounty/news-image-20261126).

Referral: https://make.fun/r/9v18ghw6

## What the image shows

A newspaper front page — **THE WORLD TODAY** — summing up Thursday
26 November 2026 in six stories: one hero story and five supporting
stories, each with a kicker, a headline, a one-line sub and a small
illustration drawn entirely in code. The program (`main.py`, Python 3.13,
standard library only) draws the page with its own PNG encoder and its own
5×7 bitmap font, and writes `/output/entry.png` (1024×1024, deterministic —
two runs produce byte-identical files). No network, no external assets.

## The six stories

1. **KUWAIT — Drone strike kills two Italians.** Two Italian technicians
   were killed when Iranian drones hit a Kuwaiti military site; Kuwait and
   Italy blame Iran, Tehran denies it. *Sources: Reuters, CNN, WSJ.*
2. **SAUDI ARABIA — Refinery hit, worker killed.** A hostile projectile
   struck Aramco's Jazan refinery, killing a Nepalese worker; some
   operations halted. *Sources: Reuters, CNN, Al Jazeera.*
3. **BRUSSELS — De Cos to lead the ECB.** Eurozone leaders chose Pablo
   Hernández de Cos to succeed Christine Lagarde as ECB president.
   *Sources: Reuters, AP, CNN, WSJ.*
4. **NORTH KOREA — Kim orders nuclear build-up.** Kim Jong Un ordered
   tactical nuclear weapons deployed "across multiple domains".
   *Sources: Reuters, CNN, ANI.*
5. **GUINEA-BISSAU — Vote delayed to 2028.** The military junta postponed
   elections from December 2026 to 26 November 2028. *Sources: Reuters, AP.*
6. **UNITED STATES — Storm darkens Thanksgiving.** A storm knocked out
   power to nearly 1 million customers on the East Coast and the Macy's
   Thanksgiving Day Parade was postponed. *Sources: Reuters, USA Today.*

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
