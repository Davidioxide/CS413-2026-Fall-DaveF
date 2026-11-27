# Agent Instructions — Assignment 9

Follow these instructions, then read `Assign09.md` and implement the program specified there.
The final deliverable MUST include a working, interactive browser-based web application connected to the in-memory database service.

## 1. Source of truth and working process

- Treat `Assign09.md` as the authoritative assignment specification. If this file conflicts with `Assign09.md`, follow `Assign09.md`.
- Treat the existing project and earlier assignments as context for integration. Inspect relevant source files before changing code.
- If a requirement is genuinely ambiguous, or a required dependency/service is missing, stop and ask for clarification rather than silently inventing behavior.
- Do not claim a requirement is complete unless it has been implemented and verified.
- Work incrementally. After each major stage, run the relevant tests and report the results.
- Preserve existing working functionality unless a change is necessary for the assignment.

## 2. Required architecture and storage behavior

- Use one shared `InMemoryDatabase` instance for the lifetime of the server process.
- Do not instantiate a new database for each HTTP request.
- Do not store required database records in JSON files, SQLite, browser local storage, cloud storage, or any other persistence mechanism.
- Store programs and collections in Python dictionaries. Store each collection's test cases as an ordered list embedded in that collection.
- Generate opaque record IDs on the server. The browser/client must never invent IDs.
- Store each test case's LAMBDA source as an independent source snapshot. Do not store only a program ID or a mutable reference to a program.
- Keep the storage implementation behind a small replaceable interface. Separate storage, business rules, request validation, and HTTP route handling.
- Successful API responses must contain JSON representations, not Python objects.
- The database service must store and retrieve source text only. It must not parse, type-check, interpret, compile, or execute user-supplied LAMBDA source.

### Process lifetime

- Data must survive browser reloads and separate HTTP requests while the server process remains running.
- Data is expected to disappear when the server process stops.
- Make this limitation clear in both the README and the studio interface.
- Do not add file/database persistence to make data survive a server restart.

### Shared state and atomicity

- Protect shared mutable state using synchronization appropriate to the selected server framework and execution model.
- Each mutation must be atomic: callers must observe either the complete mutation or no mutation.
- Validate all inputs and preconditions before changing stored state.
- A failed operation must not leave partial changes.
- Avoid returning mutable internal dictionaries or lists in a way that lets route handlers or clients mutate storage outside the database methods. Return explicit representations or safe copies.

## 3. Required data model

Implement the exact entities and fields required by `Assign09.md`.

### Programs

Each program must contain:
- Server-generated opaque ID.
- Nonempty, trimmed name.
- Nonempty LAMBDA source string.
- Description string, defaulting to empty.
- UTC ISO 8601 creation and update timestamps.
- Positive integer revision, initially `1`.

Program names must be unique among programs.

### Test collections

Each collection must contain:
- Server-generated opaque ID.
- Nonempty, trimmed name.
- Description string, defaulting to empty.
- UTC ISO 8601 creation and update timestamps.
- Positive integer revision, initially `1`.
- Ordered list of test cases.

Collection names must be unique among collections.

### Test cases

Each test case must contain:
- ID unique within its parent collection.
- Nonempty, trimmed name.
- Nonempty LAMBDA source snapshot.
- `expected` value matching exactly one of the tagged shapes in `Assign09.md`.
- Description string, defaulting to empty.

Case names must be unique within the same collection. Names may be reused across different entity kinds or different collections.

The database must treat expected outcomes as data. It must not determine whether an expectation is correct.

## 4. Revisions, ETags, and conditional mutations

- New programs and collections start at revision `1`.
- Every successful program or collection update increments that record's revision by exactly one.
- Adding, updating, or deleting a test case increments the parent collection's revision by exactly one.
- A successful delete checks the current revision but does not create a new revision.
- Return a strong ETag formatted as a quoted decimal revision, such as `ETag: "3"`.
- Require the exact current ETag value in `If-Match` for every update and delete, including test-case mutations.
- If a record does not exist, return `404` even if `If-Match` is absent or stale.
- If a record exists but `If-Match` is missing, return `428`.
- If `If-Match` is stale, return `409` with a stable `revision_conflict` error code and the current revision.
- A conflict must leave the stored record unchanged.
- Do not silently overwrite a newer version.

## 5. Snapshot-based pagination

Implement the snapshot semantics required by `Assign09.md`; ordinary offset pagination over the live dictionaries is not sufficient.

- The first list request establishes a snapshot of the full record representations in deterministic order.
- Return a bounded page and an opaque cursor for the next page when more results remain.
- Every later page in that cursor chain must use the original captured representations and order.
- Later additions must not appear in the snapshot.
- Later updates and deletions must not change the snapshot's captured representations.
- Keep snapshot state in process memory. Snapshot cursors must become invalid when the server process stops.
- Document the snapshot-token strategy, expiration/lifetime, deterministic ordering, and page-size limits.
- Validate malformed, unknown, and expired cursors with the documented parameter-error behavior.
- Do not expose internal snapshot identifiers or rely on client-generated offsets as cursors.

## 6. Validation, limits, and HTTP errors

Implement all validation and status-code behavior in `Assign09.md`.

In particular:
- Validate JSON content type, malformed JSON, route parameters, query parameters, request fields, and documented size limits.
- Reject unknown request fields, including unknown fields inside `expected`.
- Reject missing, wrongly typed, blank, and oversized required values.
- Trim leading/trailing whitespace from names before uniqueness checks and storage.
- Enforce documented uniqueness scopes.
- Validate `expected` against exactly the allowed tagged variants; reject extra or missing keys.
- Choose and document limits for source size, description length, page size, maximum cases per collection, total records, and HTTP request-body size as applicable.
- Enforce limits consistently in the service layer, not only in the browser.

Use the required status codes and stable machine-readable error codes from `Assign09.md`. Return a consistent JSON error envelope with `Content-Type: application/json`. Do not leak stack traces, internal exception messages, filesystem paths, or other implementation details in unexpected-error responses.

## 7. REST API implementation

Implement every required versioned route and its exact request/response behavior from `Assign09.md`.

- Keep route handlers thin: parse the request, call validation/business/storage methods, and serialize the response.
- Do not duplicate storage or revision logic across route handlers.
- Return the documented status codes, JSON envelopes, timestamps, and ETag headers.
- Ensure known routes with unsupported methods return the required `405` behavior.
- Keep the API independently testable without the browser.

## 8. Browser studio integration

Do not stop after implementing the Python API. The final submission must include the working studio integration or the demonstration client permitted by `Assign09.md`.

- Implement a client-side storage adapter so UI code does not spread URL, HTTP, JSON, ETag, and error-handling details throughout the interface.
- Support listing, creating, opening, editing, saving, and reloading programs.
- Clearly identify unsaved edits.
- On a stale-revision conflict, do not overwrite the server copy silently. Explain the conflict and allow the user to reload the current server version.
- Support creating and reloading named test collections.
- Support adding, editing, deleting, and ordered retrieval of test cases.
- Clearly explain in the interface that database contents are cleared when the server stops.
- Handle validation errors, API errors, and network errors with useful user-facing feedback.

### Running saved test collections

- Retrieve saved cases and send each case's source snapshot to the actual LAMBDA3 service.
- Do not replace LAMBDA3 with a mock when demonstrating successful test execution.
- Compare successful formatted values exactly against `expected.value`.
- Match only the documented syntax-error and type-checking-error categories for error expectations.
- A timeout, transport failure, or unexpected server error must not count as an expected syntax/type error.
- Continue running the remaining cases when one case fails.
- Show a per-case pass/fail summary.
- Associate each execution result with the case ID and source snapshot that produced it, so edits made during execution cannot mislabel results.

## 9. Automated testing

Use the HTTP test client to exercise the public API, not just internal database methods. Add unit tests for storage/business logic where useful, but they do not replace HTTP-level tests.

Organize distinct test suites in separate files under `/MySolution/tests`.

Cover at least:
1. Health endpoint, response content types, malformed JSON, and invalid requests.
2. Program create/list/get/update/delete.
3. Collection create/list/get/update/delete.
4. Test-case add/update/delete and preservation of order.
5. Missing, wrongly typed, blank, oversized, and unknown fields.
6. Duplicate names in every required uniqueness scope.
7. Unknown IDs, invalid parameters, page boundaries, malformed cursors, and expired cursors.
8. Snapshot pagination behavior when records are added, updated, or deleted between pages.
9. Initial revisions, exact revision increments, ETag behavior, missing preconditions, and stale update/delete conflicts.
10. Failed operations leaving state unchanged.
11. Concurrent update attempts using the same revision, with exactly one succeeding.
12. Deleting a collection removing its cases.
13. Deleting a program leaving existing test-case source snapshots unchanged.
14. Atomic behavior for concurrent mutations.
15. Studio integration that saves and reloads a program and creates/runs a collection through the actual LAMBDA3 service, including an expected success and expected error case.

Use deterministic test data created through the public API for database API tests. Tests must not depend on pre-populated hidden state or test execution inside the database service.

## 10. File and folder structure

- Put all generated project files and folders under `/MySolution` (within the assignment's required submission directory).
- Put automated tests under `/MySolution/tests`.
- Put intermediate files, auxiliary files, caches, and generated build artifacts under `/MySolution/build`, not alongside source files.
- Put different test suites in separate test files under `/MySolution/tests`.
- Include a `Makefile` with useful targets for installing/checking dependencies, running tests, and starting the service. Do not make the Makefile depend on machine-specific absolute paths.
- Include HTML, CSS, and JavaScript files if needed for the studio or demonstration client.
- Include dependency declarations and all documentation/deliverables required by `Assign09.md`.
- Do not include virtual environments, installed dependencies, caches, secrets, or unrelated files in the final submission.

## 11. Existing files and access restrictions

- Do not modify or delete `spec.md` or `Assign09.md`.
- Do not read or delete a pre-existing `AI-TRANSCRIPT.md`.
- `Assign09.md` requires an `AI-TRANSCRIPT.md` deliverable. If that file does not already exist, create it with an accurate account of AI tools and significant assistance, plus the review process. If it already exists, leave it untouched and ask me how to resolve the conflict between this access restriction and the assignment deliverable.
- Do not fabricate AI usage, test results, observed behavior, or completed work.

## 12. Required documentation and submission

Produce every deliverable required by `Assign09.md`, including:
- `API.md` with the complete contract, examples, schemas, errors, limits, pagination, revisions, and process-lifetime behavior.
- OpenAPI documentation or JSON Schemas for all request and response bodies.
- `README.md` with language/framework versions, setup, dependencies, test/start commands, endpoint URL, limits, examples, and the in-memory lifetime limitation.
- `TESTING.md` mapping requirements to test names and recording actual observed results.
- Architecture diagram showing the studio, storage adapter, REST API, in-memory store, and LAMBDA3 service.
- `AI-TRANSCRIPT.md`, subject to the access rule in Section 11.
- Makefile, dependency declarations, service implementation, client adapter/integration, and automated tests.

## 13. Implementation stages

Work in the following stages. At the end of each stage, summarize changed files, tests run, observed results, and remaining work.

1. **Inspect and plan:** Inspect the project and relevant earlier assignments. Identify reusable components, framework constraints, and how to reach the real LAMBDA3 service. Do not modify protected files.
2. **Specify:** Write `API.md` and the OpenAPI description or JSON Schemas before implementing routes.
3. **Data model and storage:** Implement the shared in-memory store, representations, ID/time generation, CRUD operations, and safe copies.
4. **Correctness mechanisms:** Implement validation, uniqueness, limits, revisions, ETags, locking, and snapshot pagination.
5. **HTTP API:** Implement all routes and error handling; run HTTP-level tests.
6. **Studio adapter and UI:** Implement the required program and collection workflows, conflict handling, and in-memory lifetime messaging.
7. **LAMBDA3 integration:** Implement collection execution and per-case outcome comparison using the actual service.
8. **Documentation and verification:** Complete documentation, Makefile, and final tests.
9. **Final audit:** Walk through every requirement in `Assign09.md` and report `implemented and tested`, `implemented but not fully tested`, or `not implemented` for each item. Do not mark an item complete based only on code inspection.

## 14. Final response expected from the agent

When implementation is complete, provide:
- A concise architecture summary.
- The location of the implementation and documentation.
- Exact setup, test, and startup commands.
- The tests actually run and their observed results.
- Any incomplete requirements, limitations, assumptions, or blockers.
- A requirement-by-requirement completion checklist referencing the relevant tests.

Do not claim the assignment is fully complete if any required behavior remains unimplemented or unverified.
