---
name: regllm-build
description: Build source-traceable training and evaluation records from the user's regulation files or an authorized regllm source, validate them, and summarize their redistribution restrictions.
---

# Build regulation records

1. Check that `regllm --help` works. If it is missing, tell the user to install it with
   `uv tool install git+https://github.com/esploro-group/regllm` and stop.
2. Ask for the source files or exact source and provisions, and a fresh output directory.
   Check each source's redistribution position and whether its adapter reads files or fetches
   over the network using `regllm build --help`. If the position is unclear, consult
   [the source registry](https://github.com/esploro-group/regllm/blob/main/regllm/sources/registry.py)
   and [legal positions](https://github.com/esploro-group/regllm/blob/main/docs/legal-positions.md).
   The installed CLI's options must match the installed version; if in doubt, stop and ask.
   - `ships`: text may be redistributed with attribution. Fetch only if the adapter supports
     network access and the user authorized the fetch.
   - `fetch-for-user`: fetch only for the user's own use, with authorization; keep the text
     and derived records inside their firm.
   - `user-files`: never fetch, scrape, or work around access restrictions. Use only copies the
     user supplies, with local paths and offline mode. If files are missing, ask for them.
   - Unknown positions, sources or permissions: treat as restricted and do not fetch.
     For supplied files, record their provenance and use the conservative `user-files` position
     unless redistribution is established. Do not mark text `ships` to bypass restrictions.
3. Use the user's own directory of provision files, following
   [the provision format](https://github.com/esploro-group/regllm/blob/main/docs/your-own-files.md).
   Preserve source text, attribution, dates and citations. Do not invent missing provenance.
   Read local files with offline mode, for example (replace the paths):

   ```sh
   regllm build --offline "./our-rules" -o "./out/records"
   regllm build --offline --source fca --path "./our-handbook" -o "./out/fca"
   ```

   The two commands are alternatives, not both required. For an explicitly authorized network
   source, use its actual selection flags from the CLI help, for example:

   ```sh
   regllm fetch --source ecfr --select title=17,part=240,section=240.10b-5 -o "./corpus"
   regllm build --offline "./corpus" -o "./out/records"
   ```

   Keep model enrichment off; do not send provision text to a model or service. Don't overwrite
   existing outputs; stop on a failed step. Choose the actual output directory in later commands.
4. Validate and summarize the result:

   ```sh
   regllm validate "./out/records"
   regllm stats "./out/records" --json
   ```

5. Report counts, rejected records, train/eval splits and `by_position`. Inspect citations and
   `metadata.position` in the output records. Identify the count and IDs of records that must stay
   inside the firm, including `fetch-for-user`, `user-files` and missing/unknown positions; summarize
   rather than exposing their regulated text. The most restrictive position applies if citations
   are mixed. Keep attribution for shareable text. The firm must approve any redistribution;
   model weights are a separate question. Show requested examples only from authorized local data.
6. Explain that generated records are not legal advice or proof of compliance; the user's
   compliance and legal teams must review them. regllm prepares files and never trains or hosts a
   model.
