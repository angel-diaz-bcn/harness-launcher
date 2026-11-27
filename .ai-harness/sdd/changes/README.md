# Cambios activos (OpenSpec Changes)

Este directorio contiene las propuestas de cambio activas del proyecto.

## Ciclo de vida

1. **Creación:** se inicializa mediante la skill `/propose-change` (`python .ai-harness/skills/propose-change/runner.py <slug>`).
2. **Estructura de cada carpeta de cambio:**
   - `proposal.md`: justificación, contratos y especificación delta (`+`, `~`, `-`).
   - `tasks.md`: lista de tareas pendientes y completadas (`- [ ]`, `- [x]`).
3. **Consolidación:** una vez implementadas y verificadas todas las tareas, el cambio se consolida en el módulo correspondiente de `modules/` y se traslada a `archive/` mediante `/consolidate-change`.

