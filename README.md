# Git-history documentation generator

This repository includes `generate_log.py`, a Python script that turns Git commit history into a categorized Markdown changelog. A GitHub Actions workflow keeps `docs/CHANGELOG.md` up to date whenever changes are pushed to `main`, and can also be run manually from the Actions tab.

## Generate locally

Run from the repository root:

```bash
python3 generate_log.py
