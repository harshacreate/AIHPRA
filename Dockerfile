FROM python:3.12-slim AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/venv/bin:$PATH"
WORKDIR /srv
COPY --from=dependencies /opt/venv /opt/venv
RUN useradd --system --uid 10001 --no-create-home analyst
COPY aihpra aihpra
COPY site site
COPY research research
COPY benchmarks benchmarks
COPY model model
RUN sha256sum -c model/SHA256SUMS
COPY tests tests
COPY experiments experiments
COPY datasets datasets
COPY scripts/generate_evidence_budget.py scripts/validate_evidence_budget.py scripts/
COPY scripts/build_sbom.py scripts/
COPY scripts/check_secret_patterns.py scripts/
COPY scripts/evaluate_language.py scripts/replay_archive.py scripts/generate_archive.py scripts/benchmark.py scripts/capstone_eval.py scripts/comparison_study.py scripts/distinction_study.py scripts/independent_review.py scripts/case_parity.py scripts/submission_eval.py scripts/frozen_eval.py scripts/package_portfolio.py scripts/fieldwork.py scripts/review_study.py scripts/profile_local.py scripts/
RUN install -d -m 700 -o analyst -g analyst /var/lib/aihpra /run/aihpra-lab
USER analyst
EXPOSE 8080
CMD ["gunicorn","--config","python:aihpra.gunicorn","--bind","0.0.0.0:8080","--workers","1","--threads","12","--timeout","35","--worker-tmp-dir","/tmp","aihpra.web:app"]

