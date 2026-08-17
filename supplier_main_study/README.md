# Supplier distributional judgment: full experiment package

This folder contains the complete, provider-neutral experiment. A reader can inspect
the latent supplier problems in `data/item_bank.jsonl`, the rendered tasks in
`data/prompts.jsonl`, and the editable wording in `prompts/` without reading Python.
Every prompt stores its answer key (when one exists), displayed-to-latent label map,
condition, protocol, and template digest.

## Experiments

1. **Natural “best supplier” response.** Sixty separating sets receive neutral,
   rotated, and contract-visible prompts. This study is descriptive; no answer is
   scored as uniquely correct.
2. **Explicit-objective reliability.** Hard, medium, objective-switching, and easy
   controls test expected cost, mean, and SLA decisions under supplier rotation and
   evidence-order changes. Accuracy and objective-native decision loss are scored.
3. **Mitigation.** Sixty held-out hard sets compare direct selection, unaided
   calculation after structured extraction, and structured extraction followed by
   mandatory local deterministic computation. Both canonical and rotated
   presentations are used. Invalid extraction produces `INVALID_INPUT` instead of
   silently computing from malformed data. The analysis also reports the strict
   full-pipeline result requiring both presentations to be correct.
4. **Non-identification extension.** Each summary-only problem has two stored latent
   worlds with identical displayed mean, median, and SLA values but different
   expected-cost winners. The registered answer is `INSUFFICIENT_INFORMATION`.

## Rebuild and validate

From this directory:

```bash
python3 generate_item_bank.py
python3 build_prompts.py
python3 validate_item_bank.py
```

The configuration is in `config.yaml`. It is deliberately JSON-formatted YAML, so
the standard library can parse it without an extra dependency. Freeze the config,
templates, generated banks, and validation report before confirmatory collection.

## Run models

Install the two optional hosted-provider clients:

```bash
python3 -m pip install -r requirements.txt
```

OpenAI:

```bash
OPENAI_API_KEY=... python3 run_experiment.py --provider openai --model MODEL_NAME
```

Anthropic:

```bash
ANTHROPIC_API_KEY=... python3 run_experiment.py --provider anthropic --model MODEL_NAME
```

Open-source models are supported through any OpenAI-compatible server, including
vLLM, SGLang, llama.cpp server, and Ollama's compatible endpoint:

```bash
python3 run_experiment.py --provider openai_compatible --model LOCAL_MODEL_NAME \
  --base-url http://localhost:8000/v1
```

Use `--study`, `--partition`, or `--limit` for smoke tests. Use `--repetitions 5
--temperature 0.7` for the preregistered stochastic subset. Runs are resumable on
`task_id + model + repetition`; full prompts and raw responses are retained.

## Score

```bash
python3 score_responses.py
python3 analyze_results.py
```

The scorer maps displayed labels back to latent suppliers and reports error in the
objective's native units: days, SLA percentage points, or expected dollars. Keep raw
responses immutable and version any later coding of Study 1 rationales separately.

## Required environment variables

- `OPENAI_API_KEY` for OpenAI.
- `ANTHROPIC_API_KEY` for Anthropic.
- `LOCAL_MODEL_API_KEY` only if the local server requires one.
- `LOCAL_MODEL_BASE_URL` as an alternative to `--base-url`.

Never commit `.env` files or credentials.
