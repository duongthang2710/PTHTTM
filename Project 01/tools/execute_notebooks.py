"""Execute notebooks with the project kernel, preserving outputs for presentation."""

import os
from pathlib import Path
import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parents[1]
os.environ["JUPYTER_PATH"] = str(root / ".jupyter/share/jupyter")
os.environ["IPYTHONDIR"] = str(root / ".jupyter/ipython")
for path in sorted((root / "notebooks").glob("*.ipynb")):
    nb = nbformat.read(path, as_version=4)
    NotebookClient(
        nb,
        timeout=600,
        kernel_name="project01",
        resources={"metadata": {"path": str(root)}},
    ).execute()
    nbformat.write(nb, path)
    print("Executed", path.name, flush=True)
