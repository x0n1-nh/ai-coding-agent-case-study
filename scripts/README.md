# Figure generation

`make_figures.py` writes the seven PNG files in `../figures/`. Each figure is an SVG rendered by headless Chromium at 3200 x 1800 pixels.

## What comes from the data

- Figures 1, 4 and 6 read their numbers from `../data/metrics.csv`. Figure 7 reads `../data/pilot-runs.csv`.
- Figures 2, 3 and 5 are diagrams. Their text is written by hand in the script and was checked against `METHODOLOGY.md` and `review-summary.md`.
- All labels, colours and layout are in the script.

## Running it

Requirements: Python 3.9 or later, the `playwright` package with a Chromium build, and the Barlow typeface, which the script loads from `node_modules`.

```sh
cd scripts
pip install playwright
playwright install chromium
npm install --no-save @fontsource/barlow @fontsource/barlow-semi-condensed
python make_figures.py
```

To use a Chrome that is already installed, skip `playwright install chromium` and set `CHROME_PATH` to its executable.

Without the fonts the script still runs, and the browser falls back to a default typeface. The layout was tuned for Barlow, so labels may overlap.

## License

The script is under the MIT license (see `LICENSE` in this folder). Barlow is distributed under the SIL Open Font License by its authors and is not included in this repository.
