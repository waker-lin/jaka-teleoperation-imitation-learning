#!/usr/bin/env python3
"""Read-only checks for the operator-selected capture baseline and worker."""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER_SHA256 = "1d44323061b05fd4a90aa197ae1acf6ea90b060bd64a238bc6eb9aaed8406ec7"


def digest(path):
    with path.open("rb") as stream:
        result = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def verify_baseline(root, manifest):
    failures = []
    for relative, expected in manifest["files"].items():
        path = root / relative
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("baseline path escapes project")
        if not path.is_file() or digest(path) != expected:
            failures.append(relative)
    if failures:
        raise ValueError("baseline files changed or missing: " + ", ".join(failures))
    return len(manifest["files"])


def verify_worker(path, expected=WORKER_SHA256):
    if not path.is_file():
        raise ValueError(f"missing selected worker: {path}")
    actual = digest(path)
    if actual != expected:
        raise ValueError(f"selected worker SHA256 mismatch: {actual}")
    if b"JAKA_DH_FEEDBACK_CACHE" not in path.read_bytes():
        raise ValueError("selected worker lacks DH feedback cache support")
    return actual


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--offline", action="store_true", help="verify source only; never contact devices")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    manifest = json.loads((root / "tools/capture_state7_baseline.json").read_text(encoding="utf-8"))
    count = verify_baseline(root, manifest)
    print(f"CAPTURE_BASELINE_UNCHANGED=PASS FILES={count}")
    if not args.offline:
        worker = Path.home() / ".cache/embodied-hand-lab/state7-native-cache-20261126/jaka_servo_worker"
        print("SELECTED_WORKER_SHA256=" + verify_worker(worker))
        for name in ("numpy", "yaml", "cv2", "h5py", "pyarrow", "mujoco", "pyrealsense2"):
            importlib.import_module(name)
        print("STATE7_CAPTURE_PREFLIGHT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
