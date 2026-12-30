# Anti-pattern catalog (Phase 2)

Severity scale:

- **CRITICAL**: serious security or architecture failure: exposes sensitive data, prevents correct operation or removes every separation of responsibilities.
- **HIGH**: strong violation of MVC or SOLID that makes maintenance and testing hard, or puts data consistency at risk.
- **MEDIUM**: inconsistency, duplication, missing validation or moderate performance cost.
- **LOW**: readability, naming, loose constants.

The severity below is the default. Raise or lower it one level when the context justifies it, and say why in the finding. The signals are starting points for a search: open the code and confirm before reporting. "PB" points to the playbook entry.

| ID | Anti-pattern | Severity | PB |
|---|---|---|---|
| AP-01 | Injection through concatenated queries or commands | CRITICAL | PB-01 |
| AP-02 | Hardcoded or exposed secrets | CRITICAL | PB-02 |
| AP-03 | Weak credential storage or credential exposure | CRITICAL | PB-03 |
| AP-04 | Unprotected dangerous operation | CRITICAL | PB-04 |
| AP-05 | God class, god file | CRITICAL | PB-05 |
| AP-06 | Business logic in routes or controllers | HIGH | PB-06 |
| AP-07 | Mutable global state and hidden dependencies | HIGH | PB-07 |
| AP-08 | Multi-step write without a transaction | HIGH | PB-08 |
| AP-09 | Missing or fake authentication | HIGH | none: deferred |
| AP-10 | N+1 queries | MEDIUM | PB-09 |
| AP-11 | Duplicated rules or mapping | MEDIUM | PB-10 |
| AP-12 | Scattered or silent error handling | MEDIUM | PB-11 |
| AP-13 | Missing or inconsistent input validation | MEDIUM | PB-12 |
| AP-14 | Deprecated APIs | MEDIUM | PB-13 |
| AP-15 | Magic numbers and strings | LOW | PB-14 |
| AP-16 | Dead code and unused dependencies | LOW | PB-14 |
| AP-17 | Poor names and ad hoc logging | LOW | PB-14 |

## CRITICAL

### AP-01 Injection through concatenated queries or commands
- **Signals**: input joined to SQL with `+`, f-string, `%`, `.format`, template literal or `String.format`; `ORDER BY` or table name taken from the request; `eval`, `exec`, `child_process.exec`, `os.system` with input.
- **Confirm**: trace the value back to the request. A value the framework converts to an integer in the route is not exploitable, but it still belongs to the same finding. Parameterized queries and ORM filters such as `column.like(value)` are not injection.

### AP-02 Hardcoded or exposed secrets
- **Signals**: literals assigned to `SECRET`, `KEY`, `TOKEN`, `PASSWORD`, `PASS`; credentials in connection strings; prefixes such as `pk_live_`, `sk_`, `AKIA`; secrets returned by health or debug routes; secrets, card numbers or passwords written to logs; debug mode always on.
- **Confirm**: rule out placeholders and values already read from the environment.

### AP-03 Weak credential storage or credential exposure
- **Signals**: password stored or compared as plain text; MD5, SHA-1 or unsalted SHA-2; homemade "crypto"; a default password; password or hash included in a serializer or response, `SELECT *` mapped straight to the output.
- **Confirm**: check seeds as well as the creation, update and login paths.

### AP-04 Unprotected dangerous operation
- **Signals**: a route that runs SQL or commands sent by the client, resets or drops data, or exposes internals, without any access check.
- **Confirm**: look for middleware registered elsewhere before saying that it is unprotected. Ordinary business routes without login belong to AP-09.

### AP-05 God class, god file
- **Signals**: one unit holding three or more of: connection, schema, routing, business rules, serialization, integrations; one file serving several domains; names such as `Manager`, `Utils`, `Helper` that keep growing.
- **Confirm**: list the responsibilities found and their lines. Size alone is not the problem. Lower to HIGH when a single layer mixes domains but does not mix layers.

## HIGH

### AP-06 Business logic in routes or controllers
- **Signals**: calculations, state rules, stock or price decisions, SQL or ORM queries and commits inside a function that also handles the HTTP request; side effects (e-mail, notifications) inline.
- **Confirm**: ask whether the rule could be tested without an HTTP request. If not, report it.

### AP-07 Mutable global state and hidden dependencies
- **Signals**: `global`, a module-level connection shared by all requests, a cache object without limit or expiry, counters at module level, a class that builds its own connection or client internally.
- **Confirm**: constants and stateless framework singletons (such as an ORM extension object bound to the app) are fine.

### AP-08 Multi-step write without a transaction
- **Signals**: two or more related `INSERT`, `UPDATE` or `DELETE` without `BEGIN`/`ROLLBACK` or a unit of work; an early return between writes; errors ignored between steps; a check done per item before a combined write; children left orphaned after a delete.
- **Confirm**: name the step at which a failure leaves inconsistent data.

### AP-09 Missing or fake authentication
- **Signals**: sensitive or administrative reads and writes open to anyone; a token that is predictable or that no route verifies; a role accepted from the client without a check.
- **Confirm**: requiring login on routes that are open today breaks existing clients. Report it as `Deferred` with the exposed routes and the risk. A predictable token can be replaced by a signed one without changing the response shape.

## MEDIUM

### AP-10 N+1 queries
- **Signals**: a query inside `for`, `forEach`, `map` or a nested callback; lazy relationships read in a loop; one `COUNT` per status or per row; counters used to know when nested callbacks finished.
- **Confirm**: state how the number of queries grows, for example `1 + orders + items`.

### AP-11 Duplicated rules or mapping
- **Signals**: the same dictionary built field by field in several places; the same validation in create and update; a rule reimplemented although a helper or model method exists.
- **Confirm**: compare the copies and report where they already differ. Differences visible to clients are part of the contract: preserve them.

### AP-12 Scattered or silent error handling
- **Signals**: the same `try/except` in each handler; `except:` or `catch {}` without log; `str(e)` or a stack trace in the response; callback errors ignored; client errors answered as 500.
- **Confirm**: check whether a central handler exists and is bypassed.

### AP-13 Missing or inconsistent input validation
- **Signals**: the body is used without checking presence or type; `int()` or `float()` on query strings without handling; create validates and update does not; an unexpected type reaches business code.
- **Confirm**: say which input causes which failure. Rejecting input that works today is a contract change; turning a crash or a 500 into a 400 is a described change.

### AP-14 Deprecated APIs
Search the code for the APIs below, read the project's versions from the manifest and compare. Then, when it can run in isolation as `SKILL.md` requires, run the project or its scripts in a temporary copy with warnings on (`python -W default`, `node --trace-deprecation`). For APIs not listed, use the library's documentation or changelog for the installed version. State since when, and the replacement.

| Stack | Deprecated | Since | Modern equivalent |
|---|---|---|---|
| Python | `datetime.utcnow()` | 3.12 | `datetime.now(timezone.utc)`; watch for naive values already stored |
| Python | `datetime.utcfromtimestamp(t)` | 3.12 | `datetime.fromtimestamp(t, timezone.utc)` |
| Python | `distutils` | 3.10, removed in 3.12 | `setuptools`, `packaging`, `shutil` |
| Python | `imp` | 3.4, removed in 3.12 | `importlib` |
| SQLAlchemy | `Model.query.get(id)`, `Query.get()` | legacy in 2.0 | `session.get(Model, id)` |
| Flask | `@app.before_first_request`, `flask.json.JSONEncoder` | removed in 2.3 | setup in the application factory, a JSON provider |
| Node.js | `new Buffer()` | 6 in the documentation, 10 at runtime | `Buffer.from()`, `Buffer.alloc()` |
| Node.js | `url.parse()` | 18.13 and 19 in the documentation, 24 at runtime for application code | `new URL()`; it throws on invalid input and needs a base for relative URLs |
| Node.js | `crypto.createCipher()` | 10 in the documentation, 11 at runtime, removed in 22 | `crypto.createCipheriv()` |
| Express | `app.del()`, `req.param()`, `res.send(status, body)` | 4, removed in 5 | `app.delete()`, `req.params`/`query`/`body`, `res.status().send()` |
| Java, Spring | `WebSecurityConfigurerAdapter` | 5.7, removed in 6 | a `SecurityFilterChain` bean |
| Go | `io/ioutil` | 1.16 | `io` and `os` |
| PHP | `mysql_*` functions | 5.5, removed in 7 | PDO or `mysqli` with prepared statements |
| .NET | `WebClient` | 6 | `HttpClient` |

- **Severity**: MEDIUM. HIGH if it was already removed in a version the project claims to support.
- **Confirm**: distinguish a deprecated call in the project from a warning caused by a transitive dependency. The latter is worth a mention, not a finding against the code.

## LOW

### AP-15 Magic numbers and strings
- **Signals**: thresholds, rates, limits, status names and ports inline; the same list of valid values in more than one place.

### AP-16 Dead code and unused dependencies
- **Signals**: imports, functions, exports and parameters that nothing uses; packages in the manifest that no file imports; constants declared and ignored.
- **Confirm**: search for references across the project, tests, scripts and dynamic registration included.

### AP-17 Poor names and ad hoc logging
- **Signals**: one-letter or abbreviated names outside tiny scopes; names that shadow builtins; `print` or `console.log` as the application log; log lines with personal data (raise to CRITICAL under AP-02 for secrets and cards).
