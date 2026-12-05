---
name: diff-review
description: Empaqueta git diff y la propuesta OpenSpec activa para una revisión adversaria opcional bajo demanda antes de consolidar.
---

# diff-review

Skill **opcional bajo demanda** (no bloquea el flujo rápido por defecto) para detectar sobreingeniería, código muerto o desviaciones respecto a la especificación OpenSpec.

## Uso

1. Generar el paquete limpio (0 tokens):
```bash
python .ai-harness/skills/diff-review/runner.py
```
2. Lanzar un subagente `research` (contexto limpio, solo lectura) con estas instrucciones:
   - Lee **únicamente** `.ai-harness/memory/ephemeral_feedback/diff_review_input.md`.
   - Señala en un máximo de 10 viñetas solo: (a) sobreingeniería o abstracciones innecesarias, (b) código muerto o duplicado, (c) desviaciones respecto a `proposal.md`.
   - Si no hay hallazgos reales, responde `SIN HALLAZGOS`.
