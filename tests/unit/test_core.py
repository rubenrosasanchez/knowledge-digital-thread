"""Pruebas del núcleo (``dt.core``) que no pasan por la línea de comandos."""

from pathlib import Path

import pytest
from rdflib import Graph, Literal, URIRef
from rdflib.compare import isomorphic

from dt.core import (
    IngestError,
    MemoryStore,
    bind,
    find_base,
    find_sources,
    ingest,
    read_sources,
    trace,
)
from dt.queries import cargar, ejecutar

DATA = Path(__file__).resolve().parents[2] / "data"
EX = "urn:dt:test:"


@pytest.mark.parametrize(
    ("consulta", "identificador"),
    [("Q1", "REQ-001"), ("Q2", "PART-Battery"), ("Q4", "PART-FlightCtrl"), ("Q5", "PART-Frame")],
)
def test_bind_da_lo_mismo_que_enlazar_los_parametros_en_rdflib(consulta, identificador):
    grafo = read_sources([DATA / "con-defectos"], base=DATA.parent).graph

    enlazada = [
        {str(variable): str(valor) for variable, valor in fila.asdict().items()}
        for fila in grafo.query(bind(cargar(consulta), id=identificador))
    ]
    esperada = [
        {variable: str(valor) for variable, valor in fila.items()}
        for fila in ejecutar(grafo, consulta, id=identificador)
    ]
    assert enlazada == esperada
    assert esperada


def test_bind_escapa_los_valores_y_sin_parametros_no_cambia_la_consulta():
    consulta = "SELECT ?x WHERE { ?x ?p ?id }"
    assert bind(consulta) == consulta
    assert bind(consulta, id='a" } ; DROP') == (
        'SELECT ?x WHERE { ?x ?p ?id }\nVALUES (?id) { ("a\\" } ; DROP") }\n'
    )


def test_find_base_sube_hasta_la_carpeta_con_pyproject(tmp_path):
    (tmp_path / "pyproject.toml").touch()
    (tmp_path / "data" / "caso").mkdir(parents=True)

    assert find_base(tmp_path / "data" / "caso") == tmp_path.resolve()


def test_find_base_sin_marcas_es_la_carpeta_de_partida(tmp_path, monkeypatch):
    monkeypatch.setattr("dt.core._ROOT_MARKERS", ("no-existe.marca",))
    assert find_base(tmp_path) == tmp_path.resolve()


def test_find_sources_ignora_las_carpetas_ocultas_y_no_repite_ficheros(tmp_path):
    for ruta in ("a.reqif", "pruebas/b.feature", ".oculta/c.feature", "notas.txt"):
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / ruta).touch()

    encontrados = find_sources([tmp_path, tmp_path / "a.reqif"])

    assert sorted(f.relative_to(tmp_path.resolve()).as_posix() for f in encontrados) == [
        "a.reqif",
        "pruebas/b.feature",
    ]


def test_una_ruta_que_no_existe_es_un_error_de_ingesta(tmp_path):
    with pytest.raises(IngestError, match="no-existe.sysml: no existe."):
        find_sources([tmp_path / "no-existe.sysml"])


def test_trace_de_un_caso_de_prueba_no_tiene_cadena_propia():
    almacen = MemoryStore()
    ingest(almacen, [DATA / "con-defectos"], base=DATA.parent)

    with pytest.raises(ValueError, match="TC-01 es un caso de prueba"):
        trace(almacen, "TC-01")


def test_el_grafo_no_depende_de_la_ruta_con_que_se_indican_los_ficheros(monkeypatch):
    absoluta = read_sources([DATA / "sin-defectos"]).graph
    monkeypatch.chdir(DATA)
    relativa = read_sources(["sin-defectos/modelo.sysml", "sin-defectos"]).graph

    assert isomorphic(absoluta, relativa)


def test_memory_store_guarda_copias_y_consulta_cada_grafo_o_su_union():
    almacen = MemoryStore()
    grafo = Graph()
    grafo.add((URIRef(f"{EX}a"), URIRef(f"{EX}p"), Literal(1)))
    almacen.put_graph(f"{EX}uno", grafo)
    almacen.put_graph(f"{EX}dos", f"<{EX}b> <{EX}p> 2 .")

    grafo.add((URIRef(f"{EX}x"), URIRef(f"{EX}p"), Literal(3)))
    almacen.get_graph(f"{EX}uno").add((URIRef(f"{EX}y"), URIRef(f"{EX}p"), Literal(4)))

    consulta = "SELECT ?s WHERE { ?s ?p ?o } ORDER BY ?s"
    assert almacen.query(consulta, default_graph=f"{EX}uno") == [{"s": f"{EX}a"}]
    assert almacen.query(consulta) == [{"s": f"{EX}a"}, {"s": f"{EX}b"}]
    assert almacen.query(consulta, default_graph=f"{EX}no-existe") == []
