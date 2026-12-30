"""Check what the response comparison cannot show: access control, stored passwords, concurrency and rollback.

Usage: python3 safety_check.py <project-dir>

Needs the project dependencies installed (.venv or node_modules). Every database is temporary.
"""
import hashlib
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path

LEGACY_USERS = "CREATE TABLE usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, email TEXT, senha TEXT, " \
               "tipo TEXT DEFAULT 'cliente', criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
HASH_LIKE = "scrypt:32768:8:1$abc$0123456789abcdef"  # accepted as a plain-text password by the legacy version

failures = []


def check(name, actual, expected):
    ok = actual == expected
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {actual!r}" + ("" if ok else f", expected {expected!r}"), flush=True)
    if not ok:
        failures.append(name)


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


@contextmanager
def running(command, project, log, **env):
    """Start the app and yield a function that sends one request and returns (status, body)."""
    port = free_port()
    environment = {**os.environ, "HOST": "127.0.0.1", "PORT": str(port), **env}
    with open(log, "a", encoding="utf-8") as output:
        process = subprocess.Popen(command, cwd=project, env=environment, stdout=output, stderr=output)

    def call(method, path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        headers = {"Content-Type": "application/json", **(headers or {})}
        request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data, headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                status, text = response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            status, text = error.code, error.read().decode()
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text

    try:
        for _ in range(100):
            with socket.socket() as client:
                if client.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.1)
        else:
            sys.exit(f"The application did not start: {Path(log).read_text(encoding='utf-8')}")
        yield call
    finally:
        process.terminate()
        process.wait()


def query(path, sql, params=()):
    with closing(sqlite3.connect(path)) as db, db:
        return db.execute(sql, params).fetchall()


def in_parallel(times, task):
    with ThreadPoolExecutor(times) as pool:
        return [status for status, _ in pool.map(lambda _: task(), range(times))]


def code_smells(project, python, folder):
    database, log = str(folder / "legacy.db"), folder / "log"
    query(database, LEGACY_USERS)
    query(database, "PRAGMA user_version = 7")  # the legacy /admin/query route allowed this
    for email, password in (("plain@example.com", "old password"), ("hash@example.com", HASH_LIKE)):
        query(database, "INSERT INTO usuarios (nome, email, senha) VALUES ('X', ?, ?)", (email, password))
    count = lambda: query(database, "SELECT COUNT(*) FROM usuarios")[0][0]

    with running([python, "app.py"], project, log, DATABASE_PATH=database, ADMIN_TOKEN="") as call:
        login = lambda email, password: call("POST", "/login", {"email": email, "senha": password})[0]
        stored = dict(query(database, "SELECT email, senha FROM usuarios"))
        check("legacy password still works", login("plain@example.com", "old password"), 200)
        check("legacy password that looks like a hash still works", login("hash@example.com", HASH_LIKE), 200)
        check("stored hash is refused as a password", login("plain@example.com", stored["plain@example.com"]), 401)
        check("no plain text left", [v for v in stored.values() if v in ("old password", HASH_LIKE)], [])
        for route in ("query", "reset-db"):
            status = call("POST", f"/admin/{route}", {"sql": "DELETE FROM usuarios"}, {"X-Admin-Token": ""})[0]
            check(f"/admin/{route} is closed when no token is configured", status, 403)

    with running([python, "app.py"], project, log, DATABASE_PATH=database, ADMIN_TOKEN="right") as call:
        unchanged = dict(query(database, "SELECT email, senha FROM usuarios")) == stored
        check("restart does not convert again", unchanged, True)
        users = count()
        check("wrong admin token", call("POST", "/admin/reset-db", None, {"X-Admin-Token": "wrong"})[0], 403)
        attached = folder / "attached.db"
        for sql, expected in (("DELETE FROM usuarios", 400), (f"ATTACH DATABASE '{attached}' AS x", 400),
                              ("SELECT COUNT(*) AS n FROM usuarios", 200)):
            status = call("POST", "/admin/query", {"sql": sql}, {"X-Admin-Token": "right"})[0]
            check(f"/admin/query {sql.split()[0]}", status, expected)
        check("no user removed, no file attached", (count(), attached.exists()), (users, False))

        large_id = {"usuario_id": "+9007199254740993", "itens": [{"produto_id": 1, "quantidade": 1}]}
        call("POST", "/pedidos", large_id)
        check("large user id is stored exactly", query(database, "SELECT usuario_id FROM pedidos"), [(9007199254740993,)])
        for table in ("pedidos", "itens_pedido"):
            query(database, f"DELETE FROM {table}")

        order = {"usuario_id": 1, "itens": [{"produto_id": 6, "quantidade": 1}]}
        statuses = in_parallel(20, lambda: call("POST", "/pedidos", order))
        stock = query(database, "SELECT estoque FROM produtos WHERE id = 6")[0][0]
        check("20 parallel orders, stock 8", (statuses.count(201), statuses.count(400), stock), (8, 12, 0))
        saved = query(database, "SELECT (SELECT COUNT(*) FROM pedidos), (SELECT COUNT(*) FROM itens_pedido)")[0]
        check("orders and items saved", saved, (8, 8))


def ecommerce(project, _python, folder):
    log = folder / "log"
    with running(["node", "src/app.js"], project, log) as call:
        buy = lambda **data: call("POST", "/api/checkout", {"usr": "A", "eml": "a@example.com", "c_id": 1, **data})
        check("numeric card", buy(card=4111)[0], 200)
        check("card of another type", buy(card=[4])[0], 400)
        check("malformed URL", call("DELETE", "/api/users/%zz"), (400, "Bad Request"))
        check("second student in the same course", buy(usr="B", eml="c@example.com", card="4111")[0], 200)
        statuses = in_parallel(20, lambda: buy(eml="b@example.com", c_id=2, card="4111"))
        check("20 parallel checkouts", statuses, [200] * 20)
        report = call("GET", "/api/admin/financial-report")[1]
        check("report ordered by course id, then enrollment id",
              [(c["course"], c["revenue"], [s["student"] for s in c["students"]]) for c in report],
              [("Clean Architecture", 2991, ["Leonan", "A", "B"]), ("Docker", 9940, ["A"] * 20)])
    check("card number absent from the log", "4111" in log.read_text(encoding="utf-8"), False)
    isolation = Path(__file__).with_name("checkout_isolation.js")
    check("checkout isolation", subprocess.run(["node", isolation, project], stderr=subprocess.DEVNULL, check=False).returncode, 0)


def verify_token(python, project, token, environment):
    code = "import sys\nfrom itsdangerous import BadSignature, URLSafeTimedSerializer\n" \
           "from controllers.auth_controller import TOKEN_SALT\nimport os\n" \
           "try: print(URLSafeTimedSerializer(os.environ['SECRET_KEY'], salt=TOKEN_SALT).loads(sys.argv[1]))\n" \
           "except BadSignature: print('BadSignature')"
    result = subprocess.run([python, "-c", code, token], cwd=project, env={**os.environ, **environment},
                            capture_output=True, text=True, check=False)
    return result.stdout.strip() or result.stderr


def task_manager(project, python, folder):
    database = str(folder / "tasks.db")
    environment = {"DATABASE_URL": f"sqlite:///{database}", "SECRET_KEY": "key used only in this check"}
    subprocess.run([python, "seed.py"], cwd=project, env={**os.environ, **environment}, check=True, capture_output=True)
    legacy = hashlib.md5(b"1234").hexdigest()  # format stored by the legacy version
    query(database, "UPDATE users SET password = ? WHERE id = 1", (legacy,))
    with running([python, "app.py"], project, folder / "log", **environment) as call:
        login = lambda password: call("POST", "/login", {"email": "joao@email.com", "password": password})[0]
        check("legacy MD5 is refused as a password", login(legacy), 401)
        check("legacy password still works", login("1234"), 200)
        stored = query(database, "SELECT password FROM users WHERE id = 1")[0][0]
        check("hash replaced after login", stored.split(":")[0], "scrypt")
        check("second login", login("1234"), 200)
        check("new hash is refused as a password", login(stored), 401)
        token = call("POST", "/login", {"email": "joao@email.com", "password": "1234"})[1]["token"]
        check("login token is signed with SECRET_KEY", verify_token(python, project, token, environment), "{'user_id': 1}")
        check("altered token is refused", verify_token(python, project, token[::-1], environment), "BadSignature")
    race = Path(__file__).with_name("legacy_login_race.py")
    result = subprocess.run([python, race], cwd=project, capture_output=True, text=True, check=False)
    check("password changed during a legacy login: login, old password, new password",
          (result.returncode, result.stdout.strip() or result.stderr), (0, "[401, 401, 200]"))
    check("no traceback in the log", "Traceback" in (folder / "log").read_text(encoding="utf-8"), False)


if __name__ == "__main__":
    projects = {"code-smells-project": code_smells, "ecommerce-api-legacy": ecommerce, "task-manager-api": task_manager}
    target = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path()
    if target.name not in projects:
        sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as temporary:
        projects[target.name](target, str(target / ".venv/bin/python"), Path(temporary))
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)
