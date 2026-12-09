from pathlib import Path

import pytest

from dt import docgen

ROOT = Path(__file__).resolve().parents[2]

REQS_YML = """\
- id: RF-01
  tipo: "funcional"
  modulo: "MOD-ING"
  texto: "El MOD-ING deberá leer ficheros ReqIF."
  descripcion: "Lectura de requisitos."
  metodo: "Test"
  criterio: "Leer un ReqIF."
  oe: "OE3"
  origen: "OE3"
  diseno: "arquitectura 4.2"
- id: RF-02
  tipo: "funcional"
  modulo: "MOD-ING"
  texto: "El MOD-ING deberá leer el subconjunto de SysML v2 definido en ADR-003."
  descripcion: "Lectura del modelo."
  metodo: "Test"
  criterio: "Leer un modelo | con barra."
  oe: "OE3"
  origen: "OE3"
  diseno: "arquitectura 4.2"
- id: RF-03
  tipo: "funcional"
  modulo: "MOD-VAL"
  texto: "El MOD-VAL deberá validar con SHACL."
  descripcion: "Validación."
  metodo: "Test"
  criterio: "Validar."
  oe: "OE4"
  origen: "OE4"
  diseno: "arquitectura 4.6"
- id: RNF-01
  tipo: "no funcional"
  modulo: "MOD-DOC"
  texto: "El MOD-DOC deberá incluir los ADR."
  descripcion: "ADR."
  metodo: "Inspeccion"
  criterio: "Revisar."
  oe: "OE1"
  origen: "OE1"
  diseno: "arquitectura 4.9.7"
"""

MODULES_MD = """\
| Módulo | Función | Ubicación prevista |
| :--- | :--- | :--- |
| `MOD-ING` | Ingesta | src/dt/ingest/ |
| `MOD-VAL` | Validación | src/dt/validation/ y shapes/ |
"""

TEST_FILE = """\
import pytest


@pytest.mark.req("RF-01")
def test_lee_reqif():
    pass


@pytest.mark.req("RF-03")
class TestValidacion:
    def test_a(self):
        pass

    @pytest.mark.req("RF-01")
    def test_b(self):
        pass


def test_sin_marca():
    pass
"""

MODULE_MARK_FILE = """import pytest

pytestmark = [pytest.mark.functional, pytest.mark.req("RF-02")]


def test_a():
    pass


@pytest.mark.req("RF-02", "RF-03")
def test_b():
    pass


class TestC:
    def test_c(self):
        pass
"""

JUNIT = """\
<testsuites><testsuite>
  <testcase classname="tests.unit.test_x" name="test_lee_reqif"/>
  <testcase classname="tests.unit.test_x.TestValidacion" name="test_a[1]"/>
  <testcase classname="tests.unit.test_x.TestValidacion" name="test_a[2]">
    <failure message="boom"/>
  </testcase>
  <testcase classname="tests.unit.test_x.TestValidacion" name="test_b"/>
</testsuite></testsuites>
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "docs" / "requisitos.yml").write_text(REQS_YML, encoding="utf-8")
    (tmp_path / "docs" / "03-requisitos.md").write_text(MODULES_MD, encoding="utf-8")
    (tmp_path / "docs" / "adr" / "adr-001-rdf.md").write_text(
        "# ADR-001\n\nAfecta a RNF-01.\n", encoding="utf-8"
    )
    (tmp_path / "tests" / "unit" / "test_x.py").write_text(TEST_FILE, encoding="utf-8")
    (tmp_path / "junit.xml").write_text(JUNIT, encoding="utf-8")
    return tmp_path


def _by_id(repo: Path) -> dict[str, docgen.Requirement]:
    reqs, _, _ = docgen.link_everything(repo)
    return {r.id: r for r in reqs}


def test_finds_marked_tests_in_functions_and_classes(repo: Path) -> None:
    refs = docgen.find_test_refs(repo / "tests", repo)
    assert refs == {
        "RF-01": [
            "tests/unit/test_x.py::test_lee_reqif",
            "tests/unit/test_x.py::TestValidacion::test_b",
        ],
        "RF-03": [
            "tests/unit/test_x.py::TestValidacion::test_a",
            "tests/unit/test_x.py::TestValidacion::test_b",
        ],
    }


def test_finds_requirements_marked_with_module_level_pytestmark(repo: Path) -> None:
    (repo / "tests" / "unit" / "test_y.py").write_text(MODULE_MARK_FILE, encoding="utf-8")

    refs = docgen.find_test_refs(repo / "tests", repo)

    # RF-02 por pytestmark y, en test_b, también por decorador: se cuenta una sola vez.
    assert refs["RF-02"] == [
        "tests/unit/test_y.py::test_a",
        "tests/unit/test_y.py::test_b",
        "tests/unit/test_y.py::TestC::test_c",
    ]
    assert refs["RF-03"] == [
        "tests/unit/test_x.py::TestValidacion::test_a",
        "tests/unit/test_x.py::TestValidacion::test_b",
        "tests/unit/test_y.py::test_b",
    ]


def test_links_adrs_from_both_directions(repo: Path) -> None:
    reqs = _by_id(repo)
    assert reqs["RF-02"].adrs == {"ADR-003"}  # citado en el requisito
    assert reqs["RNF-01"].adrs == {"ADR-001"}  # el ADR cita el requisito
    assert reqs["RF-01"].adrs == set()


def test_detects_standards(repo: Path) -> None:
    reqs = _by_id(repo)
    assert docgen.standards_of(reqs["RF-01"]) == ["ReqIF"]
    assert docgen.standards_of(reqs["RF-02"]) == ["SysML v2"]
    assert docgen.standards_of(reqs["RF-03"]) == ["SHACL"]


def test_junit_marks_parametrized_test_failed_if_any_case_fails(repo: Path) -> None:
    results = docgen.load_junit(repo / "junit.xml")
    assert results == {
        "tests/unit/test_x.py::test_lee_reqif": True,
        "tests/unit/test_x.py::TestValidacion::test_a": False,
        "tests/unit/test_x.py::TestValidacion::test_b": True,
    }


def test_verification_status(repo: Path) -> None:
    reqs = _by_id(repo)
    results = docgen.load_junit(repo / "junit.xml")
    status = {rid: docgen.verification_status(r, results) for rid, r in reqs.items()}
    assert status == {
        "RF-01": docgen.VERIFIED,
        "RF-02": docgen.NO_TESTS,
        "RF-03": docgen.NOT_VERIFIED,
        "RNF-01": docgen.MANUAL,
    }
    assert docgen.verification_status(reqs["RF-01"], None) == docgen.NOT_RUN


@pytest.mark.req("RF-39")
def test_matrix_relates_every_requirement_to_the_five_element_types(repo: Path) -> None:
    matrix, _ = docgen.generate(repo, repo / "out")
    text = matrix.read_text(encoding="utf-8")
    for rid in ("RF-01", "RF-02", "RF-03", "RNF-01"):
        assert f"**{rid}**" in text
    row = next(line for line in text.splitlines() if "**RF-02**" in line)
    assert "`MOD-ING`" in row and "src/dt/ingest/" in row
    assert "`ADR-003`" in row and "SysML v2" in row and "OE3" in row
    row = next(line for line in text.splitlines() if "**RF-01**" in line)
    assert "`tests/unit/test_x.py::test_lee_reqif`" in row


@pytest.mark.req("RF-40")
def test_vcrm_lists_every_requirement_with_method_and_status(repo: Path) -> None:
    _, vcrm = docgen.generate(repo, repo / "out", repo / "junit.xml")
    text = vcrm.read_text(encoding="utf-8")
    rows = {line.split("|")[1].strip(): line for line in text.splitlines() if "| **" in line}
    assert set(rows) == {"**RF-01**", "**RF-02**", "**RF-03**", "**RNF-01**"}
    assert "| Test |" in rows["**RF-01**"] and rows["**RF-01**"].endswith(f"| {docgen.VERIFIED} |")
    assert rows["**RF-03**"].endswith(f"| {docgen.NOT_VERIFIED} |")
    assert "| Inspeccion |" in rows["**RNF-01**"]
    assert "con barra" in rows["**RF-02**"] and "\\|" in rows["**RF-02**"]


def test_generate_does_not_rewrite_unchanged_files(repo: Path) -> None:
    matrix, _ = docgen.generate(repo, repo / "out")
    mtime = matrix.stat().st_mtime_ns
    docgen.generate(repo, repo / "out")
    assert matrix.stat().st_mtime_ns == mtime


def test_real_repository_requirements_all_appear(tmp_path: Path) -> None:
    matrix, vcrm = docgen.generate(ROOT, tmp_path)
    ids = [r.id for r in docgen.load_requirements(ROOT / "docs" / "requisitos.yml")]
    assert len(ids) == 54
    for text in (matrix.read_text(encoding="utf-8"), vcrm.read_text(encoding="utf-8")):
        assert all(f"**{rid}**" in text for rid in ids)


def test_cli_writes_both_files(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    docgen.main(["--root", str(repo), "--out", str(repo / "o")])
    assert (repo / "o" / "matriz.md").exists() and (repo / "o" / "vcrm.md").exists()
    assert capsys.readouterr().out.count("\n") == 2
