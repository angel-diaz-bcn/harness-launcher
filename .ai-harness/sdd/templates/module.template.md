# Módulo: [Nombre del Módulo / Capacidad]

```yaml
module_id: MOD-[slug]
name: "[Nombre Legible]"
target_path: "src/[ruta_o_capa]/"
scope: "block_[scope].md"
owner: "[responsable/equipo]"
version: "1.0.0"
last_updated: "YYYY-MM-DD"
```

---

## 1. Propósito y Responsabilidades

> Resumen conciso (1-2 párrafos) de la función de este módulo, qué problema resuelve y qué fronteras respeta.

### Lo que hace
- Responsabilidad 1.
- Responsabilidad 2.

### Lo que NO hace (Fronteras explícitas)
- Responsabilidad delegada en otro módulo (ej. `MOD-auth`).
- Prohibición arquitectónica específica.

### Dependencias explícitas
- `MOD-core`: Contratos base, errores tipados y utilidades transversales.
- *(Listar cada `MOD-*` del que depende y el motivo; o `Ninguna` si es módulo hoja).*

---

## 2. Contratos y Tipos Públicos (CT-*)

> Contratos e interfaces que este módulo expone al resto del sistema.
> Las firmas deben ser **fieles a los tipos e interfaces reales en código** (no pseudocódigo inventado). Todo contrato `CT-*` debe llevar su ancla `@sdd CT-NN` en el código que lo define.

### CT-01: [Nombre del Contrato o Interfaz]
- **Símbolo / Archivo:** `src/.../nombre_archivo.ext::NombreContrato`
- **Firma / Estructura:**
  ```typescript
  // Firma fiel al código real (TS / Dart / Python / Go / etc.)
  export interface NombreContrato {
    readonly id: string;
  }
  ```
- **Invariantes del contrato:**
  - Invariante 1.

---

## 3. Reglas de Negocio e Invariantes (BR-*)

> Reglas no negociables que el código debe respetar en todo momento.
> Formato obligatorio: una regla por línea con severidad explícita (`[CRITICAL]`, `[WARNING]`, `[INFO]`).
> **Prohibido agrupar rangos** (ej. `BR-001..010`). Toda regla `BR-*` debe llevar su ancla `@sdd BR-NN` en el código que la implementa.

- **BR-01 [CRITICAL]:** Descripción de la regla de negocio crítica e invariante.
- **BR-02 [WARNING]:** Restricción operativa o validación recomendada.
- **BR-03 [INFO]:** Comportamiento esperado o convención informativa.

---

## 4. Flujos y Procesos Clave

> Descripción de los flujos de ejecución o cambios de estado internos del módulo.

### Flujo: [Nombre del Flujo Principal]
```mermaid
sequenceDiagram
    participant Caller
    participant Module as Este Módulo
    participant Dependency as Dependencia Externa

    Caller->>Module: Invoca operación
    Module->>Dependency: Consulta o muta
    Dependency-->>Module: Respuesta
    Module-->>Caller: Resultado o error tipado
```

- **Paso 1:** Acción inicial.
- **Paso 2:** Validación de invariante.
- **Paso 3:** Emisión de evento o retorno.

---

## 5. Mapa de Implementación

> Símbolos y rutas reales en disco que materializan esta especificación. Toda ruta aquí listada debe existir en disco.

| Contrato / Flujo | Símbolo de Código | Ruta en Disco | Pruebas Unitarias |
|---|---|---|---|
| CT-01 | `NombreContrato` | `src/domain/nombre.ext` | `test/domain/nombre_test.ext` |
| Flujo Principal | `ejecutarOperacion` | `src/application/operacion.ext` | `test/application/operacion_test.ext` |
