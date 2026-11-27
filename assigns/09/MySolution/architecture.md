# Architecture

```text
 Browser studio (index.html + app.js)
          |
          | StoreClient: fetch, JSON, ETag, errors
          v
 Python WSGI REST API (app.py)
          |
          v
 validation.py -> InMemoryDatabase (storage.py, RLock)
                         | programs dict
                         | collections dict with ordered cases

 Browser collection runner --------------------> LAMBDA3 Assign07 /rpc
        source snapshot per case                 lambda.interpret
        compares formatted value or              syntax/type error category
        syntax/type outcome
```

The database layer only stores strings and tagged expectation data. The separate LAMBDA3 service parses, type-checks, and evaluates source during a collection run.
