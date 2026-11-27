# Propuesta de Cambio: Hardening de generadores, sync-sdd multi-target, paridad de tokens y AGENTS

```yaml
change_id: "2026-11-27-prod-hardening"
title: "Hardening de generadores, sync-sdd multi-target, paridad de tokens y AGENTS"
module: "MOD-core"               # Módulo afectado en .ai-harness/sdd/modules/
status: CONSOLIDATED
consolidated_at: "2026-11-27"
created_at: "2026-11-27"
author: "[autor/agente]"
tier: core                      # fast_path | standard | core
```

---

## 1. Motivación y Contexto

> ¿Por qué es necesario este cambio? ¿Qué problema resuelve o qué nueva capacidad habilita?

---

## 2. Delta de Especificación (Cambios sobre el Módulo Maestro)

> Detalle exacto de qué cambia en `.ai-harness/sdd/modules/[modulo].md`.
> Cada regla `BR-*` y contrato `CT-*` se referencia de forma individual (sin rangos).

### Contratos Afectados
- **[+] Añadido:** `CT-NN: [Nuevo Contrato]`
  - Descripción breve y firma real propuesta.
- **[~] Modificado:** `CT-01`
  - Qué campos o métodos cambian y por qué.
- **[-] Deprecado:** `CT-02` (si aplica).

### Invariantes y Reglas Afectadas
- **[+] Añadido:** `BR-NN [CRITICAL|WARNING|INFO]: [Nueva Regla de Negocio]`
- **[~] Modificado:** `BR-01` (si aplica).
- **[-] Deprecado:** `BR-02` (si aplica).

### Flujos Afectados
- Explicación de cómo cambia la secuencia o los estados posibles.

---

## 3. Impacto en Anclas `@sdd` y Contratos `CT-*`

> Obligatorio cuando el cambio modifica (`[~]`) o depreca (`[-]`) una regla o contrato existente.

- [ ] Se han localizado todas las anclas `@sdd` en código para los `BR-*` / `CT-*` modificados (`[~]`) o deprecados (`[-]`).
- [ ] Las anclas `@sdd` de reglas/contratos deprecados (`[-]`) se eliminarán del código en el mismo cambio (cero `SDD-ORPHAN-ANCHOR`).
- [ ] Todas las nuevas reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` tendrán su ancla `@sdd` en código y entrada en el `Mapa de Implementación`.
- [ ] Se ha revisado el impacto de los cambios en `CT-*` sobre otros módulos consumidores (`MOD-*`).

---

## 4. Casos Límite y Compatibilidad Hacia Atrás

- ¿Rompe consumidores existentes? (Sí/No y mitigación).
- ¿Cómo afecta a la migración de datos o persistencia existente?
- Casos de fallo previstos y cómo se manejan.
