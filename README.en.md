# Sidereus

[Português](README.md)

Sidereus looks for planets around other stars in open data from the TESS telescope, and shows why it believes, or doubts, each one.

Inspired by [ExoMiner++](https://github.com/nasa/ExoMiner), the AI built at NASA Ames Research Center. Independent project, not affiliated with or endorsed by NASA.

## How it works

It removes the star's own variability, searches thousands of periods for repeating dips, runs seven checks that reject impostors such as eclipsing binaries and blended neighbours, and publishes hash-chained predictions of future transits before they happen.

## Status

| Test | Result |
|---|---|
| Simulated light: 40 hidden planets | right period in all 40 |
| Simulated light: 40 stars with no planet | no false alarms |
| Blind recovery of WASP-18 b, WASP-121 b and Pi Mensae c | all three found |
| 100 randomly drawn stars with a confirmed planet, one sector each | 80 found (95% interval: 71 to 87) |
| 100 randomly drawn stars with no known candidate | 5 had a signal that passed every check |
| 400 fake planets injected into the real light of Pi Mensae | 277 found; none of the 81 smaller than 1.5 Earth radii |
| Time machine, trained only on what was known by 2025 | not run yet |

Pi Mensae c was missed on the first try; the cause and fix are in [docs/decisoes/0003](docs/decisoes/0003-ilhas-e-prova-as-cegas.md) (Portuguese). Pi Mensae is very bright, so expect lower injection rates on ordinary stars. The 5 signals are unvetted, not discoveries.

## Usage

```bash
pip install -r requirements.txt
python -m sidereus reencontro
python -m sidereus procurar --tic 261136679 --setor 1 4
```

## Limits

The seven checks can be fooled by a very close neighbour star. The classifier is in the code but has not been trained on real stars yet. Planets seen only once are out of reach. A signal that passes here is a candidate, not a confirmed planet.

## Use of AI

Conceived and directed by Ana Clara Alcântara. The code was written with help from Anthropic's Claude.

## Data and licences

MIT for the code. TESS light curves from NASA via MAST. Map stars from [d3-celestial](https://github.com/ofrohn/d3-celestial), BSD. Fonts under the Open Font License.
