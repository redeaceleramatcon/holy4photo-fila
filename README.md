# Holy4Photo: fila automática do Instagram

Posta 1 Reel 9:16 por vez no @holy4photo, às 20h (Brasília), às segundas, quartas, sextas e domingos.
Roda no GitHub Actions (`.github/workflows/postar.yml`), sem depender do Mac.

- `fotos/hNNN.jpg`: fotos prontas (JPG).
- `fila.json`: cada foto com legenda PT/EN, hashtags e status (`aprovada`, `postada`, `agendada`, `excluida`).
- `ordem.json`: ordem aleatória de postagem.
- `postar.py`: escolhe a próxima `aprovada`, monta o Reel (`make_reel.py`), envia e publica às 20h.
- Segredos do repositório: `IG_TOKEN` e `IG_USER_ID`. Nunca vão para o código.

Teste sem postar: Actions > "Postar no Instagram" > Run workflow (dry_run marcado).
