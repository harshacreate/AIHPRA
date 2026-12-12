# Historical fixtures

The 48 Qwen outputs and 31 MDN reference decisions are preserved historical fixtures. Benchmarks displays the archived measurements. Re-running the current rules against these inputs can change observations after a rule upgrade.

```sh
docker compose exec -T studio python -m scripts.replay_archive --output /tmp/current.json
```

## Reproduce the upstream header decisions

The extracted values in `header-cases.json` retain upstream file and line locators. Their reference is the pass flag at MDN HTTP Observatory revision `354b442c397606fea27dc44470490c73f880c34b`. The fixture values derive from MPL-2.0 sources. The license is included as `MDN-LICENSE.txt`. Use a fresh temporary upstream checkout for the following procedure. It writes an empty preload map because none of the 31 selected cases exercises preloading. [Upstream source](https://github.com/mdn/mdn-http-observatory/tree/354b442c397606fea27dc44470490c73f880c34b)

```sh
fixture_checkout="$(mktemp -d)"
git clone --quiet https://github.com/mdn/mdn-http-observatory "$fixture_checkout"
git -C "$fixture_checkout" checkout --quiet 354b442c397606fea27dc44470490c73f880c34b
(cd "$fixture_checkout" && npm ci --ignore-scripts)
printf '{}\n' > "$fixture_checkout/conf/hsts-preload.json"
node scripts/observatory_reference.mjs "$fixture_checkout" /tmp/observatory-replay.json
cmp benchmarks/archived/observatory-results.json /tmp/observatory-replay.json
```

## Regenerate the language-model answers

The raw outputs are in `generations.json`. Routine replay uses those strings. For fresh text generation on a compatible Apple Silicon Mac, use the pinned Qwen MLX checkpoint and software versions below. The experiment ran on an Apple M5. The ONNX verifier revision and artifact hashes are supplied in `model/NOTICE.md` and `model/SHA256SUMS`. The main results use Linux arm64 Docker and ONNX Runtime 1.32.0. The same graph and ONNX Runtime version on native macOS arm64 produced the same three-way verdict on 92 of the 96 premise–reason pairs. Both complete runs are supplied as results.json and native-results.json. On cookies-no-reversed the Docker capture verifier supported the generated reason and the native verifier left it unresolved. The frozen Qwen answers were identical inputs to both runs.

```sh
python3.12 -m venv /tmp/aihpra-generation
/tmp/aihpra-generation/bin/python -m pip install mlx==0.32.5 mlx-lm==0.30.0 transformers==5.0.0rc1 tokenizers==0.22.2
/tmp/aihpra-generation/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('mlx-community/Qwen2.5-1.5B-Instruct-4bit', revision='8b403126fc14f14cfc99bb4cfa72ecbc129ea677', local_dir='/tmp/aihpra-qwen-246')"
/tmp/aihpra-generation/bin/python -m scripts.generate_archive --weights /tmp/aihpra-qwen-246 --output /tmp/fresh-generations.json
cmp benchmarks/archived/generations.json /tmp/fresh-generations.json
```

`design.json` supplies the system message, control texts, order, seed and token budget. The generator sees one retrieved record per question. Only the evaluator sees the original capture. Thirty distinct rendered prompts underlie 48 generations. A YES or NO is scored against the capture polarity. UNKNOWN is counted as abstention. The parser was adjusted to handle the model's output formatting after generation. The archive retains each verbatim answer.

The confirmation comparison was devised after inspecting the errors. Within 22 decisive answers, retrieval support admitted 13 (eight polarity-correct), dual support admitted nine (eight correct, three wrong-route), and dual support plus route agreement admitted six (five correct). The fixture labels cover answer polarity and source scope. Independent human labels for the semantic accuracy of each generated reason remain an open validation task.

