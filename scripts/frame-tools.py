#!/usr/bin/env python3
# Small helpers for looking at captured frames: crop, zoom, diff and a contact strip.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage:
    python3 scripts/frame-tools.py crop  IN OUT X,Y,W,H
    python3 scripts/frame-tools.py zoom  IN OUT N [--region X,Y,W,H]        N times larger, nearest neighbour (pixels stay square)
    python3 scripts/frame-tools.py diff  A B [--region X,Y,W,H] [--tolerance T] [--out MARKED.png]
    python3 scripts/frame-tools.py strip OUT FRAME... [--every K] [--region X,Y,W,H] [--width W] [--columns C]

`diff` prints how many pixels differ and the box around them (`x,y,w,h`, or `none`) and exits 1 when any differ, as `qemu-shots.py
--compare` does; `--out` saves a copy of B with the box drawn. `strip` lays every K-th frame side by side (wrapping after C columns),
each cut to the region and shrunk to W pixels wide, for a contact sheet of a run. Needs Pillow (scripts/requirements-art.txt)."""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


def parse_region(text):
	try:
		x, y, w, h = (int(part) for part in text.split(","))
	except ValueError:
		raise SystemExit(f"frame-tools: a region is X,Y,W,H, not {text!r}")
	if w <= 0 or h <= 0 or x < 0 or y < 0:
		raise SystemExit(f"frame-tools: the region {text} is empty or negative")
	return x, y, w, h


def load(path):
	return Image.open(path).convert("RGB")


def cut(image, region):
	if region is None:
		return image
	x, y, w, h = region
	if x + w > image.width or y + h > image.height:
		raise SystemExit(f"frame-tools: the region {x},{y},{w},{h} is outside the {image.width}x{image.height} frame")
	return image.crop((x, y, x + w, y + h))


def zoom(image, factor):
	return image.resize((image.width * factor, image.height * factor), Image.NEAREST)


def diff(a, b, tolerance=0):
	"""(count, box) of the pixels whose channels differ by more than `tolerance`; box is (x, y, w, h) or None."""
	if a.size != b.size:
		raise SystemExit(f"frame-tools: the frames differ in size, {a.size} and {b.size}")
	# difference() is per channel; take the largest channel so one far-off channel counts
	channels = ImageChops.difference(a, b).split()
	biggest = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
	mask = biggest.point(lambda value: 255 if value > tolerance else 0)
	count = mask.histogram()[255]
	box = mask.getbbox()
	return count, (None if box is None else (box[0], box[1], box[2] - box[0], box[3] - box[1]))


def strip(frames, region, width, columns):
	cells = []
	for frame in frames:
		cell = cut(load(frame), region)
		if width and cell.width != width:
			cell = cell.resize((width, max(1, round(cell.height * width / cell.width))), Image.LANCZOS)
		cells.append(cell)
	columns = min(columns or len(cells), len(cells))
	rows = -(-len(cells) // columns)
	cell_w = max(cell.width for cell in cells)
	cell_h = max(cell.height for cell in cells)
	sheet = Image.new("RGB", (columns * cell_w, rows * cell_h), (24, 24, 24))
	for index, cell in enumerate(cells):
		sheet.paste(cell, ((index % columns) * cell_w, (index // columns) * cell_h))
	return sheet


def main(argv=None):
	parser = argparse.ArgumentParser(description="Crop, zoom, diff and strip frames captured by qemu-shots.py.")
	sub = parser.add_subparsers(dest="command", required=True)
	p = sub.add_parser("crop")
	p.add_argument("infile", type=Path)
	p.add_argument("outfile", type=Path)
	p.add_argument("region")
	p = sub.add_parser("zoom")
	p.add_argument("infile", type=Path)
	p.add_argument("outfile", type=Path)
	p.add_argument("factor", type=int)
	p.add_argument("--region")
	p = sub.add_parser("diff")
	p.add_argument("a", type=Path)
	p.add_argument("b", type=Path)
	p.add_argument("--region")
	p.add_argument("--tolerance", type=int, default=0)
	p.add_argument("--out", type=Path)
	p = sub.add_parser("strip")
	p.add_argument("outfile", type=Path)
	p.add_argument("frames", nargs="+", type=Path)
	p.add_argument("--every", type=int, default=1)
	p.add_argument("--region")
	p.add_argument("--width", type=int, default=0)
	p.add_argument("--columns", type=int, default=0)
	args = parser.parse_args(argv)
	region = parse_region(args.region) if getattr(args, "region", None) else None
	if args.command == "crop":
		cut(load(args.infile), parse_region(args.region)).save(args.outfile)
	elif args.command == "zoom":
		if args.factor < 1:
			raise SystemExit("frame-tools: the zoom factor is 1 or more")
		zoom(cut(load(args.infile), region), args.factor).save(args.outfile)
	elif args.command == "diff":
		a, b = cut(load(args.a), region), cut(load(args.b), region)
		count, box = diff(a, b, args.tolerance)
		print(f"{count} pixels differ, box {'none' if box is None else ','.join(str(n) for n in box)}")
		if args.out and box:
			marked = b.copy()
			ImageDraw.Draw(marked).rectangle((box[0], box[1], box[0] + box[2] - 1, box[1] + box[3] - 1), outline=(255, 0, 255))
			marked.save(args.out)
		return 1 if count else 0
	else:
		if args.every < 1:
			raise SystemExit("frame-tools: --every is 1 or more")
		strip(args.frames[:: args.every], region, args.width, args.columns).save(args.outfile)
	return 0


if __name__ == "__main__":
	sys.exit(main())
