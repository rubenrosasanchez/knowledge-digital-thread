# Caso de estudio: dron de reparto

Artefactos de ejemplo sobre los que se demuestra la trazabilidad. Son 10 requisitos (ReqIF), 8 partes (SysML v2) y 10 casos de prueba (Gherkin), en dos versiones del mismo sistema.

## Estructura

```text
data/
├── con-defectos/          versión con defectos de trazabilidad inyectados
│   ├── requisitos.reqif
│   ├── modelo.sysml
│   └── pruebas/*.feature
├── sin-defectos/          misma versión con todos los enlaces explícitos
│   ├── requisitos.reqif   (idéntico al de con-defectos)
│   ├── modelo.sysml
│   └── pruebas/*.feature
├── ground-truth.csv       todos los enlaces correctos
└── referencia/
    ├── defectos.csv                      defectos inyectados
    ├── violaciones-shacl-esperadas.csv   violaciones que debe dar cada defecto
    └── consultas-esperadas.json          respuestas esperadas a Q1 a Q6
```

## Cómo se escriben los artefactos

- **Identificadores:** `REQ-001`, `PART-Battery` y `TC-07`.
- **ReqIF:** un objeto por requisito, con tres atributos de texto: `ReqIF.ForeignID` (el identificador), `ReqIF.Name` (el título) y `ReqIF.Text` (la descripción). Los requisitos están redactados con patrones EARS.
- **SysML v2:** partes con su identificador en el nombre corto (`part <'PART-Battery'> battery;`), requisitos por referencia (`requirement <'REQ-001'> autonomia;`, su texto está en el ReqIF) y relaciones `satisfy <requisito> by <parte>;`. El subconjunto está pendiente de confirmar con quien haga D3, y no se ha probado con ningún analizador de SysML v2.
- **Gherkin:** en español. Cada escenario empieza por su identificador (`Escenario: TC-07 ...`) y lleva la etiqueta `@REQ-xxx` del requisito que verifica.

## Los enlaces

Hay dos tipos: `satisfiedBy` (de un requisito a una parte) y `validatesRequirement` (de una prueba a un requisito). `ground-truth.csv` lista los 29 enlaces correctos y marca cuáles aparecen de forma explícita en cada versión. En la versión con defectos hay 9 enlaces **implícitos**: son correctos, pero no figuran en los artefactos y solo pueden proponerse con IA.

## Defectos inyectados (versión con defectos)

| Defecto | Qué falta | Violaciones SHACL |
|---|---|---|
| DEF-01 | `satisfy` de REQ-004 | Requisito sin satisfacer (REQ-004) |
| DEF-02 | `satisfy` de REQ-009 | Requisito sin satisfacer (REQ-009) |
| DEF-03 | Etiqueta `@REQ-004` en TC-04 | Prueba huérfana (TC-04) y requisito sin verificar (REQ-004) |
| DEF-04 | Etiqueta `@REQ-008` en TC-08 | Prueba huérfana (TC-08) y requisito sin verificar (REQ-008) |
| DEF-05 | Etiqueta `@REQ-010` en TC-10 | Prueba huérfana (TC-10) y requisito sin verificar (REQ-010) |

Son 8 violaciones en total. Además hay cuatro **omisiones sin violación** (REQ-002 con PART-Motors, REQ-003 con PART-Battery, REQ-006 con PART-Radio y REQ-007 con PART-Motors): son enlaces implícitos que SHACL no detecta, porque esos requisitos siguen satisfechos por otra parte.

La versión sin defectos sirve para medir los falsos positivos de la validación: no debe dar ninguna violación.

## Consultas esperadas

`referencia/consultas-esperadas.json` guarda las respuestas a Q1 a Q6 para cada versión. Se calculan a partir de `ground-truth.csv` y no con la herramienta. En Q1 se devuelven las partes que satisfacen el requisito y las pruebas que lo validan; en Q5, los artefactos alcanzables siguiendo `satisfiedBy` y `validatesRequirement` en ambos sentidos.
