#!/usr/bin/env python3
# Makes the "Afterglow UI" fonts from the pinned Selawik release, or checks that the committed ones are what that release gives.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage:
    python3 scripts/build-ui-font.py --check                         the committed files equal the sums in assets/afterglow/fonts.toml
    python3 scripts/build-ui-font.py --fetch DIR                     download Selawik_Release.zip into DIR and check its SHA-256
    python3 scripts/build-ui-font.py --zip ZIP --check               also rebuild the three fonts from ZIP and require them to be the committed files
    python3 scripts/build-ui-font.py --zip ZIP --write               rebuild them and write the files (then put the new sums in fonts.toml)

The recipe (SHELL-80), from `assets/afterglow/fonts.toml`: take Selawik's Regular, Semibold and Bold from the pinned zip (each member's
SHA-256 is checked), scale the outlines 12/11 by setting `unitsPerEm` to `round(UPM * 11 / 12)` (the glyphs, the metrics and the kerning all
grow by the same 1.0911, so the letters look like Segoe UI at 9 pt), condense every x coordinate, advance and kerning value by 9/10 and set the
line height to 13 px at 8 pt, so that the dialog base units come out as Tahoma's 6 x 13 and a dialog laid out in "8 pt" units keeps its stock
proportions (SHELL-89), rename the family to "Afterglow UI" in
the `name` table (IDs 1, 2, 3, 4, 6, 16 and 17; the Reserved Font Name "Selawik" stays out of every name), add the modification notice to
the copyright, drop the trademark line and the digital signature (which no longer fits the file), and fix the timestamps. The result is
the same bytes on any machine with the same fontTools (`scripts/requirements-fonts.txt`). The plain `--check` needs only the standard
library. Exit codes: 0 fine, 1 a check failed, 2 a usage or read failure."""

import argparse
import hashlib
import io
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "assets" / "afterglow" / "fonts.toml"


class Failure(Exception):
	pass


def sha256(data):
	return hashlib.sha256(data).hexdigest()


def load_manifest(path=MANIFEST):
	return tomllib.loads(Path(path).read_text())


def names_for(family, style):
	"""The name-table entries of one style: Windows' family and style linking, so a Semibold is its own family under 'Afterglow UI'."""
	full = family if style == "Regular" else f"{family} {style}"
	if style in ("Regular", "Bold"):
		return {1: family, 2: style, 4: full, 16: None, 17: None}, f"{family.replace(' ', '')}-{style}"
	return {1: full, 2: "Regular", 4: full, 16: family, 17: style}, f"{family.replace(' ', '')}-{style}"


def condense(font, numerator, denominator):
	"""Scales everything horizontal by numerator / denominator: outlines, composite offsets, advances, side bearings, kerning and anchors."""
	k = numerator / denominator
	glyf, hmtx = font["glyf"], font["hmtx"]
	for name in font.getGlyphOrder():
		glyph = glyf[name]
		advance, _ = hmtx[name]
		if glyph.isComposite():
			for component in glyph.components:
				component.x = round(component.x * k)
		elif glyph.numberOfContours > 0:
			glyph.coordinates.scale((k, 1))
		glyph.recalcBounds(glyf)
		hmtx[name] = (round(advance * k), glyph.xMin if glyph.numberOfContours else 0)
	font["OS/2"].xAvgCharWidth = round(font["OS/2"].xAvgCharWidth * k)
	if "GPOS" in font:
		seen = set()

		def walk(node):
			if id(node) in seen:
				return
			seen.add(id(node))
			if isinstance(node, (list, tuple)):
				for item in node:
					walk(item)
			elif hasattr(node, "__dict__"):
				for attribute, value in list(node.__dict__.items()):
					if attribute in ("XAdvance", "XPlacement", "XCoordinate") and isinstance(value, int):
						setattr(node, attribute, round(value * k))
					else:
						walk(value)

		walk(font["GPOS"].table)


def set_line_height(font, ascent_px, descent_px, at_px):
	"""Sets the ascent and descent that GDI reads (usWinAscent and usWinDescent) and the matching hhea and typographic values, so that tmHeight at at_px is their sum."""
	upm = font["head"].unitsPerEm
	ascent, descent = round(upm * ascent_px / at_px), round(upm * descent_px / at_px)
	os2, hhea = font["OS/2"], font["hhea"]
	os2.usWinAscent, os2.usWinDescent = ascent, descent
	os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ascent, -descent, 0
	hhea.ascent, hhea.descent, hhea.lineGap = ascent, -descent, 0


def build_font(data, spec, recipe, version):
	"""The bytes of one Afterglow UI style made from the bytes of one Selawik style."""
	from fontTools.ttLib import TTFont

	font = TTFont(io.BytesIO(data), recalcTimestamp=False)
	family, style = recipe["family"], spec["style"]
	upm = font["head"].unitsPerEm
	font["head"].unitsPerEm = round(upm * recipe["scale_denominator"] / recipe["scale_numerator"])
	font["head"].created = font["head"].modified = recipe["timestamp"]
	condense(font, recipe["condense_numerator"], recipe["condense_denominator"])
	set_line_height(font, recipe["ascent_px"], recipe["descent_px"], recipe["metrics_px"])
	if "DSIG" in font:
		del font["DSIG"]
	table = font["name"]
	original = table.getName(0, 3, 1, 0x409).toUnicode()
	entries, postscript = names_for(family, style)
	table.names = [entry for entry in table.names if entry.platformID == 3 and entry.nameID not in (1, 2, 3, 4, 6, 7, 16, 17)]
	for name_id, text in entries.items():
		if text is not None:
			table.setName(text, name_id, 3, 1, 0x409)
	table.setName(f"{family} {style};{version}", 3, 3, 1, 0x409)
	table.setName(postscript, 6, 3, 1, 0x409)
	table.setName(f"{original} {recipe['notice']}", 0, 3, 1, 0x409)
	table.names.sort(key=lambda entry: (entry.platformID, entry.platEncID, entry.langID, entry.nameID))
	out = io.BytesIO()
	font.save(out, reorderTables=True)
	return out.getvalue()


def fetch(directory, manifest):
	url, want = manifest["source"]["url"], manifest["source"]["zip_sha256"]
	directory.mkdir(parents=True, exist_ok=True)
	with urllib.request.urlopen(url, timeout=60) as response:
		data = response.read()
	if sha256(data) != want:
		raise Failure(f"{url} is {sha256(data)}, not the pinned {want}")
	target = directory / "Selawik_Release.zip"
	target.write_bytes(data)
	print(f"fetched {target} ({len(data)} bytes, sha256 ok)")
	return target


def rebuild(zip_path, manifest):
	"""{file path: bytes} of every font, from the zip, after checking the zip and each member against the pins."""
	data = Path(zip_path).read_bytes()
	if sha256(data) != manifest["source"]["zip_sha256"]:
		raise Failure(f"{zip_path} is {sha256(data)}, not the pinned release {manifest['source']['zip_sha256']}")
	built = {}
	with zipfile.ZipFile(io.BytesIO(data)) as archive:
		for spec in manifest["font"]:
			member = archive.read(spec["member"])
			if sha256(member) != spec["member_sha256"]:
				raise Failure(f"{spec['member']} in the zip is {sha256(member)}, not the pinned {spec['member_sha256']}")
			built[spec["file"]] = build_font(member, spec, manifest["recipe"], manifest["source"]["version"])
	return built


def check_committed(manifest):
	problems = []
	for spec in manifest["font"]:
		path = ROOT / spec["file"]
		if not path.is_file():
			problems.append(f"{spec['file']} is missing")
			continue
		data = path.read_bytes()
		if sha256(data) != spec["sha256"] or len(data) != spec["bytes"]:
			problems.append(f"{spec['file']} is {sha256(data)} ({len(data)} bytes); fonts.toml pins {spec['sha256']} ({spec['bytes']} bytes)")
	licence = ROOT / "media" / "fonts" / "doc" / "AfterglowUI" / "OFL.txt"
	if not licence.is_file() or "SIL OPEN FONT LICENSE Version 1.1" not in licence.read_text():
		problems.append("media/fonts/doc/AfterglowUI/OFL.txt is missing or is not the OFL 1.1")
	return problems


def main(argv=None):
	parser = argparse.ArgumentParser(description="Make or check the Afterglow UI fonts.")
	parser.add_argument("--manifest", type=Path, default=MANIFEST)
	parser.add_argument("--fetch", type=Path, metavar="DIR", help="download the pinned Selawik release into DIR")
	parser.add_argument("--zip", type=Path, help="the pinned Selawik_Release.zip, for --check and --write")
	parser.add_argument("--check", action="store_true")
	parser.add_argument("--write", action="store_true", help="write the rebuilt fonts to their paths (needs --zip)")
	args = parser.parse_args(argv)
	try:
		manifest = load_manifest(args.manifest)
		if args.fetch:
			fetch(args.fetch, manifest)
			return 0
		if args.write:
			if not args.zip:
				raise Failure("--write needs --zip")
			for path, data in rebuild(args.zip, manifest).items():
				(ROOT / path).write_bytes(data)
				print(f"{path}: {len(data)} bytes, sha256 {sha256(data)}")
			return 0
		if not args.check:
			parser.print_usage()
			return 2
		problems = check_committed(manifest)
		if args.zip:
			for path, data in rebuild(args.zip, manifest).items():
				committed = ROOT / path
				if not committed.is_file() or committed.read_bytes() != data:
					problems.append(f"{path} is not what the pinned release gives (rebuilt sha256 {sha256(data)})")
		for problem in problems:
			print(f"FAIL {problem}", file=sys.stderr)
		if problems:
			return 1
		print("fonts: " + ("the committed files equal a rebuild from the pinned release" if args.zip else "the committed files equal their pins"))
		return 0
	except Failure as err:
		print(f"error: {err}", file=sys.stderr)
		return 1
	except OSError as err:
		print(f"error: {err}", file=sys.stderr)
		return 2


if __name__ == "__main__":
	sys.exit(main())
