# Engineering checks

The existing application workflow verifies studio behavior. The research workflow checks the frozen data, results, manuscript table, focused tests, JavaScript syntax and selected container settings. The secret-pattern guard reports file names and line numbers only. It checks a limited set of token formats in source files and skips environment files. Use its staged mode before committing.

    python3 -m scripts.check_secret_patterns --staged
    python3 -m scripts.check_container_config
    python3 -m scripts.build_sbom --created 2026-12-20T05:22:03Z

The SPDX 2.3 inventory in release/python-sbom.spdx.json records pinned Python packages only. It does not inventory OS packages, container layers or model assets. License fields remain unasserted until reviewed.

The container checks validate declared settings and do not prove runtime isolation. The local Compose startup was verified separately. The existing Dockerfile uses a non-root runtime and Compose sets resource limits and a read-only filesystem.

Dependabot version-update configuration is prepared for a future approved GitHub release. Repository administrators must configure GitHub security alerts and review dependency advisories and update pull requests. No external advisory service or container scanner was run in this session. A full image SBOM and independent container review remain outstanding.
