# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |

O projeto não carrega arquivos `.env`; `.env.example` apenas lista as variáveis. Defina-as no ambiente:

```bash
PORT=8080 npm start
```

## Estrutura

```
src/
  app.js         composição e inicialização
  config/        leitura do ambiente
  database/      conexão, schema e seed
  models/        acesso a dados, regras das entidades e erros de domínio
  services/      fluxo de checkout e hash de senha
  controllers/   leitura da requisição e formato da resposta
  routes/        registro dos endpoints
  middlewares/   tratamento de erros
```
