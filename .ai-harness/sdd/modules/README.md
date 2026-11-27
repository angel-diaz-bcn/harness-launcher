# Catálogo de módulos vivos (*living specs*)

Este directorio contiene las especificaciones consolidadas del sistema bajo **OpenSpec + Spec Anchor**.
Cada archivo `.md` representa la verdad viva y actual de una capacidad, dominio, store global o motor de cálculo del producto.

Cada módulo agrupa:
- Sus contratos y tipos públicos (`CT-*`), fieles al código real.
- Sus reglas de negocio e invariantes (`BR-*`) individuales con severidad explícita (`CRITICAL`, `WARNING`, `INFO`).
- Sus flujos y procesos de ciclo de vida.
- Su `Mapa de implementación` con rutas exactas en disco, símbolos reales y pruebas asociadas.

> **Cobertura obligatoria:** los stores globales, motores de cálculo, algoritmos de dominio o capas de persistencia complejas deben tener su propio módulo dedicado (`MOD-<nombre>-engine.md` o `MOD-<capa>.md`), nunca quedar ocultos dentro de módulos de UI o controladores.
> **Anclas `@sdd`:** todas las reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` deben anclarse en código (`// @sdd BR-01` o `# @sdd CT-01`).

---

## Índice de módulos del proyecto

*(Se completa durante la inicialización del proyecto mediante `bootstrap-harness` o al crear nuevos módulos)*

| Módulo ID | Nombre | Ruta de código | Scope asociado |
|---|---|---|---|
| *(Pendiente)* | *(Pendiente)* | `src/...` | `scopes/block_....md` |
