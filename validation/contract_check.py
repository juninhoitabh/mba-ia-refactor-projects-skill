"""Record and compare the HTTP behaviour of the three challenge projects.

record:  python3 contract_check.py record <project> <base-url> <output.json>
compare: python3 contract_check.py compare <before.json> <after.json> [<approved-changes.json> <project>]

Credentials in the responses are never saved: only the presence of the field is kept.
With the approved changes, compare fails unless the differences are exactly the approved ones.

Set ADMIN_TOKEN to send the X-Admin-Token header on /admin/ routes.
Record against a freshly created database: the scenarios depend on seed data.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

RAW = "raw-body"  # marks a body that must be sent exactly as written

PRODUCT = {"nome": "Livro Python", "descricao": "Livro", "preco": 50.0, "estoque": 5, "categoria": "livros"}
USER = {"name": "Ana Lima", "email": "ana@email.com", "password": "abcd1234"}

SCENARIOS = {
    "code-smells-project": [
        ("index", "GET", "/"),
        ("health", "GET", "/health"),
        ("products: list", "GET", "/produtos"),
        ("products: get", "GET", "/produtos/1"),
        ("products: get missing", "GET", "/produtos/999"),
        ("products: search term", "GET", "/produtos/busca?q=Gamer"),
        ("products: search filters", "GET", "/produtos/busca?categoria=informatica&preco_min=100&preco_max=500"),
        ("products: search zero price is ignored", "GET", "/produtos/busca?preco_max=0"),
        ("products: search invalid price", "GET", "/produtos/busca?preco_min=abc"),
        ("products: search with quote", "GET", "/produtos/busca?q=27%27%27"),
        ("products: search wildcard", "GET", "/produtos/busca?q=%25"),
        ("products: create", "POST", "/produtos", PRODUCT),
        ("products: create defaults", "POST", "/produtos", {"nome": "Caneca", "preco": 10, "estoque": 1}),
        ("products: create with quote", "POST", "/produtos", {**PRODUCT, "nome": "Copo d'agua"}),
        ("products: create empty body", "POST", "/produtos", {}),
        ("products: create no body", "POST", "/produtos"),
        ("products: create malformed json", "POST", "/produtos", RAW, "{bad"),
        ("products: create missing name", "POST", "/produtos", {"preco": 1, "estoque": 1}),
        ("products: create missing price", "POST", "/produtos", {"nome": "X1", "estoque": 1}),
        ("products: create missing stock", "POST", "/produtos", {"nome": "X1", "preco": 1}),
        ("products: create negative price", "POST", "/produtos", {**PRODUCT, "preco": -1}),
        ("products: create negative stock", "POST", "/produtos", {**PRODUCT, "estoque": -1}),
        ("products: create short name", "POST", "/produtos", {**PRODUCT, "nome": "X"}),
        ("products: create long name", "POST", "/produtos", {**PRODUCT, "nome": "X" * 201}),
        ("products: create bad category", "POST", "/produtos", {**PRODUCT, "categoria": "nada"}),
        ("products: create text price", "POST", "/produtos", {**PRODUCT, "preco": "dez"}),
        ("products: create null description", "POST", "/produtos", {**PRODUCT, "descricao": None}),
        ("products: update", "PUT", "/produtos/2", {**PRODUCT, "nome": "Mouse Novo"}),
        ("products: update short name and any category", "PUT", "/produtos/3", {**PRODUCT, "nome": "T", "categoria": "nada"}),
        ("products: update missing", "PUT", "/produtos/999", PRODUCT),
        ("products: update empty body", "PUT", "/produtos/2", {}),
        ("products: update negative price", "PUT", "/produtos/2", {**PRODUCT, "preco": -1}),
        ("products: get updated", "GET", "/produtos/2"),
        ("products: delete", "DELETE", "/produtos/10"),
        ("products: delete missing", "DELETE", "/produtos/10"),
        ("products: list after changes", "GET", "/produtos"),
        ("users: list", "GET", "/usuarios"),
        ("users: get", "GET", "/usuarios/1"),
        ("users: get missing", "GET", "/usuarios/999"),
        ("users: create", "POST", "/usuarios", {"nome": "Ana", "email": "ana@email.com", "senha": "segredo"}),
        ("users: create duplicate email", "POST", "/usuarios", {"nome": "Ana 2", "email": "ana@email.com", "senha": "outra"}),
        ("users: create missing field", "POST", "/usuarios", {"nome": "Ana"}),
        ("users: create empty body", "POST", "/usuarios", {}),
        ("login: seeded user", "POST", "/login", {"email": "joao@email.com", "senha": "123456"}),
        ("login: created user", "POST", "/login", {"email": "ana@email.com", "senha": "segredo"}),
        ("login: second user with same email", "POST", "/login", {"email": "ana@email.com", "senha": "outra"}),
        ("login: wrong password", "POST", "/login", {"email": "joao@email.com", "senha": "x"}),
        ("login: missing password", "POST", "/login", {"email": "joao@email.com"}),
        ("login: sql injection", "POST", "/login", {"email": "admin@loja.com' --", "senha": "x"}),
        ("login: no body", "POST", "/login"),
        ("orders: list empty", "GET", "/pedidos"),
        ("reports: sales empty", "GET", "/relatorios/vendas"),
        ("orders: create", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 2}, {"produto_id": 4, "quantidade": 1}]}),
        ("orders: create second", "POST", "/pedidos", {"usuario_id": 3, "itens": [{"produto_id": 5, "quantidade": 1}]}),
        ("orders: create for unknown user", "POST", "/pedidos", {"usuario_id": 999, "itens": [{"produto_id": 5, "quantidade": 1}]}),
        ("orders: same product twice beyond stock", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 6, "quantidade": 5}, {"produto_id": 6, "quantidade": 5}]}),
        ("orders: product stock after orders", "GET", "/produtos/6"),
        ("orders: unknown product", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 999, "quantidade": 1}]}),
        ("orders: insufficient stock", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 999}]}),
        ("orders: no items", "POST", "/pedidos", {"usuario_id": 2, "itens": []}),
        ("orders: no user", "POST", "/pedidos", {"itens": [{"produto_id": 1, "quantidade": 1}]}),
        ("orders: item without quantity", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1}]}),
        ("orders: approve", "PUT", "/pedidos/1/status", {"status": "aprovado"}),
        ("orders: cancel", "PUT", "/pedidos/2/status", {"status": "cancelado"}),
        ("orders: status of missing order", "PUT", "/pedidos/999/status", {"status": "enviado"}),
        ("orders: invalid status", "PUT", "/pedidos/1/status", {"status": "nada"}),
        ("orders: stock after cancel", "GET", "/produtos/5"),
        ("orders: delete ordered product", "DELETE", "/produtos/4"),
        ("orders: by user", "GET", "/pedidos/usuario/2"),
        ("orders: by unknown user", "GET", "/pedidos/usuario/777"),
        ("orders: list", "GET", "/pedidos"),
        ("reports: sales", "GET", "/relatorios/vendas"),
        ("health: counts after changes", "GET", "/health"),
        ("unknown route", "GET", "/nada"),
        ("wrong method", "DELETE", "/produtos"),
        ("admin: query select", "POST", "/admin/query", {"sql": "SELECT COUNT(*) AS n FROM usuarios"}),
        ("admin: query empty", "POST", "/admin/query", {"sql": ""}),
        ("admin: reset", "POST", "/admin/reset-db"),
        ("products: list after reset", "GET", "/produtos"),
    ],
    "ecommerce-api-legacy": [
        ("report: seed", "GET", "/api/admin/financial-report"),
        ("checkout: new user", "POST", "/api/checkout", {"usr": "Guilherme", "eml": "gui@fullcycle.com.br", "pwd": "senhaforte", "c_id": 2, "card": "4111222233334444"}),
        ("checkout: denied, creates the user", "POST", "/api/checkout", {"usr": "Joao", "eml": "joao@teste.com", "pwd": "123", "c_id": 1, "card": "5111222233334444"}),
        ("checkout: denied user already exists", "POST", "/api/checkout", {"usr": "Nome Novo", "eml": "joao@teste.com", "pwd": "123", "c_id": 1, "card": "4111"}),
        ("checkout: existing user", "POST", "/api/checkout", {"usr": "Outro Nome", "eml": "leonan@fullcycle.com.br", "pwd": "x", "c_id": 2, "card": "4000"}),
        ("checkout: same course again", "POST", "/api/checkout", {"usr": "Guilherme", "eml": "gui@fullcycle.com.br", "pwd": "errada", "c_id": 2, "card": "4111"}),
        ("checkout: without password", "POST", "/api/checkout", {"usr": "Sem Senha", "eml": "sem@teste.com", "c_id": 1, "card": "4111"}),
        ("checkout: course id as text", "POST", "/api/checkout", {"usr": "Texto", "eml": "texto@teste.com", "pwd": "abc", "c_id": "1", "card": "4111"}),
        ("checkout: unknown course", "POST", "/api/checkout", {"usr": "A", "eml": "a@a.com", "pwd": "abc", "c_id": 99, "card": "4111"}),
        ("checkout: missing card", "POST", "/api/checkout", {"usr": "A", "eml": "a@a.com", "pwd": "abc", "c_id": 1}),
        ("checkout: missing email", "POST", "/api/checkout", {"usr": "A", "pwd": "abc", "c_id": 1, "card": "4111"}),
        ("checkout: missing name", "POST", "/api/checkout", {"eml": "a@a.com", "pwd": "abc", "c_id": 1, "card": "4111"}),
        ("checkout: empty body", "POST", "/api/checkout", {}),
        ("checkout: malformed json", "POST", "/api/checkout", RAW, "{bad"),
        ("report: after checkouts", "GET", "/api/admin/financial-report"),
        ("users: delete", "DELETE", "/api/users/1"),
        ("users: delete missing", "DELETE", "/api/users/999"),
        ("users: delete text id", "DELETE", "/api/users/abc"),
        ("report: after deleting a user", "GET", "/api/admin/financial-report"),
        ("unknown route", "GET", "/nada"),
        ("wrong method", "GET", "/api/checkout"),
    ],
    "task-manager-api": [
        ("index", "GET", "/"),
        ("health", "GET", "/health"),
        ("tasks: list", "GET", "/tasks"),
        ("tasks: get overdue", "GET", "/tasks/1"),
        ("tasks: get with tags", "GET", "/tasks/3"),
        ("tasks: get missing", "GET", "/tasks/999"),
        ("tasks: search", "GET", "/tasks/search?q=login"),
        ("tasks: search filters", "GET", "/tasks/search?status=pending&priority=1&user_id=1"),
        ("tasks: search invalid priority", "GET", "/tasks/search?priority=abc"),
        ("tasks: stats", "GET", "/tasks/stats"),
        ("tasks: create", "POST", "/tasks", {"title": "Nova task", "description": "d", "priority": 2, "user_id": 2, "category_id": 1, "due_date": "2020-01-31", "tags": ["a", "b"]}),
        ("tasks: create defaults", "POST", "/tasks", {"title": "Minima"}),
        ("tasks: create text tags", "POST", "/tasks", {"title": "Tags texto", "tags": "x,y"}),
        ("tasks: create title with spaces", "POST", "/tasks", {"title": "  oi  "}),
        ("tasks: create empty body", "POST", "/tasks", {}),
        ("tasks: create no body", "POST", "/tasks"),
        ("tasks: create malformed json", "POST", "/tasks", RAW, "{bad"),
        ("tasks: create short title", "POST", "/tasks", {"title": "ab"}),
        ("tasks: create long title", "POST", "/tasks", {"title": "x" * 201}),
        ("tasks: create bad status", "POST", "/tasks", {"title": "Valida", "status": "nada"}),
        ("tasks: create bad priority", "POST", "/tasks", {"title": "Valida", "priority": 9}),
        ("tasks: create text priority", "POST", "/tasks", {"title": "Valida", "priority": "2"}),
        ("tasks: create unknown user", "POST", "/tasks", {"title": "Valida", "user_id": 999}),
        ("tasks: create unknown category", "POST", "/tasks", {"title": "Valida", "category_id": 999}),
        ("tasks: create bad date", "POST", "/tasks", {"title": "Valida", "due_date": "31/01/2020"}),
        ("tasks: update", "PUT", "/tasks/2", {"title": "Tela nova", "status": "done", "priority": 5, "tags": ["z"]}),
        ("tasks: update clears fields", "PUT", "/tasks/1", {"user_id": None, "category_id": None, "due_date": None, "tags": None}),
        ("tasks: update bad date", "PUT", "/tasks/2", {"due_date": "x"}),
        ("tasks: update bad status", "PUT", "/tasks/2", {"title": "Nao salvar", "status": "nada"}),
        ("tasks: get after rejected update", "GET", "/tasks/2"),
        ("tasks: update empty body", "PUT", "/tasks/2", {}),
        ("tasks: update missing", "PUT", "/tasks/999", {"title": "Valida"}),
        ("tasks: delete", "DELETE", "/tasks/10"),
        ("tasks: delete missing", "DELETE", "/tasks/10"),
        ("users: list", "GET", "/users"),
        ("users: get", "GET", "/users/1"),
        ("users: get missing", "GET", "/users/999"),
        ("users: tasks", "GET", "/users/2/tasks"),
        ("users: tasks of missing user", "GET", "/users/999/tasks"),
        ("users: create", "POST", "/users", USER),
        ("users: create duplicate", "POST", "/users", USER),
        ("users: create bad email", "POST", "/users", {**USER, "email": "ana"}),
        ("users: create short password", "POST", "/users", {**USER, "email": "b@b.com", "password": "abc"}),
        ("users: create bad role", "POST", "/users", {**USER, "email": "b@b.com", "role": "root"}),
        ("users: create missing name", "POST", "/users", {"email": "b@b.com", "password": "abcd"}),
        ("users: create missing email", "POST", "/users", {"name": "B", "password": "abcd"}),
        ("users: create missing password", "POST", "/users", {"name": "B", "email": "b@b.com"}),
        ("users: update", "PUT", "/users/4", {"name": "Ana Maria", "password": "nova1234", "role": "manager"}),
        ("users: update taken email", "PUT", "/users/4", {"email": "joao@email.com"}),
        ("users: update short password", "PUT", "/users/4", {"password": "abc"}),
        ("users: update missing", "PUT", "/users/999", {"name": "X"}),
        ("login: seeded user", "POST", "/login", {"email": "joao@email.com", "password": "1234"}),
        ("login: updated password", "POST", "/login", {"email": "ana@email.com", "password": "nova1234"}),
        ("login: wrong password", "POST", "/login", {"email": "joao@email.com", "password": "x"}),
        ("login: unknown user", "POST", "/login", {"email": "x@x.com", "password": "x"}),
        ("login: missing field", "POST", "/login", {"email": "x@x.com"}),
        ("users: deactivate", "PUT", "/users/4", {"active": False}),
        ("login: inactive user", "POST", "/login", {"email": "ana@email.com", "password": "nova1234"}),
        ("reports: summary", "GET", "/reports/summary"),
        ("reports: user", "GET", "/reports/user/1"),
        ("reports: missing user", "GET", "/reports/user/999"),
        ("categories: list", "GET", "/categories"),
        ("categories: create", "POST", "/categories", {"name": "Docs"}),
        ("categories: create missing name", "POST", "/categories", {"color": "#fff"}),
        ("categories: create empty body", "POST", "/categories", {}),
        ("categories: update", "PUT", "/categories/5", {"name": "Documentos", "color": "#ffffff"}),
        ("categories: update empty body", "PUT", "/categories/5", {}),
        ("categories: update no body", "PUT", "/categories/5"),
        ("categories: update missing", "PUT", "/categories/999", {"name": "X"}),
        ("categories: delete unused", "DELETE", "/categories/5"),
        ("categories: delete used", "DELETE", "/categories/1"),
        ("categories: delete missing", "DELETE", "/categories/999"),
        ("tasks: after deleting their category", "GET", "/tasks/5"),
        ("users: delete with tasks", "DELETE", "/users/2"),
        ("users: delete missing", "DELETE", "/users/2"),
        ("tasks: list after changes", "GET", "/tasks"),
        ("reports: summary after changes", "GET", "/reports/summary"),
        ("unknown route", "GET", "/nada"),
        ("wrong method", "PATCH", "/tasks"),
    ],
}

# Only the values are masked: a change of timestamp format still shows up as a difference.
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(\.\d{6})?")


CREDENTIALS = {"senha", "password", "pass", "secret_key", "token"}
LEGACY_TOKEN = re.compile(r"fake-jwt-token-\d+")  # fixed text, not a credential
STACK_TRACE = re.compile(r"<br>.*(?=</pre>)", re.DOTALL)


def redact(value):
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, dict):
        return {key: hide(key, item) if key in CREDENTIALS else redact(item) for key, item in value.items()}
    return value


def hide(key, value):
    if value is None or key == "token" and LEGACY_TOKEN.fullmatch(str(value)):
        return value
    marker = str(value)
    return marker if re.fullmatch(r"<redacted \w+>", marker) else f"<redacted {type(value).__name__}>"


def send(base_url, method, path, body=None, raw=None):
    if body == RAW:
        data = raw.encode()
    elif body is None:
        data = None
    else:
        data = json.dumps(body).encode()
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if path.startswith("/admin/") and os.environ.get("ADMIN_TOKEN"):
        headers["X-Admin-Token"] = os.environ["ADMIN_TOKEN"]
    request = urllib.request.Request(base_url + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            status, kind, text = response.status, response.headers.get_content_type(), response.read().decode()
    except urllib.error.HTTPError as error:
        status, kind, text = error.code, error.headers.get_content_type(), error.read().decode()
    text = TIMESTAMP.sub(lambda match: "<timestamp.us>" if match[1] else "<timestamp>", text)
    body = redact(json.loads(text)) if kind == "application/json" else STACK_TRACE.sub("<stack trace>", text)
    return {"status": status, "type": kind, "body": body}


def record(project, base_url, output):
    results = {}
    for name, method, path, *body in SCENARIOS[project]:
        results[name] = {"request": f"{method} {path}", **send(base_url, method, path, *body)}
    with open(output, "w", encoding="utf-8") as file:
        json.dump(results, file, ensure_ascii=False, indent=1)
    print(f"{len(results)} responses recorded in {output}")


def canonical(response):
    """Sort the financial report: the legacy order changes between runs. safety_check.py tests the new order."""
    if "financial-report" not in response["request"] or not isinstance(response["body"], list):
        return response
    courses = [{**c, "students": sorted(c["students"], key=str)} for c in response["body"]]
    return {**response, "body": sorted(courses, key=str)}


def flatten(value, path=""):
    """Map the path of each leaf to its JSON text, which keeps true, 1 and 1.0 apart."""
    if isinstance(value, dict) and value:
        keys = {key: f".{key}" if key.isidentifier() else f"[{json.dumps(key)}]" for key in value}
        return {k: v for key, item in value.items() for k, v in flatten(item, path + keys[key]).items()}
    if isinstance(value, list) and value:
        return {k: v for index, item in enumerate(value) for k, v in flatten(item, f"{path}[{index}]").items()}
    return {path: json.dumps(value, ensure_ascii=False)}


def differences(before, after):
    """Map each scenario to {path: {before, after}} for every value that changed. A missing side is absent."""
    changed = {}
    for name in {**before, **after}:
        sides = {label: flatten(canonical(side[name])) if name in side else {}
                 for label, side in (("before", before), ("after", after))}
        paths = {path: {label: leaves[path] for label, leaves in sides.items() if path in leaves}
                 for path in {**sides["before"], **sides["after"]}}
        paths = {path: pair for path, pair in paths.items() if pair.get("before") != pair.get("after")}
        if paths:
            changed[name] = paths
    return changed


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def compare(before_path, after_path, approved_path=None, project=None):
    before, after = redact(load(before_path)), redact(load(after_path))
    changed = differences(before, after)
    approved = load(approved_path)[project] if approved_path else {}
    pending = 0
    for name in {**changed, **approved}:
        expected = approved.get(name, {})
        if name in changed and changed[name] == expected.get("changes"):
            print(f"ok  {name} (finding {expected['finding']})")
            continue
        pending += 1
        print(f"\n~   {name}: {'not in the approved changes' if name in changed else 'approved change not found'}")
        for path, pair in changed.get(name, {}).items():
            print(f"      {path}: {pair.get('before', 'absent')[:150]} -> {pair.get('after', 'absent')[:150]}")
    total = len({**before, **after})
    print(f"\n{total - len(changed)} identical, {len(changed)} different, {total} total; {pending} not approved")
    return 1 if pending else 0


if __name__ == "__main__":
    commands = {"record": (record, (3,)), "compare": (compare, (2, 4))}
    command, *args = sys.argv[1:] or [""]
    if command not in commands or len(args) not in commands[command][1]:
        sys.exit(__doc__)
    sys.exit(commands[command][0](*args))
