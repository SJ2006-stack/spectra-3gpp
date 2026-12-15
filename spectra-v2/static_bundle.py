"""Package the recorded SPECTRA workbench for a static host."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
ANALYSIS_PAGES = ("impact.html", "review.html", "ns3.html", "compare.html", "cost.html", "breakdown.html", "report.html")
LICENSES = {
    "geist": "@fontsource-variable/geist",
    "geist-mono": "@fontsource-variable/geist-mono",
    "phosphor-icons-react": "@phosphor-icons/react",
    "react": "react",
    "react-dom": "react-dom",
    "scheduler": "scheduler",
}


def build(root: Path = ROOT, output: Path | None = None) -> Path:
    output = output if output is not None else root / "SPECTRA-static.zip"
    offline = root / "offline"
    index = (offline / "SPECTRA.html").read_bytes()
    pilot = (offline / "pilot.html").read_bytes()
    old_link = b'href="./SPECTRA.html"'
    if pilot.count(old_link) != 1:
        raise ValueError("Expected one return link to SPECTRA.html in the offline pilot.")
    entries = {
        "index.html": index,
        "pilot.html": pilot.replace(old_link, b'href="./index.html"'),
    }
    if (offline / "ambiguity.html").is_file():
        entries["ambiguity.html"] = (offline / "ambiguity.html").read_bytes().replace(old_link, b'href="./index.html"')
    for asset in ('editions.html','sample-audit.csv','scope.txt','explorer.html','walkthrough.mp4'):
        if (offline/asset).is_file():
            entries[asset]=(offline/asset).read_bytes()
    for page in ANALYSIS_PAGES:
        if (offline / page).is_file():
            entries[page] = (offline / page).read_bytes().replace(b'./SPECTRA.html', b'./index.html')
    modules = root / "web" / "node_modules"
    for name, package in LICENSES.items():
        entries[f"licenses/{name}.txt"] = (modules / package / "LICENSE").read_bytes()

    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, contents in entries.items():
            archive.writestr(name, contents)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Path for the static ZIP.")
    print(build(output=parser.parse_args().output))
