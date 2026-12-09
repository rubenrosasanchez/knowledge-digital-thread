import dt


def test_package_exposes_version() -> None:
    assert dt.__version__ == "1.0.0"


def test_rdflib_is_available() -> None:
    from rdflib import Graph

    assert len(Graph()) == 0
