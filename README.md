# focus-timer

Pomodoro timer no terminal, com estatísticas de sessão.

## Requisitos

- Python 3.7+
- macOS (o som de notificação usa `afplay`)

## Como usar

```bash
python3 focus.py
```

Digite a tarefa em que vai focar e pressione Enter. O timer começa automaticamente.

## Atalhos

| Tecla | Ação |
|-------|------|
| `P`   | Pausar / retomar |
| `S`   | Pular fase atual |
| `Q`   | Sair |

## Ciclo Pomodoro

- **25 min** — foco
- **5 min** — pausa curta
- **15 min** — pausa longa (a cada 4 pomodoros)

## Estatísticas

As sessões são salvas em `.focus_stats.json` na mesma pasta. O timer mostra no rodapé quantos pomodoros e minutos você completou hoje.
