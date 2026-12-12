"""Package the developer deliverable from an allowlist; exclude accounts and local configuration."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
STUDY_TEMPLATES = {'research/assessment/labels.csv': 'id,evidence_value,judgment,release,faults,rationale\n', 'research/assessment/usability.csv': 'participant,condition,browser_os,task,attempt,completion,decision,seconds,prompts,confusing_step,barrier_id,fix_version,retest_outcome\n', 'research/assessment/enrollment.csv': 'app,owner_code,family_code,independence_checked,release_window,sampling_rule,natural_or_authored,eligible_cases,excluded_cases,exclusion_reason,owner_permission_ref,redaction_checked,withdrawal_status\n', 'research/assessment/intake.json': '[]\n'}
STUDY_GUIDES = ('research/assessment/parser-guide.md', 'research/assessment/README.md', 'research/assessment/intake.md', 'research/assessment/consent-template.md', 'research/assessment/contribution-confirmation.md', 'research/assessment/invitations.md', 'research/assessment/reviewer-guide.md', 'research/assessment/usability.md')
REVIEW_FILES = (
    "PROJECT_AUDIT.md", "IMPROVEMENT_ROADMAP.md", "RESEARCH_VALIDATION.md",
    "BENCHMARK_RESULTS.md", "CONTRIBUTION_REGISTER.md", "VIVA_PREPARATION.md",
    "FINAL_EVALUATION.md", "PENDING_HUMAN_TASKS.md",
    "benchmarks/review-v3/before.json", "benchmarks/review-v3/after.json",
    "benchmarks/review-v3/analysis.json", "benchmarks/review-v3/docker-probe.json", "docs/FINAL_REPORT.pdf",
    "docs/Presentation.pdf", "docs/Presentation.pptx", "docs/Contribution.pdf",
)
PATTERNS=(*REVIEW_FILES,".gitattributes","README.md","Dockerfile",".dockerignore",".env.example",".gitignore","compose*.yaml","requirements.*",
          "Start AIHPRA.command","aihpra/*.py","benchmarks/archived/*.json","benchmarks/archived/*.md","benchmarks/archived/*LICENSE.txt",
          "benchmarks/submission-v2/fresh-design.json","benchmarks/submission-v2/fresh-cases.csv","benchmarks/submission-v2/frozen-evaluator-v1.zip","benchmarks/submission-v2/results.json","benchmarks/submission-v2/RESULTS.md","benchmarks/distinction/*.json","benchmarks/distinction/*.md","benchmarks/distinction/docker/*","benchmarks/distinction/macos/*",*STUDY_GUIDES,*STUDY_TEMPLATES,"benchmarks/reviewer/*","benchmarks/reviewer/github-arm64/language.csv","benchmarks/capstone/*","benchmarks/pilot/design.json","benchmarks/pilot/http.json","benchmarks/pilot/results.json","benchmarks/pilot/RESULTS.md",
          "site/*.css","site/*.html","site/*.mjs","site/*.svg","site/*.ttf","site/*.txt","site/*.png","site/*.vsix",
          "research/*.json","research/demo-server.js","research/console-preview.webp","model/*","editor/*.cjs","editor/package.json",
          "docs/figures/atlas-observations.png","docs/figures/comparison-outcomes.png",
          "docs/figures/verification-tradeoff.png","docs/FINAL_REPORT.md","docs/FIELD-GUIDE.md","docs/VERIFICATION.md",
          "docs/DEPLOYMENT.md","docs/THREAT-MODEL.md","docs/SOURCES.md","docs/VIVA.md",
          "docs/report.schema.json","docs/screenshots/benchmark-results.png",
          "docs/screenshots/benchmark-review-chart.png","docs/screenshots/capture-charts.png",
          "docs/screenshots/controlled-challenge.png","docs/screenshots/release-comparison.png",
          "docs/screenshots/static-reassessment.png","scripts/*.py","scripts/*.mjs","scripts/*.sh",
          "tests/*.py","tests/*.swift","tests/*.mjs","tests/*.cjs","deploy/Caddyfile","deploy/*.yaml",".github/workflows/verify.yml")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("archive",type=Path)
    opts=parser.parse_args()
    dest=opts.archive.resolve()
    dest.parent.mkdir(parents=True,exist_ok=True)
    selected=sorted({p for pattern in PATTERNS for p in ROOT.glob(pattern) if p.is_file() and not p.is_symlink() and p.name!=".DS_Store"})
    hashes=[]
    tmp=dest.with_suffix(".part")
    with ZipFile(tmp,"w",ZIP_DEFLATED,compresslevel=4) as pack:
        for path in selected:
            name=path.relative_to(ROOT).as_posix()
            if name in STUDY_TEMPLATES:
                content = STUDY_TEMPLATES[name].encode()
                pack.writestr("AIHPRA/"+name,content)
            else:
                content = path.read_bytes()
                pack.write(path,"AIHPRA/"+name)
            hashes.append(hashlib.sha256(content).hexdigest()+"  "+name)
        pack.writestr("AIHPRA/SHA256SUMS.txt","\n".join(hashes)+"\n")
    with ZipFile(tmp) as pack:
        if pack.testzip():raise ValueError("Archive checksum verification failed.")
    tmp.replace(dest)
    print(f"Packaged {len(selected)} files and a SHA-256 manifest in {dest}.")

if __name__=="__main__":main()

