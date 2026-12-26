# qa-toolkit

Quatro ferramentas pequenas para testar APIs em Python com pytest. Cada uma encontra um problema que os testes normais deixam passar.
[English version](README.md)

| Ferramenta | Pergunta a que responde |
| --- | --- |
| `run_together` | O que acontece quando várias pessoas fazem isto ao mesmo tempo? |
| `record_queries` | Esta página faz uma consulta por cada linha? |
| `Contract` | A API responde mesmo o que o documento OpenAPI diz? |
| `Template` | Como obtenho dados de teste válidos e mudo só um campo? |

## Instalar

```bash
uv add --dev "qa-toolkit[sqlalchemy] @ git+https://github.com/herminiodev/qa-toolkit@v0.1.0"
```

Precisa de Python 3.12 ou superior. Os exemplos e os limites de cada ferramenta estão na [versão em inglês](README.md).

## Trabalhar no projecto

```bash
uv sync
uv run ruff format --check . && uv run ruff check . && uv run mypy && uv run pytest
```

Os testes incluem programas pequenos com os erros verdadeiros: um lugar vendido duas vezes, uma consulta por linha, uma resposta que quebra o contrato. Cada ferramenta tem de encontrar o erro e aceitar a versão corrigida.

[MIT](LICENSE)
