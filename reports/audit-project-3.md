```
================================
ARCHITECTURE AUDIT REPORT
================================
Project:  task-manager-api
Stack:    Python + Flask
Files:    15 analyzed | 1158 lines of code
Date:     2026-12-30
Snapshot: e2a365650f93679148ed599e74633745b673ae423e59c6ac6b46a1200087eefa
================================
```

## Summary
CRITICAL: 4 | HIGH: 4 | MEDIUM: 9 | LOW: 3

## Findings

### [CRITICAL] 1. Segredos fixos no código (AP-02)
- **File:** app.py:13, services/notification_service.py:9-10
- **Description:** `SECRET_KEY = "supe…"` e `email_password = "senh…"` (com o usuário SMTP) são literais versionados no Git.
- **Impact:** Quem lê o repositório obtém as credenciais. Hoje nada usa a `SECRET_KEY`, mas qualquer sessão ou token assinado com ela seria falsificável.
- **Recommendation:** Ler `SECRET_KEY` do ambiente em `config/settings.py`; se ausente, gerar um valor aleatório por processo e registrar um aviso. Remover a credencial SMTP, que só existe em código morto (finding 19). Trocar os valores já versionados, caso sejam reais.
- **Contract change:** None

### [CRITICAL] 2. Modo debug sempre ativo e exposto na rede (AP-02)
- **File:** app.py:34
- **Description:** `app.run(debug=True, host='0.0.0.0', port=5000)` liga o depurador do Werkzeug em todas as interfaces, sem opção de desligar.
- **Impact:** Erros não tratados mostram stack trace e código-fonte a quem alcançar a porta. O console interativo, protegido apenas por PIN, permite executar código no servidor.
- **Recommendation:** Ler `FLASK_DEBUG`, `HOST` e `PORT` em `config/settings.py`, com debug desligado por padrão. Manter host e porta atuais.
- **Contract change:** Antes: erro 500 devolve a página do depurador, e o 400 de JSON malformado inclui o detalhe do parser. Depois: o 500 segue o finding 13, e o 400 continua em HTML com a mensagem genérica do Flask.

### [CRITICAL] 3. Hash da senha devolvido nas respostas (AP-03)
- **File:** models/user.py:21, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
- **Description:** `User.to_dict()` inclui `password`, usado em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
- **Impact:** Sem login, qualquer cliente obtém o hash de qualquer usuário. Como é MD5 sem salt, senhas fracas são recuperadas de imediato.
- **Recommendation:** Remover o campo da serialização em `models/user.py`.
- **Contract change:** Antes: as quatro respostas contêm `"password": "<hash>"`. Depois: o campo `password` não existe; os demais ficam iguais.

### [CRITICAL] 4. Senhas armazenadas com MD5 sem salt (AP-03)
- **File:** models/user.py:27-32, seed.py:19, seed.py:26, seed.py:33
- **Description:** `set_password` e `check_password` usam `hashlib.md5(...)`, sem salt e com comparação simples. O seed passa pelo mesmo caminho.
- **Impact:** Um vazamento do banco revela as senhas por tabelas prontas, e senhas iguais geram hashes iguais.
- **Recommendation:** Usar `werkzeug.security`, já instalado com o Flask. Reconhecer explicitamente o formato legado e regravar com o hash novo após um login válido.
- **Contract change:** None

### [HIGH] 5. Regras de negócio e acesso a dados dentro das rotas (AP-06)
- **File:** routes/task_routes.py:11-299, routes/user_routes.py:10-211, routes/report_routes.py:12-223
- **Description:** Os handlers fazem consultas ORM, commits, validação, cálculo de atraso e produtividade e montagem do JSON. Exemplo: `summary_report` (routes/report_routes.py:12-101) concentra consultas, métricas e resposta.
- **Impact:** Nenhuma regra pode ser testada sem requisição HTTP, e alterar uma regra exige mexer na rota.
- **Recommendation:** Criar `controllers/` para o fluxo de cada caso de uso, mover consultas e regras para `models/` e deixar `routes/` só com o registro dos caminhos.
- **Contract change:** None

### [HIGH] 6. Arquivo de relatórios também concentra categorias (AP-05)
- **File:** routes/report_routes.py:12-155, routes/report_routes.py:157-223
- **Description:** O arquivo reúne dois domínios: relatórios e o CRUD de categorias, ambos no blueprint `reports`. Severidade reduzida de CRITICAL para HIGH: conexão, schema e configuração ficam fora dele.
- **Impact:** O CRUD de categorias fica escondido, e mudanças em um domínio afetam o arquivo do outro.
- **Recommendation:** Separar em `routes/category_routes.py` e `routes/report_routes.py`, com controllers próprios.
- **Contract change:** None

### [HIGH] 7. API sem autenticação nem autorização (AP-09)
- **File:** app.py:15, routes/task_routes.py:11-299, routes/user_routes.py:10-183, routes/user_routes.py:52, routes/user_routes.py:119-122, routes/report_routes.py:12-223
- **Description:** Nenhuma rota verifica identidade. `POST /users` e `PUT /users/<id>` aceitam `role: "admin"` do cliente, `User.is_admin` nunca é chamado e o CORS aceita qualquer origem.
- **Impact:** Qualquer pessoa pode listar, alterar ou apagar usuários e tasks, trocar senhas alheias ou se tornar admin.
- **Recommendation:** Exigir token em um middleware, restringir a mudança de `role` a administradores e limitar as origens do CORS.
- **Contract change:** Deferred: definir quais rotas exigem login, o que cada papel pode fazer e quais origens são permitidas.

### [HIGH] 8. Token de login previsível (AP-09)
- **File:** routes/user_routes.py:210
- **Description:** O token é `'fake-jwt-token-' + str(user.id)`, e nenhuma rota o verifica.
- **Impact:** Qualquer pessoa escreve o token de outro usuário. Se um cliente ou serviço confiar nele, a personificação é trivial.
- **Recommendation:** Gerar um token assinado com `itsdangerous`, já instalado com o Flask, usando a `SECRET_KEY`. Isso não protege as rotas, o que depende do finding 7.
- **Contract change:** Antes: `"token": "fake-jwt-token-1"`. Depois: `"token": "<valor assinado>"`, no mesmo campo e também string.

### [MEDIUM] 9. Consultas N+1 e contagens repetidas (AP-10)
- **File:** routes/task_routes.py:41-57, routes/task_routes.py:275-287, routes/user_routes.py:22, routes/report_routes.py:15-30, routes/report_routes.py:53-56, routes/report_routes.py:161-163
- **Description:** `GET /tasks` faz `1 + usuários distintos + categorias distintas` consultas; `/users`, `1 + usuários`; `/categories`, `1 + categorias`; `/reports/summary`, `16 + usuários` (19 medidas com 3 usuários). `/tasks/stats` faz 6 fixas.
- **Impact:** O tempo de resposta cresce com o volume de dados.
- **Recommendation:** Usar eager loading em `/tasks` e contagens com `GROUP BY` nos models.
- **Contract change:** None

### [MEDIUM] 10. Regras e mapeamentos duplicados (AP-11)
- **File:** routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:96-144, routes/task_routes.py:166-213, routes/task_routes.py:284-287, routes/user_routes.py:15-23, routes/user_routes.py:61, routes/user_routes.py:106, routes/user_routes.py:162-180, routes/report_routes.py:34-36, routes/report_routes.py:67, routes/report_routes.py:132-135, routes/report_routes.py:151, models/task.py:38-60, utils/helpers.py:14-23, utils/helpers.py:57-108
- **Description:** A regra de atraso está copiada em 6 pontos, embora `Task.is_overdue` exista. Serialização, regex de e-mail, taxa de conclusão e validação de task também se repetem.
- **Impact:** As cópias já divergem: `process_task_data` aceita `DD/MM/AAAA` e as rotas não; criar e atualizar usam mensagens diferentes para data e senha.
- **Recommendation:** Manter uma cópia de cada regra em `models/`, preservando os campos e mensagens próprios de cada endpoint.
- **Contract change:** None

### [MEDIUM] 11. Entradas de tipo inválido causam erro 500 (AP-13)
- **File:** routes/task_routes.py:92-114, routes/task_routes.py:116-124, routes/task_routes.py:140-144, routes/task_routes.py:166-198, routes/task_routes.py:209-213, routes/task_routes.py:260-264, routes/user_routes.py:49-65, routes/user_routes.py:102-125, routes/user_routes.py:191-201, routes/report_routes.py:169-180, routes/report_routes.py:196-202
- **Description:** Os tipos não são verificados. Confirmado em execução: `?priority=abc`, `?user_id=x`, `priority: "2"`, `priority: null`, `title: 123`, `tags: [1]`, `email: 1`, senha numérica no cadastro, na atualização e no login, `name: null` e `active: "nao"` em `PUT`, corpo `[1]` em `POST /tasks` e corpo `null` em `PUT /categories/<id>`.
- **Impact:** Um erro do cliente aparece como falha do servidor, sem indicar o campo errado.
- **Recommendation:** Validar tipos nos controllers, com regras comuns a criação e atualização.
- **Contract change:** Antes: 500. Depois: 400 com `{"error": "<campo> inválido"}`, ou `{"error": "Dados inválidos"}` quando o problema é o corpo. Vale só para entradas que hoje resultam em 500; as aceitas continuam aceitas.

### [MEDIUM] 12. Regras de validação ausentes (AP-13)
- **File:** routes/report_routes.py:173-180, routes/report_routes.py:197-202, routes/task_routes.py:113, routes/task_routes.py:182, routes/user_routes.py:102-103
- **Description:** A API aceita `color: "nao-e-cor"` (201), `priority: 2.5` (201) e `name: ""` em `PUT /users/<id>` (200). `PUT` com corpo `[1]` responde 200 sem alterar os campos enviados.
- **Impact:** Dados incoerentes são gravados. Uma prioridade 2.5 não aparece em nenhuma faixa de `tasks_by_priority`.
- **Recommendation:** Validar formato da cor, prioridade inteira, nome não vazio e corpo como objeto.
- **Contract change:** Deferred: decidir se entradas aceitas hoje passam a ser rejeitadas.

### [MEDIUM] 13. Tratamento de erros espalhado e silencioso (AP-12)
- **File:** routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:151-154, routes/task_routes.py:204, routes/task_routes.py:221-223, routes/task_routes.py:236-238, routes/user_routes.py:87-90, routes/user_routes.py:130-132, routes/user_routes.py:149-151, routes/report_routes.py:186-188, routes/report_routes.py:207-209, routes/report_routes.py:221-223, utils/helpers.py:46-50, utils/helpers.py:88
- **Description:** Há `try/except` repetido por handler, em geral `except:` sem log. Não existe handler central, e erros fora desses blocos viram HTML.
- **Impact:** Falhas reais somem sem rastro, e o cliente recebe ora JSON, ora HTML.
- **Recommendation:** Criar `middlewares/error_handler.py` com erros de domínio, rollback e log. Manter as mensagens atuais por operação e as respostas padrão do Flask para 404, 405 e 415.
- **Contract change:** Antes: erro inesperado fora de um `try` devolve 500 em HTML. Depois: 500 com `{"error": "Erro interno"}`.

### [MEDIUM] 14. `datetime.utcnow()` depreciado (AP-14)
- **File:** models/category.py:11, models/task.py:15-16, models/task.py:52, models/user.py:14, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, seed.py:66-67, seed.py:69-70, seed.py:74, services/notification_service.py:35, utils/helpers.py:38
- **Description:** A execução com avisos ativos emitiu `DeprecationWarning` em models, rotas e seed.
- **Impact:** A função será removida em uma versão futura do Python, o que quebraria leituras e gravações.
- **Recommendation:** Criar um `utc_now()` único que devolva UTC sem fuso, compatível com os valores já gravados.
- **Contract change:** None

### [MEDIUM] 15. `Query.get()` legado (AP-14)
- **File:** routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155
- **Description:** 16 chamadas a `Model.query.get(id)`; a execução emitiu `LegacyAPIWarning`.
- **Impact:** Dificulta atualizar o SQLAlchemy, cuja versão nem está fixada no `requirements.txt`.
- **Recommendation:** Usar `db.session.get(Model, id)` nos models.
- **Contract change:** None

### [MEDIUM] 16. Seed apaga os dados antes de garantir a recarga (AP-08)
- **File:** seed.py:11-14, seed.py:37, seed.py:63, seed.py:92
- **Description:** O script apaga as três tabelas e faz commit; depois insere em três commits separados. Severidade reduzida de HIGH para MEDIUM: é um script manual, fora das requisições.
- **Impact:** Uma falha após a linha 14 deixa o banco vazio ou incompleto, sem recuperar os dados anteriores.
- **Recommendation:** Usar uma única transação, com `flush()` para obter os ids e um commit no final.
- **Contract change:** None

### [MEDIUM] 17. Aplicação global montada no import (AP-07)
- **File:** app.py:9-31, seed.py:2
- **Description:** Importar `app.py` cria a aplicação, fixa o banco e executa `create_all()`. Severidade reduzida de HIGH para MEDIUM: a sessão do banco já é isolada por requisição.
- **Impact:** Não dá para iniciar a aplicação com outro banco em testes, e importar o módulo já toca no banco real.
- **Recommendation:** Criar `create_app(settings)` em `app.py`, usada também por `seed.py`. Os comandos documentados continuam iguais; um servidor WSGI passaria a usar `app:create_app()`.
- **Contract change:** None

### [LOW] 18. Números e listas mágicas (AP-15)
- **File:** routes/task_routes.py:96-114, routes/task_routes.py:167-182, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180, models/task.py:39, models/task.py:46, utils/helpers.py:75, utils/helpers.py:110-116
- **Description:** Status, papéis, limites de título, senha e prioridade e a janela de 7 dias estão escritos inline. As constantes de `utils/helpers.py:110-116` não são usadas.
- **Impact:** Incluir um status ou mudar um limite exige editar vários pontos.
- **Recommendation:** Declarar as constantes junto do model de cada entidade.
- **Contract change:** None

### [LOW] 19. Código morto e dependências sem uso (AP-16)
- **File:** services/notification_service.py:1-48, utils/helpers.py:1-116, models/task.py:3, models/task.py:38-60, models/user.py:34-38, app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, requirements.txt:4-6
- **Description:** Nada instancia `NotificationService` nem chama as funções de `utils/helpers.py`; `report_routes.py` importa duas e não as usa. Há métodos de model sem chamador, imports sem uso e três pacotes que nenhum arquivo importa.
- **Impact:** Sugere recursos que não existem, como notificação por e-mail, e aumenta a superfície de dependências.
- **Recommendation:** Remover `services/`, `utils/`, os imports sem uso, `marshmallow` e `requests`. Aproveitar `is_overdue` (finding 10) e usar `python-dotenv` para carregar o `.env`.
- **Contract change:** None

### [LOW] 20. Log com `print` e nomes abreviados (AP-17)
- **File:** routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, routes/report_routes.py:24-28, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41, seed.py:16-90
- **Description:** O log usa `print`, sem nível; `user_routes.py:83` registra o nome do usuário. Há nomes como `p1`, `u1`, `td` e `t`.
- **Impact:** Não dá para filtrar os logs por severidade, e dados pessoais vão para a saída padrão.
- **Recommendation:** Usar `logging` apenas com ids e adotar nomes descritivos.
- **Contract change:** None

## Deprecated APIs

| API | Where | Since | Replacement |
|---|---|---|---|
| `datetime.utcnow()` | 21 linhas em models, routes, seed, services e utils (finding 14) | Python 3.12 | `datetime.now(timezone.utc)`, convertido para UTC sem fuso |
| `Model.query.get(id)` | 16 chamadas em routes (finding 15) | Legado no SQLAlchemy 2.0 | `db.session.get(Model, id)` |

## Target structure

```
app.py                         create_app(settings) e inicialização do servidor
database.py                    instância do SQLAlchemy e utc_now()
seed.py                        carga de exemplo em uma única transação
requirements.txt               sem marshmallow e requests
.env.example                   nomes das variáveis, sem valores secretos
README.md                      estrutura, variáveis e execução
config/
  settings.py                  leitura do ambiente
models/
  errors.py                    erros de domínio, sem HTTP
  task.py                      entidade, regras, consultas e estatísticas
  user.py                      entidade, senha e consultas
  category.py                  entidade e consultas
  report.py                    métricas que combinam entidades
controllers/
  validation.py                verificações de tipo compartilhadas
  task_controller.py           casos de uso de tasks
  user_controller.py           casos de uso de usuários
  auth_controller.py           login e emissão do token
  category_controller.py       casos de uso de categorias
  report_controller.py         casos de uso de relatórios
routes/
  task_routes.py               caminhos de /tasks
  user_routes.py               caminhos de /users e /login
  category_routes.py           caminhos de /categories
  report_routes.py             caminhos de /reports
  system_routes.py             / e /health
middlewares/
  error_handler.py             tratamento central de erros
```

## Contract changes to approve
- **Finding 2:** o modo debug fica desligado por padrão; o 400 de JSON malformado perde o detalhe do parser.
- **Finding 3:** o campo `password` sai das respostas de `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
- **Finding 8:** o valor de `token` no login passa de `fake-jwt-token-<id>` para um token assinado.
- **Finding 11:** entradas de tipo inválido que hoje geram 500 passam a gerar 400 em JSON.
- **Finding 13:** erros inesperados passam de 500 em HTML para 500 em JSON.

## Deferred
- **Finding 7:** definir rotas protegidas, permissões por papel e origens do CORS. Até lá, qualquer pessoa com acesso à rede pode ler, alterar e apagar dados ou se tornar admin.
- **Finding 12:** decidir se cor, prioridade fracionada, nome vazio e corpo não-objeto passam a ser rejeitados. Até lá, dados incoerentes podem ser gravados.

```
================================
Total: 20 findings
================================
```
