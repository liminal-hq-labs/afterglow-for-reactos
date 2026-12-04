#!/usr/bin/env python3
# Tests for the text-mode Setup palette in drivers/setup/blue/blue.c: the attribute registers and the contrast of the colours Setup draws.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only).

The test reads the two tables out of the C source. `VidpMode3Regs` sends each attribute register to a DAC entry, and
`DefaultPalette[]` programs DAC entries 0 to 15, so a palette is only honoured when the registers are the identity.
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
BLUE = REPO / "drivers" / "setup" / "blue" / "blue.c"

# The 16 attribute registers must read their own DAC entry; the five that follow are the mode's unchanged tail.
ATTRIBUTE_TAIL = [0x0C, 0x00, 0x0F, 0x08, 0x00]

# Index in the VGA palette of the names Setup draws with: 0 black, 1 blue (background), 4 red, 7 light grey (text and
# bars), 14 yellow (progress) and 15 white (highlight).
TEXT_PAIRS = (
	("body text", 7, 1),
	("highlighted text", 15, 1),
	("status bar", 0, 7),
	("bar label", 1, 7),
	("error on a box", 4, 7),
)
BAR_PAIRS = (
	("progress bar", 14, 1),
	("reboot countdown bar", 4, 1),
)


def numbers(block):
	return [int(value, 16) if value.lower().startswith("0x") else int(value) for value in re.findall(r"0[xX][0-9A-Fa-f]+|\d+", block)]


def table(source, opening):
	"""The body of the brace group that follows `opening`, comments removed."""
	start = source.index(opening)
	body = source[source.index("{", start):]
	depth = 0
	for position, char in enumerate(body):
		depth += char == "{"
		depth -= char == "}"
		if depth == 0:
			text = body[: position + 1]
			return re.sub(r"/\*.*?\*/", "", text, flags=re.S)
	raise ValueError(f"unterminated table after {opening}")


def attribute_registers(source):
	regs = table(source, "VidpMode3Regs =")
	# The second brace group inside the structure is the attribute controller's.
	groups = re.findall(r"\{([^{}]*)\}", regs)
	return numbers(groups[1])


def palette(source):
	values = numbers(table(source, "DefaultPalette[] ="))
	return [tuple(values[index:index + 3]) for index in range(0, len(values), 3)]


def shown(colour):
	"""What the six-bit DAC displays for an eight-bit value the driver shifts right by two."""
	result = []
	for value in colour:
		dac = value >> 2
		result.append((dac << 2) | (3 if dac & 1 else 0))
	return tuple(result)


def luminance(colour):
	def channel(value):
		value /= 255
		return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
	red, green, blue = (channel(value) for value in colour)
	return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first, second):
	light, dark = sorted((luminance(first), luminance(second)), reverse=True)
	return (light + 0.05) / (dark + 0.05)


class TextModePalette(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		source = BLUE.read_text(encoding="utf-8")
		cls.attributes = attribute_registers(source)
		cls.palette = palette(source)

	def test_attribute_registers_are_the_identity(self):
		self.assertEqual(len(self.attributes), 21)
		self.assertEqual(self.attributes, list(range(16)) + ATTRIBUTE_TAIL)

	def test_sixteen_entries(self):
		self.assertEqual(len(self.palette), 16)
		for entry in self.palette:
			self.assertTrue(all(0 <= value <= 255 for value in entry))

	def check_pairs(self, pairs, minimum):
		for use, foreground, background in pairs:
			ratio = contrast(shown(self.palette[foreground]), shown(self.palette[background]))
			self.assertGreaterEqual(ratio, minimum, f"{use}: {ratio:.2f}:1 is below {minimum}:1")

	def test_text_contrast(self):
		self.check_pairs(TEXT_PAIRS, 4.5)

	def test_bar_contrast(self):
		self.check_pairs(BAR_PAIRS, 3.0)


if __name__ == "__main__":
	unittest.main()
