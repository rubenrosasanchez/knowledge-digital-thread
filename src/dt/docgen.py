"""Genera la matriz de trazabilidad y la matriz de verificación (VCRM) del proyecto.

Fuentes:

- ``docs/requisitos.yml``: requisitos con su módulo, OE y método de verificación.
- ``docs/03-requisitos.md``: tabla de módulos con su ubicación en el repositorio.
- ``docs/adr/*.md``: ADR; se relacionan con los requisitos que citan y con los que los citan.
- ``tests/**/*.py``: pruebas marcadas con ``@pytest.mark.req("RF-xx")``, en la función, en la
  clase o en todo el módulo con ``pytestmark``.
- Un informe JUnit de pytest (opcional) con el resultado de las pruebas.

Uso: ``python -m dt.docgen [--root .] [--junit junit.xml] [--out docs/trazabilidad]``.
"""

from __future__ import annotations

import argparse
import ast
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REQ_ID = re.compile(r"\bRN?F-\d{2}\b")
ADR_ID = re.compile(r"\bADR-(\d{3})\b", re.IGNORECASE)
MODULE_ROW = re.compile(r"^\|\s*`(MOD-[A-Z]+)`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")

# Estándares del planteamiento y patrón con el que se reconocen en el texto de un requisito.
STANDARDS: dict[str, re.Pattern[str]] = {
    "ReqIF": re.compile(r"\bReqIF\b"),
    "SysML v2": re.compile(r"\bSysML\b"),
    "Gherkin": re.compile(r"\bGherkin\b|\.feature\b"),
    "RDF/OWL": re.compile(r"\bRDF\b|\bOWL\b|\bTurtle\b|\bontolog", re.IGNORECASE),
    "OSLC": re.compile(r"\bOSLC\b"),
    "Dublin Core": re.compile(r"\bDublin Core\b"),
    "SHACL": re.compile(r"\bSHACL\b"),
    "SPARQL": re.compile(r"\bSPARQL\b|\bQ[1-6]\b|Graph Store Protocol"),
}

VERIFIED = "Verificado"
NOT_VERIFIED = "No verificado"
NOT_RUN = "Sin ejecutar"
NO_TESTS = "Sin pruebas"
MANUAL = "Pendiente (manual)"


@dataclass
class Requirement:
    id: str
    tipo: str
    modulo: str
    oe: str
    metodo: str
    descripcion: str
    texto: str = ""
    criterio: str = ""
    origen: str = ""
    diseno: str = ""
    adrs: set[str] = field(default_factory=set)
    tests: list[str] = field(default_factory=list)

    @property
    def searchable(self) -> str:
        return " ".join([self.texto, self.criterio, self.origen, self.diseno])


def load_requirements(path: Path) -> list[Requirement]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    fields = Requirement.__dataclass_fields__
    return [
        Requirement(**{k: str(v) for k, v in item.items() if k in fields and k not in ("adrs",)})
        for item in data
    ]


def load_modules(path: Path) -> dict[str, str]:
    """Lee la tabla de módulos (``| `MOD-XXX` | función | ubicación |``)."""
    if not path.exists():
        return {}
    modules = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if match := MODULE_ROW.match(line):
            modules[match.group(1)] = match.group(3)
    return modules


def load_adrs(adr_dir: Path) -> dict[str, set[str]]:
    """Devuelve, por cada ADR, los requisitos que cita."""
    adrs: dict[str, set[str]] = {}
    if not adr_dir.is_dir():
        return adrs
    for path in sorted(adr_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = ADR_ID.search(path.stem.replace("adr-", "ADR-")) or ADR_ID.search(text)
        if match:
            adrs[f"ADR-{match.group(1)}"] = set(REQ_ID.findall(text))
    return adrs


def _marked_requirements(decorators: list[ast.expr]) -> list[str]:
    ids = []
    for dec in decorators:
        if (
            isinstance(dec, ast.Call)
            and isinstance(dec.func, ast.Attribute)
            and dec.func.attr == "req"
            and isinstance(dec.func.value, ast.Attribute)
            and dec.func.value.attr == "mark"
        ):
            ids += [a.value for a in dec.args if isinstance(a, ast.Constant)]
    return ids


def _module_requirements(body: list[ast.stmt]) -> list[str]:
    """Requisitos de ``pytestmark = pytest.mark.req(...)`` (o de una lista de marcas) del módulo."""
    ids = []
    for node in body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "pytestmark" for target in node.targets
        ):
            value = node.value
            marks = value.elts if isinstance(value, ast.List | ast.Tuple) else [value]
            ids += _marked_requirements(marks)
    return ids


def find_test_refs(tests_dir: Path, root: Path) -> dict[str, list[str]]:
    """Devuelve, por requisito, los identificadores de las pruebas marcadas con él.

    El identificador es ``ruta/del/fichero.py::[Clase::]test``, como el nodeid de pytest.
    """
    refs: dict[str, list[str]] = {}
    for path in sorted(tests_dir.rglob("test_*.py")):
        rel = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        module_reqs = _module_requirements(tree.body)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
                for req in dict.fromkeys(module_reqs + _marked_requirements(node.decorator_list)):
                    refs.setdefault(req, []).append(f"{rel}::{node.name}")
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                class_reqs = module_reqs + _marked_requirements(node.decorator_list)
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name.startswith("test"):
                        reqs = dict.fromkeys(class_reqs + _marked_requirements(item.decorator_list))
                        for req in reqs:
                            refs.setdefault(req, []).append(f"{rel}::{node.name}::{item.name}")
    return refs


def load_junit(path: Path) -> dict[str, bool]:
    """Devuelve, por nodeid de prueba, si todas sus ejecuciones pasaron."""
    results: dict[str, bool] = {}
    for case in ET.parse(path).iter("testcase"):
        parts = case.get("classname", "").split(".")
        name = case.get("name", "").split("[", 1)[0]
        # classname = paquete.modulo[.Clase]; el módulo es el último elemento que empieza por test_.
        idx = max((i for i, p in enumerate(parts) if p.startswith("test_")), default=len(parts) - 1)
        nodeid = "/".join(parts[: idx + 1]) + ".py::" + "::".join([*parts[idx + 1 :], name])
        passed = not any(case.find(tag) is not None for tag in ("failure", "error", "skipped"))
        results[nodeid] = results.get(nodeid, True) and passed
    return results


def verification_status(req: Requirement, results: dict[str, bool] | None) -> str:
    if req.metodo != "Test":
        return MANUAL
    if not req.tests:
        return NO_TESTS
    if results is None:
        return NOT_RUN
    if all(results.get(t, False) for t in req.tests):
        return VERIFIED
    return NOT_VERIFIED


def standards_of(req: Requirement) -> list[str]:
    return [name for name, pattern in STANDARDS.items() if pattern.search(req.searchable)]


def link_everything(root: Path) -> tuple[list[Requirement], dict[str, str], dict[str, set[str]]]:
    reqs = load_requirements(root / "docs" / "requisitos.yml")
    modules = load_modules(root / "docs" / "03-requisitos.md")
    adrs = load_adrs(root / "docs" / "adr")
    tests = find_test_refs(root / "tests", root) if (root / "tests").is_dir() else {}
    for req in reqs:
        req.adrs = {f"ADR-{n}" for n in ADR_ID.findall(req.searchable)}
        req.adrs |= {adr for adr, cited in adrs.items() if req.id in cited}
        req.tests = tests.get(req.id, [])
    return reqs, modules, adrs


def _cell(items: list[str] | set[str]) -> str:
    return "<br>".join(f"`{i}`" for i in sorted(items)) or "—"


def render_matrix(reqs: list[Requirement], modules: dict[str, str]) -> str:
    lines = [
        "# Matriz de trazabilidad",
        "",
        "Generada por `python -m dt.docgen` a partir de `docs/requisitos.yml`, los ADR de "
        "`docs/adr/` y las pruebas marcadas con `@pytest.mark.req`. No se edita a mano.",
        "",
        "| Requisito | OE | Módulo | Ubicación | ADR | Estándares | Pruebas |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in reqs:
        lines.append(
            f"| **{r.id}** {r.descripcion} | {r.oe} | `{r.modulo}` | {modules.get(r.modulo, '—')} "
            f"| {_cell(r.adrs)} | {', '.join(standards_of(r)) or '—'} | {_cell(r.tests)} |"
        )
    lines += [
        "",
        "## Requisitos por objetivo específico",
        "",
        "| OE | Requisitos |",
        "| :--- | :--- |",
    ]
    by_oe: dict[str, list[str]] = {}
    for r in reqs:
        by_oe.setdefault(r.oe, []).append(r.id)
    for oe in sorted(by_oe):
        lines.append(f"| {oe} | {', '.join(by_oe[oe])} |")
    return "\n".join(lines) + "\n"


def render_vcrm(reqs: list[Requirement], results: dict[str, bool] | None) -> str:
    statuses = [verification_status(r, results) for r in reqs]
    source = "el último informe JUnit de pytest" if results is not None else "ningún informe"
    lines = [
        "# Matriz de verificación (VCRM)",
        "",
        f"Generada por `python -m dt.docgen` con {source}. Un requisito de método Test está "
        "verificado si tiene al menos una prueba asociada y todas pasan; el resto de métodos "
        "se verifican a mano según su criterio.",
        "",
        "| Estado | Requisitos |",
        "| :--- | ---: |",
    ]
    for status in (VERIFIED, NOT_VERIFIED, NOT_RUN, NO_TESTS, MANUAL):
        lines.append(f"| {status} | {statuses.count(status)} |")
    lines += [
        "",
        "| Requisito | Método | Criterio | Pruebas | Estado |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r, status in zip(reqs, statuses, strict=True):
        criterio = r.criterio.replace("|", "\\|")
        lines.append(f"| **{r.id}** | {r.metodo} | {criterio} | {_cell(r.tests)} | {status} |")
    return "\n".join(lines) + "\n"


def _write_if_changed(path: Path, content: str) -> None:
    # Evita reescrituras idénticas, que harían que `mkdocs serve` reconstruyese en bucle.
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def generate(root: Path, out_dir: Path, junit: Path | None = None) -> tuple[Path, Path]:
    reqs, modules, _ = link_everything(root)
    results = load_junit(junit) if junit and junit.exists() else None
    out_dir.mkdir(parents=True, exist_ok=True)
    matrix, vcrm = out_dir / "matriz.md", out_dir / "vcrm.md"
    _write_if_changed(matrix, render_matrix(reqs, modules))
    _write_if_changed(vcrm, render_vcrm(reqs, results))
    return matrix, vcrm


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--junit", type=Path, default=None, help="informe JUnit de pytest")
    parser.add_argument("--out", type=Path, default=None, help="por defecto, docs/trazabilidad")
    args = parser.parse_args(argv)
    out = args.out or args.root / "docs" / "trazabilidad"
    for path in generate(args.root, out, args.junit):
        print(path)


if __name__ == "__main__":
    main()
