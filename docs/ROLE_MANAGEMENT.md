# Workspace roles

The default analyst role retains the existing workspace permissions. A reviewer can read workspace resources and cannot submit workspace requests. Roles are checked against the current account on every protected request. Public research results remain readable without an account.

The SQLite migration adds a constrained role column to existing accounts and records schema version 1. Existing accounts receive the analyst default. Role changes are recorded in the local role_changes table. The account owner cannot promote themselves through a web endpoint.

An authorized database operator can inspect the intended command without opening the database.

    python3 -m scripts.set_role --database /path/to/accounts-preview.sqlite3 --user-id 1 --role reviewer

Add --apply only after confirming the database, user ID and authorization and taking a verified backup. The command opens an existing database and updates only the role and audit table. Operating-system access to the database is the administrative trust boundary. The audit record does not independently authenticate the operator.

Test migrations against a copy before production use. The project does not provide a web-based role administration interface or a multi-tenant organization hierarchy.
