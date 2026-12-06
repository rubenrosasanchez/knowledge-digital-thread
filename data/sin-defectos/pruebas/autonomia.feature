# language: es
Característica: Autonomía y batería

  @REQ-001
  Escenario: TC-01 Autonomía con la carga máxima
    Dado un dron con la batería completa y 2 kg de carga
    Cuando vuela en estacionario hasta agotar la batería
    Entonces el tiempo de vuelo es de al menos 30 minutos

  @REQ-006
  Escenario: TC-06 Aviso de batería baja
    Dado un dron en vuelo con el 25 % de batería
    Cuando la carga de la batería baja del 20 %
    Entonces la base recibe un aviso de batería baja
