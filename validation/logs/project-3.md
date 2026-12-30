# Execução da skill no projeto 3

Mensagem final de cada turno da sessão da skill (`claude -p`, Claude Code 2.1.358), sem edição. As chamadas de ferramenta não estão aqui. O relatório da Fase 2 foi trocado por um link para o arquivo salvo.

## `/refactor-arch` (Fases 1 e 2)

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (versão não declarada; analisado com 3.14)
Framework:     Flask 3.0.0
Dependencies:  flask 3.0.0, flask-sqlalchemy 3.1.1, flask-cors 4.0.0,
               marshmallow 3.20.1 (não usada), requests 2.31.0 (não usada),
               python-dotenv 1.0.0 (não usada)
Domain:        API de gestão de tarefas (tasks, usuários, categorias), com busca,
               estatísticas, relatórios de produtividade e login
Architecture:  Parcialmente em camadas: há models/, routes/, services/ e utils/, mas
               as rotas fazem consultas, regras e serialização; não há controllers,
               e services/ e utils/ não têm uso efetivo
Source files:  15 files analyzed (1158 lines)
DB tables:     tasks, users, categories; SQLite em arquivo (sqlite:///tasks.db),
               persiste entre reinícios; schema via create_all no import de app.py
Endpoints:     22
Entry point:   python seed.py && python app.py
================================
```

[Relatório da Fase 2](../../reports/audit-project-3.md)

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Resposta `n` (cópia da mesma sessão)

Encerrado: a Fase 3 não foi iniciada e nenhum arquivo do projeto foi alterado.

O relatório ficou só nesta conversa; `../reports/audit-project-3.md` não foi criado. A cópia temporária usada nos testes foi apagada.

## Resposta `y` (Fase 3)

```
================================
PHASE 3: REFACTORING COMPLETE
================================
```

## New Project Structure
```
app.py                       create_app(settings) e inicialização do servidor
database.py                  instância do SQLAlchemy e utc_now()
seed.py                      carga de exemplo em uma única transação
requirements.txt             sem marshmallow e requests
.env.example                 variáveis, sem valores secretos
README.md                    execução, configuração e estrutura
config/settings.py           leitura do ambiente
models/
  task.py, user.py, category.py   entidades, regras e consultas
  report.py                  métricas que combinam entidades
  session.py                 busca por id e commit com rollback
  errors.py                  erros de domínio, sem HTTP
controllers/
  task, user, auth, category, report  (*_controller.py)
  validation.py              verificações de tipo compartilhadas
routes/
  task, user, category, report, system  (*_routes.py)
middlewares/error_handler.py tratamento central de erros
```
`models/session.py` não estava na estrutura aprovada; criei para não repetir busca e commit em cada model. `services/` e `utils/` foram removidos.

## Findings
Fixed: 18 of 20

Deferred:
- **7 (API sem autenticação):** falta definir rotas protegidas, papéis e origens do CORS. Até lá, **qualquer pessoa com acesso à rede pode ler, alterar e apagar dados ou se tornar admin**.
- **12 (regras de validação ausentes):** falta decidir se cor inválida, prioridade fracionada, nome vazio e corpo não-objeto passam a ser rejeitados. Até lá, dados incoerentes podem ser gravados.

## Validation
- ✓ Application boots without errors (`python seed.py && python app.py`). Usei a variável `PORT` porque a 5000 já estava ocupada nesta máquina. Sem `SECRET_KEY`, aparece um aviso novo e intencional.
- ✓ Endpoints respond as before: 1001/1518 identical, 517 approved changes, nenhuma diferença inesperada
- ✓ Approved contract changes behave as described
- ✓ Data from the original version still works, incluindo login com hash MD5 antigo e regravação com o hash novo
- ✓ No remaining signals of the fixed findings. Restam dois usos intencionais: MD5 só para reconhecer senhas antigas e `print` na saída do `seed.py`.

Também confirmei o rollback do seed e da exclusão de usuário. O número de consultas não cresce mais com os dados: `/tasks` faz 1 e `/reports/summary` faz 9.

## Contract changes applied

| Request | Before | After | Finding |
|---|---|---|---|
| JSON malformado | 400 com detalhe do parser | 400 com mensagem genérica | 2 |
| `GET /users/<id>`, `POST /users`, `PUT /users/<id>`, `POST /login` | incluem o hash em `password` | sem o campo | 3 |
| `POST /login` | `fake-jwt-token-<id>` | token assinado | 8 |
| Campos ou corpo de tipo inválido | 500 | 400 em JSON | 11 |
| Erro inesperado | 500 em HTML | 500 `{"error": "Erro interno"}` | 13 |

## Report
`../reports/audit-project-3.md`

Mantive o texto aprovado, que tem um erro de contagem: a tabela de APIs cita 21 linhas com `utcnow()`, mas são 22. Todas foram corrigidas.

```
================================
```

**O que depende de você:**
- **Segredos:** troque a `SECRET_KEY` e a senha SMTP antigas se forem reais, pois continuam no histórico do Git. Defina também uma `SECRET_KEY` fixa em produção.
- **Testes:** o projeto continua sem testes automatizados; a validação usou scripts temporários, já apagados.
- **Git:** não fiz commit.
