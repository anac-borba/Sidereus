# Sidereus

[Português](README.md)

Sidereus looks for planets around other stars in open data from the TESS telescope, and shows why it believes, or doubts, each one.

Inspired by [ExoMiner++](https://github.com/nasa/ExoMiner), the AI built at NASA Ames Research Center. Independent project, not affiliated with or endorsed by NASA.

## How it works

It removes the star's own variability, searches thousands of periods for repeating dips, runs eight checks that reject impostors such as eclipsing binaries and blended neighbours, and publishes hash-chained predictions of future transits before they happen.

## Status

| Test | Result |
|---|---|
| Simulated light: 40 hidden planets | right period in all 40 |
| Simulated light: 40 stars with no planet | no false alarms |
| Blind recovery of WASP-18 b, WASP-121 b and Pi Mensae c | all three found |
| 100 randomly drawn stars with a confirmed planet, one sector each | right period in 90; 69 passed every check |
| 100 randomly drawn stars with no known candidate | 1 false alarm |
| 800 fake planets injected into the real light of 40 stars | 536 found (67%); almost none smaller than 1.5 Earth radii |
| Classifier, on 368 signals from unseen stars | 94% of what it calls a planet is one (fixed rules: 80%) |
| Time machine, trained only on what was known by 2025 | flagged 44 of 74 planets confirmed in 2026; wrongly accepted 29 of 153 impostors |
| Hindcast: hide the last month of data and predict its transits | 10 stars, off by 0.03 to 2.5 minutes, up to 3 years ahead |
| Against NASA's ExoMiner++ on 12 stars | both agree on all 12 |

ExoMiner++ runs unmodified from the official image, and its scores never enter Sidereus training. The 11 planets compared are famous and may have been in its training set, so agreement does not say which is better. The 12th star is the red dwarf TIC 413162396: 3% from ExoMiner++, 20% from Sidereus.

The [first predictions](https://anac-borba.github.io/Sidereus/previsoes.html) were sealed on 1 January 2027: 72 transits of 12 stars.

The first blind test gave 80 planets and 5 false alarms. All five were [investigated](docs/decisoes/0004-destaque-e-nova-prova.md) (Portuguese): four were noise and one was a red dwarf star. The test was then repeated with a new draw. The rise from 80 to 90 is draw-to-draw variation, since the new check does not change the search, and 41 of the 100 planet hosts appear in both.

Pi Mensae c was missed on the first try; the cause and fix are in [docs/decisoes/0003](docs/decisoes/0003-ilhas-e-prova-as-cegas.md) (Portuguese).

## Usage

```bash
pip install -r requirements.txt
python -m sidereus reencontro
python -m sidereus procurar --tic 261136679 --setor 1 4
```

## Limits

A dwarf star is as big as a large planet and passes all eight checks; only the star's velocity tells them apart. The classifier learned from stars astronomers had already picked out, so it may do worse on ordinary ones. Planets seen only once are out of reach. A signal that passes here is a candidate, not a confirmed planet.

## Use of AI

Conceived and directed by Ana Clara Alcântara. The code was written with help from Anthropic's Claude.

## Data and licences

MIT for the code. TESS light curves from NASA via MAST. Map stars from [d3-celestial](https://github.com/ofrohn/d3-celestial), BSD. Fonts under the Open Font License.
