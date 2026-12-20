# SPDX-License-Identifier: MIT
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import tegra_cdi as cdi


class Identity(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.driver = self.root / "bus/host1x/drivers/drm"
        self.driver.mkdir(parents=True)
        self.module = self.root / "module/tegra_drm"
        self.module.mkdir(parents=True)
        (self.driver / "module").symlink_to(self.module)
        self.add_node(128, self.root)
        self.add_node(129, self.driver)

    def add_node(self, minor, driver):
        node = self.root / "class/drm" / f"renderD{minor}"
        (node / "device").mkdir(parents=True)
        (node / "device/driver").symlink_to(driver)
        (node / "dev").write_text(f"226:{minor}\n")

    def test_alternate_renderer(self):
        with patch.object(cdi, "device_number", return_value=(226, 129)):
            self.assertEqual(cdi.renderer(self.root), Path("/dev/dri/renderD129"))

    def test_reassigned_node(self):
        with patch.object(cdi, "device_number", return_value=(226, 128)):
            with self.assertRaisesRegex(ValueError, "changed"):
                cdi.renderer(self.root)

    def test_unbound(self):
        (self.root / "class/drm/renderD129/device/driver").unlink()
        with self.assertRaisesRegex(ValueError, "found 0"):
            cdi.renderer(self.root)

    def test_ambiguous(self):
        self.add_node(130, self.driver)
        with self.assertRaisesRegex(ValueError, "found 2"):
            cdi.renderer(self.root)

    def test_wrong_module(self):
        (self.driver / "module").unlink()
        (self.driver / "module").symlink_to(self.root)
        with self.assertRaisesRegex(ValueError, "provider"):
            cdi.renderer(self.root)

    def test_symlink_is_not_a_character_device(self):
        link = self.root / "link"
        link.symlink_to("/dev/null")
        with self.assertRaisesRegex(ValueError, "character device"):
            cdi.device_number(link)

    def test_fixed_csv_has_no_drm_minor(self):
        text = Path("tegra-compute.csv").read_text()
        self.assertNotIn("/dev/dri/", text)
        self.assertIn("/dev/nvgpu/igpu0/ctrl", text)

    def test_input_gaps(self):
        source = self.root / "bad.csv"
        with (patch.object(cdi, "SOURCE", source),
              patch.object(cdi, "renderer", return_value=Path("/dev/zero"))):
            for kind in ["lib", "dev"]:
                with self.subTest(kind=kind):
                    source.write_text(f"{kind}, {self.root}/missing\n")
                    with self.assertRaises((OSError, ValueError)):
                        list(cdi.inputs())


class Coverage(unittest.TestCase):
    def setUp(self):
        self.rows = [("dev", Path("/dev/null")), ("lib", Path(__file__))]
        self.nodes = [{"path": "/dev/null", "major": 1, "minor": 3}]
        self.spec = {
            "kind": "nvidia.com/gpu",
            "containerEdits": {"mounts": [{"hostPath": __file__}]},
            "devices": [{"name": n, "containerEdits": {"deviceNodes": self.nodes}}
                        for n in ("0", "all")],
        }

    def test_complete(self):
        cdi.verify(self.spec, self.rows)

    def test_partial_group(self):
        self.spec["devices"][1]["containerEdits"]["deviceNodes"] = []
        with self.assertRaisesRegex(ValueError, "all"):
            cdi.verify(self.spec, self.rows)

    def test_wrong_device(self):
        self.nodes[0]["minor"] = 4
        with self.assertRaisesRegex(ValueError, "device 0"):
            cdi.verify(self.spec, self.rows)

    def test_library_missing(self):
        self.spec["containerEdits"]["mounts"] = []
        with self.assertRaisesRegex(ValueError, "missing library"):
            cdi.verify(self.spec, self.rows)
