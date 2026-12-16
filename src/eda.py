"""Ejecuta celdas Python de un notebook confiable, sin modificarlo ni guardar salidas."""

import json
from pathlib import Path
from typing import Any

DEFAULT_NOTEBOOK = Path(__file__).resolve().parents[1] / "notebooks" / "01_eda.ipynb"


def run_notebook(notebook_path: Path = DEFAULT_NOTEBOOK) -> dict[str, Any]:
    """Comparte variables entre celdas, no entre ejecuciones; propaga los errores.

    No es un sandbox ni interpreta magias de IPython. Solo debe recibir código confiable.

    Publica `__notebook_path__` en el espacio de nombres: es el contrato con el notebook,
    que lo necesita para acreditar su propia procedencia sobre el fichero que de verdad se
    ejecutó y no sobre una ruta fija (#86). Quien lo renombre debe cambiar también la celda
    que construye el resumen; sin la variable, esa celda recurre a la ruta del repositorio,
    que es el camino de Jupyter.
    """
    notebook_path = Path(notebook_path).resolve()
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    namespace: dict[str, Any] = {"__name__": "__main__", "__notebook_path__": notebook_path}
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] == "code":
            code = compile("".join(cell["source"]), f"{notebook_path}:cell-{index}", "exec")
            exec(code, namespace)
    return namespace


if __name__ == "__main__":
    run_notebook()
