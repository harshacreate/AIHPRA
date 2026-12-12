# Private intake specification

The intake is a JSON array. One object represents an application, with keys `app` (opaque code), `ownerCode` (stable private owner pseudonym), `ownerAuthorized` and `redactionReviewed` (both true only after verification), `receiptSha256` (digest of the actual receipt), and `cases` (nonempty array). The distributed [intake template](intake.json) intentionally contains no cases or approvals.

For the external wave include `familyCode` and `independentlyDeveloped` (true only after checking shared code and provenance). Use stable codes starting with a letter, at most 40 letters, digits, hyphens or underscores. Record every development identity in private `development.json`, for example `[{"app":"priorA","familyCode":"familyA","ownerCode":"ownerA"}]`. Use an empty array only when the roster genuinely contains no prior applications. Include prior pilots and aliases. Require at least five distinct apps with separate owners, families and consent receipts. Each needs a natural claim. Match all codes against the private identity key before running the command. Digests cannot establish consent or true independence.

Each new case includes `claimProvenance` (`natural` for the unedited original assertion or `altered` for a deliberately modified one), `artifacts` and `trace`. Record the source before labeling. The classifier stays in the private coordinator roster. Owner codes keep all applications of an owner on one side of the partition. Artifacts are independent source material against which the curator's transcription can be checked.

| Artifact field | Record |
|---|---|
| capture, route | Stable pseudonyms such as c1 and r1. Preserve identity relationships within an app. |
| status, complete | Integer HTTP status, boolean indicating whether collection completed. |
| excerpt | Minimal redacted response lines and transport or HTML facts needed for the claim, including the inspected field scope. Distinguish “header omitted after inspection” from “headers not supplied.” Replace hosts with reserved .example names, cookie names and values with placeholders, paths with aliases, and resource URLs with scheme and party classification. Preserve directive names and attribute flags. |

The trace contains `claim`, `evidence` and `retrieved`. A claim has `control, value, scope, capture, route, citation`. Each evidence row has `control, value, scope, capture, route, id` and may have `kind` (observation/guidance), `coverage` (assessed/unassessed/inapplicable), and `truncated` (boolean). Use `present, missing, unknown` and `response, site` as the value and scope vocabularies. Retrieved contains control identifiers. Preserve ambiguous or unresolved citations. Every capture and route pair must have a backing excerpt. Identifiers are opaque. Exclude model output, prior judgments, filenames revealing outcomes, personal data and URLs identifying the application.

Keep the evidence the reviewer needs to challenge the transcription. For a cookie example, retain which attribute flags were issued; never retain the original cookie name or value. If faithful masking destroys the distinction, exclude the case with a documented reason. Store sampling provenance and naturally occurring versus authored status in the coordinator's private register.
