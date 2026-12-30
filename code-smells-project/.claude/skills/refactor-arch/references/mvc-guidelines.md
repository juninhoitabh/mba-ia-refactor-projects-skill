# Target architecture: MVC (Phase 3)

## Layers

| Layer | Owns | Must not |
|---|---|---|
| **Model** | Data access, transactions, business rules of its entity, domain errors | Know about HTTP: no request, response or status codes |
| **View / Route** | Path and method registration, and the shape of the response (serialization). In an API, the JSON is the view | Query the database or decide business rules |
| **Controller** | The flow of one use case: read the input, validate its format, call models, choose the response | Hold SQL, ORM queries, calculations or connection handling |
| **Config** | Reading environment variables, defaults, limits | Contain secret values |
| **Middleware** | Cross-cutting concerns: error handling, access checks | Contain rules of a single domain |
| **Entry point** (composition root) | Creating the application, connecting the pieces, starting the server | Contain routes, SQL or rules |

Dependencies point one way: `entry point → routes → controllers → models → database`. A model never imports a controller. Config is read at the edges and passed in.

## Where does this code go?

- It mentions status codes, headers, query strings or the request body: controller or route.
- It would still be true if the application were a command-line tool: model.
- It talks to a third party (e-mail, payment, storage): a service, called by the controller or passed to the model that needs it. Create the `services` layer only if such an integration or a rule spanning several models exists.
- Several domains need it and it has no rule of its own (error handler, access check): middleware.
- It changes between environments: config.

## Typical structures

Monolithic project:

```
<entry point>              composition root
config/settings            environment and constants
database/                  connection, schema, seed
models/<entity>            one file per entity
controllers/<entity>       one file per entity
views/ or routes/          route registration and serialization
middlewares/error_handler  central error handling
```

Use a `src/` folder if the project already has one or the ecosystem expects it. Otherwise keep the entry point where the documented start command finds it.

## Adapt to the starting point

- **Monolithic**: create the layers by domain. Do not carry a god file along under a new name.
- **Partially layered**: keep the folders and names that already work. Add the missing layer, move leaked rules and queries, and split files that mix domains. Do not rename for taste.
- **Already layered**: fix the findings and leave the structure alone.
- **Framework with its own convention** (Rails, Django, Laravel, Spring): follow it and map the MVC roles onto its names.

## Quality bar

- One file per domain and layer; each has one reason to change.
- The application is built by a function or factory that receives its configuration, so that a test can start it with another database.
- Each request, or unit of work, uses its own connection or session, unless the database is in memory and has to be shared.
- One central error handler. Controllers raise or forward errors instead of repeating `try/except`.
- Reads that combine tables use joins, eager loading or grouped queries.
- No layer that only forwards calls, no interface with a single implementation created "for the future", no helper without a caller.
- Dependencies change only when a finding requires it. Prefer what the standard library and the installed packages already offer.
