#!/usr/bin/env python3
# Tests for scripts/qemu-shots.py: argument parsing, PPM and PNG handling, pixel counting, the lock and a full run against a fake QEMU.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Run as `python3 -m unittest discover -s scripts/tests` (standard library only; no real QEMU is started)."""

import importlib.util
import io
import json
import os
import stat
import tempfile
import textwrap
import unittest
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "qemu-shots.py"
spec = importlib.util.spec_from_file_location("qemu_shots", SCRIPT)
shots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shots)

# A stand-in for qemu-system-i386: it opens the QMP socket named by -qmp, answers the few commands the tool uses and serves a
# screen that is solid grey until a key arrives, then solid white. It exits on `quit`, or at once when CRASH is set.
FAKE_QEMU = textwrap.dedent('''\
	#!/usr/bin/env python3
	import json, os, socket, sys
	if os.environ.get("FAKE_CRASH"):
		sys.exit(3)
	path = sys.argv[sys.argv.index("-qmp") + 1].split(",")[0][len("unix:"):]
	server = socket.socket(socket.AF_UNIX)
	server.bind(path)
	server.listen(1)
	conn, _ = server.accept()
	stream = conn.makefile("rwb")
	stream.write(b'{"QMP": {"version": {}}}\\n'); stream.flush()
	shade = 100
	for line in stream:
		cmd = json.loads(line)
		name = cmd["execute"]
		reply = {"return": {}}
		if name == "query-kvm":
			reply = {"return": {"enabled": False, "present": True}}
		elif name == "send-key":
			shade = 255
		elif name == "input-send-event":
			if os.environ.get("FAKE_EVENTS"):
				with open(os.environ["FAKE_EVENTS"], "a") as log:
					log.write(json.dumps(cmd["arguments"]["events"]) + "\\n")
			if any(event["type"] == "btn" for event in cmd["arguments"]["events"]):
				shade = 200
		elif name == "screendump":
			with open(cmd["arguments"]["filename"], "wb") as out:
				out.write(b"P6\\n8 4\\n255\\n" + bytes([shade]) * (8 * 4 * 3))
		stream.write(json.dumps(reply).encode() + b"\\n"); stream.flush()
		if name == "quit":
			break
''')


def solid(width, height, value):
	return width, height, bytes([value]) * (width * height * 3)


class ParseTests(unittest.TestCase):
	def test_times(self):
		self.assertEqual(shots.parse_times("30, 5,15"), [5.0, 15.0, 30.0])
		self.assertEqual(shots.parse_times(""), [])

	def test_times_bad(self):
		for bad in ("a,2", "-1"):
			with self.assertRaises(shots.ShotsError):
				shots.parse_times(bad)

	def test_keys(self):
		self.assertEqual(shots.parse_keys("40:ret,10:ctrl+alt+delete"), [(10.0, ["ctrl", "alt", "delete"]), (40.0, ["ret"])])

	def test_mouse(self):
		self.assertEqual(shots.parse_mouse("30:click@400,300; 5:move@10,20"), [(5.0, "move", 10, 20), (30.0, "click", 400, 300)])
		self.assertEqual(shots.parse_mouse(""), [])

	def test_mouse_bad(self):
		for text in ("30:click", "30:click@4", "x:click@1,2", "30:poke@1,2", "30:click@a,2", "30:click@-1,2", "click@1,2"):
			with self.assertRaises(shots.ShotsError, msg=text):
				shots.parse_mouse(text)

	def test_rel_path_reaches_the_pixel_from_any_start(self):
		for target in ((0, 0), (7, 3), (614, 415), (799, 599), (5000, 5000)):
			for start in ((0, 0), (799, 599), (300, 20)):
				x, y = start
				for dx, dy in shots.rel_path(*target, (800, 600)):
					x, y = min(max(x + dx, 0), 799), min(max(y + dy, 0), 599)
				self.assertEqual((x, y), (min(target[0], 799), min(target[1], 599)), (target, start))

	def test_abs_value(self):
		self.assertEqual(shots.abs_value(0, 800), 0)
		self.assertEqual(shots.abs_value(799, 800), 0x7FFF)
		self.assertEqual(shots.abs_value(5000, 800), 0x7FFF)  # past the edge pins to the edge
		self.assertEqual(shots.abs_value(0, 1), 0)

	def test_keys_bad(self):
		for bad in ("ret", "x:ret", "5:"):
			with self.assertRaises(shots.ShotsError):
				shots.parse_keys(bad)

	def test_region(self):
		self.assertEqual(shots.parse_region("1,2,3,4"), (1, 2, 3, 4))
		for bad in ("1,2,3", "1,2,0,4", "a,b,c,d"):
			with self.assertRaises(shots.ShotsError):
				shots.parse_region(bad)


class ImageTests(unittest.TestCase):
	def test_ppm_round_trip(self):
		rgb = bytes(range(12))
		self.assertEqual(shots.read_ppm(b"P6\n# note\n2 2\n255\n" + rgb), (2, 2, rgb))

	def test_ppm_truncated(self):
		with self.assertRaises(shots.ShotsError):
			shots.read_ppm(b"P6\n2 2\n255\n\x00")

	def test_png_decodes_to_the_same_pixels(self):
		width, height, rgb = 3, 2, bytes(range(18))
		png = shots.encode_png(width, height, rgb)
		self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
		# Walk the chunks, check each CRC and unfilter (all rows use filter 0).
		pos, idat = 8, b""
		while pos < len(png):
			size = int.from_bytes(png[pos:pos + 4], "big")
			kind, body = png[pos + 4:pos + 8], png[pos + 8:pos + 8 + size]
			self.assertEqual(int.from_bytes(png[pos + 8 + size:pos + 12 + size], "big"), zlib.crc32(kind + body))
			if kind == b"IDAT":
				idat += body
			pos += 12 + size
		raw = zlib.decompress(idat)
		self.assertEqual(b"".join(raw[1 + y * 10:10 + y * 10] for y in range(height)), rgb)

	def test_png_is_deterministic(self):
		self.assertEqual(shots.encode_png(2, 2, bytes(12)), shots.encode_png(2, 2, bytes(12)))

	def test_count_diff(self):
		a = solid(4, 4, 0)
		b = (4, 4, bytearray(a[2]))
		b[2][(1 * 4 + 1) * 3] = 200  # pixel (1, 1)
		b[2][(3 * 4 + 3) * 3 + 2] = 5  # pixel (3, 3), small change
		b = (4, 4, bytes(b[2]))
		self.assertEqual(shots.count_diff(a, b), 2)
		self.assertEqual(shots.count_diff(a, b, (0, 0, 2, 2)), 1)
		self.assertEqual(shots.count_diff(a, b, (2, 0, 2, 2)), 0)
		self.assertEqual(shots.count_diff(a, b, tolerance=10), 1)

	def test_count_diff_size_mismatch(self):
		self.assertEqual(shots.count_diff(solid(2, 2, 0), solid(3, 2, 0)), 4)

	def test_is_blank(self):
		self.assertTrue(shots.is_blank(bytes(30)))
		self.assertFalse(shots.is_blank(bytes([0] * 29 + [1])))


class LockTests(unittest.TestCase):
	def test_second_holder_is_refused(self):
		with tempfile.TemporaryDirectory() as tmp:
			path = Path(tmp) / "sub" / "qemu.lock"
			first = shots.take_lock(path)
			with self.assertRaises(shots.ShotsError) as ctx:
				shots.take_lock(path)
			self.assertIn("another QEMU run", str(ctx.exception))
			first.close()
			shots.take_lock(path).close()

	def test_two_slots_allow_two_holders_and_refuse_a_third(self):
		with tempfile.TemporaryDirectory() as tmp:
			path = Path(tmp) / "qemu.lock"
			first = shots.take_lock(path, 2)
			second = shots.take_lock(path, 2)
			with self.assertRaises(shots.ShotsError) as ctx:
				shots.take_lock(path, 2)
			self.assertIn("at most 2", str(ctx.exception))
			first.close()
			shots.take_lock(path, 2).close()
			second.close()


class RunTests(unittest.TestCase):
	def setUp(self):
		self.tmp = tempfile.TemporaryDirectory()
		self.addCleanup(self.tmp.cleanup)
		root = Path(self.tmp.name)
		self.fake = root / "fake-qemu"
		self.fake.write_text(FAKE_QEMU)
		self.fake.chmod(self.fake.stat().st_mode | stat.S_IXUSR)
		self.iso = root / "test.iso"
		self.iso.write_bytes(b"iso")
		self.out = root / "out"
		self.lock = root / "qemu.lock"

	def run_tool(self, *extra):
		argv = ["--iso", str(self.iso), "--out", str(self.out), "--qemu", str(self.fake), "--lock", str(self.lock),
			"--poll", "0.2", "--min-gap", "0", *extra]
		with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
			code = shots.main(argv)
		return code, err.getvalue()

	def manifest(self):
		return json.loads((self.out / "manifest.json").read_text())

	def test_at_change_and_keys(self):
		code, _ = self.run_tool("--at", "0.3", "--change", "10", "--keys", "0.8:ret", "--until", "1.6")
		self.assertEqual(code, 0)
		manifest = self.manifest()
		self.assertEqual(manifest["status"], "ok")
		self.assertFalse(manifest["kvm_used"])
		reasons = [frame["reason"] for frame in manifest["frames"]]
		self.assertIn("at", reasons)
		self.assertEqual(reasons, ["at", "change"])  # grey at 0.3 s, then white once the key lands
		for frame in manifest["frames"]:
			self.assertEqual((frame["width"], frame["height"]), (8, 4))
			self.assertTrue((self.out / frame["file"]).is_file())
			self.assertEqual(len(frame["sha256"]), 64)
		self.assertNotEqual(manifest["frames"][0]["pixels_sha256"], manifest["frames"][-1]["pixels_sha256"])

	def sent_events(self, *extra):
		events = Path(self.tmp.name) / "events.log"
		os.environ["FAKE_EVENTS"] = str(events)
		self.addCleanup(os.environ.pop, "FAKE_EVENTS", None)
		code, _ = self.run_tool("--at", "0.3", "--change", "10", "--until", "1.6", *extra)
		self.assertEqual(code, 0)
		return [json.loads(line) for line in events.read_text().splitlines()]

	def test_boot_defaults_to_the_cd_and_disk_boots_the_disk(self):
		def command(*argv):
			return shots.qemu_command(shots.build_parser().parse_args(argv), "/q")

		cd = command("--iso", "a.iso", "--disk", "d.img")
		self.assertEqual(cd[cd.index("-boot") + 1], "d")
		self.assertEqual(cd[cd.index("-cdrom") + 1], "a.iso")
		self.assertIn("file=d.img,format=raw,if=ide,index=0", cd)
		disk = command("--boot", "disk", "--disk", "d.img")
		self.assertEqual(disk[disk.index("-boot") + 1], "c")
		self.assertNotIn("-cdrom", disk)
		both = command("--boot", "disk", "--disk", "d.img", "--iso", "a.iso")
		self.assertEqual((both[both.index("-boot") + 1], both[both.index("-cdrom") + 1]), ("c", "a.iso"))

	def test_rtc_sets_the_guest_clock_and_is_absent_by_default(self):
		def command(*argv):
			return shots.qemu_command(shots.build_parser().parse_args(argv), "/q")

		self.assertNotIn("-rtc", command("--iso", "a.iso"))
		dated = command("--iso", "a.iso", "--rtc", "2026-12-24T12:00:00")
		self.assertEqual(dated[dated.index("-rtc") + 1], "base=2026-12-24T12:00:00")

	def test_boot_disk_without_a_disk_or_iso_is_refused(self):
		with redirect_stderr(io.StringIO()) as err:
			self.assertEqual(shots.main(["--boot", "disk", "--out", str(self.out)]), shots.EXIT_USAGE)
		self.assertIn("--boot disk needs --disk", err.getvalue())
		with redirect_stderr(io.StringIO()) as err:
			self.assertEqual(shots.main(["--out", str(self.out)]), shots.EXIT_USAGE)
		self.assertIn("--iso is required", err.getvalue())

	def test_boot_disk_runs_with_no_iso(self):
		disk = Path(self.tmp.name) / "d.img"
		disk.write_bytes(b"x")
		argv = ["--boot", "disk", "--disk", str(disk), "--out", str(self.out), "--qemu", str(self.fake), "--lock", str(self.lock),
			"--at", "0.3", "--until", "0.8"]
		with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
			self.assertEqual(shots.main(argv), 0)
		self.assertEqual(self.manifest()["boot"], "disk")
		self.assertIsNone(self.manifest()["iso"])

	def test_mouse_absolute_click(self):
		sent = self.sent_events("--pointer", "abs", "--mouse", "0.8:click@7,3")
		# The fake screen is 8x4, so (7, 3) is the bottom-right corner of the absolute range.
		self.assertEqual(sent[0], [{"type": "abs", "data": {"axis": "x", "value": 0x7FFF}},
			{"type": "abs", "data": {"axis": "y", "value": 0x7FFF}}])
		self.assertEqual([event[0]["data"]["down"] for event in sent[1:]], [True, False])
		self.assertEqual([event[0]["data"]["button"] for event in sent[1:]], ["left", "left"])
		self.assertEqual([frame["reason"] for frame in self.manifest()["frames"]], ["at", "change"])

	def test_mouse_relative_click_walks_from_the_corner(self):
		sent = self.sent_events("--mouse", "0.8:rightclick@7,3")
		moves = [(event[0]["data"]["value"], event[1]["data"]["value"]) for event in sent if event[0]["type"] == "rel"]
		x = y = 5  # wherever the pointer was
		for dx, dy in moves:
			x, y = max(x + dx, 0), max(y + dy, 0)
		self.assertEqual((x, y), (7, 3))
		self.assertTrue(all(abs(v) <= shots.REL_STEP for move in moves for v in move))
		buttons = [event[0]["data"] for event in sent if event[0]["type"] == "btn"]
		self.assertEqual([(b["down"], b["button"]) for b in buttons], [(True, "right"), (False, "right")])

	def test_mouse_double_click(self):
		sent = self.sent_events("--pointer", "abs", "--mouse", "0.5:move@0,0;0.7:dblclick@0,0")
		self.assertEqual(len(sent), 1 + 1 + 4)  # a move is one event batch; a double click is a move and two presses and releases
		self.assertEqual([event[0]["data"]["down"] for event in sent[2:]], [True, False, True, False])

	def test_crashed_qemu_fails(self):
		os.environ["FAKE_CRASH"] = "1"
		self.addCleanup(os.environ.pop, "FAKE_CRASH", None)
		code, err = self.run_tool("--at", "1")
		self.assertEqual(code, 1)
		self.assertIn("QEMU exited", err)
		self.assertTrue(self.manifest()["status"].startswith("error"))

	def test_timeout_fails_and_stops_qemu(self):
		code, _ = self.run_tool("--at", "30", "--timeout", "0.8")
		self.assertEqual(code, 1)
		manifest = self.manifest()
		self.assertEqual(manifest["status"], "timeout")
		with self.assertRaises(ProcessLookupError):
			os.kill(manifest["qemu_pid"], 0)

	def test_held_lock_refuses(self):
		held = shots.take_lock(self.lock)
		self.addCleanup(held.close)
		code, err = self.run_tool("--at", "1", "--slots", "1")
		self.assertEqual(code, 2)
		self.assertIn("another QEMU run", err)

	def test_nothing_to_capture(self):
		code, err = self.run_tool()
		self.assertEqual(code, 2)
		self.assertIn("nothing to capture", err)


class CompareTests(unittest.TestCase):
	def run_compare(self, *extra):
		with tempfile.TemporaryDirectory() as tmp:
			ref, frame = Path(tmp) / "ref.ppm", Path(tmp) / "frame.ppm"
			ref.write_bytes(b"P6\n4 4\n255\n" + bytes(48))
			changed = bytearray(48)
			changed[0:3] = b"\xff\xff\xff"
			frame.write_bytes(b"P6\n4 4\n255\n" + bytes(changed))
			out = io.StringIO()
			with redirect_stdout(out):
				code = shots.main(["--compare", str(ref), "--frame", str(frame), *extra])
			return code, out.getvalue()

	def test_over_the_limit_fails(self):
		code, text = self.run_compare("--region", "0,0,2,2")
		self.assertEqual(code, 1)
		self.assertIn("1 of 4 pixels differ", text)

	def test_within_the_limit_passes(self):
		self.assertEqual(self.run_compare("--region", "0,0,2,2", "--max-diff", "1")[0], 0)
		self.assertEqual(self.run_compare("--region", "2,2,2,2")[0], 0)


if __name__ == "__main__":
	unittest.main()
