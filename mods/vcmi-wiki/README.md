# VCMI Wiki

A local, offline Heroes III wiki generated from a VCMI install, its data folder and a mod preset. It covers exactly the mods that preset enables and replaces the Creature Ledger.

## Install

Add this repository in the VCMI launcher and install VCMI Wiki like any other mod. It is not a game mod, so leave it disabled. The launcher copy is a single `build_wiki.exe`; no Python needed.

Installed this way it lives in `Mods/vcmi-wiki` in the VCMI data folder. The launcher replaces that folder on every update, so the built site and saved settings go to `VCMI Wiki` beside `Mods` instead. Run from any other folder, it keeps them beside itself.

## Build

Double-click `build_wiki.exe`, or from source:

```
python build_wiki.py
```

The source needs Python 3.10 or newer. GitHub builds the exe and the launcher zip from it on every change.

The script finds the VCMI data folder (the one with `config/` and `Mods/`) in its standard place for your system, then the VCMI program folder; if there is more than one, it asks. Choices are remembered in `wiki_settings.json`. When it finishes, it opens `site/index.html`. The wiki leaves itself out of its own mod pages.

Options:

- `--preset NAME`: document a preset other than the active one
- `--data DIR` / `--install DIR`: set the folders explicitly
- `--out DIR`: write the site somewhere other than `site/`
- `--no-open`: don't open the wiki when done

Rebuild after enabling, disabling or updating mods; the wiki follows the preset.

## What is read

- Heroes III data (`Data/*.lod`): original stats and text tables, art, fonts and interface pieces
- The VCMI core configuration in the program folder
- Every mod and submod the preset enables, merged in VCMI's own load order, including each mod's English translations

Mods that VCMI itself would skip (a missing requirement or a conflict) are skipped too, and named in the output. Nothing is downloaded.

## Sharing

The `site/` folder is self-contained: zip it and send it, and it opens in any browser with no internet. Friends with Python can instead install it from the launcher and build a wiki for their own setup.
