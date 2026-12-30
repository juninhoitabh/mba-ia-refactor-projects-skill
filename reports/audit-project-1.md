```
================================
ARCHITECTURE AUDIT REPORT
================================
Project:  code-smells-project
Stack:    Python + Flask 3.1.1
Files:    4 analyzed | 780 lines of code
Date:     2026-12-30
Snapshot: 65e414924e952d5afad9706fdcdfb87d63a27473
================================
```

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 6 | LOW: 3

## Findings

### [CRITICAL] 1. SQL montado por concatenação (AP-01)
- **File:** models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297
- **Description:** Valores da requisição entram direto no texto do SQL. Confirmado: `POST /login` com email `' OR 1=1 --` devolve 200 como Admin, e um `UNION` em `/produtos/busca?q=` lê a tabela `usuarios`. Os IDs convertidos por `<int:id>` não são exploráveis, mas seguem o mesmo padrão.
- **Impact:** Qualquer pessoa entra como administrador e lê o banco sem credencial. Textos legítimos com apóstrofo, como `Copo d'agua`, causam erro 500.
- **Recommendation:** Usar parâmetros `?` em todas as consultas dos novos `models/`. Na busca, montar apenas trechos fixos de filtro.
- **Contract change:** Injeção no login: 200 → 401. Injeção na busca: dados vazados → texto literal. Cadastros com apóstrofo: 500 → 201 (ou 200 no PUT). Busca por `'`: lista vazia → produtos que contêm o caractere.

### [CRITICAL] 2. Rotas administrativas abertas (AP-04)
- **File:** app.py:47-57, app.py:59-78
- **Description:** `/admin/reset-db` apaga as quatro tabelas e `/admin/query` executa qualquer SQL recebido, ambos sem controle de acesso. Confirmado: um `UPDATE` anônimo promoveu um cliente a `admin`.
- **Impact:** Qualquer pessoa com acesso à porta pode ler, alterar ou destruir todos os dados.
- **Recommendation:** Exigir o header `X-Admin-Token` em `middlewares/admin_auth.py`, comparado com a variável `ADMIN_TOKEN`; sem a variável, negar sempre. Executar `/admin/query` em conexão SQLite somente leitura.
- **Contract change:** Sem token válido: execução → 403 `{"erro": "Acesso negado"}`. Com token, `reset-db` responde como hoje, e `/admin/query` aceita só leitura. Escrita: 200 → 400. SQL inválido: 500 com o erro do SQLite → 400 com mensagem genérica.

### [CRITICAL] 3. Senhas em texto puro e expostas pela API (AP-03)
- **File:** models.py:83, models.py:99, models.py:109-111, models.py:126-129, database.py:75-83
- **Description:** A senha é gravada e comparada sem hash, e o campo `senha` é devolvido por `GET /usuarios` e `GET /usuarios/<id>`. O seed também traz senhas literais, inclusive a do administrador (`admi…`).
- **Impact:** Uma chamada anônima entrega as credenciais de todos os usuários, que podem valer em outros serviços.
- **Recommendation:** Usar `werkzeug.security` em `models/usuario_model.py` e remover `senha` da serialização. Contas antigas continuam entrando e migram para hash no primeiro login. O seed passa a conter hashes das mesmas senhas de exemplo.
- **Contract change:** `GET /usuarios` e `GET /usuarios/<id>` deixam de devolver `senha`. O valor gravado passa de texto puro para hash. O login com as senhas atuais não muda.

### [CRITICAL] 4. Segredo no código e em `/health`, com debug sempre ligado (AP-02)
- **File:** app.py:7-8, app.py:88, controllers.py:287-289
- **Description:** `SECRET_KEY = "minh…"` está no código e é devolvida por `/health`. O servidor sobe com `debug=True` em `0.0.0.0`. Nenhum código usa a chave: não há sessão nem assinatura.
- **Impact:** A chave já é pública, e o depurador do Werkzeug fica acessível pela rede, com risco de execução de código.
- **Recommendation:** Apagar a chave sem uso. Ler `DEBUG` (desligado por padrão), `HOST`, `PORT` e `DATABASE_PATH` do ambiente em `config/settings.py`. Se a chave foi usada em outro lugar, ela deve ser trocada.
- **Contract change:** `/health` deixa de devolver `secret_key`; `debug` passa de `true` fixo para o valor real (`false` por padrão); `db_path` mostra só o nome do arquivo, `loja.db` por padrão. O servidor deixa de subir em modo debug por padrão.

### [HIGH] 5. Arquivos que acumulam domínios e responsabilidades (AP-05)
- **File:** app.py:6-88, controllers.py:1-292, models.py:1-314, database.py:7-86
- **Description:** `app.py` junta configuração, rotas, SQL e inicialização. `models.py` junta acesso a dados, regras e serialização de quatro domínios. `controllers.py` atende todos os domínios, e `get_db()` conecta, cria o schema e popula dados. A severidade foi reduzida de CRITICAL porque já existe uma separação parcial.
- **Impact:** Mudanças em um domínio afetam arquivos compartilhados por todos, e não é possível testar uma parte isolada.
- **Recommendation:** Separar por domínio e camada, com a fábrica `create_app(settings)` em `app.py`.
- **Contract change:** None

### [HIGH] 6. SQL e efeitos colaterais dentro dos handlers HTTP (AP-06)
- **File:** app.py:49-55, app.py:66-76, controllers.py:208-210, controllers.py:247-250, controllers.py:266-274
- **Description:** O reset, a consulta administrativa e o health check acessam o banco nos handlers. As notificações simuladas de e-mail, SMS e push também estão neles.
- **Impact:** Essas regras só podem ser testadas ou reutilizadas por meio de uma requisição HTTP.
- **Recommendation:** Mover o SQL para `models/` e as notificações para `services/notificacao_service.py`.
- **Contract change:** None

### [HIGH] 7. Conexão global compartilhada entre requisições (AP-07)
- **File:** database.py:4-12, database.py:86
- **Description:** Uma única conexão atende todas as threads com `check_same_thread=False`. O caminho do banco é fixo no módulo. A conexão nunca é fechada, o que gerou `ResourceWarning` no teste.
- **Impact:** Requisições simultâneas dividem a mesma transação: o commit de uma pode gravar o trabalho incompleto de outra.
- **Recommendation:** Abrir uma conexão por requisição com `flask.g`, fechá-la em `teardown_appcontext` e criar schema e seed na fábrica da aplicação.
- **Contract change:** None

### [HIGH] 8. Criação de pedido sem rollback e com verificação de estoque falha (AP-08)
- **File:** models.py:139-168
- **Description:** O pedido, os itens e a baixa de estoque não têm rollback. Confirmado com uma falha induzida por trigger no segundo item: a resposta foi 500, mas a requisição seguinte gravou o pedido com 1 de 2 itens. Além disso, o estoque é verificado por linha: duas linhas de 5 unidades de um produto com estoque 8 foram aceitas, e o estoque ficou em -2.
- **Impact:** Pedidos incompletos ficam gravados, e a loja vende mais do que possui.
- **Recommendation:** Em `models/pedido_model.py`, usar uma transação única, somar as quantidades por produto e baixar com `WHERE estoque >= ?`, desfazendo tudo se nenhuma linha mudar.
- **Contract change:** Pedido com item repetido cuja soma excede o estoque: 201 → 400 `Estoque insuficiente para <produto>`. Em falha interna, a resposta continua 500, sem gravação parcial.

### [HIGH] 9. Nenhuma rota exige autenticação (AP-09)
- **File:** app.py:9, app.py:11-28, controllers.py:167-183
- **Description:** O login não emite token nem sessão. Listar usuários, ver todos os pedidos, alterar produtos, mudar status e ler o relatório são operações abertas. `CORS(app)` aceita qualquer origem.
- **Impact:** Anônimos leem dados pessoais e pedidos de terceiros e alteram o catálogo. Qualquer site pode fazer isso pelo navegador de um visitante com acesso à API.
- **Recommendation:** Definir o mecanismo de autenticação, as permissões por rota e as origens permitidas.
- **Contract change:** Deferred: decidir quais rotas exigem login, quais exigem perfil `admin` e quais origens são aceitas.

### [MEDIUM] 10. Consultas N+1 na listagem de pedidos (AP-10)
- **File:** models.py:171-201, models.py:203-233, models.py:239-254
- **Description:** Cada pedido gera uma consulta de itens, e cada item gera outra para o nome do produto: `1 + pedidos + itens`. O relatório usa cinco consultas fixas, uma por contador ou soma.
- **Impact:** `GET /pedidos` fica mais lento conforme as vendas crescem.
- **Recommendation:** Usar um `LEFT JOIN` agrupado em memória, mantendo pedidos sem itens e `Desconhecido` para produtos apagados. No relatório, usar uma consulta agregada.
- **Contract change:** None

### [MEDIUM] 11. Mapeamentos e validações duplicados (AP-11)
- **File:** models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:178-199, models.py:211-231, controllers.py:28-46, controllers.py:72-90
- **Description:** O dicionário de produto aparece três vezes; os de usuário e pedido, duas. A validação de produto está copiada entre criação e atualização, e as cópias já divergem: só a criação verifica tamanho do nome e categoria.
- **Impact:** Uma mudança de campo ou regra precisa ser repetida, e os esquecimentos passam despercebidos.
- **Recommendation:** Um serializador por entidade em `views/` e uma validação comum no controller de produto, com as regras extras apenas na criação.
- **Contract change:** None

### [MEDIUM] 12. Tratamento de erro repetido que expõe detalhes internos (AP-12)
- **File:** app.py:77-78, controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292
- **Description:** Os 16 handlers de `controllers.py` repetem `except Exception` e devolvem `str(e)`. A maioria não registra o erro em log.
- **Impact:** O cliente vê mensagens do SQLite e do Python, úteis para um ataque, enquanto a operação fica sem rastro da falha.
- **Recommendation:** Criar um tratador central em `middlewares/error_handler.py`, com log completo no servidor e erros de domínio mapeados para status.
- **Contract change:** Erros inesperados: 500 com o texto da exceção → 500 `{"erro": "Erro interno"}`. Em `/health`, o formato `status`/`detalhes` é mantido, com texto genérico.

### [MEDIUM] 13. Entrada malformada vira erro 500 (AP-13)
- **File:** app.py:61-62, app.py:70, controllers.py:26, controllers.py:37-50, controllers.py:66, controllers.py:81-90, controllers.py:118-121, controllers.py:148-160, controllers.py:169-171, controllers.py:190-203, controllers.py:239-240
- **Description:** Tipos e formato não são verificados. Confirmado: JSON ausente ou inválido, `preco` textual ou nulo, `nome` numérico, `descricao` nula, item sem `quantidade` e `preco_min=abc` ou `nan` resultam em 500.
- **Impact:** O cliente recebe um erro de servidor para um problema da própria requisição, e os alertas de 500 perdem valor.
- **Recommendation:** Validar presença e tipo nos controllers, preservando a ordem das validações e os valores aceitos hoje, como `estoque` decimal e `produto_id` em texto numérico.
- **Contract change:** Entradas que hoje causam 500 por formato ou tipo → 400 com `{"erro": "<motivo>"}`. Em `/admin/query`, com token, `sql` que não seja texto: 500 → 400; o 415 atual para JSON ausente é mantido.

### [MEDIUM] 14. Dados inválidos aceitos como válidos (AP-13)
- **File:** controllers.py:87-92, controllers.py:157-160, controllers.py:195-203, models.py:139-146, database.py:26-52
- **Description:** Confirmado: quantidade `-5` cria pedido com total negativo e aumenta o estoque; `usuario_id` inexistente é aceito; o email pode se repetir; o PUT de produto aceita nome vazio e categoria inexistente. O schema não tem `UNIQUE` nem chaves estrangeiras.
- **Impact:** Qualquer cliente pode inflar o estoque e reduzir o faturamento. Contas com email repetido tornam o login ambíguo.
- **Recommendation:** Exigir quantidade positiva, usuário existente e email único, e aplicar ao PUT as regras do POST.
- **Contract change:** Deferred: decidir se essas entradas, aceitas hoje, passam a ser recusadas e o que fazer com os registros existentes.

### [MEDIUM] 15. Ciclo de vida do pedido incompleto (outside catalog)
- **File:** controllers.py:242-252, models.py:242-243, models.py:275-283
- **Description:** Confirmado: mudar o status de um pedido inexistente devolve 200, e cancelar não devolve o estoque, embora o log diga "Devolver estoque". Qualquer transição é aceita, e o faturamento soma pedidos cancelados.
- **Impact:** O estoque fica menor que o real após cancelamentos, e o relatório de vendas mostra receita que não existe.
- **Recommendation:** Definir as transições em `models/pedido_model.py`, repor o estoque ao cancelar e devolver 404 para pedido inexistente.
- **Contract change:** Deferred: decidir as transições válidas, a reposição de estoque, a resposta para pedido inexistente e se cancelados entram no faturamento.

### [LOW] 16. Números e textos mágicos (AP-15)
- **File:** models.py:257-262, controllers.py:47-52, controllers.py:242, app.py:36, app.py:88, controllers.py:285-287
- **Description:** Faixas de desconto, limites de nome, categorias, status, porta e versão estão soltos no código. A versão aparece em dois lugares.
- **Impact:** É difícil saber o que cada valor significa e alterá-lo sem deixar cópias para trás.
- **Recommendation:** Criar constantes nomeadas junto ao model de cada entidade; porta e versão ficam em `config/settings.py`.
- **Contract change:** None

### [LOW] 17. Código morto (AP-16)
- **File:** database.py:2, models.py:2, models.py:63, models.py:70, models.py:283, controllers.py:268
- **Description:** Os imports `os` e `sqlite3` não são usados, três funções devolvem `True` que ninguém lê, e o `SELECT 1` é redundante com os `COUNT` seguintes.
- **Impact:** Ruído na leitura e falsa impressão de dependência.
- **Recommendation:** Remover durante a divisão dos arquivos.
- **Contract change:** None

### [LOW] 18. Log com `print` e nomes ruins (AP-17)
- **File:** app.py:56, app.py:83-86, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, controllers.py:14, controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:136, controllers.py:160, models.py:24, models.py:54, models.py:65, models.py:89, models.py:187-192, models.py:219-224
- **Description:** O log usa `print`, sem nível nem horário, e grava o email do usuário no cadastro e no login. `id` encobre a função nativa, e há nomes como `cursor2` e `cursor3`.
- **Impact:** Não dá para filtrar os logs por gravidade, e dados pessoais ficam na saída do servidor.
- **Recommendation:** Usar `logging`, registrar o ID em vez do email e adotar nomes como `produto_id`.
- **Contract change:** None

## Deprecated APIs
None found: checked todos os imports e chamadas de Flask 3.1.1, flask-cors 5.0.1 e `sqlite3`, com 18 das 19 rotas (todas exceto `GET /pedidos`, que usa as mesmas APIs) exercitadas em Python 3.14.4 com `-W default`; não houve `DeprecationWarning`.

## Target structure
```
app.py                          fábrica create_app e inicialização
.env.example                    nomes das variáveis de ambiente
README.md                       setup, estrutura e variáveis
requirements.txt                sem mudança
config/
  settings.py                   leitura do ambiente e padrões
database/
  connection.py                 conexão por requisição
  schema.py                     criação das tabelas
  seed.py                       dados de exemplo
models/
  errors.py                     erros de domínio
  produto_model.py              dados e regras de produto
  usuario_model.py              dados, hash e login
  pedido_model.py               transação e consulta de pedidos
  relatorio_model.py            agregação e desconto
  admin_model.py                reset, consulta somente leitura e contadores
controllers/
  request_parsing.py            leitura e checagem comum do JSON
  produto_controller.py         fluxo HTTP de produtos
  usuario_controller.py         fluxo HTTP de usuários e login
  pedido_controller.py          fluxo HTTP de pedidos
  relatorio_controller.py       fluxo HTTP do relatório
  sistema_controller.py         index, health e administração
services/
  notificacao_service.py        notificações simuladas
views/
  routes.py                     registro das 19 rotas
  serializers.py                formato JSON das entidades
middlewares/
  admin_auth.py                 verificação do X-Admin-Token
  error_handler.py              tratamento central de erros
```

## Contract changes to approve
- **1:** injeção no login passa de 200 para 401; na busca, vira texto literal; apóstrofos passam a funcionar.
- **2:** `/admin/*` exige `X-Admin-Token` (403 sem ele); `/admin/query` só lê, e escrita ou SQL inválido devolve 400.
- **3:** `senha` sai de `GET /usuarios` e `GET /usuarios/<id>`; o banco passa a guardar hash.
- **4:** `secret_key` sai de `/health`; `debug` mostra o valor real, `db_path` só o nome do arquivo; debug desligado por padrão.
- **8:** itens repetidos cuja soma excede o estoque passam de 201 para 400; falhas não deixam gravação parcial.
- **12:** erros 500 passam a ter mensagem genérica.
- **13:** entradas malformadas passam de 500 para 400.

## Deferred
- **9:** decidir autenticação, permissões e origens CORS. Até lá, dados pessoais, pedidos e catálogo seguem abertos a anônimos.
- **14:** decidir se quantidade negativa, usuário inexistente, email repetido e PUT sem regras serão recusados. Até lá, estoque e faturamento podem ser manipulados.
- **15:** decidir as regras de status, cancelamento e faturamento. Até lá, o cancelamento não repõe estoque e o relatório inclui cancelados.

```
================================
Total: 18 findings
================================
```

---

**Notas posteriores, fora da saída da skill**

- O achado 3 prevê migrar as senhas no primeiro login. A versão final converte todas de uma vez no primeiro início, porque o formato de uma senha antiga não pode ser deduzido do texto gravado.
- O achado 10 inclui as cinco consultas fixas do relatório de vendas. Elas são consultas repetidas, não N+1: a quantidade não cresce com os dados.
