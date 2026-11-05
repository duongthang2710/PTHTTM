"""Record the direct dependency versions used in the completed local experiment."""

import platform
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path
from packaging.requirements import Requirement

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from diabetes_lab.settings import ROOT, OUT, save_json

project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
packages = {}
for text in project["project"]["dependencies"]:
    name = Requirement(text).name
    packages[name] = version(name)
save_json(
    OUT / "environment.json",
    dict(
        python=platform.python_version(),
        platform=platform.platform(),
        packages=packages,
    ),
)
(ROOT / "requirements-lock.txt").write_text(
    "\n".join(f"{k}=={v}" for k, v in packages.items()) + "\n", encoding="utf-8"
)
print(
    "Recorded direct dependencies in requirements-lock.txt and outputs/environment.json"
)
