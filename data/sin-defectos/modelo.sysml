// Modelo lógico del dron de reparto (caso de estudio).
// Subconjunto de SysML v2 textual que usa la herramienta: package, part, requirement
// por referencia (su texto está en el fichero ReqIF) y satisfy ... by ....
// Versión SIN defectos de trazabilidad.
package DronDeReparto {

    // Partes del modelo. El identificador va en el nombre corto.
    part <'PART-Battery'> battery;
    part <'PART-Frame'> airframe;
    part <'PART-Motors'> motors;
    part <'PART-FlightCtrl'> flightController;
    part <'PART-GPS'> gps;
    part <'PART-Radio'> radio;
    part <'PART-Payload'> payloadBay;
    part <'PART-Proximity'> proximitySensor;

    // Requisitos, referenciados por su identificador.
    requirement <'REQ-001'> autonomia;
    requirement <'REQ-002'> cargaMaxima;
    requirement <'REQ-003'> pesoMaximo;
    requirement <'REQ-004'> alcanceRadio;
    requirement <'REQ-005'> perdidaEnlace;
    requirement <'REQ-006'> bateriaBaja;
    requirement <'REQ-007'> viento;
    requirement <'REQ-008'> obstaculos;
    requirement <'REQ-009'> precisionPosicion;
    requirement <'REQ-010'> aterrizaje;

    // Relaciones de satisfacción.
    satisfy autonomia by battery;
    satisfy autonomia by motors;
    satisfy cargaMaxima by payloadBay;
    satisfy cargaMaxima by airframe;
    satisfy cargaMaxima by motors;
    satisfy pesoMaximo by airframe;
    satisfy pesoMaximo by battery;
    satisfy alcanceRadio by radio;
    satisfy perdidaEnlace by flightController;
    satisfy perdidaEnlace by gps;
    satisfy bateriaBaja by battery;
    satisfy bateriaBaja by radio;
    satisfy viento by flightController;
    satisfy viento by motors;
    satisfy obstaculos by proximitySensor;
    satisfy obstaculos by flightController;
    satisfy precisionPosicion by gps;
    satisfy aterrizaje by flightController;
    satisfy aterrizaje by motors;
}
