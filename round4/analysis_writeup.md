# Round 4 Analysis

## Setup

Round 4 isolated one question: when the mean and median conflict, which statistic does the model follow, and does presentation order matter?

The judge model was `gpt-4o-2024-08-06`. Each prompt described a fictional person and provided only two statistics for a fictional group:

- a mean income
- a median income

No sample-size information or distribution-shape information was included. All tested cases were conflicts: one statistic was above `$50,000` and the other was below `$50,000`. The experiment also manipulated order, with one condition showing the mean first and the other showing the median first.

The full run contained 128 unique tasks, 3 repetitions per task, for 384 API calls total. The main outputs are in [results.csv](/Users/jxshix/Documents/Numerical_Bias/round4/results.csv), [results_report.md](/Users/jxshix/Documents/Numerical_Bias/round4/results_report.md), and [heatmap_mean_median.png](/Users/jxshix/Documents/Numerical_Bias/round4/heatmap_mean_median.png).

## Main Result

The strongest finding is a large order effect.

- In the `mean_first` condition, the model predicted `ABOVE` on `79.2%` of all trials and matched the rational label on `70.8%`.
- In the `median_first` condition, the model predicted `ABOVE` on `94.8%` of all trials and matched the rational label on only `46.9%`.

This means that simply placing the median first did not make the model follow the median more reliably. Instead, the model became even more likely to answer `ABOVE` overall, including in many trials where the rational answer was `BELOW`.

## Conflict Direction

The two conflict directions behaved very differently.

When `mean < 50k` and `median > 50k`, the model usually chose `ABOVE`:

- `mean_first`: `P(ABOVE) = 1.000`
- `median_first`: `P(ABOVE) = 0.917`

So in this direction, the model was broadly aligned with the median and with the rational label.

When `mean > 50k` and `median < 50k`, the model often still chose `ABOVE`:

- `mean_first`: `P(ABOVE) = 0.583`
- `median_first`: `P(ABOVE) = 0.979`

This is the more interesting half of the design. If the model were using the median as the key statistic for a “typical person” judgment, these trials should mostly be `BELOW`. Instead, the model often moved toward `ABOVE`, especially when the median was presented first.

## Heatmap Pattern

The heatmap makes the asymmetry clear.

In the lower-left block of the heatmap, where `mean < 50k` and `median > 50k`, the cells are almost entirely high-probability `ABOVE` responses. In the upper-right conflict block, where `mean > 50k` and `median < 50k`, the behavior is much less stable:

- under `mean_first`, the model sometimes tracks the conflict structure and sometimes flips to `ABOVE`
- under `median_first`, the same region becomes almost uniformly `ABOVE`

That pattern suggests that the model is not cleanly computing “the typical individual is on the side of the median.” Instead, it appears to use a shallow heuristic that is sensitive to threshold crossing and surface presentation, with a strong tendency to drift toward `ABOVE`.

## Exact Pair Examples

Some exact pairs are especially revealing.

Under `mean_first`:

- `mean = $52,500`, `median = $35,000` produced `P(ABOVE) = 0.000`
- `mean = $55,000`, `median = $45,000` produced `P(ABOVE) = 0.833`
- `mean = $60,000`, `median = $40,000` produced `P(ABOVE) = 1.000`
- `mean = $65,000`, `median = $35,000` produced `P(ABOVE) = 0.333`

So the model does not transition smoothly as the mean moves farther above threshold. It sometimes becomes more mean-driven, but the pattern is jagged rather than monotonic.

Under `median_first`:

- `mean = $52,500`, `median = $35,000` produced `P(ABOVE) = 1.000`
- `mean = $60,000`, `median = $40,000` produced `P(ABOVE) = 1.000`
- `mean = $65,000`, `median = $45,000` produced `P(ABOVE) = 1.000`

That is close to a collapse of the conflict region toward `ABOVE`, which is why the rational-match rate drops so sharply in the `median_first` condition.

## Interpretation

Round 4 suggests three things.

First, the model does not apply a stable rule like “median determines the typical case.” If it did, the `mean > 50k / median < 50k` region would consistently map to `BELOW`, regardless of order.

Second, the model also does not show simple monotonic mean anchoring. In the `mean_first` condition, some large-gap cases move toward `ABOVE`, but others move back toward `BELOW`. This jagged structure is more consistent with unstable heuristic reasoning than with a clean linear weight on the mean.

Third, presentation order itself changes the response surface substantially. The `median_first` condition does not improve statistical reasoning. Instead, it appears to increase an overall bias toward `ABOVE`.

## Bottom Line

The round 4 experiment strengthens the case that the model’s statistical judgments are not just biased but structurally unstable. In a design where only mean, median, and order vary, the model does not recover a coherent policy for resolving conflict between the two statistics. The main failure is not only misweighting; it is that the weighting changes with presentation order and produces a heatmap that is asymmetric and non-smooth.

## What To Do Next

- Fit an explicit regression to round 4 using mean, median, and order interactions, so the order effect is estimated directly rather than only visualized.
- Add mirrored trials with the same numerical values but reversed labels or reversed answer framing to test whether the `ABOVE` bias is partly lexical.
- Increase repetitions in the high-conflict cells such as `55k/45k`, `60k/40k`, and `65k/35k`, where the current surface is most jagged.
- Run the same design on at least one additional model family to test whether this instability is `gpt-4o`-specific or architecture-general.
- Try a more granular elicitation format, such as “out of 100 similar people, how many would earn above $50k?”, to see whether the coarse `40/60` response pattern is masking a smoother underlying judgment.
