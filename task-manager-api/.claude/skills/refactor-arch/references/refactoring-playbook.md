# Refactoring playbook (Phase 3)

Each entry shows one transformation with a before and an after. The language of the example is incidental: apply the same idea with the project's own stack, driver and style. "Preserve" lists what usually breaks.

Suggested order: PB-02, PB-05, PB-07, PB-01, PB-03, PB-08, PB-09, PB-06, PB-10, PB-12, PB-04, PB-11, PB-13, PB-14.

## PB-01 Parameterize queries (AP-01)

Before (Python, DB-API):

```python
cursor.execute("SELECT * FROM users WHERE email = '" + email + "'")

query = "SELECT * FROM items WHERE 1=1"
if term:
    query += " AND name LIKE '%" + term + "%'"
```

After:

```python
cursor.execute("SELECT * FROM users WHERE email = ?", (email,))

filters, params = [], []
if term:
    filters.append("name LIKE ?")
    params.append(f"%{term}%")
where = f" WHERE {' AND '.join(filters)}" if filters else ""
cursor.execute(f"SELECT * FROM items{where}", params)
```

Only fixed text written by the developer may enter the SQL string. For a dynamic column or sort order, choose from an allowlist.

Preserve: `LIKE` wildcards sent by the client, filters ignored when empty or zero, type coercion done by the database.

## PB-02 Move configuration and secrets to the environment (AP-02)

Before (JavaScript):

```js
const config = { gatewayKey: "pk_live_...", port: 3000 };
console.log(`Charging card ${card} with key ${config.gatewayKey}`);
```

After:

```js
// config/settings.js
function loadSettings(env = process.env) {
  return { gatewayKey: env.PAYMENT_GATEWAY_KEY, port: Number(env.PORT || 3000) };
}

// payment code
logger.info("Charging card", { lastDigits: String(card).slice(-4) });
```

- Defaults are fine for ports, paths and limits, never for secrets.
- Missing secret: if a feature cannot work without it, fail with a clear message when the feature is used, or at boot if everything depends on it. If the documented start command works today without any setup, keep it working: generate a random value per process for a session signing key and log a warning.
- Debug mode comes from the environment and is off by default.
- Secrets the code never uses are deleted, not moved.
- Remove secrets from responses and logs. Tell the user that values already committed must be rotated.
- Provide `.env.example` with names and no values. If the project does not load `.env` files, say how to export the variables instead of implying that the file is read.

## PB-03 Hash passwords and stop exposing them (AP-03)

Before (Python):

```python
user.password = hashlib.md5(password.encode()).hexdigest()

def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```

After:

```python
import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

LEGACY_MD5 = re.compile(r"[0-9a-f]{32}")

def set_password(self, password):
    self.password = generate_password_hash(password)

def check_password(self, password):
    if LEGACY_MD5.fullmatch(self.password):
        legacy = hashlib.md5(password.encode()).hexdigest()
        return hmac.compare_digest(self.password, legacy)
    return check_password_hash(self.password, password)

def authenticate(email, password):
    user = find_by_email(email)
    if user is None or not user.check_password(password):
        return None
    if LEGACY_MD5.fullmatch(user.password) and not upgrade_password(user, password):
        return authenticate(email, password)  # changed meanwhile: check again
    return user

def upgrade_password(user, password):
    # Write only if the stored value is still the one just verified,
    # so that a password change made at the same time is not undone.
    result = db.session.execute(
        db.update(User)
        .where(User.id == user.id, User.password == user.password)
        .values(password=generate_password_hash(password))
    )
    db.session.commit()
    return result.rowcount == 1

def to_dict(self):
    return {"id": self.id, "email": self.email}
```

This works because every legacy value has the MD5 shape. When the legacy column holds plain text, any value is possible, even one that looks like a hash, so the format cannot be inferred from the value. Convert all rows once, in a transaction, and record in that same transaction that it was done: in the stack's migration tool, or in a table created only for this. A generic marker such as SQLite's `PRAGMA user_version` may already have a value in the legacy database. New databases start already marked. After that, every row accepts only the strong check.

Use the hash the stack already offers: `werkzeug.security`, `crypto.scrypt` with a random salt in Node, `password_hash` in PHP, `BCryptPasswordEncoder` in Spring.

Preserve: existing accounts. When the database survives restarts, and the legacy format is identifiable, accept it once and store the new hash after a successful login, committing that write. Plain text follows the one-time conversion above. Recognize the legacy format explicitly, so that a stored strong hash can never be used as a password. Make sure the column is long enough for the new hash. Update the seeds too.

## PB-04 Protect a dangerous operation (AP-04)

Before (Python, Flask):

```python
@app.route("/admin/query", methods=["POST"])
def run_query():
    cursor.execute(request.get_json()["sql"])
```

After:

```python
# middlewares/admin_auth.py
def require_admin(view):
    @wraps(view)
    def guarded(*args, **kwargs):
        expected = current_app.config["ADMIN_TOKEN"]
        received = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(received.encode(), expected.encode()):
            return jsonify({"error": "Forbidden"}), 403
        return view(*args, **kwargs)
    return guarded

# models/admin_model.py: a read-only connection, enforced by the database
def deny_attach(action, *_details):
    return sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_ATTACH else sqlite3.SQLITE_OK

connection = sqlite3.connect(f"file:{quote(path)}?mode=ro", uri=True)
connection.set_authorizer(deny_attach)  # mode=ro covers the main file only
```

Keep the path and method. Deny when the token is not configured. Restrict arbitrary SQL to reads through a database mechanism (read-only connection or role), not by inspecting the text of the query. This is always a described contract change.

Preserve: the successful response for an authorized call, and the format of the project's error responses.

## PB-05 Split a god class by domain and layer (AP-05)

Before (JavaScript, Express):

```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(":memory:"); }
  initDb() { /* schema and seed */ }
  setupRoutes(app) {
    app.get("/orders/:id", (req, res) => {
      this.db.get("SELECT * FROM orders WHERE id = ?", [req.params.id], (err, row) => res.json(row));
    });
  }
}
```

After:

```js
// models/orderModel.js
class OrderModel {
  constructor(db) { this.db = db; }
  findById(id) { return this.db.get("SELECT * FROM orders WHERE id = ?", [id]); }
}

// controllers/orderController.js
class OrderController {
  constructor(orders) { this.orders = orders; }
  show = async (req, res) => res.json(await this.orders.findById(req.params.id));
}

// routes/orderRoutes.js
const orderRoutes = (controller) => Router().get("/orders/:id", asyncHandler(controller.show));

// app.js: composition root
const orders = new OrderModel(db);
app.use(orderRoutes(new OrderController(orders)));
```

Move one domain at a time. Delete the old file when nothing uses it.

Preserve: registration order when routes overlap (`/items/search` before `/items/:id`), and seeds that run at boot.

## PB-06 Take business rules out of the HTTP handler (AP-06)

Before (Python, Flask and SQLAlchemy):

```python
@bp.route("/invoices/<int:id>/close", methods=["POST"])
def close(id):
    invoice = Invoice.query.get(id)
    total = sum(line.price * line.quantity for line in invoice.lines)
    invoice.total = total * 0.9 if total > 1000 else total
    db.session.commit()
    return jsonify({"total": invoice.total})
```

After:

```python
# models/invoice.py
class Invoice(db.Model):
    def close(self):
        subtotal = sum(line.price * line.quantity for line in self.lines)
        self.total = subtotal * (1 - VOLUME_DISCOUNT) if subtotal > VOLUME_THRESHOLD else subtotal

# controllers/invoice_controller.py
def close_invoice(invoice_id):
    invoice = Invoice.find_or_fail(invoice_id)
    invoice.close()
    db.session.commit()
    return jsonify({"total": invoice.total})

# routes/invoice_routes.py
bp.route("/invoices/<int:invoice_id>/close", methods=["POST"])(close_invoice)
```

Preserve: the order of validations, because it decides which error the client sees first.

## PB-07 Replace global state with scoped, injected resources (AP-07)

Before (Python):

```python
db_connection = None

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("shop.db", check_same_thread=False)
    return db_connection
```

After:

```python
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()

def create_app(settings):
    app = Flask(__name__)
    app.config.from_mapping(settings)
    app.teardown_appcontext(close_db)
    with app.app_context():
        create_schema(get_db())
        seed_if_empty(get_db())
    return app
```

Outside a web framework, pass the resource through the constructor. A cache that nobody reads is deleted.

Preserve: when schema and seed run. An in-memory database disappears with its connection, so it needs one shared connection. When statements of several requests share it, run each transaction exclusively (see PB-08).

## PB-08 Make a multi-step write atomic (AP-08)

Before (JavaScript):

```js
db.run("INSERT INTO enrollments ...", [userId, courseId], function () {
  db.run("INSERT INTO payments ...", [this.lastID, price], () => {
    db.run("INSERT INTO audit_logs ...", [action], (err) => res.json({ ok: true }));
  });
});
```

After:

```js
// database/connection.js: one transaction at a time on a shared connection
let queue = Promise.resolve();

function transaction(work) {
  const result = queue.then(async () => {
    await run("BEGIN");
    try {
      const value = await work();
      await run("COMMIT");
      return value;
    } catch (error) {
      await run("ROLLBACK");
      throw error;
    }
  });
  queue = result.catch(() => {});
  return result;
}
```

With a connection per request, use the driver's own mechanism: `with connection:` in Python's `sqlite3`, `session.begin()` in SQLAlchemy, `@Transactional` in Spring, `db.BeginTx` in Go.

- Validate everything before the first write. Add up quantities per product, so that a repeated item cannot pass the check twice.
- Guard the write against concurrency: `UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?`, and roll back when no row changes.
- Call external services outside the transaction.
- On a shared connection, every other operation on the same tables must also go through the queue. A write outside it lands inside someone else's transaction and may be rolled back with it. A read outside it sees uncommitted rows: a report could count a sale that is about to be undone. Only the statements of the transaction itself call the connection directly.

Preserve: which effects survive a business failure today. If a declined payment still leaves the new user registered, that is a decision for the report, not an accident to fix silently.

## PB-09 Remove N+1 queries (AP-10)

Before (Python):

```python
for order in orders:
    items = db.execute("SELECT * FROM items WHERE order_id = ?", (order["id"],)).fetchall()
    for item in items:
        product = db.execute("SELECT name FROM products WHERE id = ?", (item["product_id"],)).fetchone()
```

After:

```python
rows = db.execute("""
    SELECT o.id AS order_id, i.product_id, i.quantity, p.name AS product_name
    FROM orders o
    LEFT JOIN items i ON i.order_id = o.id
    LEFT JOIN products p ON p.id = i.product_id
    ORDER BY o.id, i.id
""").fetchall()
```

Group the rows by order in one pass. With an ORM, use eager loading (`joinedload`, `selectinload`, `include`, `@EntityGraph`). For counters, use one query with `GROUP BY` instead of one `COUNT` per value.

Preserve: parents without children and children whose parent was deleted (`LEFT JOIN`, not `INNER JOIN`), the order of the results, zero for groups without rows.

## PB-10 Keep one copy of each rule and mapping (AP-11)

Before (Python):

```python
data["overdue"] = bool(t.due_date and t.due_date < now and t.status not in ("done", "cancelled"))
# ... the same expression in four other handlers
```

After:

```python
class Task(db.Model):
    def is_overdue(self, now):
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

def task_to_dict(task, now):
    return {**task.to_dict(), "overdue": task.is_overdue(now)}
```

Preserve: endpoints that return different sets of fields for the same entity. Share the common part and add the specific fields; do not make them equal.

## PB-11 Centralize error handling (AP-12)

Before (Python, repeated in every handler):

```python
try:
    ...
except Exception as e:
    return jsonify({"error": str(e)}), 500
```

After:

```python
# middlewares/error_handler.py
def register_error_handlers(app):
    @app.errorhandler(DomainError)
    def handle_domain_error(error):
        return jsonify({"error": str(error)}), STATUS_BY_ERROR.get(type(error), 400)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return error

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled error")
        return jsonify({"error": "Internal error"}), 500
```

In Express, register `app.use((error, req, res, next) => ...)` after the routes, and wrap async handlers in version 4, because it does not forward rejected promises.

Map domain errors to status codes here, so that models stay free of HTTP.

Preserve: the format of each error body and the framework's own 404 and 405 responses, unless the report describes a change.

## PB-12 Validate input at the boundary (AP-13)

Before (JavaScript):

```js
if (!req.body.card) return res.status(400).send("Bad Request");
const approved = req.body.card.startsWith("4"); // a number crashes the process
```

After:

```js
// body is always an object here: express.json() rejects primitives by default
function parseCheckout(body) {
  const { usr: name, eml: email, pwd: password, c_id: courseId, card } = body;
  if (!name || !email || !courseId || !card) throw new ValidationError("Bad Request");
  if (!["string", "number"].includes(typeof card)) throw new ValidationError("Bad Request");
  return { name, email, password, courseId, card: String(card) };
}
```

Create and update share the rules they have in common. Prefer a small function, or a validation library the project already uses.

Preserve: accepted types and formats. Do not reject what works today; a stricter rule is `Deferred`.

## PB-13 Replace deprecated APIs (AP-14)

Before (Python, SQLAlchemy):

```python
user = User.query.get(user_id)
created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

After:

```python
user = db.session.get(User, user_id)

def utc_now():
    """Naive UTC, the format already stored in the database."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utc_now)
```

Before and after (Node.js): `new Buffer(text)` becomes `Buffer.from(text)`; `url.parse(value)` becomes `new URL(value, base)`.

Check that the replacement exists in the oldest version the project supports.

Preserve: serialized formats and comparisons with stored values. Mixing naive and aware dates raises errors.

## PB-14 Name constants, delete dead code, use a logger (AP-15, AP-16, AP-17)

Before (JavaScript):

```js
const { config, totalRevenue } = require("./utils"); // totalRevenue is never used
let cc = req.body.card;
let status = cc.startsWith("4") ? "PAID" : "DENIED";
console.log("Processing " + cc);
```

After:

```js
const APPROVED_CARD_PREFIX = "4";
const PaymentStatus = Object.freeze({ PAID: "PAID", DENIED: "DENIED" });

const status = card.startsWith(APPROVED_CARD_PREFIX) ? PaymentStatus.PAID : PaymentStatus.DENIED;
```

- Constants of one entity live with its model; limits that vary by environment live in the configuration.
- Search for references in the whole project before deleting. Remove unused packages from the manifest.
- Use the platform's logger (`logging`, `app.logger`, the project's own). In a small Node project without one, `console` is acceptable for operational messages without personal data.

Preserve: names that belong to the public contract, such as JSON fields and query parameters.
