# Construcción, pruebas, documentación, despliegue y carga del caso de estudio (B6, RNF-04).
#
# Solo necesita Docker con Compose v2 y make: el lint, las pruebas y la documentación se ejecutan
# en el servicio tools de docker-compose.yml, y la carga del caso de estudio en el de la app.
# make all lo hace todo, sin intervención manual; make help lista los objetivos.

COMPOSE ?= docker compose
DOCKER ?= docker
# Versión del caso de estudio que se carga en el grafo main (con-defectos o sin-defectos).
CASO ?= con-defectos

TOOLS := $(COMPOSE) run --rm --build tools
DOCS_CONTAINER := dt-docs

.DEFAULT_GOAL := help
.NOTPARALLEL:
.PHONY: all help build up lint test docs load down clean

all: build up lint test docs load ## Construye, despliega, prueba, documenta y carga el caso de estudio
	@echo ""
	@echo "Listo. El caso de estudio ($(CASO)) está cargado en el grafo main."
	@echo "  Interfaz:      http://localhost:8501"
	@echo "  Fuseki:        http://localhost:3030"
	@echo "  Documentación: site/index.html"

help: ## Muestra los objetivos disponibles
	@grep -E '^[a-z]+:.*## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*## "}; {printf "  %-8s %s\n", $$1, $$2}'

build: ## Construye las imágenes de Fuseki, de la app y de herramientas
	$(COMPOSE) --profile tools build

up: ## Arranca Fuseki y la interfaz, espera a que respondan y crea los grafos
	$(COMPOSE) up -d --wait fuseki app
	$(COMPOSE) run --rm fuseki-init

lint: ## Comprueba el estilo y el formato con Ruff
	$(COMPOSE) run --rm --build --no-deps tools ruff check src tests
	$(COMPOSE) run --rm --no-deps tools ruff format --check src tests

test: ## Ejecuta todas las pruebas, también las funcionales contra Fuseki
	$(TOOLS) pytest --junitxml=/informes/junit.xml

docs: ## Genera la documentación en site/, con la VCRM según el resultado de las pruebas
	-@$(DOCKER) rm -f $(DOCS_CONTAINER) >/dev/null 2>&1
	$(COMPOSE) run --build --no-deps --name $(DOCS_CONTAINER) -e DT_DOCS_OFFLINE=true tools \
		mkdocs build --strict --no-directory-urls --site-dir /tmp/site
	rm -rf site
	$(DOCKER) cp $(DOCS_CONTAINER):/tmp/site site
	$(DOCKER) rm $(DOCS_CONTAINER) >/dev/null

load: ## Carga el caso de estudio en el grafo main (CASO=con-defectos o sin-defectos) y lo valida
	$(COMPOSE) run --rm app dt ingest data/$(CASO)
# FIXME: descomentar tras completar E4 (#33). Carga en el grafo suggestions las sugerencias de la
# IA o, sin token, las precalculadas de data/suggestions.ttl. Ajustar la orden a la de E4.
#	$(COMPOSE) run --rm app dt suggest
	$(COMPOSE) run --rm app dt validate

down: ## Detiene los servicios y conserva los datos de Fuseki
	$(COMPOSE) --profile tools down

clean: ## Detiene los servicios y borra los datos de Fuseki, los informes y site/
	$(COMPOSE) --profile tools down --volumes --remove-orphans
	rm -rf site
