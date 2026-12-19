"""Execute from cleared outputs and a fresh kernel. Discard transient metadata."""

import os
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parents[1]
os.chdir(root)
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
path = root / "analysis.ipynb"
nb = nbformat.read(path, as_version=4)
for cell in nb.cells:
    if cell.cell_type == "code":
        cell.outputs = []
        cell.execution_count = None
client = NotebookClient(
    nb, timeout=120, kernel_name="python3", allow_errors=False, record_timing=False
)
client.execute(cwd=str(root))
count = 0
for cell in nb.cells:
    cell.metadata = {}
    if cell.cell_type == "code":
        count += 1
        if cell.execution_count != count or any(
            out.output_type == "error" for out in cell.outputs
        ):
            raise RuntimeError("Incomplete execution")
        for out in cell.outputs:
            if "metadata" in out:
                out.metadata = {}
nb.metadata = {
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}
}
nbformat.validate(nb)
nbformat.write(nb, path)
print(f"Clean notebook passed. {count} code cells executed in order.")
