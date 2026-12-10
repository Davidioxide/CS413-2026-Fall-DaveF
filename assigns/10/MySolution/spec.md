# Supplementary Implementation Specification

## Repository Structure, Development Workflow, Portability, and Deployment

**Applies to:** `Assign10.md`\
**Project directory:** `MySolution/`\
**Status:** Supplementary instructions

------------------------------------------------------------------------

## 1. Purpose and scope

This document defines the implementation workflow, repository
organization, quality checks, configuration practices, and
deployment-readiness expectations for the project.

It supplements `Assign10.md`. It does not replace, weaken, or duplicate
the detailed application, security, API, persistence, testing, and
submission requirements in `Assign10.md`.

The implementation must satisfy both goals:

1.  Run locally in the manner required by `Assign10.md`, including its
    required local, single-process deployment target.
2.  Be structured so it can be configured, packaged, and deployed to a
    suitable hosting environment later without requiring a fundamental
    rewrite.

Deployment-readiness must not be achieved by changing the assignment's
required behavior or by making an optional hosting provider a mandatory
dependency.

## 2. Source of truth and conflict resolution

1.  Read this document and `Assign10.md` before implementation.
2.  `Assign10.md` is the authoritative source for application behavior,
    security controls, API contracts, database durability, LAMBDA3
    integration, required tests, and assignment deliverables.
3.  If any requirement in this document conflicts with `Assign10.md`,
    follow `Assign10.md`.
4.  Do not silently omit, reinterpret, or weaken a requirement to make
    implementation or deployment easier.
5.  If a requirement is ambiguous, record the ambiguity and the chosen
    interpretation in project documentation. Ask for clarification when
    the ambiguity affects compliance or security.

## 3. Protected files and access boundaries

-   AI-agents should **not** inspect, read, parse, summarize, quote, modify, rename,
    move, or delete `AI-TRANSCRIPT.md`.
-   Do **not** delete `spec.md`.
-   Do not overwrite or remove existing project files without first
    inspecting their purpose and determining that a change is necessary.
-   Do not place secrets, credentials, production data, or private
    deployment configuration in source control.
-   Do not include the contents of protected files in generated
    documentation, test output, logs, or other artifacts.

## 4. Repository organization

### 4.1 Project boundary

-   Keep all project source, configuration, tests, documentation, and
    project-generated artifacts under `MySolution/`.
-   Do not create additional project files outside `MySolution/`, except
    for temporary files strictly required by the execution environment.
-   Inspect the existing repository before creating files. Reuse and
    extend suitable existing modules rather than creating duplicate
    implementations.

### 4.2 Required directories

Use this layout as the default. Preserve a sensible existing structure
where possible, provided all explicit requirements below are met.

``` text
MySolution/
├── Makefile
├── README.md
├── API.md
├── openapi.yaml
├── TESTING.md
├── EXPLANATION.md                 # or the equivalent section required by Assign10.md
├── ... application source ...
├── tests/
│   ├── ... separate test modules ...
├── build/
│   └── ... generated artifacts and caches ...
└── data/
    └── ... local persistent database and related local data ...
```

Requirements:

-   Put every automated test suite in its own appropriate file under
    `MySolution/tests/`.
-   Keep intermediate files, generated build output, temporary
    artifacts, and application/test caches under `MySolution/build/`.
-   Do not put the live persistent database in `build/`; build cleanup
    must never delete application data.
-   Keep the database location configurable. The default local database
    location must be documented and must work when following the setup
    instructions.
-   Keep application code organized by responsibility. Authentication,
    session/CSRF handling, API routes, persistence, and LAMBDA3 client
    integration should have clear boundaries.
-   Do not create unnecessary layers or abstractions solely to make the
    directory tree look elaborate.

### 4.3 Existing files

Before editing an existing file:

1.  Identify its role and current behavior.
2.  Check whether it is referenced by the application, tests, or
    documentation.
3.  Preserve existing behavior required by `Assign10.md`.
4.  Make the smallest coherent change that satisfies the requirements.
5.  Update affected tests and documentation.

Do not replace the existing Assign09 implementation wholesale if it can
be extended while preserving its required API behavior.


## 5. Assign09 solution as the implementation base

### 5.1 Required reference project

The implementation must use the existing Assign09 LAMBDA-studio solution as its starting-point reference:

```text
assign/09/Solution/
```

The implementer is explicitly authorized and expected to access and inspect the contents of this folder. Treat it as the available Assign09 LAMBDA-studio library and reference implementation.

Review its structure and relevant source files before designing or implementing the Assign10 solution. Do not assume the Assign09 implementation's architecture, APIs, or behavior without inspecting the actual project.

### 5.2 Adapt the existing design

- Use the Assign09 solution as the architectural and functional base for the Assign10 implementation.
- Reuse and adapt suitable existing modules, components, interfaces, UI workflows, API behavior, and tests where appropriate.
- Preserve the Assign09 functionality and API invariants that `Assign10.md` requires to remain compatible.
- Extend the existing design to support Assign10's application-managed accounts, password verification, server-managed sessions, CSRF protection, per-account authorization, and durable transactional persistence.
- Adapt the existing storage layer to the durable database requirements. Do not retain an in-memory or process-local library store as the persistent source of truth.
- Adapt the existing studio UI and client adapters rather than building an unrelated replacement, where the existing implementation provides a suitable foundation.
- Keep the real Assign07 LAMBDA3 integration and its responsibilities separate from the account and library persistence service, as required by `Assign10.md`.

Do not copy the Assign09 project blindly. Inspect it, identify what can be reused, and make the smallest coherent architectural changes needed to meet Assign10.

### 5.3 Source and destination boundaries

- Treat `assign/09/Solution/` as a reference/base project to inspect and adapt.
- Put the resulting Assign10 implementation and all submission deliverables under `MySolution/`, as required by `Assign10.md`.
- Do not use the Assign09 folder as the destination for the new implementation.
- Do not modify or delete the original Assign09 solution unless explicitly instructed.
- When adapting a file, bring the required implementation into `MySolution/` and make subsequent Assign10 changes there. Preserve attribution or existing project notices where applicable.

### 5.4 Required inspection and adaptation workflow

Before substantial implementation:

1. Inspect the Assign09 folder structure and identify its backend, frontend/studio, API, storage, LAMBDA3 integration, configuration, and test components.
2. Identify the existing interfaces and behaviors that Assign10 requires to preserve.
3. Map each relevant Assign09 component to its planned Assign10 role.
4. Identify components that must be extended, replaced, or newly introduced to satisfy Assign10's security and durability requirements.
5. Record important architectural decisions and compatibility changes in the project explanation or README.
6. Implement and test the adapted solution under `MySolution/`.

Do not claim that a component was reused, inspected, or preserved unless that action was actually performed.

## 6. Runtime and technology constraints

-   Use Python 3.12 or later for the backend.
-   Use an instructor-approved HTTP framework, as required by
    `Assign10.md`.
-   Do not introduce an external identity provider. Authentication and
    account ownership remain application-managed.
-   Keep the required LAMBDA3 service integration separate from the
    library database service. Do not execute LAMBDA source in the
    library service.
-   Select maintained dependencies appropriate to the project's Python
    runtime and document them.
-   Avoid dependencies that require a particular hosting provider unless
    that dependency is isolated behind a replaceable adapter and is
    genuinely needed.

## 7. Configuration and environment

### 6.1 Configuration principles

-   Do not hardcode environment-specific values such as database paths,
    service URLs, allowed origins, hostnames, ports, or secrets.
-   Read deployment-specific configuration from environment variables or
    a clearly documented configuration mechanism.
-   Provide safe local-development defaults where appropriate.
-   Validate required configuration at startup and fail with a clear,
    non-secret-bearing error when required settings are missing or
    invalid.
-   Never print secret values in startup messages, exceptions, logs, or
    diagnostic endpoints.

### 6.2 Configuration documentation

Document every supported environment variable in `README.md`, including:

-   Name
-   Purpose
-   Whether it is required or optional
-   Local-development default, if one exists
-   Example format using a placeholder rather than a real secret

At minimum, configuration should account for the database location or
connection, application secret material if required by the
implementation, allowed browser origins where applicable, LAMBDA3
service URL, and runtime host/port.

Do not commit real `.env` files or credentials. If an example
environment file is useful, include placeholders only.

## 8. Database and persistence portability

-   Implement the durable transactional persistence required by
    `Assign10.md`.
-   SQLite is the default for the required local setup unless an
    alternative is explicitly approved.
-   Keep database access behind a storage/repository boundary so
    application routes and business logic do not depend on a hardcoded
    filesystem path or provider-specific database API.
-   Configure the database through application settings.
-   Use the transaction, migration, foreign-key, durability, backup, and
    recovery behavior required by `Assign10.md`.
-   Keep schema creation and migrations repeatable and safe to run as
    documented.
-   Do not silently fall back to an in-memory database when persistent
    storage is unavailable.
-   Do not use a temporary or ephemeral deployment filesystem for data
    that must survive restarts or redeployments.

### 7.1 Hosted database compatibility

The required local implementation must work with the documented local
database configuration.

If a hosted deployment is attempted, use a persistent database service
and a database adapter/driver compatible with the chosen hosting
environment. Do not assume that a serverless or container filesystem is
durable. Any alternative database must satisfy the assignment's approval
and transactional requirements; deployment convenience does not override
the instructor-approval requirement.

Document any differences between local and hosted database
configuration, backup, restore, and operational behavior.

## 9. Application architecture and deployment portability

### 8.1 Separate application concerns

Structure the application so that these concerns are not unnecessarily
coupled:

-   HTTP application creation and route registration
-   Authentication and password verification
-   Session validation and revocation
-   CSRF and origin validation
-   Account-scoped authorization
-   Durable storage and transaction management
-   LAMBDA3 service client
-   Browser studio/static asset serving
-   Environment and runtime configuration

The HTTP application should be startable through a documented,
conventional entry point. Avoid requiring a developer to edit source
code to change a port, database path, service URL, or allowed origin.

### 8.2 Same-origin default

-   Prefer serving the studio and API from the same origin, consistent
    with `Assign10.md`.
-   If separate origins are supported, configure the allowed studio
    origins explicitly.
-   Do not use wildcard CORS for credentialed requests.
-   Document cookie, credentials, CSRF, and origin-validation
    implications for any cross-origin configuration.
-   Preserve all cookie, session, CSRF, and authorization requirements
    from `Assign10.md`.

### 8.3 Hosting-neutral design

-   Do not make the core application dependent on a specific cloud
    platform's proprietary runtime or request lifecycle.
-   Keep provider-specific deployment files, if any, separate from core
    application logic.
-   Support configuration of the runtime bind host and port through
    environment settings or the framework's standard mechanism.
-   Ensure startup does not depend on a developer's working directory
    being outside or inside a particular IDE.
-   Provide a documented production-style start command in addition to
    the local development command.
-   Do not claim compatibility with a hosting provider until the actual
    runtime, database, session, cookie, and persistence behavior have
    been checked.

### 8.4 Deployment target distinction

The required acceptance target remains the local, single-process
application specified by `Assign10.md`.

Hosted deployment is optional unless the assignment instructions are
later changed. The code should nevertheless be portable enough that a
suitable persistent hosting environment can be configured without
redesigning authentication, storage, or business logic.

In particular, do not assume that a serverless platform with ephemeral
local storage can host the required SQLite database safely. If a
serverless deployment is pursued, first establish a compatible
persistent database and confirm that the hosting model supports the
application's startup, request handling, migrations, and security
requirements.

## 10. Dependency management

-   Record runtime and development/test dependencies in a standard
    dependency manifest appropriate to the project.
-   Document the supported Python version.
-   Use reproducible dependency installation instructions.
-   Pin or constrain dependency versions appropriately; avoid unbounded
    dependency upgrades.
-   Prefer maintained libraries with clear security and compatibility
    support.
-   Do not add a package when the standard library or an existing
    project dependency is sufficient.
-   Keep test-only dependencies distinguishable from runtime
    dependencies where practical.
-   Do not commit virtual environments, installed package directories,
    or dependency caches.

## 11. Makefile requirements

Create `MySolution/Makefile` with clearly documented targets. At
minimum:

  -----------------------------------------------------------------------
  Target                              Required behavior
  ----------------------------------- -----------------------------------
  `make help`                         Show available targets and their
                                      purpose.

  `make test`                         Run the complete automated test
                                      suite.

  `make clean`                        Remove generated build artifacts
                                      and caches under
                                      `MySolution/build/` without
                                      deleting persistent data, source,
                                      or protected files.

  `make run`                          Start the application using the
                                      documented local-development
                                      configuration.
  -----------------------------------------------------------------------

Add `lint`, `format`, `typecheck`, `migrate`, `backup`, or `restore`
targets only when the corresponding tools or commands are actually
configured and documented.

Make targets must return a failing exit status when the underlying
command fails. Do not make a test target appear successful when tests
were skipped or failed.

## 12. Testing and quality requirements

-   Keep test suites in separate files under `MySolution/tests/`.
-   Tests must be repeatable and should not rely on execution order.
-   Use isolated test databases and test accounts.
-   Tests must not modify a developer's real database or production
    data.
-   Ensure tests clean up only their own temporary data.
-   Do not use mocks in place of the successful end-to-end LAMBDA3
    demonstration required by `Assign10.md`.
-   Follow the security, HTTP, persistence, crash-recovery,
    backup/restore, and studio integration coverage specified in
    `Assign10.md`.
-   Add regression tests when modifying existing Assign09 behavior.
-   Keep test output free of passwords, password verifiers, session
    identifiers, CSRF tokens, and secrets.

`TESTING.md` must explain how to run tests and map important
requirements to the relevant test modules or test names. Report actual
test results; do not claim tests passed unless they were run
successfully.

## 13. Documentation requirements

Keep documentation inside `MySolution/` and maintain it as
implementation changes.

### 12.1 README.md

Document:

-   Project purpose and architecture overview
-   Supported Python version and prerequisites
-   Installation and environment setup
-   Local database default and how to configure its location
-   Environment variables and safe example values
-   Local start command and production-style start command
-   Test commands
-   Studio and API URLs
-   LAMBDA3 service configuration
-   Database migration, backup, restore, and integrity-check procedures
-   Session behavior across restart
-   Account, password, and authentication limitations
-   Known deployment constraints and any verified hosting instructions

### 12.2 API.md and openapi.yaml

Keep the API documentation and OpenAPI description consistent with the
implemented API and the contracts required by `Assign10.md`.

### 12.3 TESTING.md

Describe test setup, commands, coverage mapping, and observed test
results. Distinguish automated test coverage from manual demonstration
steps.

### 12.4 Architecture and explanation

Include the architecture diagram and project explanation required by
`Assign10.md`. Show the browser, authentication and security checks,
API, storage boundary, durable per-user database, and LAMBDA3 service.

### 12.5 AI-TRANSCRIPT.md

`Assign10.md` requires this deliverable. However, this supplementary
document explicitly prohibits any AI-agent from inspecting, reading, parsing, summarizing,
quoting, modifying, renaming, moving, or deleting `AI-TRANSCRIPT.md`.

Do not interact with that file under this supplementary instruction. If
the assignment deliverable must be created or updated, request
clarification or have the authorized student handle it separately. Do
not silently violate this access restriction.

## 14. Local setup and acceptance procedure

A new developer should be able to follow the README from a clean
checkout and:

1.  Install the documented Python version and dependencies.
2.  Configure the required environment values using placeholders or
    local values.
3.  Initialize or migrate the local persistent database using documented
    commands.
4.  Start the application using the documented command.
5.  Open the studio and complete the required registration/sign-in flow.
6.  Exercise the required program and collection workflows.
7.  Run the automated test suite using `make test`.
8.  Stop and restart the application and verify the persistence/session
    behavior documented by the project.
9.  Create and validate a backup using the documented procedure.

The exact application behavior and required demonstration steps are
defined by `Assign10.md`.

## 15. Deployment-readiness acceptance criteria

The implementation is considered deployment-ready in structure---not
necessarily deployed---when all of the following are true:

-   Environment-specific settings are configurable without source edits.
-   The application has a documented startup entry point and
    configurable bind host/port.
-   The database location/connection is configurable.
-   Core application logic is not coupled to a hosting provider's
    proprietary APIs.
-   Persistent data is not stored in a build directory or an ephemeral
    filesystem.
-   The same-origin configuration is documented and preferred.
-   Any supported cross-origin configuration has explicit origin,
    cookie, credentials, and CSRF documentation.
-   Secrets are supplied outside source control and are not logged.
-   Startup, migrations, health diagnostics (if provided), and
    backup/restore behavior are documented.
-   The required local, single-process acceptance target still works.
-   Any claimed hosted configuration has been tested in that actual
    hosting environment.

A deployment guide must clearly distinguish verified deployment
instructions from possible future hosting options.

## 16. Completion checklist

Before declaring the project complete:

-   [ ] `Assign10.md` requirements have been reviewed and implemented.
-   [ ] Existing Assign09 behavior required by the assignment is
    preserved.
-   [ ] All project files are under `MySolution/`.
-   [ ] Automated test suites are separate files under
    `MySolution/tests/`.
-   [ ] Generated files and caches are confined to `MySolution/build/`.
-   [ ] Persistent application data is kept outside `build/`.
-   [ ] A Makefile exists and its documented targets work.
-   [ ] Dependencies and environment variables are documented.
-   [ ] Local setup and startup work from the README instructions.
-   [ ] The complete automated test suite has been run and results
    recorded.
-   [ ] Persistence, restart, backup, restore, and integrity behavior
    have been verified.
-   [ ] API, OpenAPI, testing, architecture, and explanation
    documentation are current.
-   [ ] No unsupported security, durability, or hosting claims are made.
-   [ ] Protected-file restrictions in Section 3 have been followed.

## 17. Final implementation report

At completion, provide a concise report stating:

1.  What was implemented.
2.  The project structure and key entry points.
3.  The commands used to install, run, test, migrate, and back up the
    application.
4.  The database configuration and where local persistent data is
    stored.
5.  Which tests were run and their actual results.
6.  Which requirements, if any, remain incomplete.
7.  Whether hosting was merely prepared for, or actually deployed and
    verified.

Do not report optional deployment as completed unless it was actually
performed and tested.
