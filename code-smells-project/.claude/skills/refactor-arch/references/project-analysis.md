# Project analysis (Phase 1)

Goal: describe the project accurately enough that someone who has never seen it knows what it does, what it runs on and where each responsibility lives today.

## 1. List the source files

Exclude dependencies, build output, generated files, lockfiles, version control and tool folders (`node_modules`, `.venv`, `vendor`, `dist`, `build`, `target`, `__pycache__`, `.git`, `.claude`). Count the remaining files that contain code, tests and scripts included. Count lines with a tool, not by estimate.

## 2. Detect the language and framework

Start with the manifest and confirm with imports: a manifest may list packages that nobody uses.

| Manifest | Language | Framework evidence in the code |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile` | Python | `Flask(__name__)`, `FastAPI()`, `DJANGO_SETTINGS_MODULE` |
| `package.json` | JavaScript, or TypeScript with `tsconfig.json` | `express()`, `fastify()`, `@Module(` (NestJS), `new Koa()` |
| `pom.xml`, `build.gradle` | Java, Kotlin | `@SpringBootApplication`, `@Path` (JAX-RS) |
| `go.mod` | Go | `gin.Default()`, `echo.New()`, `http.HandleFunc` |
| `composer.json` | PHP | `Illuminate\`, `Symfony\` |
| `Gemfile` | Ruby | `Rails.application`, `Sinatra::Base` |
| `*.csproj` | C# | `WebApplication.CreateBuilder`, `[ApiController]` |

For any other stack, find the manifest, the entry point and the route registration, and describe those.

Version: use the lockfile, then the pinned version, then the declared range (quote the range as declared). List runtime dependencies and mark the ones that no file imports.

## 3. Detect the database

| Evidence | Meaning |
|---|---|
| `sqlite3`, `pg`, `mysql2`, `psycopg`, `database/sql` | Direct driver: look for SQL strings |
| `SQLAlchemy`, `sequelize`, `typeorm`, `prisma`, `hibernate`, `ActiveRecord`, `Eloquent` | ORM: look for model classes |
| `CREATE TABLE`, migration folders, `create_all`, `sync()` | Where the schema comes from |
| Connection string, `:memory:`, file path | Where the data lives and whether it survives a restart |

List tables from the schema or the models, not from guesses. Note who creates the schema and the seed data, and when.

## 4. Describe the domain

Derive it from routes, tables and seed data. Name the main entities and the operations that go beyond plain create, read, update and delete (checkout, reports, login).

## 5. Map the architecture

For each file, note which of these responsibilities it holds: configuration, application wiring, routing, request parsing and validation, business rules, data access, serialization, external integrations, error handling.

| Pattern found | Name it |
|---|---|
| Most responsibilities in one or a few files | Monolithic, no layers |
| Folders by layer, but rules and queries inside routes | Partially layered: say which layer is missing or leaking |
| Responsibilities separated and dependencies pointing one way | Layered: audit the details |

Folder names prove nothing. Check what the code inside them does.

Then list every endpoint (method, path, handler), including those registered through loops, blueprints, routers or decorators. Phase 3 depends on this list being complete.

## 6. Take the snapshot

Compute one checksum over the sorted source files and manifests (for example `shasum` of the individual checksums). Print it in the report. Phase 3 uses it to confirm that the approved code is still the current code.

## Output

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <language and version, if declared>
Framework:     <framework and version>
Dependencies:  <runtime dependencies; mark unused ones>
Domain:        <what the application does> (<main entities>)
Architecture:  <pattern and the evidence in one sentence>
Source files:  <n> files analyzed (<lines> lines)
DB tables:     <tables>, <engine and where the data lives>
Endpoints:     <n>
Entry point:   <documented start command>
================================
```
