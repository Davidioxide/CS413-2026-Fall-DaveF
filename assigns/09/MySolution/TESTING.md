# Testing record

Observed with `python3 -m unittest discover -s tests -v` on 2026-11-27 after the expanded suite: 23 tests passed and 1 optional live Assign07 test was skipped because `RUN_LIVE` was not configured.

| Requirement area | Test | Result |
|---|---|---|
| Health, JSON content type, malformed JSON | `ApiTests.test_health_content_and_malformed` | PASS |
| Program CRUD, initial/update revisions, ETag, stale conflict, delete | `ApiTests.test_program_crud_and_revisions` | PASS |
| Collection/case creation, expected-shape validation, order | `ApiTests.test_cases_preserve_order_and_snapshot`, `test_validation_duplicates_and_expected_shape` | PASS |
| Duplicate names and unknown fields | `ApiTests.test_validation_duplicates_and_expected_shape` | PASS |
| Snapshot pagination excludes later additions | `ApiTests.test_cases_preserve_order_and_snapshot` | PASS |
| Atomic concurrent same-revision updates | `ApiTests.test_atomic_same_revision` | PASS (200 and 409) |
| Program deletion leaves source snapshot | `StorageTests.test_program_delete_does_not_change_case_snapshot` | PASS |
| Failed mutation leaves state unchanged | `StorageTests.test_failed_mutations_leave_state_unchanged` | PASS |
| Collection deletion removes cases | `StorageTests.test_delete_collection_removes_cases` | PASS |
| Required collection CRUD and case add/update/delete routes | `ApiTests.test_collection_crud_and_case_mutations` | PASS |
| Required 405, 404, 428, and invalid-parameter behavior | `ApiTests.test_contract_method_and_precondition_errors` | PASS |
| Studio controls, same-origin LAMBDA3 proxy forwarding, and unavailable-service error | `StudioTests.test_static_studio_has_interactive_workflows`, `StudioTests.test_same_origin_proxy_forwards_json_rpc`, `StudioTests.test_proxy_reports_unavailable_lambdA3` | PASS |
| Assign07-before-Assign09 startup orchestration and configurable ports | `LauncherTests.test_start_orders_dependency_before_studio`, `LauncherTests.test_assign07_command_uses_configured_rpc_endpoint`, `LauncherTests.test_makefile_delegates_start_and_stop_to_launcher` | PASS |
| Startup rollback when Assign09 cannot become ready | `LauncherTests.test_failed_second_start_cleans_new_dependency` | PASS |
| Assign07 dependency bootstrap from its declared requirements | `LauncherTests.test_missing_assign07_dependencies_are_installed_from_declared_file` | PASS |
| Field types, blank/oversized/unknown fields, and request-body limit | `ApiTests.test_field_types_blank_sizes_unknown_fields_and_body_limit` | PASS |
| Record/case capacity limits | `ApiTests.test_capacity_limits` | PASS |
| Snapshot immutability and cursor reuse/cross-kind rejection | `ApiTests.test_snapshot_freezes_updates_deletes_and_cursor_reuse`, `ApiTests.test_precondition_variants_and_cross_kind_cursor` | PASS |

## Manual interactive-app test

The recommended manual collection contains **4 test cases**: two successful values, one syntax error, and one type error. Use the `Interactive demo` / `Four checks` procedure in `README.md` with these exact cases:

1. `20 + 22` → value `42`
2. `(1, true)` → value `(1, true)`
3. `if then` → syntax error
4. `1 + true` → type error

This verifies program save/reload, collection save/reload, ordered cases, actual Assign07 execution, exact formatted-value comparison, both documented error categories, per-case results, and continuation after each result. The test is complete when all four rows show `PASS` and the saved program and collection reappear after a browser reload. Stop the managed services with `make stop` afterward.

The live Assign07 test is opt-in because it requires Assign07 dependencies and a real service process. `make test-live` starts both services, exercises program/collection creation through the public API, sends the saved source snapshot through the Assign09 proxy, checks the actual formatted result, and stops the managed services afterward. The default suite covers browser asset wiring, same-origin proxy request, source forwarding, and clear unavailable-service behavior without executing LAMBDA inside Assign09.
