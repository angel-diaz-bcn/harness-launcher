# Convención de especificaciones SDD (arquitectura OpenSpec)

Este directorio define el estándar para la evolución de especificaciones en el arnés.
El sistema sigue el paradigma **Delta-First**:
1. **`modules/`:** la verdad viva consolidada (una spec por módulo o capacidad).
2. **`changes/`:** propuestas activas de cambio (*deltas* aislados y revisables en 2 minutos).
3. **`archive/`:** histórico inmutable de cambios implementados y consolidados.

---

## 1. Plantillas canónicas

| Plantilla | Propósito | Destino al instanciarse |
|---|---|---|
| `module.template.md` | Especificación viva de una capacidad o módulo completo | `.ai-harness/sdd/modules/<slug>.md` |
| `proposal.template.md` | Propuesta de cambio aislada (delta) | `.ai-harness/sdd/changes/<id>/proposal.md` |
| `tasks.template.md` | Checklist de tareas técnicas | `.ai-harness/sdd/changes/<id>/tasks.md` |

---

## 2. Ciclo de vida de un cambio

1. **Propuesta (`changes/<id>/`):** el agente o desarrollador crea una propuesta con `proposal.md` y `tasks.md`.
2. **Revisión humana:** se valida el delta conceptual sin ruido de código.
3. **Consolidación:** se aplican las modificaciones en `modules/<modulo>.md` y la propuesta pasa a `archive/<id>/`.
4. **Implementación:** se programa el código y los tests guiándose por `tasks.md`.
5. **Auditoría:** `sync-sdd` y `preflight` validan que no quedan tareas pendientes ni deriva de contratos.
