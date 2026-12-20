# SAP BTP audit evidence for AIHPRA

## English

This independent portfolio extension summarizes local JSON exports using the
field names documented for the SAP BTP Neo audit log retrieval API. It counts
unique events by category, reports the observed UTC interval, and identifies
duplicate UUIDs. It rejects conflicting metadata for the same UUID.

The included data is synthetic. The tool does not connect to SAP, authenticate
to a tenant, certify compliance, or establish that an export is complete.
Unobserved categories are gaps in the supplied evidence only. Other SAP export
formats may require a separately reviewed mapping.

From the repository root, using Python 3.12:

```sh
python3 -m aihpra.sap_audit examples/sap-btp/audit-events.json
python3 -m aihpra.sap_audit examples/sap-btp/audit-events.json --format json
python3 -m aihpra.sap_audit examples/sap-btp/audit-events.json --language de
python3 -m unittest discover -s tests -p test_sap_audit.py
```

Input is a JSON array of objects with `UUID`, `Category`, and an offset-aware
`Time`. The four supported categories are `audit.security-events`,
`audit.configuration`, `audit.data-access`, and
`audit.data-modification`, including their subcategories. Files are limited
to 1 MiB and 10,000 records. User and message fields are never included in the
report. Keep real exports out of source control and handle them according to
your organization’s data policy.

SAP documentation
[Audit Log Retrieval API Usage for the Neo Environment](https://help.sap.com/docs/BTP/ea72206b834e4ace9cd834feed6c0e09/e4d818da43af43e1983df8e9e5caadb2.html?locale=en-US).

## Deutsch

Diese unabhängige Portfolio-Erweiterung fasst lokale JSON-Exporte anhand der
Feldnamen der SAP-BTP-Neo-Audit-Log-API zusammen. Sie zählt eindeutige Ereignisse
je Kategorie, zeigt den UTC-Zeitraum und erkennt doppelte UUIDs.

Die Beispieldaten sind synthetisch. Es besteht keine Verbindung zu einem
SAP-Tenant. Fehlende Kategorien erlauben keine Aussage über die Compliance
oder Vollständigkeit des Exports. Verwenden Sie `--language de` für die
deutsche Textausgabe. Echte Audit-Daten gehören nicht in ein öffentliches
Repository.

## Portfolio description

Built an offline SAP BTP audit-evidence summarizer for AIHPRA using Python.
It validates event metadata, deduplicates UUIDs, and produces English, German,
and JSON reports from synthetic examples. The extension has not been tested
against a live SAP tenant and is not an SAP-certified product.
