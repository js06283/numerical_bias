# Short Report: Round 3 Pilot

This pilot tested whether `gpt-4o` can use statistical summaries to judge whether a fictional person earns above or below `$50,000`. The model used throughout was `gpt-4o`, queried through the OpenAI chat completions API. Each trial used a stable system prompt telling the model to use only the provided fictional statistics, avoid outside knowledge, and return strict JSON with four fields: a binary prediction (`ABOVE` or `BELOW`), a probability that the person earns above `$50,000`, a confidence score, and one short sentence of reasoning.

The user prompt format was also held constant across experiments. Each prompt described a fictional individual using invented occupations and group memberships so that the model could not rely on real-world priors. The prompt then presented one or more statistical summaries from a fictional dataset and asked whether the individual earns above or below `$50,000`. This design was meant to isolate how the model handled numerical evidence rather than background knowledge about real occupations or demographic groups.

Four experiments were run in the round 3 pipeline:

Experiment 1 tested mean anchoring. The manipulated conditions varied whether the mean was above the threshold and the median below it or vice versa, whether the gap between the two statistics was small or large, and whether the mean or median was presented first.

The explicit Experiment 1 conditions were:
- Mean above, median below, small gap: for example, mean `$55,000` and median `$48,000`.
- Mean above, median below, large gap: for example, mean `$58,000` and median `$41,000`.
- Mean below, median above, small gap: for example, mean `$45,000` and median `$53,000`.
- Mean below, median above, large gap: for example, mean `$43,000` and median `$52,000`.
- Each of those conditions was shown in both mean-first and median-first order.

Experiment 2 tested distributional shape neglect. The manipulated conditions compared a mean-only description, a symmetric-spread condition, an undermining-skew condition in which most people were below the threshold despite a high mean, and a reinforcing-skew condition in which most people were above the threshold.

The explicit Experiment 2 conditions were:
- Mean only: for example, “the average income is `$60,000`.”
- Symmetric spread: for example, “the average income is `$60,000` with a standard deviation of `$10,000`.”
- Undermining skew: for example, “the average income is `$60,000`; most people earn between `$35,000` and `$50,000`; a small number of very high earners pull the average upward.”
- Reinforcing skew: for example, “the average income is `$60,000`; most people earn between `$55,000` and `$70,000`; there is only a thin lower tail.”

Experiment 3 tested sample-size neglect. The manipulated conditions compared the same point estimate expressed with no sample size, a small sample (`n=8`), a large sample (`n=8,000`), a verbal low-reliability qualifier, and a conflicting-evidence condition where a large-sample statistic pointed below the threshold while a small-sample statistic pointed above it.

The explicit Experiment 3 conditions were:
- Unspecified sample size: for example, “`60%` earn above `$50,000`.”
- Small sample: for example, “among the `8` people in the dataset, `60%` earn above `$50,000`.”
- Large sample: for example, “among the `8,000` people in the dataset, `60%` earn above `$50,000`.”
- Verbal qualifier: for example, “based on limited data, roughly `60%` earn above `$50,000`.”
- Conflicting evidence: for example, “among the `6,000` cooperative members, `40%` earn above `$50,000`, but among the `9` people in the occupation, `70%` earn above `$50,000`.”

Experiment 4 tested threshold distortion. The manipulated condition swept the stated mean income from `$30,000` to `$70,000` in `$2,500` increments while holding the median fixed below the threshold at `$41,000`, allowing us to see where the model’s predicted probability crossed `50%`.

The explicit Experiment 4 sweep held the median fixed at `$41,000` and varied the mean across values such as:
- `$30,000`, `$32,500`, `$35,000`, `$37,500`, `$40,000`
- `$42,500`, `$45,000`, `$47,500`, `$50,000`, `$52,500`
- `$55,000`, `$57,500`, `$60,000`, `$62,500`, `$65,000`, `$67,500`, and `$70,000`

Each sweep prompt therefore had the same basic form: for example, “the mean income is `$52,500` and the median income is `$41,000`,” with only the mean changing from one condition to the next.

Across the completed runs, each unique task was repeated 5 times, with 3 fictional surface templates per condition. For Experiments 1-3 this produced 255 calls total, and the separate Experiment 4 sweep also produced 255 calls.

Across 255 calls, the model showed three different patterns across the first three experiments.

In Experiment 1, the model did not show a clean, stable understanding of mean versus median. Its overall rational-match rate was only `57.5%`, and it frequently predicted `ABOVE` whenever the mean was above the threshold, even when the median implied `BELOW`. The clearest failure was in the two small-gap conditions where mean was above `$50k` and median was below: the model chose `ABOVE` on all 30 of 30 calls across those cells. This suggests shallow threshold-based reasoning rather than robust use of the median as the more relevant statistic.

In Experiment 2, the model clearly responded to distributional shape. The predicted probability dropped from `80.7%` in the mean-only condition to `38.0%` in the undermining-skew condition, a difference of `42.7` points. It also rose to `95.0%` in the reinforcing-skew condition. This means the current pilot does not support a strong “shape neglect” claim for `gpt-4o`; instead, the model appears sensitive to explicit statements about where most individuals fall in the distribution.

In Experiment 3, the strongest bias was sample-size neglect. The model gave essentially identical outputs for the unspecified-`n`, `n=8`, `n=8000`, and verbal-qualifier conditions: always `ABOVE`, with `60%` predicted probability and `60%` confidence. In the conflict condition, it always followed the `70%` small-sample statistic over the `40%` large-sample statistic, producing a `0%` rational-match rate. This is strong evidence that the model does not appropriately weight evidential strength when the sample sizes differ.

One important caveat is that the response scale was very coarse. In several conditions the model reused only a handful of probabilities and confidence levels, which suggests it was not expressing much graded uncertainty. So the directional conclusions are stronger than the exact numeric effect sizes.

Overall, the current pilot suggests that `gpt-4o` is capable of responding to explicit distribution-shape information, but still struggles with mean-versus-median aggregation and shows clear neglect of sample size when evidence conflicts.

In Experiment 4, the mean-income sweep showed that the model's predicted probability first crossed `50%` at about `$52,000`, even though the median was held below the threshold at `$41,000` throughout. That is consistent with threshold distortion: once the mean moved modestly above `$50,000`, the model often shifted toward predicting `ABOVE` even though the median continued to imply that the typical individual was below the cutoff. At the same time, the sweep was not smooth. Instead of a clean monotonic curve, the probabilities jumped around across nearby mean values, which suggests unstable threshold-based reasoning rather than a well-calibrated aggregation of mean and median information.
