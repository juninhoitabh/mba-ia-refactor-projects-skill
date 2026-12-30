```
================================
ARCHITECTURE AUDIT REPORT
================================
Project:  ecommerce-api-legacy
Stack:    JavaScript (Node.js) + Express 4.22.1
Files:    3 analyzed | 180 lines of code
Date:     2026-12-30
Snapshot: ef138e616a0d07aa9903af07f0ebec4b6a15e6a17e272695e308490137604691
================================
```

## Summary
CRITICAL: 3 | HIGH: 6 | MEDIUM: 4 | LOW: 3

## Findings

### [CRITICAL] 1. Segredos no código e dados de cartão no log (AP-02)
- **File:** src/utils.js:2-5, src/AppManager.js:45
- **Description:** O código fixa `dbUser`, `dbPass = "senh…"`, `paymentGatewayKey = "pk_l…"` e `smtpUser`. Cada checkout que chega à etapa de pagamento grava no log o número completo do cartão e a chave do gateway.
- **Impact:** Quem lê o repositório ou os logs obtém credenciais e cartões de clientes.
- **Recommendation:** Remover as quatro entradas: três nunca são usadas e a chave só aparece no log. Remover também o log do cartão. Ler `PORT` do ambiente em `src/config/settings.js`, com padrão 3000. Os valores já versionados devem ser rotacionados.
- **Contract change:** None

### [CRITICAL] 2. Senhas em texto puro, hash caseiro e senha padrão (AP-03)
- **File:** src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
- **Description:** O seed grava a senha em texto puro. `badCrypto` repete os 2 primeiros caracteres do base64 e corta em 10, então só o início da senha importa: `[removido]` e `[removido]` geram o mesmo valor (confirmado). Sem `pwd`, o cadastro usa uma senha padrão fixa.
- **Impact:** Um vazamento do banco revela as senhas ou permite adivinhá-las, e as contas sem `pwd` compartilham uma senha conhecida.
- **Recommendation:** Usar `crypto.scrypt` com salt aleatório, também no seed. Sem `pwd`, gerar uma senha aleatória descartada em seguida.
- **Contract change:** As respostas HTTP não mudam. Em `users.pass`, antes: texto puro ou 10 caracteres previsíveis; depois: salt e hash scrypt. Cadastro sem `pwd`, antes: senha padrão conhecida; depois: conta sem senha utilizável. Não há rota de login nem banco persistente a migrar.

### [CRITICAL] 3. God class `AppManager` (AP-05)
- **File:** src/AppManager.js:4-139
- **Description:** Uma classe reúne conexão (7), schema (12-16), seed (18-21), rotas (28, 80, 131), validação (35), regra de pagamento (46-48), SQL de cinco tabelas (37-73, 83-106, 133) e serialização (112-115).
- **Impact:** Nenhuma parte pode ser testada ou alterada isoladamente, e uma mudança no relatório pode afetar o checkout.
- **Recommendation:** Dividir por domínio e camada, conforme "Target structure", e excluir `AppManager.js` e `utils.js`.
- **Contract change:** None

### [HIGH] 4. Tipo inesperado em `card` ou `pwd` derruba o processo (AP-13)
- **File:** src/AppManager.js:46, src/AppManager.js:68, src/utils.js:20
- **Description:** `card` numérico faz `cc.startsWith` lançar `TypeError`. `pwd` numérico, com usuário novo, faz `Buffer.from` lançar. Ambos ocorrem dentro de callbacks do banco e encerram o Node (confirmado nos dois casos). Severidade elevada de MEDIUM para HIGH porque uma única requisição para o serviço inteiro.
- **Impact:** Qualquer cliente anônimo pode derrubar a API, e o banco em memória se perde.
- **Recommendation:** Normalizar `card` e `pwd` antes do uso e encaminhar exceções ao tratador central.
- **Contract change:** Antes: conexão encerrada e processo morto. Depois: `card` numérico é tratado como texto (200, ou 400 `Pagamento recusado`); `card` de outro tipo retorna 400 `Bad Request`, depois da verificação do curso; `pwd` que não seja texto é convertido em texto e aceito.

### [HIGH] 5. Checkout sem transação (AP-08)
- **File:** src/AppManager.js:40-75
- **Description:** Usuário, matrícula, pagamento e auditoria são gravados em `INSERT`s independentes. Se o pagamento falha (55), a matrícula permanece. O erro da auditoria (57) é ignorado. A busca por e-mail (40) e o cadastro (69) também são separados, sem `UNIQUE` em `email`.
- **Impact:** Pode haver matrícula sem pagamento, venda sem auditoria e usuário duplicado em checkouts simultâneos.
- **Recommendation:** Executar a operação em uma transação exclusiva na conexão compartilhada, com `ROLLBACK` em caso de erro. Calcular o hash antes dela.
- **Contract change:** O sucesso não muda. Falha de gravação, antes: dados parciais; depois: nada é gravado, com as mensagens 500 atuais. Falha na auditoria, antes: 200; depois: 500 `Erro DB` e rollback. Checkouts simultâneos com o mesmo e-mail novo, antes: podiam criar dois usuários; depois: criam um.

### [HIGH] 6. Exclusão de usuário deixa registros órfãos (AP-08)
- **File:** src/AppManager.js:131-137
- **Description:** O `DELETE` remove só a linha de `users`. A própria resposta admite que matrículas e pagamentos "ficaram sujos". Depois da exclusão, o relatório mostra `Unknown` (confirmado).
- **Impact:** A integridade se perde e a receita passa a ter compradores não identificáveis.
- **Recommendation:** Escolher entre exclusão em cascata, anonimização ou bloqueio quando houver matrícula. Até lá, manter o comportamento e a mensagem.
- **Contract change:** Deferred: definir a política de retenção de matrículas e pagamentos

### [HIGH] 7. Rotas sensíveis sem autenticação (AP-09)
- **File:** src/AppManager.js:80, src/AppManager.js:131, src/AppManager.js:40-75
- **Description:** O relatório financeiro e a exclusão de usuários não verificam acesso, e nenhum middleware de autenticação é registrado em src/app.js:5-10. No checkout, um e-mail já cadastrado é aceito sem conferir `pwd`.
- **Impact:** Qualquer pessoa vê nomes e receita, exclui usuários e cria matrículas em contas alheias.
- **Recommendation:** Definir autenticação e papel de administrador e aplicá-los por middleware.
- **Contract change:** Deferred: definir o mecanismo de login, quem é administrador e como migrar os clientes atuais

### [HIGH] 8. Regras de negócio dentro dos handlers HTTP (AP-06)
- **File:** src/AppManager.js:28-78, src/AppManager.js:80-129
- **Description:** A aprovação do pagamento, a sequência da matrícula e o cálculo da receita ficam em callbacks que também escrevem em `res`.
- **Impact:** As regras só podem ser testadas por requisições HTTP e não podem ser reutilizadas.
- **Recommendation:** Mover o fluxo de compra para `services/checkoutService.js` e as regras de cada entidade para os models. Os controllers só leem a entrada e respondem.
- **Contract change:** None

### [HIGH] 9. Estado global mutável e dependências ocultas (AP-07)
- **File:** src/utils.js:9, src/utils.js:12-15, src/AppManager.js:7, src/AppManager.js:59
- **Description:** `globalCache` recebe uma chave por comprador, não tem limite nem expiração e nunca é lido. `AppManager` cria a própria conexão no construtor.
- **Impact:** A memória cresce sem benefício, e não é possível iniciar a aplicação com outro banco em testes.
- **Recommendation:** Excluir o cache. Criar a conexão na composição da aplicação e injetá-la nos models.
- **Contract change:** None

### [MEDIUM] 10. N+1 consultas no relatório financeiro (AP-10)
- **File:** src/AppManager.js:83-128
- **Description:** O relatório faz `1 + cursos + 2 × matrículas` consultas e usa contadores manuais para saber quando terminou. A ordem do resultado depende de qual callback termina primeiro: no teste, os alunos saíram fora da ordem de matrícula.
- **Impact:** O tempo cresce com o número de vendas, e a mesma consulta pode retornar ordens diferentes.
- **Recommendation:** Usar uma consulta com `LEFT JOIN`, ordenada por id e agrupada em uma passagem, preservando cursos sem alunos e `Unknown`.
- **Contract change:** Campos e valores não mudam. Ordem, antes: variável; depois: cursos por id e alunos por id da matrícula.

### [MEDIUM] 11. Erros ignorados, mal classificados ou expostos (AP-12)
- **File:** src/app.js:6, src/AppManager.js:38, src/AppManager.js:92-93, src/AppManager.js:104, src/AppManager.js:106, src/AppManager.js:133-135
- **Description:** Não há tratador central. JSON malformado devolve a stack trace com caminhos do servidor (confirmado). Um erro de banco na busca do curso vira 404. No relatório, um erro em matrículas causa exceção em `enrollments.length`, e os de usuário e pagamento são ignorados. O `DELETE` responde sucesso mesmo quando falha.
- **Impact:** Detalhes internos vazam, e falhas reais ficam escondidas de clientes e operadores.
- **Recommendation:** Criar `middlewares/errorHandler.js`, encaminhar os erros a ele e registrar as falhas inesperadas sem dados pessoais.
- **Contract change:** JSON malformado, antes: 400 com HTML e stack trace; depois: 400 `Bad Request`. Erro de banco na busca do curso, antes: 404; depois: 500 `Erro DB`. Erro de banco no relatório, antes: queda do processo ou dados incorretos; depois: 500 `Erro DB`. Erro de banco no `DELETE`, antes: 200 com mensagem de sucesso; depois: 500 `Erro DB`.

### [MEDIUM] 12. Validação superficial do checkout (AP-13)
- **File:** src/AppManager.js:29-35
- **Description:** A rota só verifica se os campos estão presentes. `usr` como objeto e `eml` como lista são aceitos com 200, e o aluno aparece como `[object Object]` no relatório (confirmado). Formato de e-mail e de cartão não é verificado.
- **Impact:** Dados inválidos entram no cadastro e no relatório.
- **Recommendation:** Definir tipos e formatos aceitos e validá-los no controller.
- **Contract change:** Deferred: decidir quais entradas aceitas hoje passam a ser rejeitadas

### [MEDIUM] 13. Pagamento recusado mantém o usuário cadastrado (outside catalog)
- **File:** src/AppManager.js:46-48, src/AppManager.js:66-72
- **Description:** O usuário é inserido antes da decisão do pagamento. Quando o cartão é recusado, a resposta é 400, mas o cadastro permanece.
- **Impact:** Tentativas sem compra acumulam cadastros, e o cliente não é informado de que a conta foi criada.
- **Recommendation:** Decidir se o cadastro deve depender da aprovação. Até lá, preservar o comportamento.
- **Contract change:** Deferred: decidir se uma compra recusada deve criar a conta

### [LOW] 14. Valores mágicos (AP-15)
- **File:** src/AppManager.js:46, src/AppManager.js:48, src/AppManager.js:108, src/AppManager.js:113, src/utils.js:6, src/utils.js:19
- **Description:** O prefixo de cartão aprovado, os status `PAID` e `DENIED`, o rótulo `Unknown`, a porta e o número de iterações estão soltos no código.
- **Impact:** O significado não é claro, e os status repetidos podem divergir.
- **Recommendation:** Nomear as constantes junto ao model correspondente e mover a porta para a configuração.
- **Contract change:** None

### [LOW] 15. Código morto (AP-16)
- **File:** src/utils.js:10, src/utils.js:25, src/AppManager.js:2
- **Description:** `totalRevenue` é declarado, exportado e importado, mas nunca usado. `globalCache` é exportado sem que ninguém o importe.
- **Impact:** Sugere um controle de receita que não existe.
- **Recommendation:** Excluir junto com `utils.js`.
- **Contract change:** None

### [LOW] 16. Nomes obscuros e log improvisado (AP-17)
- **File:** src/AppManager.js:29-33, src/AppManager.js:89, src/AppManager.js:102, src/utils.js:12-17
- **Description:** Há nomes como `u`, `e`, `p`, `cid`, `cc`, `c` e `enr`. `logAndCache` junta duas funções e registra no log a chave com o id do usuário.
- **Impact:** A leitura fica mais difícil, e o log não ajuda a operação.
- **Recommendation:** Usar nomes descritivos internamente, manter os campos JSON públicos e limitar o log a inicialização e erros.
- **Contract change:** None

## Deprecated APIs
None found: checked o código contra o catálogo de Node.js e Express, e a execução dos três endpoints com `node --trace-deprecation` no Node v24.17.0, sem avisos. O lockfile traz pacotes transitivos descontinuados (como `glob` 7.2.3, `tar` 6.2.1 e `prebuild-install` 7.1.3), que o projeto não usa diretamente.

## Target structure
```
.env.example                         variável PORT, sem segredos
README.md                            estrutura e configuração atualizadas
src/
  app.js                             composição e inicialização; mantém npm start
  config/settings.js                 leitura do ambiente
  database/connection.js             conexão, promises e transação exclusiva
  database/schema.js                 criação das tabelas
  database/seed.js                   dados iniciais
  models/userModel.js                usuários
  models/courseModel.js              cursos
  models/enrollmentModel.js          matrículas
  models/paymentModel.js             pagamentos, status e regra de aprovação
  models/auditLogModel.js            auditoria
  models/financialReportModel.js     consulta e cálculo do relatório
  models/errors.js                   erros de domínio, sem HTTP
  services/checkoutService.js        fluxo de compra que envolve vários models
  services/passwordHasher.js         hash scrypt
  controllers/checkoutController.js  entrada e resposta do checkout
  controllers/reportController.js    resposta do relatório
  controllers/userController.js      exclusão de usuário
  routes/index.js                    registro dos três endpoints
  middlewares/asyncHandler.js        encaminhamento de promises rejeitadas
  middlewares/errorHandler.js        tratamento central de erros
```

## Contract changes to approve
- **2:** senhas armazenadas com scrypt; cadastro sem `pwd` deixa de receber a senha padrão.
- **4:** `card` ou `pwd` de tipo inesperado deixa de derrubar o processo.
- **5:** falha no checkout desfaz todas as gravações; falha na auditoria passa de 200 para 500; e-mails simultâneos não duplicam o usuário.
- **10:** a ordem do relatório passa a ser fixa, por id.
- **11:** JSON malformado não expõe mais a stack trace; erros de banco retornam 500 `Erro DB`.

## Deferred
- **6:** definir a retenção na exclusão de usuário. Risco: continuam surgindo registros órfãos.
- **7:** definir autenticação e autorização. Risco: relatório, exclusão e matrícula em conta alheia seguem abertos a qualquer pessoa.
- **12:** definir regras mais rígidas de entrada. Risco: dados inválidos continuam sendo gravados.
- **13:** decidir se uma compra recusada cria conta. Risco: cadastros sem compra continuam se acumulando.

```
================================
Total: 16 findings
================================
```

---

**Notas posteriores, fora da saída da skill**

- No achado 2, duas senhas de exemplo foram trocadas por `[removido]`. O resto do texto é o aprovado na Fase 2.
- O achado 6 tem outro risco, que continua no código: `users.id` pode ser reutilizado depois de excluir o usuário de maior id. Um cadastro novo passa então a aparecer no relatório como dono das compras antigas. A correção depende da mesma decisão sobre retenção.
- No achado 1, só `dbPass` e `paymentGatewayKey` são segredos. `dbUser` e `smtpUser` são identificadores sem uso.
