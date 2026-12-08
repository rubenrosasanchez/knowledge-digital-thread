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
├── suggestions.ttl        enlaces sugeridos por la IA para con-defectos (pendientes de revisión)
└── referencia/
    ├── defectos.csv                      defectos inyectados
    ├── violaciones-shacl-esperadas.csv   violaciones que debe dar cada defecto
    └── consultas-esperadas.json          respuestas esperadas a Q1 a Q6
```

## Cómo se escriben los artefactos

- **Identificadores:** `REQ-001`, `PART-Battery` y `TC-07`.
- **ReqIF:** un objeto por requisito, con tres atributos de texto: `ReqIF.ForeignID` (el identificador), `ReqIF.Name` (el título) y `ReqIF.Text` (la descripción). Los requisitos están redactados con patrones EARS.
- **SysML v2:** partes con su identificador en el nombre corto (`part <'PART-Battery'> battery;`), requisitos por referencia (`requirement <'REQ-001'> autonomia;`, su texto está en el ReqIF) y relaciones `satisfy autonomia by battery;`, que se escriben con los nombres declarados en el fichero. El subconjunto está definido en el ADR-003 y los dos modelos se validaron con el Pilot Implementation de SysML v2. Hay que evitar sus palabras reservadas: `frame` no se puede usar como nombre, y por eso la parte `PART-Frame` se llama `airframe`.
- **Gherkin:** en español. Cada escenario empieza por su identificador (`Escenario: TC-07 ...`) y lleva la etiqueta `@REQ-xxx` del requisito que verifica.

## Los enlaces

Hay dos tipos: `satisfiedBy` (de un requisito a una parte) y `validatesRequirement` (de una prueba a un requisito). `ground-truth.csv` lista los 29 enlaces correctos y marca cuáles aparecen de forma explícita en cada versión. En la versión con defectos hay 9 enlaces **implícitos**: son correctos, pero no figuran en los artefactos y solo pueden proponerse con IA (ver [Sugerencias precalculadas](#sugerencias-precalculadas)).

## Defectos inyectados (versión con defectos)

`referencia/defectos.csv` los lista todos con su identificador, su tipo y el lugar donde se inyectan: el fichero (relativo a la carpeta de cada versión), la línea de la versión sin defectos que se ha quitado y el elemento quitado.

| Defecto | Qué falta | Dónde | Violaciones SHACL |
|---|---|---|---|
| DEF-01 | `satisfy` de REQ-004 | `modelo.sysml`, línea 37 | Requisito sin satisfacer (REQ-004) |
| DEF-02 | `satisfy` de REQ-009 | `modelo.sysml`, línea 46 | Requisito sin satisfacer (REQ-009) |
| DEF-03 | Etiqueta `@REQ-004` en TC-04 | `pruebas/comunicaciones.feature`, línea 4 | Prueba huérfana (TC-04) y requisito sin verificar (REQ-004) |
| DEF-04 | Etiqueta `@REQ-008` en TC-08 | `pruebas/vuelo.feature`, línea 10 | Prueba huérfana (TC-08) y requisito sin verificar (REQ-008) |
| DEF-05 | Etiqueta `@REQ-010` en TC-10 | `pruebas/vuelo.feature`, línea 16 | Prueba huérfana (TC-10) y requisito sin verificar (REQ-010) |

Son 8 violaciones en total. Además hay cuatro **omisiones sin violación**: son enlaces implícitos que SHACL no detecta, porque esos requisitos siguen satisfechos por otra parte.

| Omisión | Qué falta | Dónde |
|---|---|---|
| OMISION-1 | `satisfy` de REQ-002 por PART-Motors | `modelo.sysml`, línea 34 |
| OMISION-2 | `satisfy` de REQ-003 por PART-Battery | `modelo.sysml`, línea 36 |
| OMISION-3 | `satisfy` de REQ-006 por PART-Radio | `modelo.sysml`, línea 41 |
| OMISION-4 | `satisfy` de REQ-007 por PART-Motors | `modelo.sysml`, línea 43 |

Las líneas son las de la versión sin defectos, donde sí está el elemento.

La versión sin defectos sirve para medir los falsos positivos de la validación: no debe dar ninguna violación.

## Consultas esperadas

`referencia/consultas-esperadas.json` guarda las respuestas a Q1 a Q6 para cada versión. Se calculan a partir de `ground-truth.csv` y no con la herramienta. En Q1 se devuelven las partes que satisfacen el requisito y las pruebas que lo validan; en Q5, los artefactos alcanzables siguiendo `satisfiedBy` y `validatesRequirement` en ambos sentidos.

## Sugerencias precalculadas

`suggestions.ttl` guarda los enlaces que propuso el modelo de lenguaje para la versión con defectos, como `dt:SuggestedLink` con estado `pending`. Se cargan cuando no hay credenciales del Copilot SDK (RF-15). Se generan con el token en el entorno, nunca en un fichero del repositorio:

```bash
GH_TOKEN=$(gh auth token) uv run python -m dt.linking.generate
```

En PowerShell: `$env:GH_TOKEN = (gh auth token); uv run python -m dt.linking.generate`. El token debe ser `gho_`, `ghu_` o `github_pat_` con el permiso "Copilot Requests"; los clásicos `ghp_` no valen. El modelo se elige con `DT_COPILOT_MODEL` y, si no se indica, se usa el del SDK.

| Fecha | Modelo | Comando | Sugerencias |
|---|---|---|---|
| 2026-12-08 | predeterminado del SDK | `uv run python -m dt.linking.generate --version con-defectos` | 13 |

La cabecera de `suggestions.ttl` repite estos datos. Hay que regenerarlo si cambia el caso de estudio.
