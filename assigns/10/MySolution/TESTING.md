# Test and verification record

Run `make test` from this directory. Each concern is maintained in a
separate test module; the suites exercise the REST
contract through Flask's HTTP test client; all records are created through the
public API and no external service is needed for this database-only suite.

| Assignment behavior | Test suite | Result |
|---|---|---|
| Health, JSON content type, malformed JSON, unsupported media type | `test_health_and_content_types` | PASS |
| Browser page and storage adapter assets served by the app | `test_studio_assets_are_served` | PASS |
| Program create, get, update, delete, ETags | `test_program_crud_and_etag` | PASS |
| Collection create, ordered cases, case update/delete, collection delete | `test_collection_crud_and_case_order` | PASS |
| Missing, wrongly typed, blank, unknown, and oversized inputs | `test_invalid_program_payloads`, `test_size_limits_and_unknown_case_fields` | PASS |
| Duplicate names, unknown IDs/routes, unsupported method | `test_unique_names_unknown_ids_and_methods` | PASS |
| Missing/stale preconditions, revision values, no partial writes | `test_missing_precondition_and_stale_revision_do_not_mutate`, `test_failed_duplicate_update_has_no_partial_effect` | PASS |
| Stable cursor snapshot across concurrent add/update/delete | `test_list_snapshot_pagination_stable_under_add_update_delete`, `test_invalid_cursor_and_page_parameters` | PASS |
| Missing nested case takes precedence over missing precondition | `test_unknown_case_and_missing_header_order` | PASS |
| Atomic concurrent updates, one winner for one revision | `test_concurrent_same_revision_has_exactly_one_winner` | PASS |
| Program snapshots remain after program deletion; collection deletion removes cases | `test_delete_collection_removes_cases_and_program_delete_keeps_snapshot` | PASS |
| JSON error envelope on unknown path | `test_error_responses_are_json_and_do_not_disclose_internal_details` | PASS |
| Collection and total record capacity limits, failed mutation leaves state intact | `test_collection_and_total_record_capacity_limits` | PASS |
| Live studio save/reload and expected value + syntax case through LAMBDA3 | `python tools/integration_demo.py` (requires both services) | Not run in this environment |

The focused suites are:

| Suite | Coverage |
|---|---|
| `test_authentication.py` | Registration, six-character minimum, normalization, generic login failures, public account response |
| `test_sessions_csrf.py` | Cookie flags, CSRF/origin checks, logout revocation, password-change rotation |
| `test_authorization.py` | Per-account isolation and nested case authorization |
| `test_persistence.py` | Restart durability, SQLite integrity, backup validation |
| `test_api_invariants.py` | ETags, stale writes, duplicate-name atomicity, ordered cases |
| `test_rpc.py` | Public JSON-RPC health, parameter validation, unknown methods |
| `test_api.py` | Basic authenticated HTTP and persistence smoke tests |

Run the full suite with `make test`. `make clean` removes test caches and
intermediate artifacts without deleting the live database; `make clean-all`
also removes `.venv`, requiring `make setup` before the next test run. Python compilation and
`node --check studio/app.js` are additional static checks. The LAMBDA3
integration demo remains separate because it requires the real Assign07
interpreter.
The integration demo uses the real Assign07 `lambda.interpret` endpoint and
checks its documented syntax error code `-32010`; it does not replace LAMBDA3
with a fake interpreter. Run it as documented in `README.md` after starting
both services.
