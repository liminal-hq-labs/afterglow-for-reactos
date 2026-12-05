#!/usr/bin/env python3
# Boots an ISO headless in QEMU and captures screenshots, so every CI-built ISO can be looked at.
#
# (c) Copyright 2026 Liminal HQ, Scott Morris
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Capture frames from an ISO booted headless in QEMU.

    python3 scripts/qemu-shots.py --iso bootcd.iso --out frames --at 5,15,30,60 --change 2000 --until 90
    python3 scripts/qemu-shots.py --iso bootcd.iso --out frames --keys '10:ret,40:ret' --at 20,50
    python3 scripts/qemu-shots.py --compare ref.png --frame frames/frame-001.png --region 100,80,200,120 --max-diff 50

Capture mode starts `qemu-system-i386` (KVM when the host has it, else TCG) with a CD-ROM boot (or `--boot disk` for the attached `--disk`), no network and no display,
under the shared lock `~/.cache/reactos-liminal/qemu.lock`, a wall-clock timeout and an address-space cap. It talks to
QEMU over a QMP socket kept in a private temporary directory:

  --at LIST        take a frame at each of these seconds after launch
  --change PIXELS  also take a frame whenever the screen differs from the last saved frame by more than PIXELS pixels
                   (checked every --poll seconds, at most one frame per --min-gap seconds), which catches the boot menu,
                   the splash animation, Setup and the desktop without knowing when they appear
  --keys SCRIPT    `SECONDS:KEY[+KEY],...`, sent with `send-key` at those times (QEMU qcodes: ret, esc, down, f8, spc ...)
  --mouse SCRIPT   `SECONDS:ACTION@X,Y;...`, pointer actions (`move`, `click`, `rightclick`, `dblclick`) sent with
                   `input-send-event`; X and Y are pixels of the screen as the last frame shows it. The default PS/2 mouse is
                   walked from the top left corner in small relative steps; `--pointer abs` uses a USB tablet instead

QEMU is always stopped by its own PID (QMP `quit`, then SIGTERM, then SIGKILL), also on an error or Ctrl-C. `--out` gets the
PNGs and a `manifest.json` (times, sizes, SHA-256 of each frame, whether KVM was used). Exit codes: 0 done, 1 QEMU crashed or the
timeout hit, 2 bad arguments or the lock is held.

Compare mode prints how many pixels of a region differ between two images (a pixel differs when any channel is further
than --tolerance apart) and exits 1 when that is above --max-diff. PNG input needs Pillow; PPM input and all capture output do not.

Standard library only (Python 3.11 or later); Pillow only to read a PNG in compare mode.
"""

import argparse
import fcntl
import hashlib
import json
import os
import resource
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

DEFAULT_LOCK = Path.home() / ".cache" / "reactos-liminal" / "qemu.lock"
EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2


class ShotsError(Exception):
	"""A problem the user can fix (bad argument, lock held, QEMU missing)."""


# ---------------------------------------------------------------------------------------------------------------------
# Arguments
# ---------------------------------------------------------------------------------------------------------------------

def parse_times(text):
	"""'5,15,30' -> [5.0, 15.0, 30.0], sorted."""
	try:
		times = sorted(float(part) for part in text.split(",") if part.strip())
	except ValueError:
		raise ShotsError(f"bad time list {text!r}: expected seconds separated by commas")
	if any(t < 0 for t in times):
		raise ShotsError("times must not be negative")
	return times


def parse_keys(text):
	"""'10:ret,40:ctrl+alt+delete' -> [(10.0, ['ret']), (40.0, ['ctrl', 'alt', 'delete'])], sorted by time."""
	script = []
	for item in filter(None, (part.strip() for part in text.split(","))):
		when, sep, keys = item.partition(":")
		if not sep or not keys:
			raise ShotsError(f"bad key step {item!r}: expected SECONDS:KEY[+KEY]")
		try:
			script.append((float(when), keys.split("+")))
		except ValueError:
			raise ShotsError(f"bad key step {item!r}: {when!r} is not a number of seconds")
	return sorted(script, key=lambda step: step[0])


MOUSE_ACTIONS = ("move", "click", "rightclick", "dblclick")


def parse_mouse(text):
	"""'30:click@400,300;35:move@10,10' -> [(30.0, 'click', 400, 300), (35.0, 'move', 10, 10)], sorted by time."""
	script = []
	for item in filter(None, (part.strip() for part in text.split(";"))):
		when, sep, rest = item.partition(":")
		action, at, point = rest.partition("@")
		x, comma, y = point.partition(",")
		if not sep or not at or not comma:
			raise ShotsError(f"bad mouse step {item!r}: expected SECONDS:ACTION@X,Y")
		if action not in MOUSE_ACTIONS:
			raise ShotsError(f"bad mouse step {item!r}: the action must be one of {', '.join(MOUSE_ACTIONS)}")
		try:
			script.append((float(when), action, int(x), int(y)))
		except ValueError:
			raise ShotsError(f"bad mouse step {item!r}: the time and the coordinates must be numbers")
		if script[-1][2] < 0 or script[-1][3] < 0:
			raise ShotsError(f"bad mouse step {item!r}: the coordinates must not be negative")
	return sorted(script, key=lambda step: step[0])


def abs_value(pixel, size):
	"""A pixel of a screen `size` pixels across -> QEMU's absolute axis range 0..0x7fff."""
	return round(min(pixel, size - 1) * 0x7FFF / max(size - 1, 1))


def send_mouse(qmp, action, x, y, size, pointer="rel"):
	"""Moves the pointer to pixel (x, y) of a screen of `size` = (width, height), then clicks as the action says.

	`rel` is for QEMU's default PS/2 mouse, which takes no absolute events: the pointer is first pushed into the top left
	corner, then walked to the pixel in steps small enough that the guest applies no pointer acceleration. `abs` is for a
	machine with a tablet (`--pointer abs` adds a USB one) and sends the position at once."""
	if pointer == "abs":
		qmp.command("input-send-event", events=[{"type": "abs", "data": {"axis": "x", "value": abs_value(x, size[0])}},
			{"type": "abs", "data": {"axis": "y", "value": abs_value(y, size[1])}}])
	else:
		for dx, dy in rel_path(x, y, size):
			qmp.command("input-send-event", events=[{"type": "rel", "data": {"axis": "x", "value": dx}},
				{"type": "rel", "data": {"axis": "y", "value": dy}}])
			time.sleep(0.002)
	button = "right" if action == "rightclick" else "left"
	for _ in range({"move": 0, "click": 1, "rightclick": 1, "dblclick": 2}[action]):
		for down in (True, False):
			qmp.command("input-send-event", events=[{"type": "btn", "data": {"down": down, "button": button}}])
			time.sleep(0.05)


REL_STEP = 3


def rel_path(x, y, size):
	"""The relative moves that take the pointer from anywhere on a screen of `size` to pixel (x, y): enough steps up and left
	to reach the corner, then steps of at most REL_STEP pixels to the target."""
	moves = [(-REL_STEP, -REL_STEP)] * (-(-max(size) // REL_STEP) + 2)
	x, y = min(x, size[0] - 1), min(y, size[1] - 1)
	while x > 0 or y > 0:
		dx, dy = min(x, REL_STEP), min(y, REL_STEP)
		moves.append((dx, dy))
		x, y = x - dx, y - dy
	return moves


def parse_region(text):
	"""'x,y,w,h' -> (x, y, w, h)."""
	try:
		x, y, w, h = (int(part) for part in text.split(","))
	except ValueError:
		raise ShotsError(f"bad region {text!r}: expected x,y,w,h")
	if w <= 0 or h <= 0 or x < 0 or y < 0:
		raise ShotsError("a region needs x, y >= 0 and w, h > 0")
	return x, y, w, h


# ---------------------------------------------------------------------------------------------------------------------
# Images: raw RGB bytes, with PPM in and PNG out by hand so capture needs no Pillow
# ---------------------------------------------------------------------------------------------------------------------

def read_ppm(data):
	"""Parses a binary PPM (P6, 8 bit) into (width, height, rgb bytes)."""
	fields, pos = [], 0
	while len(fields) < 4:
		while data[pos:pos + 1].isspace():
			pos += 1
		if data[pos:pos + 1] == b"#":
			pos = data.index(b"\n", pos)
			continue
		end = pos
		while end < len(data) and not data[end:end + 1].isspace():
			end += 1
		fields.append(data[pos:end])
		pos = end
	if fields[0] != b"P6" or fields[3] != b"255":
		raise ShotsError("not an 8-bit binary PPM")
	width, height = int(fields[1]), int(fields[2])
	rgb = data[pos + 1:pos + 1 + width * height * 3]
	if len(rgb) != width * height * 3:
		raise ShotsError("truncated PPM")
	return width, height, rgb


def encode_png(width, height, rgb):
	"""RGB bytes -> a PNG (8-bit truecolour, no filtering). Deterministic, so frames hash the same run to run."""
	def chunk(kind, body):
		return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

	stride = width * 3
	raw = b"".join(b"\x00" + rgb[y * stride:(y + 1) * stride] for y in range(height))
	return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
		+ chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def load_image(path):
	"""Reads a PPM, or a PNG through Pillow, into (width, height, rgb bytes)."""
	data = Path(path).read_bytes()
	if data[:2] == b"P6":
		return read_ppm(data)
	try:
		from PIL import Image
	except ImportError:
		raise ShotsError("reading a PNG needs Pillow (pip install pillow); a PPM needs nothing")
	with Image.open(path) as img:
		img = img.convert("RGB")
		return img.width, img.height, img.tobytes()


def count_diff(a, b, region=None, tolerance=0):
	"""Counts pixels that differ between two (w, h, rgb) images inside region (x, y, w, h), or the whole frame.

	A pixel differs when any channel is more than `tolerance` apart. Images of different sizes differ everywhere."""
	(wa, ha, da), (wb, hb, db) = a, b
	x, y, w, h = region or (0, 0, wa, ha)
	if (wa, ha) != (wb, hb):
		return w * h
	x2, y2 = min(x + w, wa), min(y + h, ha)
	count = 0
	for row in range(y, y2):
		ra, rb = da[(row * wa + x) * 3:(row * wa + x2) * 3], db[(row * wa + x) * 3:(row * wa + x2) * 3]
		if ra == rb:
			continue
		for i in range(0, len(ra), 3):
			if (abs(ra[i] - rb[i]) > tolerance or abs(ra[i + 1] - rb[i + 1]) > tolerance
					or abs(ra[i + 2] - rb[i + 2]) > tolerance):
				count += 1
	return count


def is_blank(rgb):
	"""True when every byte is the same (an all-black or all-white screen)."""
	return rgb.count(rgb[:1]) == len(rgb)


# ---------------------------------------------------------------------------------------------------------------------
# QMP
# ---------------------------------------------------------------------------------------------------------------------

class Qmp:
	"""A minimal QMP client: connect, negotiate, run commands, skip asynchronous events."""

	def __init__(self, path, deadline, alive):
		"""Waits until the socket accepts (QEMU creates it a moment after launch), or `deadline` (monotonic) passes.
		`alive()` says whether QEMU is still running, so a crash at start is reported at once."""
		self.sock = socket.socket(socket.AF_UNIX)
		while True:
			try:
				self.sock.connect(str(path))
				break
			except (FileNotFoundError, ConnectionRefusedError):
				if not alive():
					raise ShotsError("QEMU exited before its QMP socket came up")
				if time.monotonic() > deadline:
					raise ShotsError("QEMU's QMP socket never came up")
				time.sleep(0.05)
		self.sock.settimeout(15)
		self.stream = self.sock.makefile("rwb")
		json.loads(self.stream.readline())  # the greeting
		self.command("qmp_capabilities")

	def command(self, name, **arguments):
		message = {"execute": name}
		if arguments:
			message["arguments"] = arguments
		self.stream.write(json.dumps(message).encode() + b"\n")
		self.stream.flush()
		while True:
			line = self.stream.readline()
			if not line:
				raise ShotsError("QEMU closed the QMP socket")
			reply = json.loads(line)
			if "return" in reply:
				return reply["return"]
			if "error" in reply:
				raise ShotsError(f"QMP {name}: {reply['error'].get('desc', reply['error'])}")
			# anything else is an event; keep reading

	def close(self):
		try:
			self.sock.close()
		except OSError:
			pass


# ---------------------------------------------------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------------------------------------------------

def take_lock(path, slots=1):
	"""Takes one of the shared QEMU lock slots without waiting. Slot 1 is `path`, slot 2 is `path` plus `.2`, and so on. The returned
	file must stay open for as long as the lock is wanted."""
	path.parent.mkdir(parents=True, exist_ok=True)
	for number in range(1, max(slots, 1) + 1):
		slot = path if number == 1 else path.with_name(f"{path.name}.{number}")
		handle = open(slot, "a")
		try:
			fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
		except BlockingIOError:
			handle.close()
			continue
		return handle
	raise ShotsError(f"another QEMU run holds {path}; wait for it to finish (at most {max(slots, 1)} QEMU runs at a time)")


def kvm_usable():
	return os.access("/dev/kvm", os.R_OK | os.W_OK)


def qemu_command(args, qmp_path):
	cmd = [args.qemu, "-machine", "pc,accel=kvm:tcg", "-cpu", "qemu32", "-m", str(args.memory), "-vga", "std",
		"-display", "none", "-boot", "d" if args.boot == "cd" else "c"]
	if args.iso:
		cmd += ["-cdrom", str(args.iso)]
	cmd += ["-qmp", f"unix:{qmp_path},server=on,wait=off", "-no-reboot", "-nic", "none"]
	if args.pointer == "abs":
		cmd += ["-device", "qemu-xhci", "-device", "usb-tablet"]
	if args.disk:
		cmd += ["-drive", f"file={args.disk},format=raw,if=ide,index=0"]
	if args.rtc:
		cmd += ["-rtc", f"base={args.rtc}"]
	return cmd


def stop_qemu(proc, qmp):
	"""Stops our own QEMU by its PID: ask over QMP, then SIGTERM, then SIGKILL. Never touches another process."""
	if proc.poll() is None and qmp is not None:
		try:
			qmp.command("quit")
		except (ShotsError, OSError, ValueError):
			pass
	for sig in (None, signal.SIGTERM, signal.SIGKILL):
		if proc.poll() is not None:
			return
		if sig is not None:
			try:
				proc.send_signal(sig)
			except ProcessLookupError:
				return
		try:
			proc.wait(timeout=3)
		except subprocess.TimeoutExpired:
			pass


class Capture:
	"""Frames taken so far, and the last saved one for change detection."""

	def __init__(self, out_dir, scratch, qmp):
		self.out_dir, self.scratch, self.qmp = out_dir, scratch, qmp
		self.frames, self.last = [], None
		self.last_saved_at = -1e9

	def grab(self):
		"""Takes a screendump and returns (width, height, rgb)."""
		dump = self.scratch / "dump.ppm"
		self.qmp.command("screendump", filename=str(dump), format="ppm")
		image = read_ppm(dump.read_bytes())
		dump.unlink()
		return image

	def save(self, image, when, reason):
		width, height, rgb = image
		name = f"frame-{len(self.frames) + 1:03d}-t{when:05.1f}-{reason}.png"
		png = encode_png(width, height, rgb)
		(self.out_dir / name).write_bytes(png)
		self.frames.append({"file": name, "t": round(when, 2), "reason": reason, "width": width, "height": height,
			"sha256": hashlib.sha256(png).hexdigest(), "pixels_sha256": hashlib.sha256(rgb).hexdigest()})
		self.last, self.last_saved_at = image, when
		print(f"  t={when:6.1f}s  {reason:6}  {width}x{height}  {name}", flush=True)


def write_manifest(args, info, frames):
	manifest = {"iso": str(args.iso) if args.iso else None, "boot": args.boot, "disk": str(args.disk) if args.disk else None, **info, "frames": frames}
	(args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def capture(args):
	"""Runs the capture. Returns the exit code."""
	times, keys, mouse = parse_times(args.at or ""), parse_keys(args.keys or ""), parse_mouse(args.mouse or "")
	if not times and not args.change:
		raise ShotsError("nothing to capture: give --at and/or --change")
	until = args.until if args.until is not None else max(times + [step[0] for step in keys] + [step[0] for step in mouse] + [0]) + 1
	if args.iso and not args.iso.is_file():
		raise ShotsError(f"no such ISO: {args.iso}")
	if shutil.which(args.qemu) is None:
		raise ShotsError(f"{args.qemu} not found")
	args.out.mkdir(parents=True, exist_ok=True)

	lock = take_lock(args.lock, args.slots)
	# A unix socket path is limited to about 100 bytes, so the private directory goes under the user's runtime dir
	# (short, per-user, tmpfs) rather than a deep TMPDIR.
	scratch = Path(tempfile.mkdtemp(prefix="qemu-shots-", dir=os.environ.get("XDG_RUNTIME_DIR") or None))
	scratch.chmod(0o700)
	proc = qmp = None
	status, code = "ok", EXIT_OK
	info = {"kvm_requested": kvm_usable(), "kvm_used": False, "status": status}
	cap = None
	start = time.monotonic()

	def on_term(signum, frame):
		raise KeyboardInterrupt

	old_term = signal.signal(signal.SIGTERM, on_term)
	try:
		limit = args.vmem_mb * 1024 * 1024
		proc = subprocess.Popen(qemu_command(args, scratch / "qmp.sock"), stdin=subprocess.DEVNULL,
			stdout=subprocess.DEVNULL, stderr=(scratch / "qemu.err").open("w"),
			preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_AS, (limit, limit)) if limit else None)
		info["qemu_pid"] = proc.pid
		qmp = Qmp(scratch / "qmp.sock", start + 30, lambda: proc.poll() is None)
		info["kvm_used"] = bool(qmp.command("query-kvm").get("enabled"))
		print(f"QEMU pid {proc.pid}, KVM {'on' if info['kvm_used'] else 'off (TCG)'}", flush=True)

		cap = Capture(args.out, scratch, qmp)
		pending_at, pending_keys, pending_mouse = list(times), list(keys), list(mouse)
		next_poll = 0.0
		while True:
			now = time.monotonic() - start
			if proc.poll() is not None:
				raise ShotsError(f"QEMU exited early (code {proc.returncode}): {(scratch / 'qemu.err').read_text().strip()[-400:]}")
			if now > args.timeout:
				status, code = "timeout", EXIT_FAIL
				print(f"timeout after {args.timeout:.0f}s", file=sys.stderr)
				break
			while pending_keys and pending_keys[0][0] <= now:
				_, chord = pending_keys.pop(0)
				qmp.command("send-key", keys=[{"type": "qcode", "data": key} for key in chord])
			while pending_mouse and pending_mouse[0][0] <= now:
				_, action, x, y = pending_mouse.pop(0)
				size = (cap.last or cap.grab())[:2]
				send_mouse(qmp, action, x, y, size, args.pointer)
			if pending_at and pending_at[0] <= now:
				while pending_at and pending_at[0] <= now:
					pending_at.pop(0)
				cap.save(cap.grab(), now, "at")
			elif args.change and now >= next_poll:
				next_poll = now + args.poll
				image = cap.grab()
				if cap.last is None:
					# The first poll saves only a frame with something on it, not the blank screen before the BIOS draws.
					if not is_blank(image[2]):
						cap.save(image, now, "change")
				elif (now - cap.last_saved_at >= args.min_gap and len(cap.frames) < args.max_frames
						and count_diff(image, cap.last) > args.change):
					cap.save(image, now, "change")
			if now >= until and not pending_at and not pending_keys and not pending_mouse:
				break
			time.sleep(0.1)
	except KeyboardInterrupt:
		status, code = "interrupted", 130
		print("interrupted; stopping QEMU", file=sys.stderr)
	except (ShotsError, OSError) as err:
		status, code = f"error: {err}", EXIT_FAIL
		print(f"error: {err}", file=sys.stderr)
	finally:
		signal.signal(signal.SIGTERM, old_term)
		if proc is not None:
			stop_qemu(proc, qmp)
		if qmp is not None:
			qmp.close()
		shutil.rmtree(scratch, ignore_errors=True)
		info.update(status=status, seconds=round(time.monotonic() - start, 1))
		write_manifest(args, info, cap.frames if cap else [])
		lock.close()
	print(f"{len(cap.frames) if cap else 0} frames, status {status}, manifest {args.out / 'manifest.json'}")
	return code


def compare(args):
	"""Prints and judges how many pixels of a region differ between two images."""
	if not args.frame:
		raise ShotsError("--compare needs --frame IMAGE")
	ref, frame = load_image(args.compare), load_image(args.frame)
	region = parse_region(args.region) if args.region else None
	total = region[2] * region[3] if region else ref[0] * ref[1]
	diff = count_diff(ref, frame, region, args.tolerance)
	print(f"{diff} of {total} pixels differ" + (f" in region {args.region}" if region else "")
		+ f" (tolerance {args.tolerance}, limit {args.max_diff})")
	return EXIT_OK if diff <= args.max_diff else EXIT_FAIL


def build_parser():
	p = argparse.ArgumentParser(description="Capture frames from an ISO booted headless in QEMU, or compare two images.")
	p.add_argument("--iso", type=Path, help="the ISO to boot (CD-ROM boot)")
	p.add_argument("--disk", type=Path, help="a raw disk image to attach (none by default)")
	p.add_argument("--boot", choices=("cd", "disk"), default="cd",
		help="what to boot: the CD-ROM (default; --iso is required) or the --disk image (--iso is then optional and stays attached)")
	p.add_argument("--out", type=Path, default=Path("qemu-shots"), help="where frames and manifest.json go")
	p.add_argument("--at", help="seconds after launch to take a frame, e.g. 5,15,30,60")
	p.add_argument("--change", type=int, default=0, metavar="PIXELS", help="also save a frame when this many pixels changed")
	p.add_argument("--poll", type=float, default=1.0, help="seconds between change checks (default 1)")
	p.add_argument("--min-gap", type=float, default=2.0, help="least seconds between change frames (default 2)")
	p.add_argument("--max-frames", type=int, default=60, help="cap on change frames (default 60)")
	p.add_argument("--keys", help="key script, e.g. '10:ret,40:ret' or '5:ctrl+alt+delete'")
	p.add_argument("--mouse", help="mouse script, e.g. '30:click@400,300;35:move@10,10' (move, click, rightclick, dblclick)")
	p.add_argument("--pointer", choices=("rel", "abs"), default="rel",
		help="how --mouse moves the pointer: rel (default) walks the PS/2 mouse from the corner, abs adds a USB tablet and jumps")
	p.add_argument("--until", type=float, help="seconds to keep running (default: last --at or key time, plus 1)")
	p.add_argument("--timeout", type=float, default=300, help="wall-clock cap in seconds; exceeding it fails (default 300)")
	p.add_argument("--memory", type=int, default=1024, help="guest memory in MiB (default 1024)")
	p.add_argument("--rtc", metavar="DATETIME", help="the guest clock at power on, e.g. 2026-12-24T12:00:00 (QEMU's -rtc base=; default the host's clock)")
	p.add_argument("--vmem-mb", type=int, default=6144, help="address-space cap for QEMU in MiB, like ulimit -v; 0 for none")
	p.add_argument("--lock", type=Path, default=DEFAULT_LOCK, help=f"shared lock file (default {DEFAULT_LOCK})")
	p.add_argument("--slots", type=int, default=int(os.environ.get("AFTERGLOW_QEMU_SLOTS", "2")),
		help="how many QEMU runs may hold the lock at once: the lock file, then the same name plus .2 and so on (default 2, or $AFTERGLOW_QEMU_SLOTS)")
	p.add_argument("--qemu", default="qemu-system-i386", help="the QEMU binary (default qemu-system-i386)")
	p.add_argument("--compare", metavar="REF", help="compare mode: the reference image")
	p.add_argument("--frame", help="compare mode: the image to check against the reference")
	p.add_argument("--region", help="compare mode: x,y,w,h to compare (default the whole image)")
	p.add_argument("--max-diff", type=int, default=0, help="compare mode: most pixels allowed to differ (default 0)")
	p.add_argument("--tolerance", type=int, default=0, help="compare mode: per-channel difference to ignore (default 0)")
	return p


def main(argv=None):
	args = build_parser().parse_args(argv)
	try:
		if args.compare:
			return compare(args)
		if args.boot == "disk" and not args.disk:
			raise ShotsError("--boot disk needs --disk")
		if args.boot == "cd" and not args.iso:
			raise ShotsError("--iso is required (or use --compare)")
		return capture(args)
	except ShotsError as err:
		print(f"error: {err}", file=sys.stderr)
		return EXIT_USAGE


if __name__ == "__main__":
	sys.exit(main())
