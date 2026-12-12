# Sources and licenses


Control passages are original summaries informed by the [OWASP HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html), [MDN HTTP Observatory](https://developer.mozilla.org/en-US/observatory), and the per-control MDN references in the corpus. Project comparisons include [Mozilla’s Observatory implementation](https://github.com/mozilla/http-observatory) and [OWASP’s source repository](https://github.com/OWASP/CheatSheetSeries).

The verification design draws on claim-level faithfulness evaluation in [RAGAs, EACL 2024](https://aclanthology.org/2024.eacl-demo.16/). Neural replay uses the [cross-encoder DeBERTa model](https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall). The editor handoff uses the [VS Code extension API](https://code.visualstudio.com/api/references/vscode-api). The silent knot is original procedural artwork, inspired by the interactive presentation at [Organimo](https://organimo.com/). DM Sans is bundled with its font license in `site/FONT-LICENSE.txt`.


The thirteen passages in research/corpus.json are original paraphrases. Each records its applicable input, source, review date and version. The historical MDN fixtures preserve an MPL-2.0 license in benchmarks/archived/MDN-LICENSE.txt. ASVS requirement identifiers and the digest of the 5.0.0 source CSV are in research/asvs-index.json.

## Control mappings

Mappings use [ASVS 5.0.0](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/docs_en) and its requirement index. The cookie association requires a sensitive cookie, and the cleartext association requires sensitive data in transit. [CWE-614](https://cwe.mitre.org/data/definitions/614.html) · [CWE-319](https://cwe.mitre.org/data/definitions/319.html)
