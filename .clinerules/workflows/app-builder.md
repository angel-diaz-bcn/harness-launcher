# Workflow — Construcción End-to-End (`app-builder`)

## Objetivo
Construir la aplicación sobre el chasis del arnés cumpliendo **SDD-First**, **Spec Anchor (`@sdd`)**, TDD y todas las puertas deterministas.

## Protocolo
1. Leer `.agents/skills/app-builder/SKILL.md` y asegurar que el cambio está registrado en `.ai-harness/sdd/changes/` y consolidado en `modules/`.
2. Ejecutar verificación de fases y gates:
```bash
python .ai-harness/skills/app-builder/runner.py
```
3. Al concluir la implementación y pasar todos los gates, fijar la línea base:
```bash
python .ai-harness/skills/sync-sdd/runner.py --baseline
```
