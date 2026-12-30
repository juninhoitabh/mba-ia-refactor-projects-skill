# task-manager-api

API de Task Manager em Python/Flask, organizada em MVC. Gerencia tasks, usuários e categorias, com busca, estatísticas e relatórios.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias. Ele substitui todos os dados existentes.

Em um servidor WSGI, use a factory: `app:create_app()`.

## Configuração

Todas as variáveis são opcionais. Para defini-las, copie `.env.example` para `.env`, que é lido na inicialização, ou exporte-as no ambiente.

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada execução | Assina os tokens de login. Defina-a em produção |
| `DATABASE_URL` | `sqlite:///tasks.db` | Conexão com o banco |
| `HOST` / `PORT` | `0.0.0.0` / `5000` | Endereço do servidor |
| `FLASK_DEBUG` | desligado | `1` liga o modo debug. Não use em produção |

## Estrutura

```
app.py          cria a aplicação e inicia o servidor
config/         leitura do ambiente
routes/         caminhos e métodos HTTP
controllers/    leitura da requisição, validação de formato e resposta
models/         entidades, regras, consultas, transações e erros de domínio
middlewares/    tratamento central de erros
database.py     instância do SQLAlchemy
seed.py         dados de exemplo
```

## Limitação conhecida

As rotas não exigem autenticação: o token devolvido por `POST /login` é assinado, mas nenhuma rota o verifica. Não exponha a API em uma rede não confiável.
