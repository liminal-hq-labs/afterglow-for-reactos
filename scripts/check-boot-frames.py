#!/usr/bin/env python3
# Boots the CI-built disc headless and checks frames of the boot against known pixels (CI-26).
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Usage:
    python3 scripts/check-boot-frames.py run --iso bootcd.iso --out frames       boot, capture, check; exit 1 when a stage fails
    python3 scripts/check-boot-frames.py check --frames frames                   check frames a run already took
    python3 scripts/check-boot-frames.py update --frames frames [--write]        measure frames and show (or save) new expected numbers

The expectations are in `assets/afterglow/boot-frames.toml` (`--expect FILE` for another): stages (the boot menu, the kernel logo,
the LiveCD welcome page, the live desktop), each a frame size and region checks (the share of pixels near a colour, a count, a mean
colour, the left and right edge of lit pixels), so a pixel of tolerance never makes a test flaky and nothing is a whole-frame hash.
A stage passes when any captured frame of its size passes all its checks, so boot timing does not matter. No graphical frame, from the
first desktop paint on, may be more than 1% stock ReactOS blue, and the first 1024 x 768 frame with anything painted must be Dusk
(CI-29): the checks that catch the colour flash at the switch to the desktop size, which the 0.2 s cadence of `run` samples. `run` refuses to boot without KVM: a TCG boot takes about ten minutes and flakes, and a check
that did not run must not look like one that passed. `report.json` lists every stage, its best frame and each check's number.

`update` is how the expectations are refreshed after a change that moves them on purpose: it measures the frames, prints each old
and new number, and with `--write` rewrites the numbers in the data file in place (comments and regions stay). Read the diff and look
at the frames before committing it. Needs Pillow. Exit codes: 0 pass, 1 a stage failed or KVM is off, 2 bad input."""

import argparse
import importlib.util
import json
import sys
import tomllib
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
DEFAULT_EXPECT = HERE.parent / "assets" / "afterglow" / "boot-frames.toml"

_spec = importlib.util.spec_from_file_location("qemu_shots", HERE / "qemu-shots.py")
shots = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shots)


class InputError(Exception):
	pass


def flat(image):
	"""The image's pixels as a list of tuples. Pillow 12 renamed getdata (which Pillow 14 removes); Ubuntu 24.04 still ships 10."""
	image = image.convert("RGB")
	return list(image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata())


def near(pixel, colour, tolerance):
	return all(abs(a - b) <= tolerance for a, b in zip(pixel, colour))


def lit(pixel):
	return sum(pixel) > 300


def pixels(image, region):
	x, y, w, h = region
	if x + w > image.width or y + h > image.height:
		raise InputError(f"region {region} is outside the {image.width}x{image.height} frame")
	return flat(image.crop((x, y, x + w, y + h)))


def measure(check, image):
	"""The number a check looks at: a share, a count, a mean colour or the (left, right) edge, or None when nothing matched."""
	kind, region = check["type"], check["region"]
	data = pixels(image, region)
	colour, tolerance = check.get("colour"), check.get("tolerance", 0)
	if kind == "fraction":
		return sum(1 for p in data if near(p, colour, tolerance)) / len(data)
	if kind == "count":
		return sum(1 for p in data if near(p, colour, tolerance))
	if kind == "mean":
		return tuple(sum(p[c] for p in data) / len(data) for c in range(3))
	if kind == "extent":
		width = region[2]
		match = (lambda p: near(p, colour, tolerance)) if colour else lit
		xs = [index % width for index, p in enumerate(data) if match(p)]
		return (min(xs) + region[0], max(xs) + region[0]) if xs else None
	raise InputError(f"unknown check type {kind!r}")


def verdict(check, value):
	"""(ok, text) for a measured value against what the check expects."""
	kind = check["type"]
	if kind == "fraction":
		return check["min"] <= value <= check["max"], f"{value:.4f}, wanted {check['min']} to {check['max']}"
	if kind == "count":
		return abs(value - check["expect"]) <= check["slack"], f"{value}, wanted {check['expect']} +/- {check['slack']}"
	if kind == "mean":
		ok = all(abs(a - b) <= check["tolerance"] for a, b in zip(value, check["expect"]))
		return ok, f"({', '.join(f'{v:.0f}' for v in value)}), wanted {tuple(check['expect'])} +/- {check['tolerance']}"
	if value is None:
		return False, f"nothing matched, wanted edges {tuple(check['expect'])}"
	ok = all(abs(a - b) <= check["slack"] for a, b in zip(value, check["expect"]))
	return ok, f"edges {value}, wanted {tuple(check['expect'])} +/- {check['slack']}"


def run_stage(stage, frames):
	"""Tries every frame of the stage's size and keeps the best: (passed, frame name, [(check what, ok, text)])."""
	best = None
	for name, image in frames:
		if list(image.size) != stage["size"]:
			continue
		results = []
		for check in stage["check"]:
			try:
				ok, text = verdict(check, measure(check, image))
			except InputError as err:
				ok, text = False, str(err)
			results.append((check["what"], ok, text))
		passed = sum(1 for _, ok, _ in results if ok)
		if best is None or passed >= best[0]:
			best = (passed, name, results)
		if passed == len(results):
			return True, name, results
	if best is None:
		return False, None, [(f"a {stage['size'][0]}x{stage['size'][1]} frame", False, "no frame of this size was captured")]
	return False, best[1], best[2]


def stock_blue(spec, frames):
	"""The graphical frames (at least 800 wide) with too much stock blue: [(name, fraction)]. Every such frame counts, from the first
	desktop paint on: win32k starts from the colours in the registry, so there is no start-up moment to excuse (CI-29)."""
	rule = spec["stock_blue"]
	bad = []
	for name, image in frames:
		if image.width < 800:
			continue
		data = flat(image)
		share = sum(1 for p in data if near(p, rule["colour"], rule["tolerance"])) / len(data)
		if share > rule["max_fraction"]:
			bad.append((name, share))
	return bad


def first_paint(spec, frames):
	"""The first frame of the desktop size with anything painted must be mostly Dusk (CI-29): {frame, fraction, painted, ok, text}.
	Black pixels are the framebuffer before win32k has painted them, so they are left out of the share. A frame that is all black is not
	yet a paint and is skipped; no painted frame at all is a failure."""
	rule = spec["first_paint"]
	for name, image in frames:
		if list(image.size) != rule["size"]:
			continue
		data = flat(image)
		painted = [p for p in data if not near(p, (0, 0, 0), rule["black_tolerance"])]
		if len(painted) / len(data) < rule["min_painted"]:
			continue
		share = sum(1 for p in painted if near(p, rule["colour"], rule["tolerance"])) / len(painted)
		return {"frame": name, "fraction": round(share, 4), "painted": round(len(painted) / len(data), 4), "ok": share >= rule["min"],
			"text": f"{share:.2%} of the painted pixels are the Dusk colour, wanted at least {rule['min']:.0%}"}
	return {"frame": None, "fraction": 0.0, "painted": 0.0, "ok": False,
		"text": f"no {rule['size'][0]}x{rule['size'][1]} frame with painted pixels was captured"}


def evaluate(spec, frames):
	report = {"stages": [], "stock_blue": [], "first_paint": None, "passed": True}
	for stage in spec["stage"]:
		passed, name, results = run_stage(stage, frames)
		report["stages"].append({"id": stage["id"], "what": stage["what"], "passed": passed, "frame": name,
			"checks": [{"what": what, "ok": ok, "text": text} for what, ok, text in results]})
		report["passed"] &= passed
	report["stock_blue"] = [{"frame": name, "fraction": round(share, 4)} for name, share in stock_blue(spec, frames)]
	report["passed"] &= not report["stock_blue"]
	report["first_paint"] = first_paint(spec, frames)
	report["passed"] &= report["first_paint"]["ok"]
	return report


def print_report(report):
	for stage in report["stages"]:
		print(f"{'ok  ' if stage['passed'] else 'FAIL'} {stage['id']}: {stage['what']} ({stage['frame']})")
		for check in stage["checks"]:
			if not check["ok"] or not stage["passed"]:
				print(f"       {'ok  ' if check['ok'] else 'FAIL'} {check['what']}: {check['text']}")
	for item in report["stock_blue"]:
		print(f"FAIL stock ReactOS blue in {item['frame']}: {item['fraction']:.2%} of the frame")
	paint = report["first_paint"]
	print(f"{'ok  ' if paint['ok'] else 'FAIL'} first desktop paint ({paint['frame']}): {paint['text']}")
	print("boot frames: pass" if report["passed"] else "boot frames: FAIL")


def load_spec(path):
	try:
		return tomllib.loads(Path(path).read_text())
	except (OSError, tomllib.TOMLDecodeError) as err:
		raise InputError(f"cannot read {path}: {err}")


def load_frames(directory):
	manifest = Path(directory) / "manifest.json"
	if not manifest.is_file():
		raise InputError(f"{manifest} does not exist")
	frames = []
	for entry in json.loads(manifest.read_text()).get("frames", []):
		frames.append((entry["file"], Image.open(Path(directory) / entry["file"]).convert("RGB")))
	return frames


def cmd_check(args):
	spec = load_spec(args.expect)
	report = evaluate(spec, load_frames(args.frames))
	(Path(args.frames) / "report.json").write_text(json.dumps(report, indent=1) + "\n")
	print_report(report)
	return 0 if report["passed"] else 1


def cmd_run(args):
	spec = load_spec(args.expect)
	run = spec["run"]
	argv = ["--iso", str(args.iso), "--out", str(args.out), "--keys", run["keys"], "--at", run["at"], "--until", str(run["until"]),
		"--change", str(run["change"]), "--poll", str(run["poll"]), "--min-gap", str(run["min_gap"]),
		"--max-frames", str(run["max_frames"]), "--timeout", str(args.timeout),
		*(["--rtc", run["rtc"]] if run.get("rtc") else []), *args.passthrough]
	code = shots.main(argv)
	manifest = Path(args.out) / "manifest.json"
	info = json.loads(manifest.read_text()) if manifest.is_file() else {}
	if code != 0 or info.get("status") != "ok":
		print(f"error: the capture did not finish ({info.get('status', 'no manifest')})", file=sys.stderr)
		return 1
	if not info.get("kvm_used") and not args.allow_tcg:
		print("error: QEMU ran without KVM; a TCG boot is too slow to check, so this did not run (--allow-tcg to try anyway)", file=sys.stderr)
		return 1
	return cmd_check(argparse.Namespace(expect=args.expect, frames=args.out))


def new_expectation(check, value):
	"""The numbers `update` would write for a check, as {key: text}, or None when the check should not change."""
	kind = check["type"]
	if value is None:
		return None
	if kind == "fraction":
		if check["min"] <= value <= check["max"]:  # still inside the bounds a human set: leave them
			return None
		return {"min": f"{round(value * 0.5, 4):g}", "max": f"{min(1.0, round(value * 1.6 + 0.002, 4)):g}"}
	if kind == "count":
		return {"expect": str(value)} if abs(value - check["expect"]) > 0 else None
	if kind == "mean":
		return {"expect": "[" + ", ".join(str(round(v)) for v in value) + "]"} if not verdict(check, value)[0] else None
	return {"expect": f"[{value[0]}, {value[1]}]"} if list(value) != list(check["expect"]) else None


def cmd_update(args):
	spec = load_spec(args.expect)
	frames = load_frames(args.frames)
	text_lines = Path(args.expect).read_text().split("\n")
	stage_index = check_index = -1
	changed = 0
	for number, line in enumerate(text_lines):
		stripped = line.strip()
		if stripped == "[[stage]]":
			stage_index += 1
			check_index = -1
		elif stripped == "[[stage.check]]":
			check_index += 1
			stage = spec["stage"][stage_index]
			check = stage["check"][check_index]
			_, name, _ = run_stage(stage, frames)
			image = dict(frames).get(name)
			value = measure(check, image) if image is not None else None
			wanted = new_expectation(check, value)
			if wanted is None:
				print(f"keep {stage['id']}: {check['what']}" + ("" if image is not None else " (no frame of this size)"))
				continue
			for key, new in wanted.items():
				for look in range(number + 1, len(text_lines)):
					if text_lines[look].startswith(("[[", "[")) and look > number + 0:
						break
					if text_lines[look].startswith(f"{key} = "):
						if text_lines[look] != f"{key} = {new}":
							print(f"{stage['id']}: {check['what']}\n    {text_lines[look]}  ->  {key} = {new}")
							text_lines[look] = f"{key} = {new}"
							changed += 1
						break
	print(f"{changed} number(s) would change" if not args.write else f"{changed} number(s) changed")
	if args.write:
		Path(args.expect).write_text("\n".join(text_lines))
	return 0


def main(argv=None):
	parser = argparse.ArgumentParser(description="Check the boot of the CI-built disc against known pixels.")
	parser.add_argument("--expect", type=Path, default=DEFAULT_EXPECT, help="the expectations (default assets/afterglow/boot-frames.toml)")
	sub = parser.add_subparsers(dest="command", required=True)
	p = sub.add_parser("run")
	p.add_argument("--iso", type=Path, required=True)
	p.add_argument("--out", type=Path, default=Path("boot-frames"))
	p.add_argument("--timeout", type=float, default=240)
	p.add_argument("--allow-tcg", action="store_true", help="run even without KVM (slow, for a developer's machine)")
	p = sub.add_parser("check")
	p.add_argument("--frames", type=Path, required=True)
	p = sub.add_parser("update")
	p.add_argument("--frames", type=Path, required=True)
	p.add_argument("--write", action="store_true")
	args, rest = parser.parse_known_args(argv)
	args.passthrough = rest
	try:
		return {"run": cmd_run, "check": cmd_check, "update": cmd_update}[args.command](args)
	except (InputError, shots.ShotsError, KeyError) as err:
		print(f"error: {err}", file=sys.stderr)
		return 2


if __name__ == "__main__":
	sys.exit(main())
