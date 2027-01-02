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
| The same 600 small planets in one and in four months of light (11 stars) | between 1.25 and 1.75 Earth radii, recovery rose from 12% to 53% |
| Classifier, on 368 signals from unseen stars | 95% of what it calls a planet is one (fixed rules: 80%) |
| Time machine, trained only on what was known by 2025 | flagged 46 of 74 planets confirmed in 2026; wrongly accepted 21 of 153 impostors (strict mode: 45 and 11) |
| Hindcast: hide the last month of data and predict its transits | 10 stars, off by 0.03 to 2.5 minutes, up to 3 years ahead |
| Against NASA's ExoMiner++ on 12 stars | both agree on all 12 |
| Survey of 63,409 stars with no known planet | two new, unconfirmed [candidates](https://anac-borba.github.io/Sidereus/en/candidatos.html), TIC 594723 and TIC 322705950; independently recovered KOI-531.01 and KOI-1465.01, Kepler candidates |
| The same sieve on 296 stars with confirmed planets | 149 reached the end |

ExoMiner++ runs unmodified from the official image, and its scores never enter Sidereus training. The 11 planets compared are famous and may have been in its training set, so agreement does not say which is better. The 12th star is the red dwarf TIC 413162396: 3% from ExoMiner++, 7% from Sidereus.

The [first predictions](https://anac-borba.github.io/Sidereus/previsoes.html) were sealed on 1 January 2027: 72 transits of 12 stars.

The first blind test gave 80 planets and 5 false alarms. All five were [investigated](docs/decisoes/0004-destaque-e-nova-prova.md) (Portuguese): four were noise and one was a red dwarf star. The test was then repeated with a new draw. The rise from 80 to 90 is draw-to-draw variation, since the new check does not change the search, and 41 of the 100 planet hosts appear in both.

Pi Mensae c was missed on the first try; the cause and fix are in [docs/decisoes/0003](docs/decisoes/0003-ilhas-e-prova-as-cegas.md) (Portuguese).

## Usage

```bash
pip install -r requirements.txt
python -m sidereus reencontro
python -m sidereus procurar --tic 261136679 --setor 1 4
```

## Paper

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25898303.svg)](https://doi.org/10.5281/zenodo.25898303)

Method, results and limits: [docs/artigo/sidereus.pdf](docs/artigo/sidereus.pdf). Every number is read from `resultados/`. It has not been peer reviewed.

## Limits

A dwarf star is as big as a large planet and passes all eight checks; only the star's velocity tells them apart. The classifier learned from stars astronomers had already picked out, so it may do worse on ordinary ones. Planets seen only once are out of reach. A signal that passes here is a candidate, not a confirmed planet.

## Use of AI

Conceived and directed by Ana Clara Alcântara.

## Data and licences

MIT for the code. TESS light curves from NASA via MAST. Map stars from [d3-celestial](https://github.com/ofrohn/d3-celestial), BSD. Hanken Grotesk typeface, under the Open Font License. Photos: Sun and Venus, NASA/SDO, AIA, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/); HR 8799, NASA, ESA, CSA, STScI, W. Balmer, L. Pueyo, M. Perrin; southern sky, NASA/MIT/TESS and Ethan Kruse (USRA); Earth, NASA; Neptune, NASA/JPL; Jupiter, NASA, ESA and A. Simon. All-sky photo: ESO/S. Brunier, CC BY 4.0. M24: ESO/TIMER survey, CC BY 4.0. Venus: NASA/JPL-Caltech. Jupiter up close: NASA/JPL-Caltech/SwRI/MSSS/Kevin M. Gill. TESS: NASA/Kim Shiflett. The photos are not covered by the MIT license.
