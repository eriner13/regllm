---
name: regllm-export
description: Export existing regllm records for the fine-tuning service requested by the user and explain the generated README without uploading data or starting training.
---

# Export regulation records

1. Check that `regllm --help` works. If it is missing, suggest
   `uv tool install git+https://github.com/esploro-group/regllm` and stop.
2. Confirm the records file or build output directory, service, training method, and a separate,
   fresh export directory. Run `regllm export --help` for the current target names and options;
   use the canonical names from
   [TARGETS](https://github.com/esploro-group/regllm/blob/main/regllm/export/__init__.py).
   If the service or fine-tuning method is ambiguous, ask the user; do not guess.
3. Run `regllm validate "./out/records"` and `regllm stats "./out/records" --json`.
   Stop if validation fails. Warn that records with `fetch-for-user`, `user-files` or unknown
   positions must stay inside the firm; preserve attribution and provenance. A local export is
   not permission to upload it. Do not mix eval records into train files.
4. Run the export matching the user's selected target. For example, choose one:

   ```sh
   regllm export "./out/records" --to azure-foundry-sft -o "./out/azure-sft"
   regllm export "./out/records" --to trl-sft -o "./out/trl-sft"
   ```

   Respect export errors, service limits and warnings; do not use overrides to silence them.
   If the requested target is absent, explain the available options instead.
5. Read the export's generated `README.md` and walk the user through its next steps, input
   files, grader if present, provenance, prerequisites and limitations. List the output files.
   Do not execute the README's service commands, upload files, access credentials, start a
   training job, or pay for anything. The user handles those steps separately.
6. Explain that regllm prepares files but does not train or host models, certify compliance
   or judge legal correctness.
