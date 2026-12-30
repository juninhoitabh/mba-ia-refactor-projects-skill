# Skill de Auditoria e Refatoração Arquitetural

Solução do desafio "Criação de Skills" do MBA em Engenharia de Software com IA da Full Cycle. A skill `refactor-arch`, feita para o Claude Code, analisa um projeto backend, gera um relatório de auditoria, espera a confirmação do usuário e refatora o código para MVC. Ela foi executada nos três projetos legados deste repositório, e o código aqui é o resultado.

| | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| Pasta | [`code-smells-project`](code-smells-project) | [`ecommerce-api-legacy`](ecommerce-api-legacy) | [`task-manager-api`](task-manager-api) |
| Stack | Python + Flask | Node.js + Express | Python + Flask |
| Findings | 18 | 16 | 20 |
| Corrigidos / adiados | 15 / 3 | 12 / 4 | 18 / 2 |
| Relatório | [audit-project-1.md](reports/audit-project-1.md) | [audit-project-2.md](reports/audit-project-2.md) | [audit-project-3.md](reports/audit-project-3.md) |

O enunciado está no [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill), e o código original está no primeiro commit.

**Seções:** [Análise Manual](#análise-manual) · [Construção da Skill](#construção-da-skill) · [Resultados](#resultados) · [Como Executar](#como-executar)

## Análise Manual

Li o código dos três projetos e gravei a resposta de cada endpoint antes de escrever a skill. As severidades seguem a escala do enunciado.

### Projeto 1: code-smells-project (Python/Flask, e-commerce)

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1.1 | CRITICAL | SQL montado por concatenação em quase todas as queries | `models.py:28, 47-50, 57-61, 109-111, 126-129, 279-281, 289-297` | O login aceita `admin@loja.com' --` com qualquer senha e devolve 200 como administrador. Um apóstrofo no nome do produto derruba o cadastro com 500. |
| 1.2 | CRITICAL | `/admin/query` executa qualquer SQL e `/admin/reset-db` apaga tudo, sem autenticação | `app.py:47-78` | Qualquer cliente que alcance a porta lê, altera ou destrói o banco. |
| 1.3 | CRITICAL | `SECRET_KEY` fixa no código e devolvida pelo `/health` | `app.py:7`, `controllers.py:289` | O segredo está no Git e em um endpoint público. |
| 1.4 | CRITICAL | Senhas em texto puro, no banco e nas respostas de `/usuarios` | `models.py:83, 99, 126-129`, `database.py:75-83` | Uma requisição GET expõe as credenciais de todos os usuários. |
| 1.5 | HIGH | `models.py` reúne acesso a dados, serialização e regras de quatro domínios | `models.py:1-314` | A regra de desconto só pode ser testada com banco, e toda mudança passa pelo mesmo arquivo. |
| 1.6 | HIGH | Uma conexão SQLite global e mutável atende todas as requisições | `database.py:4-12` | Uma requisição pode confirmar a transação incompleta de outra. |
| 1.7 | HIGH | Pedido valida o estoque item a item e não faz rollback | `models.py:133-169` | O mesmo produto em dois itens deixa o estoque negativo: medi `-2`. |
| 1.8 | MEDIUM | N+1 na listagem de pedidos | `models.py:187-199, 219-231` | Cada pedido gera uma query de itens e cada item gera outra de produto. |
| 1.9 | MEDIUM | Código duplicado que já divergiu | `models.py:171-233`, `controllers.py:28-54, 72-90` | O POST de produto valida nome e categoria, e o PUT aceita qualquer valor. |
| 1.10 | MEDIUM | `try/except` repetido em cada função, com `str(e)` na resposta | `controllers.py:10-12, 60-62` e demais funções | Erro do cliente vira 500, e detalhes internos do SQL chegam ao consumidor. |
| 1.11 | LOW | Números e listas mágicos | `models.py:257-262`, `controllers.py:52, 242` | As faixas de desconto e os status válidos não têm nome nem lugar único. |
| 1.12 | LOW | `print` no lugar de log, imports sem uso e parâmetro `id` sobre o builtin | `controllers.py:8, 208-210`, `models.py:2, 24`, `database.py:2` | Dificulta operar e ler o código. |

### Projeto 2: ecommerce-api-legacy (Node.js/Express, LMS com checkout)

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 2.1 | CRITICAL | Senha de banco e chave do gateway fixas no código | `src/utils.js:1-7` | Credenciais com formato de produção ficam no histórico do Git. |
| 2.2 | CRITICAL | Número do cartão e chave do gateway gravados no log | `src/AppManager.js:45` | Dado de pagamento em texto puro em qualquer coletor de log. |
| 2.3 | CRITICAL | `AppManager` concentra conexão, schema, seed, rotas, pagamento e relatório | `src/AppManager.js:4-139` | É a God Class do enunciado: nada pode ser testado isoladamente. |
| 2.4 | CRITICAL | `badCrypto` não é hash: repete os 2 primeiros caracteres do base64 da senha | `src/utils.js:17-23`, `src/AppManager.js:18, 68` | Senhas com o mesmo início geram o mesmo valor. Sem senha, usa `123456` como padrão, com o mesmo `badCrypto`. |
| 2.5 | HIGH | Checkout grava matrícula, pagamento e auditoria sem transação | `src/AppManager.js:50-63` | Uma falha no meio deixa matrícula sem pagamento, e o erro da auditoria é ignorado. |
| 2.6 | HIGH | Relatório financeiro e exclusão de usuário sem autenticação | `src/AppManager.js:80, 131` | Nomes e valores ficam públicos, e qualquer um apaga usuários. |
| 2.7 | HIGH | Estado global mutável | `src/utils.js:9-15` | O cache cresce sem limite e nunca é lido. |
| 2.8 | MEDIUM | N+1 no relatório, com callbacks aninhados e contadores manuais | `src/AppManager.js:83-128` | A ordem do relatório muda entre execuções: observei isso em duas gravações seguidas. |
| 2.9 | MEDIUM | Validação só de presença e erros de banco ignorados | `src/AppManager.js:35, 46, 92, 104, 106, 133` | Um cartão enviado como número derruba o processo inteiro: testei, e o servidor parou de responder. |
| 2.10 | LOW | Nomes opacos | `src/AppManager.js:29-33` | `u`, `e`, `p`, `cid` e `cc` obrigam a procurar o significado. |
| 2.11 | LOW | Import e export sem uso, e regra de aprovação solta no código | `src/AppManager.js:2, 46`, `src/utils.js:10, 25` | `totalRevenue` nunca é usado, e o prefixo `"4"` decide o pagamento sem nome. |

### Projeto 3: task-manager-api (Python/Flask, gerenciador de tarefas)

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 3.1 | CRITICAL | Senhas em MD5 sem salt | `models/user.py:27-32` | MD5 é rápido e tem tabelas prontas: não protege senhas. |
| 3.2 | CRITICAL | Hash da senha devolvido pela API | `models/user.py:16-25`, `routes/user_routes.py:33, 85, 129, 209` | Consultar, criar, editar e entrar expõem o hash. |
| 3.3 | CRITICAL | `SECRET_KEY` e senha de SMTP no código | `app.py:13`, `services/notification_service.py:7-10` | Segredos versionados. |
| 3.4 | HIGH | Token previsível, `fake-jwt-token-<id>`, que nenhuma rota confere | `routes/user_routes.py:207-211` | Dá aparência de autenticação a uma API aberta. |
| 3.5 | HIGH | Regra de negócio, consulta e transação dentro das rotas | `routes/task_routes.py:85-223`, `routes/report_routes.py:12-101` | As pastas sugerem camadas, mas falta o controller. |
| 3.6 | MEDIUM | N+1 em tarefas, relatório, categorias e usuários | `routes/task_routes.py:41-57`, `routes/report_routes.py:53-68, 161-163`, `routes/user_routes.py:22` | O número de queries cresce com o de registros. |
| 3.7 | MEDIUM | Regra de atraso copiada em seis lugares, embora exista `Task.is_overdue()` | `routes/task_routes.py:30-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43, 132-135` | Mudar a regra exige achar todas as cópias. |
| 3.8 | MEDIUM | APIs obsoletas: `Query.get()` e `datetime.utcnow()` | `routes/task_routes.py:42, 51, 67`, `models/task.py:15-16, 52` | A primeira é legada no SQLAlchemy 2.0. A segunda está obsoleta desde o Python 3.12 e emite aviso. |
| 3.9 | MEDIUM | `except:` sem tipo e sem log | `routes/task_routes.py:62, 137, 236`, `routes/user_routes.py:130, 149`, `routes/report_routes.py:186, 207, 221` | Esconde a causa da falha. |
| 3.10 | LOW | Código morto e imports sem uso | `utils/helpers.py:2-7, 57-108`, `app.py:7`, `routes/task_routes.py:7` | `process_task_data` tem regras diferentes das rotas e ninguém o chama. |
| 3.11 | LOW | Constantes existem, mas as rotas repetem os valores | `utils/helpers.py:110-116`, `routes/task_routes.py:96-114`, `routes/user_routes.py:64, 71` | Status, prioridades e limites aparecem soltos em cada validação. |

## Construção da Skill

### Estrutura

A skill fica em `.claude/skills/refactor-arch/`, com cópias idênticas nos três projetos.

| Arquivo | Área de conhecimento | Quando é lido |
|---|---|---|
| `SKILL.md` | Fluxo das três fases, pausa obrigatória, regras de contrato e de validação | Sempre |
| `references/project-analysis.md` | Detecção de linguagem, framework e banco, e mapeamento da arquitetura | Fase 1 |
| `references/anti-patterns.md` | Catálogo com sinais, severidade e forma de confirmar | Fase 2 |
| `references/report-template.md` | Formato do relatório e do resumo final | Fases 2 e 3 |
| `references/mvc-guidelines.md` | Papel de cada camada e adaptação ao ponto de partida | Fase 3 |
| `references/refactoring-playbook.md` | 14 transformações com código antes e depois | Fase 3 |

### Decisões de design

- **O `SKILL.md` diz o que fazer, e as referências dizem como reconhecer e corrigir.** O agente carrega cada referência só na fase que precisa dela.
- **As Fases 1 e 2 não gravam nada, nem o relatório.** A skill imprime o relatório, pergunta e encerra o turno. O arquivo só é salvo depois do "y", com o texto aprovado. Assim, "nenhum arquivo modificado antes da confirmação" vale ao pé da letra.
- **A aprovação vale para o código auditado.** O relatório traz um checksum dos fontes, e a Fase 3 o recalcula antes de começar.
- **Cada finding declara o efeito no contrato da API.** `Contract change` pode ser `None`, a descrição do antes e depois, ou `Deferred`, quando a correção depende de uma decisão de produto. Refatorar não autoriza mudar o comportamento em silêncio.
- **A validação compara com o original.** A Fase 3 grava as respostas do código antigo antes de editar e repete as mesmas requisições no código novo.
- **`disable-model-invocation: true`.** A skill altera o projeto inteiro, então só roda quando alguém digita `/refactor-arch`.

### Catálogo de anti-patterns

São 17 entradas, escolhidas a partir da análise manual. Incluí o que apareceu em pelo menos um dos projetos e pode ser reconhecido em qualquer stack.

| Severidade | Anti-patterns |
|---|---|
| CRITICAL | Injeção por concatenação; segredos fixos ou expostos; senha fraca ou exposta; operação perigosa sem proteção; God Class |
| HIGH | Regra de negócio na rota ou no controller; estado global mutável; escrita em várias etapas sem transação; autenticação ausente ou falsa |
| MEDIUM | N+1; duplicação de regras; tratamento de erros espalhado; validação ausente; **APIs deprecated** |
| LOW | Números e textos mágicos; código morto; nomes ruins e log improvisado |

Cada entrada tem **sinais** para a busca e um passo **Confirm**, que evita falsos positivos. Exemplo: `Task.title.like(...)` no SQLAlchemy usa parâmetros, então não é SQL Injection. A detecção de APIs deprecated combina uma tabela por stack com a execução em cópia temporária e avisos ligados.

### Como a skill é agnóstica de tecnologia

- O catálogo descreve conceitos, e a sintaxe de cada linguagem entra só como exemplo de sinal.
- A detecção parte do manifesto e do código. Há exemplos para sete ecossistemas e um caminho para stacks fora da lista.
- As guidelines definem responsabilidades, não nomes de pastas, e tratam três pontos de partida: monólito, camadas parciais e camadas prontas.
- O playbook mistura Python e JavaScript, e cada entrada tem um campo **Preserve** com o que costuma quebrar.
- Nenhum arquivo da skill cita os projetos do desafio.

### Desafios e iterações

Rodei as Fases 1 e 2 três vezes em cada projeto antes de aprovar a refatoração.

| Rodada | O que observei | O que mudei |
|---|---|---|
| 1 | A pausa funcionou, mas no projeto 2 a auditoria leu o README da raiz, com o enunciado, e o meu verificador. A moldura do relatório variou entre execuções. | Regra "fique dentro do projeto", e template com blocos delimitados |
| 2 | Escopo respeitado e contagens corretas. No GitHub, os campos de cada finding apareciam em um parágrafo só. | Campos do finding em lista |
| 3 | Resultado final, usado nos relatórios. A resposta "n" encerrou sem mudar arquivos nos três projetos. | - |

Depois da refatoração, duas revisões independentes, feitas por outro modelo de IA, acharam defeitos que a validação da skill não pegou:

| Defeito | Correção no código | Correção na skill |
|---|---|---|
| Projeto 2: o relatório financeiro lia pagamentos ainda não confirmados. Se o checkout falhasse, a receita subia e voltava. | A leitura entrou na mesma fila das transações | PB-08 e a lista de validação |
| Projeto 1: uma senha antiga em texto puro com aparência de hash deixava de funcionar | Todas as senhas antigas são convertidas uma vez, no primeiro início. A primeira versão dessa correção usava um marcador que o banco antigo podia já ter, e foi refeita com uma tabela própria. | PB-03 |
| Projeto 1: um controller reunia diagnóstico público e operações administrativas | Controller administrativo separado | - |
| Playbook: o exemplo de consulta somente leitura não bloqueava `ATTACH` | O código do projeto 1 já bloqueava | PB-04 |
| Projeto 3: no primeiro login de uma conta antiga, uma troca de senha simultânea podia ser desfeita | O login só grava o novo hash se a senha ainda for a que ele verificou | PB-03 e a lista de validação |
| Projeto 1: um `usuario_id` enviado como texto com sinal e acima de 2^53 perdia precisão | O texto é lido primeiro como inteiro | - |
| Skill: uma cópia temporária não isola banco externo, filas ou `.env` | - | Regra de isolamento em todas as fases |

As três primeiras correções no código foram feitas pela própria sessão da skill; os pedidos e as respostas estão nos [logs](validation/logs). As duas últimas fiz fora da skill, assim como pequenas simplificações no projeto 1: a conexão somente leitura foi para `database/connection.py`, e três repetições ou dependências entre camadas saíram.

Os relatórios e o código entregue vêm da rodada 3, com esses ajustes. Para testar a skill corrigida, rodei as três fases de novo, do zero, em cópias do código original:

| Projeto | Arquivos alterados antes do "y" | Respostas idênticas (rodada 3) | Observação |
|---|---|---|---|
| 1 | Nenhum | 60 de 79 (60) | A senha antiga com aparência de hash funcionou |
| 2 | Nenhum | 20 de 21 (20) | O relatório não lê dados não confirmados |
| 3 | Nenhum | 71 de 79 (71) | A troca de senha simultânea foi preservada |

As respostas que mudaram são as mesmas nas duas versões. Entre as duas versões variam só o texto de algumas mensagens de erro 400, nos projetos 1 e 3, e o `/health` do projeto 1: a execução nova também removeu `db_path` e `debug`. Os projetos 1 e 2 rodaram antes da regra de isolamento; o projeto 3 rodou com a skill exatamente como está aqui.

## Resultados

### Relatórios de auditoria

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|
| 1. code-smells-project | 4 | 5 | 6 | 3 | 18 |
| 2. ecommerce-api-legacy | 3 | 6 | 4 | 3 | 16 |
| 3. task-manager-api | 4 | 4 | 9 | 3 | 20 |

No projeto 1, a skill encontrou os 12 problemas da análise manual (o mínimo era 5):

| Análise manual | 1.1 | 1.2 | 1.3 | 1.4 | 1.5 | 1.6 | 1.7 | 1.8 | 1.9 | 1.10 | 1.11 | 1.12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Finding no relatório | 1 | 2 | 4 | 3 | 5 | 7 | 8 | 10 | 11 | 12 | 16 | 17, 18 |

Conferi por script que as 326 referências `arquivo:linha` dos três relatórios existem no código original.

### Antes e depois

**Projeto 1**: de 4 arquivos sem separação por domínio para camadas por domínio.

```
ANTES                     DEPOIS
app.py                    app.py            fábrica create_app e inicialização
controllers.py            config/           variáveis de ambiente
database.py               database/         conexão por requisição, schema, conversão de senhas e seed
models.py                 models/           produto, usuario, pedido, relatorio, sistema, admin, errors
                          controllers/      produto, usuario, pedido, relatorio, sistema, admin
                          views/            rotas e formato das respostas
                          services/         notificações simuladas
                          middlewares/      token administrativo e erros
```

**Projeto 2**: a God Class foi dividida, e as dependências passaram a ser injetadas.

```
ANTES                     DEPOIS
src/app.js                src/app.js        composição e inicialização
src/AppManager.js         src/config/       variáveis de ambiente
src/utils.js              src/database/     conexão com fila de transações, schema e seed
                          src/models/       user, course, enrollment, payment, auditLog, financialReport
                          src/services/     checkout e hash de senha
                          src/controllers/  checkout, report, user
                          src/routes/       registro dos endpoints
                          src/middlewares/  erros
```

**Projeto 3**: as pastas úteis ficaram, a camada que faltava entrou e o código sem uso saiu.

```
ANTES                     DEPOIS
app.py, database.py       app.py, database.py
seed.py                   seed.py           uma única transação
models/                   models/           regras e consultas saíram das rotas; report, session, errors
routes/ (com regras)      routes/           só registro; categorias e sistema ganharam arquivo próprio
services/ (sem uso)       controllers/      task, user, auth, category, report
utils/ (sem uso)          config/           variáveis de ambiente
                          middlewares/      erros
```

### Prova de que os endpoints continuam funcionando

O [`validation/contract_check.py`](validation/contract_check.py) é independente da skill. Com ele, gravei as respostas do código original antes da refatoração e repeti as mesmas requisições depois, com banco novo e o comando de início documentado.

| Projeto | Requisições | Idênticas | Diferentes | Não aprovadas |
|---|---|---|---|---|
| 1 | 79 | 60 | 19 | 0 |
| 2 | 21 | 20 | 1 | 0 |
| 3 | 79 | 71 | 8 | 0 |

Cada diferença está em [`approved-changes.json`](validation/approved-changes.json), com o valor antes e depois e o finding do relatório que a justifica. A comparação falha se aparecer uma diferença a mais, a menos ou com outro valor. Ela ignora o valor dos timestamps e, no projeto 2, a ordem do relatório financeiro, que já variava no original. As credenciais são trocadas por `<redacted>` antes de salvar.

Final da saída real da comparação:

```
$ python3 validation/contract_check.py compare validation/responses/before-1.json validation/responses/after-1.json validation/approved-changes.json code-smells-project
ok  health (finding 4)
ok  products: search invalid price (finding 13)
...
60 identical, 19 different, 79 total; 0 not approved
```

Aplicações iniciadas após a refatoração (linhas dos logs de execução):

```
$ python app.py        # projeto 1, PORT=5801
 * Running on http://127.0.0.1:5801
2026-12-30 13:14:37,966 INFO werkzeug: 127.0.0.1 - - [30/Dec/2026 13:14:37] "GET /health HTTP/1.1" 200 -
2026-12-30 13:14:37,967 INFO werkzeug: 127.0.0.1 - - [30/Dec/2026 13:14:37] "GET /produtos HTTP/1.1" 200 -

$ npm start            # projeto 2, PORT=5802
Frankenstein LMS rodando na porta 5802...

$ python seed.py && python app.py   # projeto 3, PORT=5803
Seed concluído com sucesso!
 * Running on http://127.0.0.1:5803
INFO:werkzeug:127.0.0.1 - - [30/Dec/2026 13:14:42] "GET /health HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [30/Dec/2026 13:14:42] "GET /tasks HTTP/1.1" 200 -
```

O [`validation/safety_check.py`](validation/safety_check.py) testa o que a comparação não mostra. Todos os casos passaram, e a [saída está nos logs](validation/logs/safety-check.txt):

| Verificação | Resultado |
|---|---|
| Senhas da versão original, projetos 1 e 3 | Continuam funcionando e passam a ser gravadas como `scrypt`. O hash gravado não funciona como senha. |
| Troca de senha durante o primeiro login de uma conta antiga, projeto 3 | A senha nova vale e a antiga é recusada |
| Token de login, projeto 3 | Assinado com `SECRET_KEY`; um token alterado é recusado |
| 20 pedidos simultâneos de um produto com estoque 8 | 8 aceitos, 12 recusados, estoque 0 |
| `/admin/*` sem `ADMIN_TOKEN` configurado ou com token errado | 403, sem efeito no banco |
| `DELETE` e `ATTACH` em `/admin/query` com token válido | 400, sem efeito |
| Cartão enviado como número, projeto 2 | 200. No original, o processo caía. |
| Relatório financeiro lido durante um checkout, projeto 2 | O relatório espera o checkout terminar. Se o checkout falha, ele responde 500, nada é gravado e o relatório mostra a receita anterior. |

A mensagem final de cada turno da skill, com a resposta "n" e a resposta "y", está em [`validation/logs`](validation/logs).

### Mudanças de contrato

Paths, métodos e formatos de sucesso foram mantidos. Estas mudanças corrigem falhas e estavam no relatório aprovado, salvo as duas indicadas abaixo:

| Projeto | Antes | Depois |
|---|---|---|
| 1 | Injeção no login entrava como administrador | 401 |
| 1 | `/admin/query` e `/admin/reset-db` abertos | Exigem o header `X-Admin-Token`; a query aceita só leitura |
| 1 | `/usuarios` devolvia `senha`; `/health` devolvia `secret_key` | Campos removidos |
| 1 | Item repetido passava do estoque | 400 |
| 1 | Entrada malformada: 500 com o texto da exceção | 400 com mensagem clara; erro interno com texto genérico |
| 2 | JSON malformado devolvia stack trace | 400 `Bad Request` |
| 2 | Falha na auditoria respondia sucesso; erro de banco virava 404 ou 200 | 500, sem gravação parcial |
| 2 | Relatório em ordem variável | Ordem por ID |
| 3 | Hash da senha em quatro respostas | Campo removido |
| 3 | Token `fake-jwt-token-<id>` | Token assinado |
| 3 | Tipo inválido: 500 em HTML | 400 em JSON |

- **Projeto 1, bancos existentes:** as senhas em texto puro são convertidas no primeiro início. A versão original deve estar encerrada, porque não consegue ler os hashes.
- **Projeto 2, URL malformada:** ficou fora do relatório. A skill parou, informou `REFACTORING INCOMPLETE` e pediu autorização antes de mudar.
- **Projeto 1, `usuario_id` com expressão SQL:** um valor como `"1+1"` era calculado pelo banco e agora dá 400. A skill relatou esse efeito no resumo final, como consequência da correção de SQL Injection.

### O que ficou adiado

A skill não toma decisões de produto. Estes riscos continuam no código, de propósito:

- **Autenticação nos três projetos.** Exigir login quebraria os clientes atuais e os exemplos do `api.http`.
- **Regras de negócio permissivas.** Exemplos: quantidade negativa em pedidos, cancelamento que não devolve estoque e nome vazio em atualizações.
- **Exclusão de usuário no projeto 2.** Matrículas e pagamentos ainda ficam órfãos.

Por isso, a skill não declara "zero anti-patterns": informa quantos corrigiu e quantos adiou, com o motivo.

### Checklist de validação

| Fase 1: Análise | P1 | P2 | P3 |
|---|---|---|---|
| Linguagem detectada corretamente | [x] Python | [x] JavaScript | [x] Python |
| Framework detectado corretamente | [x] Flask 3.1.1 | [x] Express 4.22.1 | [x] Flask 3.0.0 |
| Domínio descrito corretamente | [x] E-commerce | [x] LMS com checkout | [x] Task Manager |
| Número de arquivos condiz com a realidade | [x] 4 | [x] 3 | [x] 15 |

| Fase 2: Auditoria | P1 | P2 | P3 |
|---|---|---|---|
| Relatório segue o template | [x] | [x] | [x] |
| Cada finding tem arquivo e linhas exatos | [x] | [x] | [x] |
| Findings ordenados por severidade | [x] | [x] | [x] |
| Mínimo de 5 findings | [x] 18 | [x] 16 | [x] 20 |
| Detecção de APIs deprecated | [x] Nenhuma encontrada | [x] Nenhuma encontrada | [x] `utcnow()` e `Query.get()` |
| Pausa e pede confirmação antes da Fase 3 | [x] | [x] | [x] |

| Fase 3: Refatoração | P1 | P2 | P3 |
|---|---|---|---|
| Estrutura de diretórios segue MVC | [x] | [x] | [x] |
| Configuração em módulo próprio, sem hardcoded | [x] | [x] | [x] |
| Models abstraem os dados | [x] | [x] | [x] |
| Views/Routes separadas | [x] | [x] | [x] |
| Controllers concentram o fluxo | [x] | [x] | [x] |
| Error handling centralizado | [x] | [x] | [x] |
| Entry point claro | [x] `app.py` | [x] `src/app.js` | [x] `app.py` |
| Aplicação inicia sem erros | [x] | [x] | [x] |
| Endpoints originais respondem corretamente | [x] | [x] | [x] |

### Comportamento em stacks diferentes

- **Projeto 1, Flask com SQL direto.** Foi a maior mudança de estrutura. A skill manteve o `sqlite3` puro, sem adicionar ORM, e o vocabulário em português do código.
- **Projeto 2, Express com callbacks.** A skill trocou os callbacks por promises. Como o banco em memória exige uma conexão única, serializou as escritas em uma fila de transações.
- **Projeto 3, camadas parciais.** A skill não recriou o que funcionava. Moveu regras das rotas para controllers e models e foi a única execução em que achou APIs deprecated.
- **Variação entre execuções.** As auditorias não são idênticas. Os problemas principais aparecem sempre, mas achados menores entram ou saem. Na rodada 2 do projeto 2, por exemplo, a skill notou que um usuário novo pode herdar as compras de um usuário excluído, por reuso de ID. Isso não apareceu na rodada final. Registrei o risco em uma nota no relatório, e ele continua no código.

## Como Executar

### Pré-requisitos

- [Claude Code](https://code.claude.com/docs) instalado e autenticado (usei a versão 2.1.358)
- Python 3.10 ou superior (usei 3.14)
- Node.js 20 ou superior (usei 24)

### Executar a skill

Os projetos deste repositório já estão refatorados. Para ver a skill agir sobre o código original, recupere-o do primeiro commit em uma pasta separada:

```bash
git worktree add ../projetos-originais 6d1ce62
for p in code-smells-project ecommerce-api-legacy task-manager-api; do
  mkdir -p ../projetos-originais/$p/.claude/skills
  cp -R $p/.claude/skills/refactor-arch ../projetos-originais/$p/.claude/skills/
done
cd ../projetos-originais
```

Depois, em cada projeto:

```bash
cd code-smells-project
claude "/refactor-arch ../reports/audit-project-1.md"

cd ../ecommerce-api-legacy
claude "/refactor-arch ../reports/audit-project-2.md"

cd ../task-manager-api
claude "/refactor-arch ../reports/audit-project-3.md"
```

O argumento é opcional. Sem ele, o relatório vai para `reports/audit-<projeto>.md`, dentro do projeto. A skill imprime o relatório e pergunta `Proceed with refactoring (Phase 3)? [y/n]`. Responda `y` para refatorar ou `n` para encerrar sem alterações.

Para usar em outro projeto, copie a pasta `.claude/skills/refactor-arch` para dentro dele.

### Rodar os projetos refatorados

Rode cada bloco em um terminal, a partir da raiz do repositório.

```bash
# Projeto 1
cd code-smells-project
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ADMIN_TOKEN=um-token-seu PORT=5001 .venv/bin/python app.py
```

```bash
# Projeto 2
cd ecommerce-api-legacy
npm ci && PORT=3000 npm start
```

```bash
# Projeto 3
cd task-manager-api
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py && PORT=5003 .venv/bin/python app.py
```

A porta padrão dos projetos Flask é a 5000. No macOS, o AirPlay costuma ocupá-la, por isso os exemplos usam `PORT`. `ADMIN_TOKEN` só é necessário para as rotas `/admin/*`.

### Validar a refatoração

Com o projeto rodando e o banco recém-criado, grave as respostas e compare com as do código original, a partir da raiz:

```bash
ADMIN_TOKEN=um-token-seu python3 validation/contract_check.py record code-smells-project http://localhost:5001 /tmp/depois.json
python3 validation/contract_check.py compare validation/responses/before-1.json /tmp/depois.json validation/approved-changes.json code-smells-project
```

Para os outros projetos, troque o nome, a porta e o número do arquivo `before`. O resultado esperado é `0 not approved`. O roteiro altera os dados: antes de repetir, apague o `loja.db`, rode o `seed.py` de novo ou reinicie o projeto 2.

O comparador tem testes próprios:

```bash
python3 -m unittest validation/test_contract_check.py
```

Os testes de segurança e concorrência sobem o projeto sozinhos, com banco temporário. Só precisam das dependências instaladas:

```bash
python3 validation/safety_check.py code-smells-project
python3 validation/safety_check.py ecommerce-api-legacy
python3 validation/safety_check.py task-manager-api
```
