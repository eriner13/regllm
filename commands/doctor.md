---
description: Check that the regllm CLI is installed and build, validate and score a bundled synthetic example offline.
---

Check the installed regllm CLI and report each step as ok or failed, with the fix for any
failure. Stop on a failed step; do not install or fetch anything automatically.

1. Run `regllm --help`. If it fails, suggest
   `uv tool install git+https://github.com/esploro-group/regllm` and then restart the session.
2. Use the installed plugin's own `skills/regllm-build/example/` directory, which contains
   a two-provision synthetic corpus and sample predictions, unrelated to real law or customer
   data. Claude Code substitutes the plugin-root placeholder in the Markdown below when it
   loads this command; it does not supply that variable to the Bash environment. If the
   placeholder is unresolved (for example, outside Claude Code), stop and ask for the absolute
   path of a known regllm plugin checkout. Use that path in the assignment instead. Never use
   the current directory as an implicit plugin root or download a substitute.
3. Run the following POSIX shell block. It checks the fixture exists, creates a fresh writable
   temporary directory and stops if any CLI command fails (the current directory may be empty).

   ```sh
   set -eu
   example_dir="${CLAUDE_PLUGIN_ROOT}/skills/regllm-build/example"
   if [ ! -f "$example_dir/corpus/provisions.json" ] || [ ! -f "$example_dir/predictions.jsonl" ]; then
       echo "Bundled regllm example not found; provide the plugin checkout path." >&2
       exit 1
   fi
   work_dir="$(mktemp -d)"
   printf 'Doctor outputs: %s\n' "$work_dir"
   regllm build --offline "$example_dir/corpus" --templates requirement_qa --eval-fraction 0 -o "$work_dir/records"
   regllm validate "$work_dir/records"
   regllm stats "$work_dir/records" --json
   regllm eval "$example_dir/predictions.jsonl" --records "$work_dir/records" --json
   ```

4. Report the actual `overall.score`, the number of records scored and missing, and where the
   temporary outputs were written. This fixture checks the installed regllm CLI, not a model.
   Do not guess a score if evaluation fails. Do not upload, train or call a model. A high score
   is not legal correctness or proof of compliance.
