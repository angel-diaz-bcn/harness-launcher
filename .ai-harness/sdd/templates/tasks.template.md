# Tareas de Implementación: [Título del Cambio]

> Checklist de ejecución técnica asociado a `proposal.md`.
> El agente debe marcar con `[x]` cada tarea conforme se complete y verifique.

---

## 1. Fase de Especificación y Diseño
- [ ] Validar la propuesta con el usuario / equipo de producto.
- [ ] Confirmar que no hay colisión con otros cambios en curso en `changes/`.

## 2. Fase de Consolidación Documental
- [ ] Ejecutar `/consolidate-change` (o aplicar delta en `modules/[modulo].md`).
- [ ] Commit documental: `docs(specs): consolidar [slug-del-cambio]`.

## 3. Fase de Implementación de Código
- [ ] Actualizar interfaces y contratos en el código fuente respetando tipos reales.
- [ ] Implementar la lógica de negocio y flujos correspondientes.
- [ ] Añadir/actualizar anclas `@sdd` en código para todas las reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` afectados.
- [ ] Eliminar anclas `@sdd` de reglas/contratos deprecados (`[-]`) para evitar huérfanos.
- [ ] Actualizar el `Mapa de Implementación` en el módulo maestro con rutas y símbolos reales.

## 4. Fase de Pruebas y Validación Determinista
- [ ] Escribir o actualizar pruebas unitarias para los nuevos contratos y reglas.
- [ ] Ejecutar suite de tests del proyecto y verificar 100% verde.
- [ ] Verificar rutas del `Mapa de Implementación` y cero anclas `@sdd` huérfanas.
- [ ] Ejecutar `preflight` del arnés.
- [ ] Ejecutar `python .ai-harness/skills/sync-sdd/runner.py --check` y confirmar cero deriva ni anclas sin cubrir.
- [ ] Actualizar la línea base con `python .ai-harness/skills/sync-sdd/runner.py --baseline`.
