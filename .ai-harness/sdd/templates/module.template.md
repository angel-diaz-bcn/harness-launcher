# Módulo: [Nombre del módulo / capacidad]

```yaml
module_id: MOD-[slug]
name: "[Nombre legible]"
target_path: "src/[ruta_o_capa]/"
scope: "block_[scope].md"
owner: "[responsable/equipo]"
version: "1.0.0"
last_updated: "YYYY-MM-DD"
```

---

## 1. Propósito y responsabilidades

> Resumen conciso (1-2 párrafos) de la función de este módulo, qué problema resuelve y qué fronteras respeta.
> Si es un store global, motor de cálculo o capa de persistencia compleja, documentarlo aquí como módulo dedicado (`MOD-<nombre>-engine`).

### Lo que hace
- Responsabilidad 1.
- Responsabilidad 2.

### Lo que NO hace (fronteras explícitas)
- Responsabilidad delegada en otro módulo (ej. `MOD-auth`).
- Prohibición arquitectónica específica.

### Dependencias explícitas
- Módulos o stores consumidos: `MOD-[dependencia]` (indicar motivo o contrato consumido; si no tiene, indicar `Ninguna`).

---

## 2. Contratos y tipos públicos (CT-*)

> Contratos e interfaces reales que este módulo expone al resto del sistema.
> **Regla:** usar firmas fieles a los tipos/interfaces reales del código fuente (prohibido inventar pseudocódigo o símbolos inexistentes).

### CT-01: [Nombre del contrato o interfaz]
- **Símbolo / archivo:** `src/.../nombre_archivo.ext::Simbolo`
- **Ancla en código:** `@sdd CT-01`
- **Firma / estructura:**
  ```typescript
  // o Dart / Python (fiel al tipo real en disco)
  interface NombreContrato {
    id: string;
    // ...
  }
  ```
- **Invariantes del contrato:**
  - Invariante 1.

---

## 3. Reglas de negocio e invariantes (BR-*)

> Reglas individuales con severidad explícita (`[CRITICAL]`, `[WARNING]`, `[INFO]`).
> **Prohibido agrupar rangos** (ej. nunca escribir `BR-001..010`): cada regla debe ser individual para admitir deltas `[+]` / `[~]` / `[-]` y anclas `@sdd`.
> Todas las reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` deben contar con su ancla `@sdd` en código (`// @sdd BR-01` o `# @sdd BR-01`).

- **BR-01** `[CRITICAL]`: Descripción verificable de la regla de negocio crítica.
- **BR-02** `[WARNING]`: Restricción operativa o validación recomendada.
- **BR-03** `[INFO]`: Comportamiento informativo o convención de dominio.

---

## 4. Flujos y procesos clave

> Descripción de los flujos de ejecución o cambios de estado internos del módulo.

### Flujo: [Nombre del flujo principal]
```mermaid
sequenceDiagram
    participant Caller
    participant Module as Este módulo
    participant Dependency as Dependencia externa

    Caller->>Module: Invoca operación
    Module->>Dependency: Consulta o muta
    Dependency-->>Module: Respuesta
    Module-->>Caller: Resultado o error tipado
```

- **Paso 1:** acción inicial.
- **Paso 2:** validación de invariante.
- **Paso 3:** emisión de evento o retorno.

### Especificación funcional de UI (obligatorio si el módulo tiene interfaz de usuario)
> Documentar aquí todos los elementos interactivos visibles, no solo tipos técnicos:
- **Menús, botoneras y barras de herramientas:** cada botón, desplegable, atajo y su acción asociada.
- **Modales, diálogos y formularios:** disparador, validaciones, estados (`loading`/`error`/`empty`) y confirmación.
- **Interacciones directas (lienzo/canvas/gestos táctiles):** clics, arrastre, zoom, selección y feedback visual.

---

## 5. Mapa de implementación

> Rutas exactas en disco, símbolos exportados reales y archivo de pruebas asociado. `sync-sdd` verifica que estas rutas existan en el repositorio.

| Contrato / flujo | Símbolo de código | Ruta en disco | Pruebas / verificación |
|---|---|---|---|
| CT-01 | `NombreClase` | `src/domain/nombre.ext` | `test/domain/nombre_test.ext` |
| Flujo principal | `ejecutarOperacion` | `src/application/operacion.ext` | `test/application/operacion_test.ext` |
