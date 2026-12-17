## ADDED Requirements

### Requirement: Formulario de demostración en la raíz

`GET /` SHALL devolver una página HTML en UTF-8 con un campo por predictor, con las mismas
categorías que la validación compartida, que envía el paciente a `POST /predict` y muestra la
respuesta. SHALL NOT cargar recursos de otros sitios ni formar parte del esquema OpenAPI, y
SHALL avisar de que solo admite pacientes inventados y no es un diagnóstico.

#### Scenario: Consulta desde el navegador
- **WHEN** se rellena el ejemplo y se pulsa Predecir con el modelo cargado
- **THEN** la página muestra clase, probabilidad, umbral y versión devueltos por `/predict`

#### Scenario: Campo inválido
- **WHEN** la API responde 422
- **THEN** la página marca los campos indicados y no muestra ninguna predicción
