# Prompt catalog

Each text file is a version-controlled template. `build_prompts.py` records the
template filename and SHA-256 digest in every generated task, so the exact wording
used in a run can be recovered. Edit templates here, then rebuild and revalidate the
prompt bank before freezing a confirmatory run.
