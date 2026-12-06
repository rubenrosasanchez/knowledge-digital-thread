# language: es
Característica: Carga y peso

  @REQ-002
  Escenario: TC-02 Transporte de la carga máxima
    Dado un dron en el suelo con un paquete de 2 kg
    Cuando despega y se mantiene a 10 m de altura
    Entonces transporta el paquete sin pérdida de altura

  @REQ-003
  Escenario: TC-03 Peso con la carga máxima
    Dado un dron con la carga máxima cargada
    Cuando se pesa el conjunto
    Entonces el peso es de 5 kg como máximo
