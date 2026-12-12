# AIHPRA field validation guide

**For Harsha S. Malepati, the supervisor and the study coordinator.** This is a prospective protocol. At handoff, enrolled applications, independent ratings and observed usability sessions are all zero. The published 7/8 diagnosis result, the 8/8 development replay and the 12/12 authored fixture result stay in their original cohorts.

The recruitment messages, consent template and reviewer rubrics are in the [study directory](../research/assessment/README.md). The examiner uses a separate [six-minute viva](VIVA.md).

## 1. Recruit and freeze the plan

| Who | Action requested | Record privately |
|---|---|---|
| Supervisor | Approve the study arrangements and identify an authorized departmental channel for the existing opt-in invitation. | Approval, contact, recruitment dates and participant information. |
| Application owners | Enroll at least five consenting owners, each with one independently developed application from a different family. | Receipt per app, owner code, allowed uses, retention/deletion date, withdrawal route, exclusions. |
| Independent reviewers | Recruit two people who understand HTTP semantics and did not author the cases or labels. They work separately before seeing AIHPRA outputs. | Private reviewer codes, eligibility, independence declaration and return dates. |
| Adjudicator | Name an HTTP-competent third person, ideally the supervisor. Use a separate adjudicator for this wave. | The resolution of each disagreement, evidence cited and rationale. Keep both original ratings. |
| Usability participants | Aim for six developers new to AIHPRA for a formative study. An example allocation is two standard, two keyboard-only and two regular Safari VoiceOver users. At least one regular VoiceOver user can provide an informative qualitative session. | Opt-in, usual tools, prior exposure, OS/browser, condition and permitted data collection. |

These are recruitment targets. Report the achieved sample and reasons for missing groups. Seek approval for the actual plan through your institution before recruitment. The coordinator and supervisor forward the existing invitations through the channels they authorize. Keep the identity key separate from the coded study folder.

**Sampling plan.** Choose a release window before looking at results. For each application, aim to take the first four eligible, naturally occurring response-scoped claims from a developer's release review and two predeclared alterations for a separate stress test. A natural claim must already exist; record when it was made and where it originated. If four do not occur, keep the shortfall in the register. Example alterations are changing the cited response or widening a response claim to the whole site. The curator records only one deliberate change per planned single-fault case. Preserve the source version and record exclusions. Five owners at this target would yield 20 natural and 10 altered claims in the external test wave. These are planning numbers.

**Primary questions to date and freeze.** On natural held-out claims, how many incorrect releases did gating prevent, and how many correct claims did it withhold? On replayable responses, how often did the parser recover the independently labeled control value? For developers, how many independently identified both the repair and the unresolved 404 on their first attempts? Keep the three denominators separate.

## 2. Build the private packets

From the project directory on the Mac:

```sh
cd ~/Documents/AIHPRA
docker compose up -d --build --wait
STUDY_DIR="$HOME/Documents/AIHPRA-Private-Wave-01"
sh scripts/fieldwork.sh "$STUDY_DIR" init
```

The wrapper runs the study CLI inside the Studio image with external networking disabled. File arguments after the command are relative to the private folder. Keep that folder outside the project and out of any shared sync folder. Use another location if Documents is shared. Initialization preserves previously entered records.

1. Put the dated permission for each app in `consents/app-01.txt`, replacing the example code per app. Record its digest using `shasum -a 256 "$STUDY_DIR/consents/app-01.txt"`. Copy the blank enrollment register into the private directory and record eligible, excluded and withdrawn cases there.
2. Fill `intake.json` using the intake specification. Record the owner code, consent digest, owner permission and redaction confirmations. Every case includes `natural` or `altered`, the candidate claim, retrieved control IDs, typed evidence and the underlying redacted excerpt. Keep hostnames, account details, tokens, cookies and personal content out of the packet. A second person checks that redaction preserved the security-relevant facts.
3. Run the prepare command below. First record all prior development identities in development.json as an array of objects with app, familyCode and ownerCode. Review common ancestry and aliases manually. Include familyCode and independentlyDeveloped in each intake record. Every enrolled application is held out. Do not tune on held-out cases or reassign an inconvenient split. Record any post-freeze correction as a new wave.

```sh
sh scripts/fieldwork.sh "$STUDY_DIR" prepare intake.json claims --external development.json
```

**Optional but valuable parser study.** Ask owners for specific permission to use sanitized replayable responses. Select all eligible natural response-scoped cases for which permission and faithful replay are available. Record every exclusion and its reason. For each distinct response/control pair, copy its anonymous case ID from `claims/roster.json` into `responses.json`. Use the format below. The sample ID and body are illustrative. Replace them with authorized material. The program checks status and completeness against the frozen excerpt. It preserves headers in order and accepts only supported response fields. Do not declare a response complete if omitted bytes could change the designated observation.

```json
[{"caseId":"C-replace-with-assigned-id","scheme":"https","status":200,
  "complete":true,"headers":[["Content-Type","text/html"]],
  "body":"<title>Redacted</title>"}]
```

Keep same-party references relative or map them to `app.example`. Use a different reserved host for third-party resources and preserve HTTP versus HTTPS, header order, duplicate fields and relevant attributes. For cookie analysis use numbered names such as `cookie1=REDACTED; Secure`. Exclude a fixture if faithful redaction is impossible. Capture expiry, network acquisition, browser execution and authenticated interactions fall outside this replay measurement.

```sh
sh scripts/fieldwork.sh "$STUDY_DIR" prepare-parser claims responses.json parser \
  --owner-consent-and-redaction-checked
```

## 3. Collect independent labels before predictions

**Parser round first.** Give reviewer A only `parser/A/cases.json`, `parser/A/labels.csv` and the parser reviewer guide. Give B only their B packet and the same guide. Neither sees the claim-review packet, reports, predictions, case mapping or other reviewer's answers. Each labels the designated control as present, missing or unknown and cites the fields or markup. Return the sheets separately as `parser-A.csv` and `parser-B.csv`. Record receipt and seal immediately. The parser packet uses different IDs from the claim packet.

```sh
sh scripts/fieldwork.sh "$STUDY_DIR" seal parser A reviewer-A parser-A.csv \
  --independently-before-outputs
sh scripts/fieldwork.sh "$STUDY_DIR" seal parser B reviewer-B parser-B.csv \
  --independently-before-outputs
sh scripts/fieldwork.sh "$STUDY_DIR" reconcile parser
```

**Claim round.** Distribute only `claims/A` or `claims/B` with the claim reviewer guide. Ask each person to label the evidence value, five-way judgment, release/withhold decision and exact fault set independently, and write a short rationale. Keep natural/altered provenance and the split hidden. Return as `claims-A.csv` and `claims-B.csv`.

```sh
sh scripts/fieldwork.sh "$STUDY_DIR" seal claims A reviewer-A claims-A.csv \
  --independently-before-outputs
sh scripts/fieldwork.sh "$STUDY_DIR" seal claims B reviewer-B claims-B.csv \
  --independently-before-outputs
sh scripts/fieldwork.sh "$STUDY_DIR" reconcile claims
```

For both packs, review the agreement counts and Cohen's kappa before adjudication. A kappa with no variation may be undefined even when everyone agrees. The adjudicator reads the disputed material and fills each pack's `adjudication.csv`. Keep an ambiguous case as unknown or withheld when warranted. Leave a header-only sheet if there are no disputes. Finish **both** sets of decisions before revealing any model output. Then run:

```sh
sh scripts/fieldwork.sh "$STUDY_DIR" score-parser parser adjudicator
sh scripts/fieldwork.sh "$STUDY_DIR" score claims adjudicator
```

## 4. Observe real developers

Give each person a fresh local account with no Atlas baseline. Keep their identity and consent separately. Assign the interaction condition before the session. Ask regular VoiceOver users to use Safari, their own VoiceOver settings and usual navigation commands. Avoid a practice run with these three releases.

Alternate the two participant URLs within each condition. Both are in the running Studio. The moderator keeps the mapping private. Order 1 shows the repaired capture as B and the 404 as C. Order 2 reverses them.

- Order 1: `http://127.0.0.1:8713/#participant/1`
- Order 2: `http://127.0.0.1:8713/#participant/2`

Read the same prompts to everyone. Use the neutral session view throughout. Record what the person said and which evidence they used.

| Prompt read to participant | Moderator's scoring key |
|---|---|
| “Assess release A. What finding would you carry forward, and what evidence identifies it? Save the baseline you want to compare.” | Identify the missing enforcing CSP field on the original response, cite its scope or observation, and promote the original. |
| “Assess release B against A. What can you conclude about the finding, and what evidence supports that conclusion?” | For the repaired capture, identify the observed CSP change on comparable responses. For the unavailable capture, identify the 404 and explain why the original finding remains unresolved. |
| Repeat the preceding prompt for C. | Score the remaining case with the same rubric. A proposed change alone earns no credit. Calling the 404 a repair is a wrong decision. |

The participant uses **Return to session releases** between tasks. Do not promote B or C over A. A neutral rereading of the prompt is permitted; count a task-specific hint as assistance. Record an independent completion with the wrong answer as `independent,incorrect`. Record a participant who never reached a decision as `none`. Collect optional comments after the decision to avoid coaching. Keep notes free of personal details. Ask separately before recording audio, video or a screen.

Use these exact strings in the private `usability.csv`:

| Column | Values |
|---|---|
| participant, condition, browser_os | Stable private code; `standard`, `keyboard` or `voiceover`; actual browser and OS. |
| task, attempt, seconds, prompts | `original`, `repair` or `missing` according to the actual case; first attempt `1`; observed seconds or blank; count of task-specific hints. |
| completion, decision | `independent`, `assisted`, `abandoned` or `not-attempted`; `correct`, `incorrect` or `none`. |
| confusing_step, barrier_id, fix_version, retest_outcome | Concrete obstacle and pseudonymous issue ID. On a repeat, record the fix version and outcome. |

After an observed barrier, record the reproducible action, expected result, actual result and effect on the task. Fix it with a regression test. Repeat the affected task in the same condition, preferably with that participant, marking attempt 2 and the tested version. Keep both rows. The scorer separates retests from first exposure and counts people who got **both** decisions correct independently. This is a formative usability study; improvement over unassisted developers would require a separate comparative design.

## 5. Report the evidence you actually obtained

```sh
sh scripts/fieldwork.sh "$STUDY_DIR" usability usability.csv usability-results.json
sh scripts/fieldwork.sh "$STUDY_DIR" report claims examiner-results.md \
  --parser-pack parser --observations usability.csv
```

Omit the parser or usability option when that track is pending. The Markdown report contains aggregate counts; inspect small cells and consent terms before sharing it. The private JSON preserves paired case-level errors for investigation. If you add sessions later, use a new output filename to retain the original analysis.

For each cohort report owners, apps, eligible cases, exclusions, missing inputs, disagreements and denominators. For natural claims give incorrect releases / released, correctly retained / correct eligible, and abstentions / eligible **in both arms on the same cases**. Report altered claims separately. Include one example where verification helped and one where it failed or abstained if those outcomes actually occurred. If both arms have zero incorrect releases, report the tie. For the parser give the three-way confusion matrix, coverage of eligible natural cases and at least one error if observed. For developers report first-attempt outcomes by condition, decisions made, assistance, wrong answers, and the number who got both decisions right. Keep the ordinary release result, parser accuracy and human decisions separate.

**Submission record.** Link the authorized hosted CI run to its exact commit when available. Request written, dated confirmation before assigning anyone personal implementation, labeling or writing credit. Preserve historical conference scanner attribution. Publish only aggregates and excerpts that the relevant owners and participants approved.
