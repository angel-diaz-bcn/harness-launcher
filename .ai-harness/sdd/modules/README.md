# Catálogo de Módulos Vivos (Living Specs)

Este directorio contiene las especificaciones consolidadas del sistema bajo metodología **OpenSpec + Spec Anchor (SDD Anchor)**.
Cada archivo `.md` representa la verdad viva y contractual de una capacidad, dominio o motor del producto, sincronizada bidireccionalmente (`spec ↔ código`).

Cada módulo agrupa:
- Sus fronteras y dependencias explícitas con otros `MOD-*`.
- Sus contratos y tipos públicos (`CT-*`) fieles al código real.
- Sus reglas de negocio e invariantes (`BR-*`) individuales con severidad (`[CRITICAL]`, `[WARNING]`, `[INFO]`).
- Sus flujos y procesos clave.
- Su `Mapa de Implementación` con rutas y símbolos reales en disco.

> **Cobertura de motores y estado:** Stores globales, motores de cálculo, algoritmos de dominio, FSMs y capas de persistencia complejas deben declararse en su propio módulo dedicado (ej. `MOD-<nombre>-engine.md` en `<nombre>-engine.md`), nunca ocultos dentro de módulos de UI.
> **Trazabilidad `@sdd`:** Toda regla `BR-*` y contrato `CT-*` declarado aquí debe estar anclado en el código fuente mediante `// @sdd <ID>` o `# @sdd <ID>` (o `@sdd MOD-<slug>:<ID>`). `sync-sdd` audita ambas direcciones de forma determinista.

---

## Índice de Módulos del Proyecto

*(Se completa durante la inicialización del proyecto mediante `bootstrap-harness` o al crear nuevos módulos)*

| Módulo ID | Nombre | Ruta de Código | Scope Asociado |
|---|---|---|---|
| *(Pendiente)* | *(Pendiente)* | `src/...` | `scopes/block_....md` |
