# language: es
Característica: Vuelo

  @REQ-007
  Escenario: TC-07 Estabilidad con viento de 40 km/h
    Dado un dron en estacionario con viento de 40 km/h
    Cuando se mide su posición durante 60 s
    Entonces el error de posición es de 1 m como máximo

  @REQ-008
  Escenario: TC-08 Detención ante un obstáculo
    Dado un dron que avanza hacia un obstáculo
    Cuando el obstáculo queda a menos de 5 m
    Entonces el dron se detiene

  @REQ-010
  Escenario: TC-10 Aterrizaje en 30 segundos
    Dado un dron en vuelo a 30 m de altura
    Cuando recibe la orden de aterrizaje
    Entonces se posa en 30 s como máximo
