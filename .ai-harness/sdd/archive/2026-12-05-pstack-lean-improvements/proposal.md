# Propuesta de cambio: Perfiles JIT, poda activa, Bugfix Gate y diff-review

```yaml
change_id: "2026-12-05-pstack-lean-improvements"
title: "Perfiles JIT, Subtract before you add, Bugfix Gate y diff-review"
module: "MOD-harness"
status: CONSOLIDATED
consolidated_at: "2026-12-05"
created_at: "2026-12-05"
author: "agent"
tier: standard
```

---

## 1. Motivación y contexto

Incorporar de forma ligera y determinista las 4 piezas de alto retorno inspiradas en `pstack` sin penalizar la velocidad del flujo actual ni aumentar el consumo de tokens por defecto.

---

## 2. Delta de especificación

### Invariantes y reglas afectadas
- **[+] Añadido:** `BR-05 [WARNING]`: Principio *Subtract before you add* (podar antes de añadir) en `system_identity.md` y perfiles de carga JIT (`feature`, `bugfix`, `refactor`, `audit`) en `AGENTS.md`.
- **[+] Añadido:** `BR-06 [CRITICAL]`: Gate determinista `--bugfix --repro "<cmd>"` en `propose-change` que exige reproducción en rojo (`returncode != 0`) antes de habilitar la implementación.
- **[+] Añadido:** `BR-07 [INFO]`: Skill opcional `diff-review` que empaqueta `git diff` + `proposal.md` en `.ai-harness/memory/ephemeral_feedback/diff_review_input.md` para revisión adversaria bajo demanda.

---

## 3. Impacto en anclas `@sdd` y contratos `CT-*`

> Obligatorio cuando el cambio modifica (`[~]`) o depreca (`[-]`) una regla o contrato existente.

- [ ] Se han localizado todas las anclas `@sdd` en código para los `BR-*` / `CT-*` modificados (`[~]`) o deprecados (`[-]`).
- [ ] Las anclas `@sdd` de reglas/contratos deprecados (`[-]`) se eliminarán del código en el mismo cambio (cero `SDD-ORPHAN-ANCHOR`).
- [ ] Todas las nuevas reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` tendrán su ancla `@sdd` en código y entrada en el `Mapa de implementación`.
- [ ] Se ha revisado el impacto de los cambios en `CT-*` sobre otros módulos consumidores (`MOD-*`).

---

## 4. Casos límite y compatibilidad hacia atrás

- ¿Rompe consumidores existentes? (Sí/No y mitigación).
- ¿Cómo afecta a la migración de datos o persistencia existente?
- Casos de fallo previstos y cómo se manejan.
