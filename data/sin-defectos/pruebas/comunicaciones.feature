# language: es
Característica: Comunicaciones

  @REQ-004
  Escenario: TC-04 Alcance del enlace de radio
    Dado un dron a 5 km de la base
    Cuando la base envía una orden
    Entonces el dron la recibe y confirma

  @REQ-005
  Escenario: TC-05 Pérdida de enlace y regreso a la base
    Dado un dron en vuelo a 1 km de la base
    Cuando se corta el enlace de radio durante 11 s
    Entonces el dron vuelve a la base
