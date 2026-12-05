#!/usr/bin/env python3
# Tests for scripts/check-boot-frames.py with synthetic frames and the fake QEMU: the check types, stage selection, stock blue, update.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (needs Pillow, as sync-art does)."""

import importlib.util
import io
import json
import stat
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

try:
	from PIL import Image, ImageDraw
except ImportError:
	Image = None

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def load(name, path):
	spec = importlib.util.spec_from_file_location(name, path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


SPEC_TEXT = """
[run]
keys = "1:ret"
at = "0.2"
until = 1
change = 3000
poll = 0.2
min_gap = 0
max_frames = 150

[stock_blue]
colour = [58, 110, 165]
tolerance = 6
max_fraction = 0.01

[first_paint]
size = [1024, 768]
colour = [9, 14, 42]
tolerance = 6
min = 0.85
black_tolerance = 4
min_painted = 0.01

[[stage]]
id = "menu"
what = "a menu"
size = [100, 50]

[[stage.check]]
type = "fraction"
what = "brown bar"
region = [0, 10, 100, 10]
colour = [168, 87, 0]
tolerance = 8
min = 0.5
max = 0.9

[[stage.check]]
type = "extent"
what = "bar width"
region = [0, 10, 100, 10]
colour = [168, 87, 0]
tolerance = 8
expect = [0, 59]
slack = 2

[[stage.check]]
type = "count"
what = "title rows"
region = [5, 0, 1, 50]
colour = [0, 0, 200]
tolerance = 5
expect = 3
slack = 1

[[stage.check]]
type = "mean"
what = "corner is dark"
region = [90, 40, 10, 10]
expect = [0, 0, 0]
tolerance = 5

[[stage]]
id = "desk"
what = "a desktop"
size = [1024, 768]

[[stage.check]]
type = "fraction"
what = "no dialog grey"
region = [0, 0, 1024, 768]
colour = [212, 208, 200]
tolerance = 6
min = 0.0
max = 0.01
"""


DUSK = (9, 14, 42)
STOCK = (58, 110, 165)


def half(painted, size=(1024, 768)):
	"""A desktop-size frame painted from the top down: the top half in `painted`, the rest still black."""
	image = Image.new("RGB", size, (0, 0, 0))
	ImageDraw.Draw(image).rectangle((0, 0, size[0] - 1, size[1] // 2 - 1), fill=painted)
	return image


def menu_frame(bar_to=60):
	image = Image.new("RGB", (100, 50), (0, 0, 0))
	draw = ImageDraw.Draw(image)
	draw.rectangle((0, 10, bar_to - 1, 19), fill=(168, 87, 0))
	draw.rectangle((5, 20, 5, 22), fill=(0, 0, 200))
	return image


@unittest.skipIf(Image is None, "Pillow is not installed")
class CheckTests(unittest.TestCase):
	def setUp(self):
		self.tool = load("check_boot_frames", ROOT / "scripts" / "check-boot-frames.py")
		self.spec = tomllib.loads(SPEC_TEXT)

	def evaluate(self, *frames):
		return self.tool.evaluate(self.spec, [(f"f{i}", image) for i, image in enumerate(frames)])

	def stage(self, report, name):
		return next(stage for stage in report["stages"] if stage["id"] == name)

	def test_a_matching_frame_passes_its_stage(self):
		report = self.evaluate(menu_frame())
		self.assertTrue(self.stage(report, "menu")["passed"])
		self.assertEqual(self.stage(report, "menu")["frame"], "f0")

	def test_the_bar_edge_is_found_within_the_slack(self):
		self.assertTrue(self.stage(self.evaluate(menu_frame(61)), "menu")["passed"])
		failed = self.stage(self.evaluate(menu_frame(75)), "menu")
		self.assertFalse(failed["passed"])
		self.assertEqual([c["what"] for c in failed["checks"] if not c["ok"]], ["bar width"])

	def test_a_stage_passes_when_any_frame_of_its_size_does(self):
		wrong = Image.new("RGB", (100, 50), (0, 0, 0))
		report = self.evaluate(wrong, menu_frame(), wrong)
		self.assertTrue(self.stage(report, "menu")["passed"])
		self.assertEqual(self.stage(report, "menu")["frame"], "f1")

	def test_no_frame_of_the_size_is_a_failure_that_says_so(self):
		stage = self.stage(self.evaluate(menu_frame()), "desk")
		self.assertFalse(stage["passed"])
		self.assertIn("no frame of this size", stage["checks"][0]["text"])

	def test_stock_blue_in_a_large_frame_fails_the_run(self):
		desktop = Image.new("RGB", (1024, 768), (58, 110, 165))
		report = self.evaluate(menu_frame(), desktop)
		self.assertFalse(report["passed"])
		self.assertEqual([item["frame"] for item in report["stock_blue"]], ["f1"])
		# small frames (the text-mode menu, the logo) are not looked at for it
		small = Image.new("RGB", (640, 480), (58, 110, 165))
		self.assertEqual(self.evaluate(small)["stock_blue"], [])

	def test_stock_blue_before_the_welcome_page_now_fails(self):
		"""The inverse of CI-28's rule: the first paint is looked at like every other frame."""
		cold = half(STOCK)
		frames = [("menu", menu_frame()), ("cold", cold), ("calm", Image.new("RGB", (1024, 768), DUSK))]
		report = self.tool.evaluate(self.spec, frames)
		self.assertFalse(report["passed"])
		self.assertEqual([item["frame"] for item in report["stock_blue"]], ["cold"])
		self.assertNotIn("from_stage", self.spec["stock_blue"])

	def test_a_half_stock_blue_first_frame_fails_the_first_paint_rule(self):
		report = self.evaluate(half(STOCK), Image.new("RGB", (1024, 768), DUSK))
		paint = report["first_paint"]
		self.assertFalse(paint["ok"])
		self.assertEqual((paint["frame"], paint["fraction"]), ("f0", 0.0))
		self.assertFalse(report["passed"])

	def test_a_half_dusk_first_frame_passes_the_first_paint_rule(self):
		paint = self.evaluate(half(DUSK))["first_paint"]
		self.assertTrue(paint["ok"], paint["text"])
		self.assertEqual(paint["fraction"], 1.0)
		self.assertEqual(paint["painted"], 0.5)

	def test_the_first_paint_rule_skips_black_frames_and_other_sizes(self):
		black = Image.new("RGB", (1024, 768), (0, 0, 0))
		logo = Image.new("RGB", (640, 480), STOCK)
		report = self.evaluate(logo, black, half(DUSK), Image.new("RGB", (1024, 768), STOCK))
		self.assertEqual(report["first_paint"]["frame"], "f2", "the first frame of the size with anything painted decides")
		self.assertTrue(report["first_paint"]["ok"])
		self.assertEqual([item["frame"] for item in report["stock_blue"]], ["f3"], "stock blue later still fails the run")
		none = self.evaluate(logo, black)["first_paint"]
		self.assertFalse(none["ok"])
		self.assertIn("no 1024x768 frame with painted pixels", none["text"])

	def test_a_frame_caught_late_with_the_please_wait_box_still_passes(self):
		image = Image.new("RGB", (1024, 768), DUSK)
		ImageDraw.Draw(image).rectangle((300, 300, 700, 460), fill=(212, 208, 200))  # about 8% of the frame
		self.assertTrue(self.evaluate(image)["first_paint"]["ok"])

	def test_a_dialog_grey_desktop_fails_the_absence_check(self):
		grey = Image.new("RGB", (1024, 768), (212, 208, 200))
		self.assertFalse(self.stage(self.evaluate(grey), "desk")["passed"])
		self.assertTrue(self.stage(self.evaluate(Image.new("RGB", (1024, 768), DUSK)), "desk")["passed"])

	def test_flat_works_with_the_older_pillow_api(self):
		class Older:  # Pillow 10, as Ubuntu 24.04 ships it, has getdata and no get_flattened_data
			def __init__(self, image):
				self.image = image

			def convert(self, mode):
				return self

			def getdata(self):
				return self.image.getdata()

		self.assertEqual(self.tool.flat(Older(Image.new("RGB", (2, 2), (1, 2, 3)))), [(1, 2, 3)] * 4)

	def test_measure_edge_cases(self):
		check = {"type": "extent", "region": [0, 0, 10, 10], "expect": [0, 0], "slack": 0}
		self.assertIsNone(self.tool.measure(check, Image.new("RGB", (10, 10), (0, 0, 0))))
		self.assertEqual(self.tool.verdict(check, None)[0], False)
		with self.assertRaises(self.tool.InputError):
			self.tool.measure(dict(check, region=[5, 5, 20, 20]), Image.new("RGB", (10, 10)))


@unittest.skipIf(Image is None, "Pillow is not installed")
class UpdateAndRunTests(unittest.TestCase):
	def setUp(self):
		self.tool = load("check_boot_frames_b", ROOT / "scripts" / "check-boot-frames.py")
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		self.root = Path(self.tmp.name)
		self.expect = self.root / "expect.toml"
		self.expect.write_text(SPEC_TEXT)

	def frames_dir(self, *images):
		folder = self.root / "frames"
		folder.mkdir(exist_ok=True)
		entries = []
		for index, image in enumerate(images):
			image.save(folder / f"f{index}.png")
			entries.append({"file": f"f{index}.png", "width": image.width, "height": image.height})
		(folder / "manifest.json").write_text(json.dumps({"frames": entries, "status": "ok", "kvm_used": True}))
		return folder

	def run_tool(self, *argv):
		with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
			code = self.tool.main(["--expect", str(self.expect), *argv])
		return code, out.getvalue(), err.getvalue()

	def test_check_writes_a_report_and_exits_by_the_result(self):
		folder = self.frames_dir(menu_frame(), Image.new("RGB", (1024, 768), DUSK))
		code, out, _ = self.run_tool("check", "--frames", str(folder))
		self.assertEqual(code, 0, out)
		self.assertTrue(json.loads((folder / "report.json").read_text())["passed"])
		folder = self.frames_dir(menu_frame(80), Image.new("RGB", (1024, 768), DUSK))
		self.assertEqual(self.run_tool("check", "--frames", str(folder))[0], 1)

	def test_update_shows_the_changes_and_writes_them_only_on_request(self):
		folder = self.frames_dir(menu_frame(80), Image.new("RGB", (1024, 768), DUSK))
		before = self.expect.read_text()
		code, out, _ = self.run_tool("update", "--frames", str(folder))
		self.assertEqual(code, 0)
		self.assertIn("expect = [0, 59]  ->  expect = [0, 79]", out)
		self.assertEqual(self.expect.read_text(), before)
		self.run_tool("update", "--frames", str(folder), "--write")
		after = self.expect.read_text()
		self.assertIn("expect = [0, 79]", after)
		self.assertIn("[[stage.check]]", after)
		self.assertEqual(self.run_tool("check", "--frames", str(folder))[0], 0, "the refreshed numbers pass")
		self.assertIn("min = 0.5\nmax = 0.9", after, "numbers still inside their bounds are left alone")

	def test_the_shipped_expectations_are_well_formed(self):
		spec = tomllib.loads((ROOT / "assets" / "afterglow" / "boot-frames.toml").read_text())
		self.assertEqual([stage["id"] for stage in spec["stage"]], ["menu", "logo", "welcome", "desktop"])
		self.assertNotIn("from_stage", spec["stock_blue"], "CI-29: stock blue is checked from the first paint")
		self.assertEqual(spec["first_paint"]["colour"], [9, 14, 42], "Dusk, the machine's colours")
		self.assertEqual(spec["first_paint"]["size"], [1024, 768])
		self.assertLessEqual(spec["run"]["poll"], 0.2)
		self.assertLessEqual(spec["run"]["min_gap"], 0.2)
		self.assertGreaterEqual(spec["run"]["max_frames"], 150)
		rtc = spec["run"]["rtc"]
		self.assertRegex(rtc, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
		self.assertFalse(rtc[5:7] == "12" and 20 <= int(rtc[8:10]) <= 31, "the Christmas logo's window would change the expected logo")
		for stage in spec["stage"]:
			for check in stage["check"]:
				self.assertIn(check["type"], ("fraction", "count", "mean", "extent"))
				x, y, w, h = check["region"]
				self.assertLessEqual(x + w, stage["size"][0], check["what"])
				self.assertLessEqual(y + h, stage["size"][1], check["what"])

	def test_run_refuses_to_boot_without_kvm_and_reports_a_failed_capture(self):
		source = load("test_qemu_shots_for_boot_frames", HERE / "test_qemu_shots.py").FAKE_QEMU
		fake = self.root / "fake-qemu"
		fake.write_text(source)
		fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
		iso = self.root / "a.iso"
		iso.write_bytes(b"iso")
		common = ["run", "--iso", str(iso), "--out", str(self.root / "out"), "--qemu", str(fake), "--lock", str(self.root / "lock")]
		code, _, err = self.run_tool(*common)
		self.assertEqual(code, 1)
		self.assertIn("without KVM", err)
		# with TCG allowed the fake's 8x4 frames match no stage, so the check fails by its own result
		code, out, _ = self.run_tool(*common, "--allow-tcg")
		self.assertEqual(code, 1)
		self.assertIn("no frame of this size", out)


if __name__ == "__main__":
	unittest.main()
