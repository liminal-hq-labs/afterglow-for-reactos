#!/usr/bin/env python3
# Checks the Afterglow boot and shutdown screen layout from the source tree, and the logo resources in a built kernel.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Boot screen layout check (BOOT-1).

    python3 scripts/check-boot-screen.py [--root DIR] [--shots DIR]
    python3 scripts/check-boot-screen.py [--root DIR] --kernel ntoskrnl.exe

Default mode reads ntoskrnl/inbv (logo.h, bootanim.c and the bitmaps in resources/), with no build and no network. It
computes where the boot screen puts each element (the formula of BitBltAligned in bootanim.c) and where the shutdown
screen puts the logo and its message, and fails when something runs off the 640 x 480 screen, the shutdown message
meets the logo, the copyright and the rotating line meet the logo, the progress frame or bar leaves the logo's
index 0 box, or the logo is not the 4 bpp RLE4 bitmap with a 16-colour palette that bootvid expects. Afterglow's own
copyright bitmap (BOOT-19) is checked the same way: it is placed with the right-aligned formula, 22 px in from the
right and 20 px up, and must be on screen, must not meet the logo, the progress frame or bar, the rotating line or
ReactOS's copyright, and must be the same kind of bitmap as the logo with the logo's palette. It also fails when
the bootanim.c lines the layout was derived from are not present, so an upstream change is re-derived on purpose.

--shots DIR writes boot.png and shutdown.png, composited through the logo palette as the VGA DAC shows it (needs
Pillow; the checks do not).

--kernel PATH reads the PE resources of a built ntoskrnl.exe and requires the RT_BITMAP resources 5 (IDB_LOGO_DEFAULT)
and 13 (IDB_SERVER_LOGO) to equal logo.bmp, resource 22 (IDB_COPYRIGHT, ReactOS's own) to equal copyright.bmp and
resource 23 (IDB_AFTERGLOW_COPYRIGHT) to equal afterglow_copyright.bmp, each without its 14-byte file header. While
ntoskrnl/include/resource.h defines AFTERGLOW_XMAS_LOGO (BOOT-24), resource 19 (IDB_LOGO_XMAS) must equal logo_xmas.bmp
too. This also catches a stale incremental build, and a kernel that lost or changed ReactOS's copyright.

The Christmas logo (BOOT-24) is checked in the tree mode as the logo is: the logo's size, 4 bpp RLE4 with a 16-colour palette
that agrees with the logo's at indices 0 and 15 (the copyright bitmaps' only two), and index 0 under the progress frame and
bar. The date window of IsXmasTime() in bootanim.c is one of the anchors.

Standard library only for the checks. Exit codes: 0 ok, 1 a check failed, 2 a usage or read failure.
"""

import argparse
import re
import struct
import sys
from pathlib import Path

SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480

INBV = "ntoskrnl/inbv"
RESOURCES = INBV + "/resources"

# Resource ids from ntoskrnl/inbv/include/resource.h that both logo entries in bootanim.rc use.
LOGO_RESOURCE_IDS = (5, 13)
# The Christmas logo's resource id, carried while resource.h defines the switch.
XMAS_RESOURCE = (19, "logo_xmas.bmp", "IDB_LOGO_XMAS")
XMAS_SWITCH = re.compile(r"^#define\s+AFTERGLOW_XMAS_LOGO\b", re.M)
# The kernel resources checked against a file in resources/: id -> (file, what it is).
KERNEL_RESOURCES = (
	(5, "logo.bmp", "IDB_LOGO_DEFAULT"),
	(13, "logo.bmp", "IDB_SERVER_LOGO"),
	(22, "copyright.bmp", "IDB_COPYRIGHT, ReactOS's own"),
	(23, "afterglow_copyright.bmp", "IDB_AFTERGLOW_COPYRIGHT"),
)

# Lines of bootanim.c the layout was derived from. If one goes missing upstream changed it: re-derive the layout.
BOOTANIM_ANCHORS = (
	("the logo is centred, 34 up", re.compile(r"BitBltAligned\(BootLogo,\s*TRUE,\s*AL_HORIZONTAL_CENTER,\s*AL_VERTICAL_CENTER,\s*0, 0, 0, 34\);")),
	("the progress frame is centred, 118 down", re.compile(r"BitBltAligned\(BootProgress,\s*TRUE,\s*AL_HORIZONTAL_CENTER,\s*AL_VERTICAL_CENTER,\s*0, 118, 0, 0\);")),
	("the copyright is at the bottom left", re.compile(r"BitBltAligned\(BootCopy,\s*TRUE,\s*AL_HORIZONTAL_LEFT,\s*AL_VERTICAL_BOTTOM,\s*22, 0, 0, 20\);")),
	("Afterglow's copyright is at the bottom right", re.compile(r"BitBltAligned\(BootAfterglowCopy,\s*TRUE,\s*AL_HORIZONTAL_RIGHT,\s*AL_VERTICAL_BOTTOM,\s*0, 0, 22, 20\);")),
	("the Christmas window is 20 to 31 December", re.compile(r"return \(\(Time\.Month == 12\) && \(20 <= Time\.Day\) && \(Time\.Day <= 31\)\);")),
	("the Christmas logo is chosen by IsXmasTime()", re.compile(r"SELECT_LOGO_ID\(IDB_LOGO_DEFAULT, IsXmas, IDB_LOGO_XMAS\)")),
	("REACTOS_SKUS is off", re.compile(r"^// #define REACTOS_SKUS$", re.M)),
	("REACTOS_FANCY_BOOT is off", re.compile(r"^// #define REACTOS_FANCY_BOOT$", re.M)),
	("the default bar is the progress bar", re.compile(r"^#define ROT_BAR_DEFAULT_MODE    RB_PROGRESS_BAR$", re.M)),
	("the horizontal centre formula", re.compile(re.escape("(SCREEN_WIDTH - BitmapInfoHeader->biWidth + 1) / 2"))),
	("the right-aligned formula", re.compile(re.escape("MarginLeft - MarginRight + SCREEN_WIDTH - BitmapInfoHeader->biWidth"))),
	("the bottom-aligned formula", re.compile(re.escape("MarginTop - MarginBottom + SCREEN_HEIGHT - BitmapInfoHeader->biHeight"))),
	("the vertical centre formula", re.compile(re.escape("(SCREEN_HEIGHT - BitmapInfoHeader->biHeight + 1) / 2"))),
	("the rotating line is 6 high at the bottom", re.compile(r"VidBufferToScreenBlt\(RotLineBuffer, Index, SCREEN_HEIGHT-6,")),
)


class Failure(Exception):
	"""A check failed; the message says which and with what numbers."""


class Bitmap:
	"""A BMP file reduced to what the checks need: size, palette and the pixel indices (top row first)."""

	def __init__(self, name, data):
		self.name = name
		self.data = data
		if data[:2] != b"BM":
			raise Failure(f"{name}: not a BMP file")
		(self.size, self.width, self.height, self.planes, self.bits, self.compression, _image, _x, _y,
			self.clr_used, _important) = struct.unpack_from("<IiiHHIIiiII", data, 14)
		self.offset = struct.unpack_from("<I", data, 10)[0]
		self.flipped = self.height < 0
		self.height = abs(self.height)
		if self.size != 40:
			raise Failure(f"{name}: biSize is {self.size}, expected 40")

	def palette(self):
		count = self.clr_used or (1 << self.bits)
		start = 14 + self.size
		return [tuple(self.data[start + 4 * i:start + 4 * i + 3][::-1]) for i in range(count)]

	def indices(self):
		"""Rows of palette indices, top row first. Supports 4 bpp, uncompressed or RLE4."""
		if self.bits != 4:
			raise Failure(f"{self.name}: {self.bits} bpp, expected 4")
		pixels = self.data[self.offset:]
		if self.compression == 0:
			stride = ((self.width * 4 + 31) // 32) * 4
			rows = []
			for y in range(self.height):
				row = pixels[y * stride:(y + 1) * stride]
				rows.append([(row[x // 2] >> 4) if x % 2 == 0 else (row[x // 2] & 15) for x in range(self.width)])
		elif self.compression == 2:
			rows = decode_rle4(pixels, self.width, self.height)
		else:
			raise Failure(f"{self.name}: compression {self.compression}, expected 0 or 2")
		if not self.flipped:
			rows.reverse()
		return rows


def decode_rle4(pixels, width, height):
	"""Decode BI_RLE4 into rows, bottom row first (the order of a bottom-up DIB). Unset pixels are index 0."""
	rows = [[0] * width for _ in range(height)]
	x = y = 0
	i = 0
	count = len(pixels)

	def put(value):
		if 0 <= x < width and 0 <= y < height:
			rows[y][x] = value

	while i + 1 < count:
		run, value = pixels[i], pixels[i + 1]
		i += 2
		if run:
			for k in range(run):
				put(value >> 4 if k % 2 == 0 else value & 15)
				x += 1
			continue
		if value == 0:
			x = 0
			y += 1
		elif value == 1:
			break
		elif value == 2:
			if i + 1 >= count:
				break
			x += pixels[i]
			y += pixels[i + 1]
			i += 2
		else:
			nbytes = (value + 1) // 2
			for k in range(value):
				byte = pixels[i + k // 2]
				put(byte >> 4 if k % 2 == 0 else byte & 15)
				x += 1
			i += nbytes + (nbytes & 1)
	return rows


def read_logo_h(root):
	text = (root / INBV / "logo.h").read_text(encoding="utf-8", errors="replace")
	values = {name: int(number) for name, number in re.findall(r"^#define\s+(VID_\w+)\s+(\d+)\b", text, re.M)}
	needed = ("VID_PROGRESS_BAR_LEFT", "VID_PROGRESS_BAR_TOP", "VID_PROGRESS_BAR_WIDTH", "VID_PROGRESS_BAR_HEIGHT",
		"VID_SHUTDOWN_LOGO_LEFT", "VID_SHUTDOWN_LOGO_TOP", "VID_SHUTDOWN_MSG_LEFT", "VID_SHUTDOWN_MSG_TOP")
	missing = [name for name in needed if name not in values]
	if missing:
		raise Failure(f"logo.h: no #define for {', '.join(missing)}")
	return values


def read_bitmaps(root):
	bitmaps = {}
	for name in ("logo", "logo_xmas", "progress", "copyright", "afterglow_copyright", "line", "shutdown"):
		path = root / RESOURCES / f"{name}.bmp"
		try:
			bitmaps[name] = Bitmap(f"{name}.bmp", path.read_bytes())
		except OSError as error:
			raise Failure(f"{path}: {error}") from error
	return bitmaps


def centre(extent, size, margin_a=0, margin_b=0):
	"""BitBltAligned's centring, with 32-bit wrap-around as the kernel's ULONG has it."""
	return (margin_a - margin_b + (extent - size + 1) // 2) & 0xFFFFFFFF


def layout(logo_h, bmp):
	"""Rectangles (x, y, w, h) of every element on both screens."""
	logo, progress, copyright_, line, message = (bmp[n] for n in ("logo", "progress", "copyright", "line", "shutdown"))
	ours = bmp["afterglow_copyright"]
	boot_logo = (centre(SCREEN_WIDTH, logo.width), centre(SCREEN_HEIGHT, logo.height, 0, 34), logo.width, logo.height)
	return {
		"boot logo": boot_logo,
		"progress frame": (centre(SCREEN_WIDTH, progress.width), centre(SCREEN_HEIGHT, progress.height, 118, 0), progress.width, progress.height),
		"progress bar": (logo_h["VID_PROGRESS_BAR_LEFT"], logo_h["VID_PROGRESS_BAR_TOP"], logo_h["VID_PROGRESS_BAR_WIDTH"], logo_h["VID_PROGRESS_BAR_HEIGHT"]),
		"copyright": (22, SCREEN_HEIGHT - copyright_.height - 20, copyright_.width, copyright_.height),
		# BitBltAligned(AL_HORIZONTAL_RIGHT, AL_VERTICAL_BOTTOM, 0, 0, 22, 20) in 32-bit unsigned arithmetic
		"afterglow copyright": ((0 - 22 + SCREEN_WIDTH - ours.width) & 0xFFFFFFFF, (0 - 20 + SCREEN_HEIGHT - ours.height) & 0xFFFFFFFF, ours.width, ours.height),
		"rotating line": (0, SCREEN_HEIGHT - 6, SCREEN_WIDTH, line.height),
		"shutdown logo": (logo_h["VID_SHUTDOWN_LOGO_LEFT"], logo_h["VID_SHUTDOWN_LOGO_TOP"], logo.width, logo.height),
		"shutdown message": (logo_h["VID_SHUTDOWN_MSG_LEFT"], logo_h["VID_SHUTDOWN_MSG_TOP"], message.width, message.height),
	}


def intersects(a, b):
	return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def inside(inner, outer):
	return inner[0] >= outer[0] and inner[1] >= outer[1] and inner[0] + inner[2] <= outer[0] + outer[2] and inner[1] + inner[3] <= outer[1] + outer[3]


def check_tree(root):
	"""Return (messages, failures) for the source tree at root."""
	failures = []
	notes = []

	def need(ok, ok_text, fail_text):
		(notes if ok else failures).append(ok_text if ok else fail_text)

	bootanim = (root / INBV / "bootanim.c").read_text(encoding="utf-8", errors="replace")
	for what, pattern in BOOTANIM_ANCHORS:
		need(pattern.search(bootanim), f"bootanim.c: {what}", f"bootanim.c changed upstream ({what} not found); re-derive the layout")

	logo_h = read_logo_h(root)
	bmp = read_bitmaps(root)
	logo = bmp["logo"]
	need((logo.bits, logo.compression, logo.size, logo.clr_used) == (4, 2, 40, 16),
		"logo.bmp: 4 bpp, BI_RLE4, biSize 40, biClrUsed 16",
		f"logo.bmp: bpp {logo.bits}, compression {logo.compression}, biSize {logo.size}, biClrUsed {logo.clr_used}; expected 4, 2, 40, 16")
	ours = bmp["afterglow_copyright"]
	need((ours.bits, ours.compression, ours.size, ours.clr_used) == (4, 2, 40, 16),
		"afterglow_copyright.bmp: 4 bpp, BI_RLE4, biSize 40, biClrUsed 16",
		f"afterglow_copyright.bmp: bpp {ours.bits}, compression {ours.compression}, biSize {ours.size}, biClrUsed {ours.clr_used}; expected 4, 2, 40, 16")
	need(ours.palette() == logo.palette(), "afterglow_copyright.bmp has the logo's palette (the screen shows every bitmap through it)",
		"afterglow_copyright.bmp's palette differs from the logo's, and the boot screen shows it through the logo's palette")
	xmas = bmp["logo_xmas"]
	need((xmas.bits, xmas.compression, xmas.size, xmas.clr_used, xmas.width, xmas.height) == (4, 2, 40, 16, logo.width, logo.height),
		f"logo_xmas.bmp: the logo's size ({logo.width} x {logo.height}), 4 bpp, BI_RLE4, biSize 40, biClrUsed 16",
		f"logo_xmas.bmp: {xmas.width} x {xmas.height}, bpp {xmas.bits}, compression {xmas.compression}, biSize {xmas.size}, biClrUsed {xmas.clr_used}; expected {logo.width} x {logo.height}, 4, 2, 40, 16")
	need(xmas.palette()[0] == logo.palette()[0] and xmas.palette()[15] == logo.palette()[15],
		"logo_xmas.bmp agrees with the logo at palette indices 0 and 15 (the copyright bitmaps' two)",
		"logo_xmas.bmp's palette differs from the logo's at index 0 or 15, which both copyright bitmaps and the progress fill are drawn with")
	rects = layout(logo_h, bmp)
	screen = (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
	for name, rect in rects.items():
		need(inside(rect, screen), f"{name} {rect} is on screen", f"{name} {rect} runs off the {SCREEN_WIDTH} x {SCREEN_HEIGHT} screen")

	boot_logo = rects["boot logo"]
	for name in ("copyright", "rotating line"):
		need(not intersects(rects[name], boot_logo), f"{name} does not meet the boot logo",
			f"{name} {rects[name]} overlaps the boot logo {boot_logo}")
	for other in ("boot logo", "progress frame", "progress bar", "rotating line", "copyright"):
		need(not intersects(rects["afterglow copyright"], rects[other]), f"afterglow copyright does not meet the {other}",
			f"afterglow copyright {rects['afterglow copyright']} overlaps the {other} {rects[other]}")
	need(not intersects(rects["shutdown message"], rects["shutdown logo"]), "the shutdown message does not meet the shutdown logo",
		f"shutdown message {rects['shutdown message']} intersects logo {rects['shutdown logo']}")
	need(rects["shutdown logo"][:2] == boot_logo[:2], "the shutdown logo sits where the boot logo does",
		f"the shutdown logo is at {rects['shutdown logo'][:2]}, the boot logo at {boot_logo[:2]}")
	gap = rects["shutdown message"][1] - (rects["shutdown logo"][1] + logo.height)
	need(gap == 16, "the shutdown message is 16 px below the logo", f"the shutdown message is {gap} px below the logo, expected 16")
	message_centre = (SCREEN_WIDTH - rects["shutdown message"][2]) / 2
	need(abs(rects["shutdown message"][0] - message_centre) <= 1, "the shutdown message is centred",
		f"the shutdown message is at {rects['shutdown message'][0]}, the centre is {message_centre}")

	# The frame and the bar are drawn over the logo with stock indices; the logo must hold index 0 under them.
	for picture, bitmap in (("logo", logo), ("logo_xmas", xmas)):
		if (bitmap.width, bitmap.height) != (logo.width, logo.height):
			continue  # its size was reported above
		rows = bitmap.indices()
		_check_box(rects, boot_logo, picture, rows, logo, need, failures)
	return notes, failures, rects


def _check_box(rects, boot_logo, picture, rows, logo, need, failures):
	"""The progress frame and bar must lie on index 0 of the given logo's rows."""
	for name in ("progress frame", "progress bar"):
		x0, y0 = rects[name][0] - boot_logo[0], rects[name][1] - boot_logo[1]
		in_logo = 0 <= x0 and 0 <= y0 and x0 + rects[name][2] <= logo.width and y0 + rects[name][3] <= logo.height
		if not in_logo:
			failures.append(f"{name} {rects[name]} is not inside the boot logo {boot_logo}")
			continue
		stray = sorted({rows[y][x] for y in range(y0, y0 + rects[name][3]) for x in range(x0, x0 + rects[name][2])} - {0})
		need(not stray, f"{name} lies on index 0 of {picture}.bmp (logo-local {x0}, {y0})",
			f"{name} covers {picture}.bmp indices {stray} at logo-local {x0}, {y0}; the logo must be index 0 there")


def shown(value):
	"""A channel value as the VGA DAC (6 bits) shows it after bootvid's shift."""
	top = value >> 2
	return (top << 2) | (3 if top & 1 else 0)


def write_shots(root, directory):
	try:
		from PIL import Image
	except ImportError as error:
		raise Failure("--shots needs Pillow") from error
	logo_h = read_logo_h(root)
	bmp = read_bitmaps(root)
	rects = layout(logo_h, bmp)
	palette = [tuple(shown(c) for c in colour) for colour in bmp["logo"].palette()]
	directory.mkdir(parents=True, exist_ok=True)

	def draw(order):
		image = Image.new("RGB", (SCREEN_WIDTH, SCREEN_HEIGHT), palette[0])
		for key, name in order:
			rows = bmp[name].indices()
			x0, y0 = rects[key][0], rects[key][1]
			for y, row in enumerate(rows):
				for x, index in enumerate(row):
					if 0 <= x0 + x < SCREEN_WIDTH and 0 <= y0 + y < SCREEN_HEIGHT:
						image.putpixel((x0 + x, y0 + y), palette[index])
		return image

	draw([("boot logo", "logo"), ("progress frame", "progress"), ("copyright", "copyright"), ("afterglow copyright", "afterglow_copyright"), ("rotating line", "line")]).save(directory / "boot.png")
	# The message is drawn first and the logo second, as bootanim.c does.
	draw([("shutdown message", "shutdown"), ("shutdown logo", "logo")]).save(directory / "shutdown.png")


def read_pe_bitmap(data, resource_id):
	"""Return the bytes of the RT_BITMAP resource with the given numeric id (first language), from a PE image."""
	if data[:2] != b"MZ":
		raise Failure("not a PE file (no MZ header)")
	pe = struct.unpack_from("<I", data, 0x3C)[0]
	if data[pe:pe + 4] != b"PE\0\0":
		raise Failure("not a PE file (no PE signature)")
	section_count, = struct.unpack_from("<H", data, pe + 6)
	optional_size, = struct.unpack_from("<H", data, pe + 20)
	optional = pe + 24
	magic, = struct.unpack_from("<H", data, optional)
	directory_base = optional + (96 if magic == 0x10B else 112)
	rsrc_rva, rsrc_size = struct.unpack_from("<II", data, directory_base + 2 * 8)
	if not rsrc_rva:
		raise Failure("the PE file has no resource directory")
	sections = []
	table = optional + optional_size
	for n in range(section_count):
		_name, virtual_size, virtual_address, raw_size, raw_pointer = struct.unpack_from("<8sIIII", data, table + 40 * n)
		sections.append((virtual_address, max(virtual_size, raw_size), raw_pointer))

	def to_offset(rva):
		for virtual_address, size, raw_pointer in sections:
			if virtual_address <= rva < virtual_address + size:
				return raw_pointer + rva - virtual_address
		raise Failure(f"RVA {rva:#x} is in no section")

	base = to_offset(rsrc_rva)

	def entries(offset):
		named, ids = struct.unpack_from("<HH", data, base + offset + 12)
		for n in range(named + ids):
			name, target = struct.unpack_from("<II", data, base + offset + 16 + 8 * n)
			yield name, target

	def find(offset, wanted):
		for name, target in entries(offset):
			if not name & 0x80000000 and name == wanted:
				if not target & 0x80000000:
					raise Failure(f"resource {wanted}: expected a sub-directory")
				return target & 0x7FFFFFFF
		raise Failure(f"resource id {wanted} not found")

	type_dir = find(0, 2)
	name_dir = find(type_dir, resource_id)
	language = next(iter(entries(name_dir)), None)
	if language is None or language[1] & 0x80000000:
		raise Failure(f"RT_BITMAP {resource_id}: no language entry")
	rva, size = struct.unpack_from("<II", data, base + language[1])
	start = to_offset(rva)
	return data[start:start + size]


def check_kernel(root, kernel):
	data = Path(kernel).read_bytes()
	notes, failures = [], []
	resources = KERNEL_RESOURCES
	header = root / "ntoskrnl/include/resource.h"
	if header.is_file() and XMAS_SWITCH.search(header.read_text(encoding="utf-8", errors="replace")):
		resources = KERNEL_RESOURCES + (XMAS_RESOURCE,)
	for resource_id, file_name, what in resources:
		expected = (root / RESOURCES / file_name).read_bytes()[14:]
		try:
			found = read_pe_bitmap(data, resource_id)
		except Failure as error:
			failures.append(f"{kernel}: RT_BITMAP {resource_id} ({what}): {error}")
			continue
		if found == expected:
			notes.append(f"RT_BITMAP {resource_id} ({what}) equals {file_name} ({len(found)} bytes)")
		else:
			failures.append(f"{kernel}: RT_BITMAP {resource_id} ({what}) is {len(found)} bytes and differs from {file_name} ({len(expected)} bytes); stale build?")
	return notes, failures


def main(argv=None):
	parser = argparse.ArgumentParser(description="Check the boot and shutdown screen layout, and the logo in a built kernel.")
	parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="the repository to read (default: this one)")
	parser.add_argument("--shots", type=Path, metavar="DIR", help="write boot.png and shutdown.png here (needs Pillow)")
	parser.add_argument("--kernel", type=Path, metavar="PATH", help="check the logo resources in a built ntoskrnl.exe instead of the layout")
	args = parser.parse_args(argv)
	try:
		if args.kernel:
			notes, failures = check_kernel(args.root, args.kernel)
		else:
			notes, failures, _rects = check_tree(args.root)
			if args.shots and not failures:
				write_shots(args.root, args.shots)
	except (Failure, OSError, struct.error) as error:
		print(f"check-boot-screen: {error}", file=sys.stderr)
		return 2
	for note in notes:
		print(f"ok: {note}")
	for failure in failures:
		print(f"FAIL: {failure}", file=sys.stderr)
	return 1 if failures else 0


if __name__ == "__main__":
	sys.exit(main())
