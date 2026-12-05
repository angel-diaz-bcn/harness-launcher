# Workflow — Revisión adversaria del diff (`diff-review`)

Ejecuta una revisión adversaria opcional con contexto limpio sobre los cambios actuales:

1. Empaqueta el diff y la propuesta activa:
```bash
python .ai-harness/skills/diff-review/runner.py
```
2. Invoca un subagente `research` de solo lectura sobre `.ai-harness/memory/ephemeral_feedback/diff_review_input.md` pidiendo un máximo de 10 viñetas enfocadas en sobreingeniería, código muerto y desviaciones de `proposal.md`.
