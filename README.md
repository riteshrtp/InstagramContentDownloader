# Insta Archive

Turn **your own** Instagram photos and videos into a dated, browsable archive on your computer. It began as a college project that downloaded profile media.

The old version relied on undocumented web endpoints and scraped profiles. Instagram's terms do not allow that, so this version uses only your data export or the official API.

## Features

- Reads the data export ZIP, or the official API
- Sorts into `Images/` and `Videos/`, named by date
- Offline `index.html` gallery and `index.json` with captions
- Safe to re-run; private messages are skipped
- Command line and desktop window, no third party packages

## Use

```sh
python -m pip install .
insta-archive export instagram-export.zip -o archive
insta-archive gui
```

See [docs/USAGE.md](docs/USAGE.md) for how to get the export or an API token.

Tests: `python -m pip install -e . && python -m unittest discover -s tests`
