"""Hook de MkDocs: regenera la matriz de trazabilidad y la VCRM antes de cada build.

Si existe un informe JUnit (variable DT_JUNIT, por defecto junit.xml en la raíz), la VCRM
usa los resultados de las pruebas.
"""

import os
from pathlib import Path

from dt.docgen import generate


def on_pre_build(config, **kwargs) -> None:
    root = Path(config.config_file_path).parent
    junit = Path(os.environ.get("DT_JUNIT", root / "junit.xml"))
    generate(root, Path(config.docs_dir) / "trazabilidad", junit)
