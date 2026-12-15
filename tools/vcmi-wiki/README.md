# VCMI Wiki

A local, offline Heroes III wiki generated from a VCMI install, its data folder and a mod preset. It covers exactly the mods that preset enables and replaces the Creature Ledger.

## Where it goes

Put this folder in your home folder as `VCMI Wiki`:

- Windows: `%USERPROFILE%\VCMI Wiki` (for example `C:\Users\<you>\VCMI Wiki`)
- Linux and macOS: `~/VCMI Wiki`

Not inside VCMI's own data folder, where a launcher reset or reinstall can take it with it, and not in `Documents`, which Windows often syncs to OneDrive, along with the thousands of images in `site/`.

## Build

```
python build_wiki.py
```

The script finds the VCMI data folder (the one with `config/` and `Mods/`) in its standard place for your system, then the VCMI program folder; if there is more than one, it asks. Choices are remembered in `wiki_settings.json`. When it finishes, it opens `site/index.html`.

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

The `site/` folder is self-contained: zip it and send it, and it opens in any browser with no internet. Friends with Python can instead download this folder from the repository, put it in the same place and build a wiki for their own setup.
