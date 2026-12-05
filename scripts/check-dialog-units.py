#!/usr/bin/env python3
# Checks that the default UI font gives dialogs the same base units as Tahoma 8 pt, so a dialog keeps its stock proportions.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage:
    python3 scripts/check-dialog-units.py [--max-percent 5] [--px 11]

A dialog template is laid out in dialog units, and GDI sizes a unit from the dialog font ("MS Shell Dlg" 8 pt, which Afterglow maps to
"Afterglow UI"): one horizontal unit is (width of "a-zA-Z" / 26 + 1) / 2 pixels and one vertical unit is the font's line height
(usWinAscent + usWinDescent at the pixel size). Fixed-pixel bitmaps in a dialog (the banner, icons) are drawn for Tahoma's 6 x 13, so a face
whose letters are wider or whose lines are taller makes every dialog bigger than its art (SHELL-89). This reads the Regular, Semibold
and Bold files named in `assets/afterglow/fonts.toml` and Tahoma (`media/fonts/tahoma.ttf`) and fails when

  - the horizontal unit or the vertical unit differs from Tahoma's, or
  - the width of "a-zA-Z" differs from Tahoma's by more than --max-percent (the integer unit hides how near a flip is: the unit becomes 7
    at a width 8.7% above Tahoma's), or
  - the line height of any style differs from Tahoma's.

Advances come from `hmtx` scaled linearly to the pixel size, a model of GDI's: FreeType's hinted advances for Tahoma are about 1% narrower,
and the `Boot frames` check measures the real dialog on the built disc. Needs fontTools (`scripts/requirements-fonts.txt`); exit codes:
0 fine, 1 a check failed, 2 a usage or read failure."""

import argparse
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "assets" / "afterglow" / "fonts.toml"
TAHOMA = ROOT / "media" / "fonts" / "tahoma.ttf"
ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


class Failure(Exception):
	pass


def round_half_up(value):
	return int(value + 0.5)


def measure(path, px):
	"""(width of the 52-letter alphabet in pixels, horizontal unit, line height) of a font file at a pixel size, as GDI computes them."""
	from fontTools.ttLib import TTFont

	font = TTFont(path, lazy=True)
	upm = font["head"].unitsPerEm
	cmap, hmtx = font.getBestCmap(), font["hmtx"]
	try:
		units = sum(hmtx[cmap[ord(letter)]][0] for letter in ALPHABET)
	except KeyError as err:
		raise Failure(f"{path}: no glyph for {err}") from err
	width = units * px / upm
	os2 = font["OS/2"]
	if os2.fsSelection & 0x80:
		ascent, descent = font["hhea"].ascent, -font["hhea"].descent
	else:
		ascent, descent = os2.usWinAscent, os2.usWinDescent
	height = round_half_up(ascent * px / upm) + round_half_up(descent * px / upm)
	return width, (round_half_up(width) // 26 + 1) // 2, height


def check(ui_paths, tahoma, px, max_percent):
	"""Problems found, as sentences; none when the first path (the Regular face) and the rest match Tahoma."""
	problems = []
	ref_width, ref_unit, ref_height = measure(tahoma, px)
	for index, path in enumerate(ui_paths):
		width, unit, height = measure(path, px)
		name = Path(path).name
		if height != ref_height:
			problems.append(f"{name}: a text line is {height} px high at {px} px; Tahoma's is {ref_height} (the vertical dialog unit)")
		if index:
			continue  # Only the Regular face sizes dialogs; the others are checked for their line height.
		if unit != ref_unit:
			problems.append(f"{name}: the horizontal dialog unit is {unit} at {px} px; Tahoma's is {ref_unit}")
		percent = (width / ref_width - 1) * 100
		if abs(percent) > max_percent:
			problems.append(f"{name}: the width of a-zA-Z is {width:.0f} px, {percent:+.1f}% against Tahoma's {ref_width:.0f}; the limit is {max_percent}%")
	return problems, (ref_width, ref_unit, ref_height)


def main(argv=None):
	parser = argparse.ArgumentParser(description="Check the UI font's dialog base units against Tahoma's.")
	parser.add_argument("--manifest", type=Path, default=MANIFEST)
	parser.add_argument("--tahoma", type=Path, default=TAHOMA)
	parser.add_argument("--max-percent", type=float, default=5.0, help="the largest width difference from Tahoma, in percent")
	parser.add_argument("--px", type=int, default=11, help="the pixel size: 11 is 8 pt at 96 dpi")
	args = parser.parse_args(argv)
	try:
		manifest = tomllib.loads(args.manifest.read_text())
		paths = [ROOT / font["file"] for font in manifest["font"]]
		problems, (ref_width, ref_unit, ref_height) = check(paths, args.tahoma, args.px, args.max_percent)
		width, unit, height = measure(paths[0], args.px)
	except ImportError:
		print("error: fontTools is needed (pip install --require-hashes -r scripts/requirements-fonts.txt)", file=sys.stderr)
		return 2
	except (OSError, KeyError, Failure) as err:
		print(f"error: {err}", file=sys.stderr)
		return 2
	print(f"Tahoma at {args.px} px: a-zA-Z {ref_width:.0f} px, dialog unit {ref_unit} x {ref_height}")
	print(f"{paths[0].name} at {args.px} px: a-zA-Z {width:.0f} px, dialog unit {unit} x {height}")
	for problem in problems:
		print(f"FAIL {problem}", file=sys.stderr)
	if problems:
		return 1
	print("dialog units: the UI font gives dialogs Tahoma's base units")
	return 0


if __name__ == "__main__":
	sys.exit(main())
