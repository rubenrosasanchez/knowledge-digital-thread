# Apache Jena Fuseki con versión fijada y checksum verificado.
FROM eclipse-temurin:21-jre-noble

ARG FUSEKI_VERSION=6.3.0
ARG FUSEKI_SHA512=9381800dd5644abbb6a347424229d2f0cfbf721a7afebe33a19c812a1196c3f6d558c34c854a96c671ea7d7b23141ccb163d0673c69e99236f04a2e51ca82505

ENV FUSEKI_HOME=/opt/fuseki \
    FUSEKI_BASE=/fuseki \
    JAVA_OPTIONS="-Xmx1g"

# --retry: Maven Central responde a veces 429 a los runners del CI. curl reintenta esos errores
# (y los 5xx) antes de darse por vencido; el SHA-512 de abajo sigue comprobando el fichero.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p "$FUSEKI_HOME" "$FUSEKI_BASE/databases" \
    && curl -fsSL --retry 5 --retry-delay 10 -o "$FUSEKI_HOME/fuseki-server.jar" \
       "https://repo1.maven.org/maven2/org/apache/jena/jena-fuseki-server/${FUSEKI_VERSION}/jena-fuseki-server-${FUSEKI_VERSION}.jar" \
    && echo "${FUSEKI_SHA512}  $FUSEKI_HOME/fuseki-server.jar" | sha512sum -c - \
    && useradd --system --uid 10001 --home-dir "$FUSEKI_BASE" fuseki \
    && chown -R fuseki:fuseki "$FUSEKI_BASE"

COPY --chown=fuseki:fuseki config.ttl /fuseki/config.ttl

USER fuseki
WORKDIR /fuseki
VOLUME ["/fuseki/databases"]
EXPOSE 3030

HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=10 \
    CMD curl -fsS http://localhost:3030/$/ping || exit 1

ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTIONS -jar \"$FUSEKI_HOME/fuseki-server.jar\" --config=/fuseki/config.ttl"]
