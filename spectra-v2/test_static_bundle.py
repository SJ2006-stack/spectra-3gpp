import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from static_bundle import ANALYSIS_PAGES, LICENSES, build


class StaticBundleTests(unittest.TestCase):
    def test_packages_only_the_recorded_pages_and_licenses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            offline = root / "offline"
            offline.mkdir()
            index = b'<a href="./pilot.html">Pilot</a>'
            pilot = b'<a href="./SPECTRA.html">Evidence workbench</a>'
            (offline / "SPECTRA.html").write_bytes(index)
            (offline / "pilot.html").write_bytes(pilot)
            (root / ".env").write_text("API_KEY=fixture")
            for page in ANALYSIS_PAGES:
                (offline / page).write_bytes(b'<a href="./SPECTRA.html#analysis">Return</a>')
            licenses = {}
            for name, package in LICENSES.items():
                path = root / "web" / "node_modules" / package / "LICENSE"
                path.parent.mkdir(parents=True)
                contents = f"License for {package}".encode()
                path.write_bytes(contents)
                licenses[f"licenses/{name}.txt"] = contents

            output = build(root)
            self.assertEqual(output, root / "SPECTRA-static.zip")
            with ZipFile(output) as archive:
                self.assertEqual(
                    {name: archive.read(name) for name in archive.namelist()},
                    {
                        "index.html": index,
                        "pilot.html": b'<a href="./index.html">Evidence workbench</a>',
                        **{p: b'<a href="./index.html#analysis">Return</a>' for p in ANALYSIS_PAGES},
                        **licenses,
                    },
                )
            self.assertEqual((offline / "pilot.html").read_bytes(), pilot)
