#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Adapt the Xavier CSV to the active Host1x renderer and check CDI coverage."""

import csv
import os
from pathlib import Path
import stat
import sys

import yaml


SOURCE = Path("/usr/share/tegra-cdi/tegra-compute.csv")
STAGE = Path("/run/tegra-cdi")


def device_number(path):
    st = path.lstat()
    if not stat.S_ISCHR(st.st_mode):
        raise ValueError(f"expected a character device at {path}")
    return os.major(st.st_rdev), os.minor(st.st_rdev)


def renderer(sysfs=Path("/sys")):
    driver = sysfs / "bus/host1x/drivers/drm"
    if not (driver / "module").samefile(sysfs / "module/tegra_drm"):
        raise ValueError("unexpected Host1x DRM provider")
    matches = []
    for node in (sysfs / "class/drm").glob("renderD[0-9]*"):
        owner = node / "device/driver"
        if owner.exists() and owner.samefile(driver):
            matches.append(node)
    if len(matches) != 1:
        raise ValueError(f"expected one Host1x renderer, found {len(matches)}")
    node = matches[0]
    path = Path("/dev/dri") / node.name
    major, minor = device_number(path)
    if (node / "dev").read_text().strip() != f"{major}:{minor}":
        raise ValueError(f"{path} changed during discovery")
    return path


def inputs():
    # nvidia-ctk CSV mode can silently omit missing devices and libraries.
    # R36 names igpu0 explicitly. DRM assigns the render minor at runtime.
    yield "dev", renderer()
    with SOURCE.open(newline="") as source:
        for kind, name in csv.reader(source, skipinitialspace=True):
            path = Path(name)
            if kind == "dev":
                device_number(path)
            elif kind != "lib" or not path.is_file():
                raise ValueError(f"invalid or missing Xavier entry {kind} {path}")
            yield kind, path


def verify(spec, rows):
    # Re-read the current devices to catch removal or replacement during
    # generation. Additional library mounts and symlink hooks belong to CTK.
    if spec["kind"] != "nvidia.com/gpu":
        raise ValueError("unexpected CDI kind")
    mounts = {Path(m["hostPath"]).resolve(strict=True)
              for m in spec["containerEdits"]["mounts"]}
    expected = {}
    for kind, path in rows:
        if kind == "dev":
            expected[str(path)] = device_number(path)
        elif path.resolve(strict=True) not in mounts:
            raise ValueError(f"missing library in generated CDI spec: {path}")
    devices = {d["name"]: d["containerEdits"] for d in spec["devices"]}
    for name in ("0", "all"):
        actual = {n["path"]: (n["major"], n.get("minor", 0))
                  for n in devices[name]["deviceNodes"]}
        if actual != expected:
            raise ValueError(f"CDI device {name} differs from Xavier inputs")


def main(action):
    if action == "prepare":
        with (STAGE / "compute.csv").open("w", newline="") as target:
            csv.writer(target, lineterminator="\n").writerows(inputs())
    elif action == "publish":
        staged = STAGE / "nvidia-xavier.yaml"
        verify(yaml.safe_load(staged.read_text()), inputs())
        target = Path("/run/cdi")
        target.mkdir(exist_ok=True)
        staged.replace(target / staged.name)
    else:
        raise ValueError("expected prepare or publish")


if __name__ == "__main__":
    main(sys.argv[1])
