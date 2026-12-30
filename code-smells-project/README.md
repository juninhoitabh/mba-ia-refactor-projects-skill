# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

Um `loja.db` criado pela versão original, com senhas em texto puro, é convertido para hash no primeiro boot. Encerre a versão antiga antes de iniciar esta. A conversão ocorre uma única vez e fica registrada pela existência da tabela `migracao_senhas_com_hash`. Não apague essa tabela: sem ela, as senhas seriam convertidas de novo e os logins falhariam.

## Configuração

Todas as variáveis são opcionais e lidas do ambiente. O `.env.example` lista os nomes; a aplicação não carrega arquivos `.env` sozinha, então exporte as variáveis antes de iniciar.

| Variável | Padrão | Uso |
|---|---|---|
| `ADMIN_TOKEN` | vazio | Token das rotas `/admin/*`. Vazio, essas rotas respondem sempre 403 |
| `DATABASE_PATH` | `loja.db` | Arquivo do SQLite |
| `DEBUG` | `false` | Modo debug do Flask. Use apenas em desenvolvimento |
| `HOST` | `0.0.0.0` | Endereço de escuta |
| `PORT` | `5000` | Porta |

## Rotas administrativas

`POST /admin/reset-db` e `POST /admin/query` exigem o header `X-Admin-Token`. A segunda aceita somente consultas de leitura:

```bash
export ADMIN_TOKEN="$(openssl rand -hex 32)"
python app.py

# em outro terminal, com o mesmo ADMIN_TOKEN
curl -X POST http://localhost:5000/admin/query \
  -H "X-Admin-Token: $ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{"sql": "SELECT id, nome FROM produtos"}'
```

## Estrutura

```
app.py         fábrica da aplicação e inicialização
config/        variáveis de ambiente e padrões
database/      conexão por requisição, schema, conversão de senhas e dados de exemplo
models/        acesso a dados, transações e regras de negócio
controllers/   leitura e validação da entrada, fluxo de cada caso de uso
views/         registro das rotas e formato JSON das respostas
services/      notificações simuladas
middlewares/   token administrativo e tratamento central de erros
```
