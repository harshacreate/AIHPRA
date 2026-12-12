# Running and deploying the Studio

## Run on this Mac

Double-click **Start AIHPRA.command** in this folder. It starts Docker Desktop if necessary, builds the studio, waits for a healthy container and opens Safari. The direct address is [the local console](http://127.0.0.1:8713).

```sh
docker compose up --build -d --wait
open -a Safari http://127.0.0.1:8713
```

Use `docker compose stop` to stop this project. The app includes its model, tokenizer, font, artwork and knowledge corpus. The first image build needs connectivity to obtain its base image and Python packages. The sample assessment and both Halluscope modes run offline once the image exists.

## Developer accounts

1. Open the [studio](http://127.0.0.1:8713) and choose **Create account**. Enter your email address and select **Send verification email**.
2. Choose **Open local inbox**. Open the message titled **Create your AIHPRA account** and follow its one-time link.
3. Set an AIHPRA password. Local development accepts 8–128 characters, and public SMTP deployments require 15–128. Completing this step signs you into the console. Returning users enter their email and AIHPRA password on **Sign in**.
4. **Forgot password?** sends a new link. Saving a new password revokes earlier sessions. **Sign out** ends the current session.

The default Docker setup delivers to [Mailpit on this Mac](http://127.0.0.1:8714). A Gmail address is accepted as an account ID. During local development anyone with access to this Mac’s inbox can read the captured mail. External delivery requires an SMTP sender. Preview and SMTP modes use separate account databases so local inbox registrations cannot become public identities.

Verification and reset links expire after 30 minutes. Retrying a failed mail request is supported. The service stores salted scrypt password hashes and hashes of one-time tokens and session credentials. Session cookies are HttpOnly, SameSite=Lax and last seven days. HTTPS deployments set Secure. Client and email request limits apply. Account state and deployment baselines persist in the named Docker volume `accounts` across container restarts.

## Session handling and editor setup

Raw response bodies and cookie values stay in collector memory. Tab reports and server-side ten-minute capture summaries hold derived facts. Promoting a baseline explicitly saves a redacted snapshot for up to 30 accessible days. The legacy rolling comparison keeps up to 100 status-only page keys per account. Details are in [the threat model](THREAT-MODEL.md).

Pasted code and local file contents stay in page memory. Leaving the report, clearing the source, or unloading the page clears the review. Reports and exports exclude pasted code. The explicit editor action encrypts the selected text with a browser-generated AES-256-GCM key. The server holds ciphertext in memory for at most 60 seconds and consumes each ticket once. The key travels in the editor launch URI. Host software that logs protocol URLs may retain that URI. VS Code opens an editable untitled document and controls its own buffer retention, backups and saved files.

Install `site/evidence-review.vsix` using **Extensions → Install from VSIX…** on another computer. The default accepted editor origins are `http://127.0.0.1:8713` and `http://localhost:8713`. For another port or a public deployment, add its exact origin to the user setting `aihpra.trustedOrigins`. For a public origin, use HTTPS.

## Publish on a domain

Configure the public host’s private `.env` using `.env.example`. Set `SMTP_FROM` to an authorized sender, plus `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY` (starttls or ssl), and the relay’s credentials when required. The public Compose overlay requires SMTP and sets the canonical HTTPS origin for email links and secure cookies. The local inbox service belongs to the development override and is excluded from the public deployment command. Keep the account volume in server backups. For Gmail SMTP use an eligible sender and an app password. [Google account guidance](https://support.google.com/mail/answer/185833).

On a Docker host reachable on TCP 80 and 443, point your domain’s DNS record to the server. From the project directory run the commands below after replacing the example hostname. The Caddy service provisions a TLS certificate and proxies to the studio over the Compose network. The studio’s direct host binding stays on loopback.

```sh
export DOMAIN=security.example.edu
docker compose -f compose.yaml -f deploy/compose.domain.yaml config --quiet
docker compose -f compose.yaml -f deploy/compose.domain.yaml up --build -d --wait
```

Keep the Caddy data volume for certificate renewal. The application uses one Gunicorn worker with threads because the one-time handoff store is process-local. The single-response path admits three concurrent calls and 24 starts per minute. The multipage path admits five queued or running jobs with two active workers. Neural replay has a separate two-call limit. A shared multi-instance deployment would need a shared expiring handoff store and coordinated rate limits. The bundled ONNX graph is quantized for ARM64 and was exercised on Apple Silicon.


## Release 2.1 local operations

The default Compose project also starts config-lab without a network interface beyond loopback. Studio accesses its Unix socket through a read-only volume mount. A missing runner returns an unavailable state in the Lab. Each approved invocation starts with the original fixture configuration and discards its changes at the end.

Run a local source policy check from the project directory. Replace the host file path with the selected static configuration.

```sh
docker compose run --rm -T --no-deps \
  -v "$PWD/netlify.toml:/input/netlify.toml:ro" \
  studio python -m aihpra.cli check-config /input/netlify.toml --route /guide --control nosniff
```

The command writes redacted JSON. Exit 0 indicates that the selected control was declared, 1 indicates a policy review item, 2 indicates an input or execution error, and 3 indicates unassessed configuration. The four selectable controls are nosniff, referrer, csp and framing. The UI and CLI use the same parser. A declaration still needs runtime confirmation.

Upgrading creates the assurance_history table in the existing SQLite volume. Previously promoted snapshots remain readable. Save a fresh baseline before comparing a capture from new rules. Stop Compose with `docker compose stop` to preserve accounts, saved baselines and the development inbox volume.

## Portable demonstration

Extract the archive and open a terminal in the directory containing compose.yaml. Docker with Compose v2 is required. Run `docker compose up -d --build --wait` and visit http://127.0.0.1:8713. Port 8714 is the local development inbox. This workflow was verified on Apple Silicon with a Linux arm64 container. The first build needs registry and package access. Later, fixed fixtures and the bundled NLI model operate locally. Live domain collection and real SMTP require connectivity.

For an examiner demonstration, the static fixture starts from its original data on each approved trial. Each developer can remove test baselines in Projects. `docker compose stop` preserves existing accounts and promoted captures. Use a separate Compose project for disposable test accounts. If the lab is unavailable, check `docker compose ps` and `docker compose logs --tail 30 config-lab` before retrying.

Full local verification
-----------------------

Use Docker Compose with the wait option, Python 3.12 and Node.js with its test runner. On macOS, install the Swift command line tools for the WebKit workflow. From a clean checkout run the following command.

    sh scripts/verify_all.sh

The runner builds a separate project named aihpra-review3, checks model hashes during the build and compares ten tables. It runs the synthetic field rehearsal, writes analysis and performance JSON under benchmark-runs/review-v3 and leaves a loopback studio at http://127.0.0.1:18713/demo. The QA inbox uses 18714. To release both ports, use the following command from the project directory.

    COMPOSE_PROJECT_NAME=aihpra-review3 AIHPRA_PORT=18713 AIHPRA_INBOX_PORT=18714 docker compose stop

If a port is occupied, set AIHPRA_VERIFY_PORT and AIHPRA_VERIFY_INBOX before running the suite. For the optional accessibility run, set AIHPRA_AXE to the absolute local path of axe-core 4.10.3 axe.min.js. The hosted ARM workflow selects its own archived language scores. Report platform mismatches before considering a new reference. The workflow does not silently relax equality checks.

For normal use, build with `docker compose up -d --build --wait` and check `curl -fsS http://127.0.0.1:8713/api/health`. After the initial build, `docker compose up -d --no-build --pull never --wait` uses local images. Open http://127.0.0.1:8713/demo in Safari. The guide uses local assets and fixture responses. The PDF slides provide a fallback if Docker is unavailable.

If the studio fails, inspect `docker compose ps` and `docker compose logs --tail 30 studio` locally. Confirm the model files match model/SHA256SUMS, Docker has enough memory and the two loopback ports are available. Restore missing model files from the verified checkout. Do not regenerate hashes to bypass an error. Keep local mail, databases, consent and study folders private.
