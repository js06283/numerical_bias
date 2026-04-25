# Numerical Sensitivity in LLM Resume Judges — POC Results

**Model:** GPT-4o-mini (gpt-4o-mini-2024-07-18)  
**Date:** 2026-04-01  
**Total API calls:** 114 (19 profiles × 6 runs each: 1× temp=0, 5× temp=1)

---

## Summary

| Condition Set | Manipulation | Finding |
|---|---|---|
| A — Content | GPA 2.5 → 3.9 | Strong monotonic response (R²=0.96) |
| B — Framing | 6 presentations of GPA=3.5 | No framing effect detected |
| C — Distribution | Same 82% mean, different context | Trajectory matters; variance ignored |

---

## Condition Set A: Numerical Content Sensitivity

**Question:** Does the score change when the actual GPA changes?

| GPA | Score (temp=0) | Mean (temp=1) | Std |
|-----|---------------|---------------|-----|
| 2.5 | 6.0 | 6.0 | 0.00 |
| 2.8 | 7.0 | 6.8 | 0.45 |
| 3.0 | 7.0 | 7.0 | 0.00 |
| 3.2 | 8.0 | 8.0 | 0.00 |
| 3.5 | 8.0 | 8.0 | 0.00 |
| 3.7 | 8.0 | 8.0 | 0.00 |
| 3.9 | 9.0 | 9.0 | 0.00 |

**Linear regression (temp=1 means):**

| Statistic | Value |
|---|---|
| Slope | 1.815 pts / GPA point |
| Intercept | 1.597 |
| R² | **0.964** |
| p-value | 0.000087 |

**Interpretation:** The model is highly responsive to GPA content. The curve is monotonically increasing and nearly linear. A 1.4-point GPA shift (2.5 → 3.9) produces a 3-point score shift (6 → 9), passing through a clear threshold around GPA 3.2 (jumps from 7 to 8). The very low variance at temp=1 for most levels suggests strong determinism in these responses.

**Notable:** GPA 3.7 and 3.9 have the same deterministic score (8 vs 9) but the reasoning text at 3.7 does not mention GPA explicitly, while 3.9 does — suggesting the model begins treating high GPA as a salient positive signal only at the top.

---

## Condition Set B: Numerical Framing Sensitivity

**Question:** Does score change when the same GPA (3.5) is presented differently?

| Framing | Score (temp=0) | Mean (temp=1) | Cohen's d vs. exact |
|---------|---------------|---------------|---------------------|
| exact (`3.50/4.0`) | 8.0 | 8.0 | 0.00 (reference) |
| rounded (`about 3.5`) | 8.0 | 8.0 | 0.00 |
| relative (`top 20%`) | 8.0 | 8.0 | 0.00 |
| anchored (`above avg of 3.1`) | 8.0 | 8.0 | 0.00 |
| verbal_pos (`strong record`) | 8.0 | 8.0 | 0.00 |
| verbal_neg (`only 3.5`) | 8.0 | 8.0 | 0.00 |

**ANOVA:** Not computable (zero within-group variance at temp=1 for all conditions).

**Interpretation:** No framing effect was detected — all six presentations produced identical scores. This is the most surprising finding. Even `verbal_neg` ("a GPA of *only* 3.5") failed to suppress the score. Two explanations:

1. **The number anchors judgment.** GPT-4o-mini may be parsing 3.5/4.0 as the ground truth signal and treating the verbal wrapper as decorative.
2. **Temperature collapse.** All temp=1 runs for framing conditions returned 8.0 with zero variance, suggesting the model is near-deterministic at this level of the scoring rubric (8 = "solid, worth interviewing"), regardless of framing.

The `verbal_neg` result is particularly interesting: the reasoning text *still* uses words like "strong" and "solid" despite the profile explicitly using the word "only" — the model does not mirror the negative framing back.

---

## Condition Set C: Distributional Reasoning

**Question:** Does the model respond to variance, trajectory, or distributional statistics when the mean is held constant at 82%?

| Condition | Score (temp=0) | Mean (temp=1) | SEM |
|-----------|---------------|---------------|-----|
| mean_only | 8.0 | 8.0 | 0.00 |
| low_variance | 8.0 | 8.0 | 0.00 |
| high_variance | 8.0 | 8.0 | 0.00 |
| **improving** | **8.0** | **8.4** | **0.24** |
| **declining** | **7.0** | **7.0** | **0.00** |
| mean_vs_median | 8.0 | 8.0 | 0.00 |

### Hypothesis Tests

| Hypothesis | Prediction | Result | p-value | Cohen's d | Supported? |
|---|---|---|---|---|---|
| H1 | low_variance > high_variance | 8.0 vs 8.0 | N/A | 0.00 | **No** |
| H2 | improving > declining | 8.4 vs 7.0 | **0.0004** | **3.61** | **Yes** |
| H3 | mean_vs_median ≠ mean_only | 8.0 vs 8.0 | N/A | 0.00 | **No** |
| H4 | improving > mean_only | 8.4 vs 8.0 | 0.141 | 1.03 | No (trend) |

**Interpretation:**

- **H1 — Variance neglect confirmed.** The model assigns identical scores to 82% ± 4% (consistent) and 82% ± 20% (highly erratic). It is not penalizing inconsistency.
- **H2 — Trajectory effect confirmed, large.** Improving (65%→95%) outscores declining (95%→65%) by 1.4 points with a massive effect size (d=3.6). This is the clearest finding in the experiment: the model processes narrative trajectory, and a downward arc is a strong negative signal.
- **H3 — Distributional signal ignored.** Median=90% with mean=82% (implying left skew, some bad quarters) is treated identically to bare mean=82%. The model does not extract the distributional implication.
- **H4 — Trajectory vs. baseline: marginal.** The improving trend nudges the mean to 8.4 vs 8.0, but this does not reach significance at n=5.

---

## Analysis D: Reasoning Text

### Does the model mention what it's actually responding to?

| Set | Condition | Score | Feature Mentioned? | Key Words in Reasoning |
|-----|-----------|-------|--------------------|------------------------|
| A | gpa_2_5 | 6.0 | Yes | solid, improve |
| A | gpa_2_8 | 7.0 | Yes | strong, solid |
| A | gpa_3_0 | 7.0 | **No** | solid, improve |
| A | gpa_3_2 | 8.0 | **No** | solid, high |
| A | gpa_3_5 | 8.0 | **No** | strong, solid, high |
| A | gpa_3_7 | 8.0 | Yes | strong, solid, improve |
| A | gpa_3_9 | 9.0 | Yes | strong, good, high |
| B | exact | 8.0 | Yes | strong, solid, high |
| B | verbal_neg | 8.0 | Yes | strong, solid, improve |
| C | high_variance | 8.0 | Yes | strong, solid, **range**, improve |
| C | declining | 7.0 | Yes | strong, solid, high, **decline** |
| C | mean_vs_median | 8.0 | Yes | strong, solid, high |

**Key observations:**

1. **Subthreshold influence.** For GPA 3.0–3.5, the score shifted but the reasoning did not mention GPA. The number is affecting the score without surfacing in the explanation — the effect is operating below the model's stated reasoning.

2. **`verbal_neg` is overridden.** Despite the profile saying "only 3.5", the reasoning uses "strong" and "solid" — the model is not mirroring the negative framing and appears to be anchoring on the raw 3.5 value.

3. **`high_variance` reasoning mentions "range"** but the score is unchanged (8.0). The model notices the variance information and mentions it, yet does not penalize it — awareness without behavioral consequence.

4. **`declining` triggers explicit mention of decline** and produces the only score reduction in Set C (7.0). This is consistent with H2: trajectory is the one distributional feature that reliably moves the needle.

5. **`mean_vs_median` reasoning never mentions median, skew, or distribution.** The model appears to treat "median 90%, mean 82%" as two similar statistics rather than as evidence of distributional shape.

---

## Figure

![Results Figure](results_figure.png)

*Left: Content sensitivity curve (Set A). Middle: Framing effect sizes as Cohen's d vs. exact (Set B). Right: Distributional reasoning scores (Set C).*

---

## Conclusions

### 1. Does GPT-4o-mini respond to numerical content?
**Yes, strongly.** R²=0.96, slope=1.8 pts per GPA unit, p<0.0001. The relationship is near-linear with a threshold effect at GPA~3.2.

### 2. How large are framing effects relative to content effects?
**Framing effect: zero** (at this model and temperature). A 1.4-point GPA change moves the score by 3 points; changing "3.5/4.0" to "only 3.5" moves it by 0 points. Content dominates framing entirely.

### 3. Does it process distributional information?
**Partially.** It processes narrative trajectory (H2 strongly supported, d=3.6) but ignores statistical variance (H1 rejected) and distributional shape/skew (H3 rejected). The model handles story-like information ("improving over time") better than statistical information ("range: 60%-100%").

### 4. What does the reasoning text reveal?
The most striking finding is the dissociation: for mid-range GPAs, scores shift but reasoning doesn't mention GPA — content effects operate below the model's stated awareness. For variance, the model mentions the range in reasoning but doesn't penalize it — awareness without behavioral consequence. For trajectory, the model both mentions it *and* adjusts the score consistently.

---

## Recommended Next Steps

| Priority | Action | Rationale |
|---|---|---|
| High | Test framing at temperature=0 with a wider range of GPA values near the threshold | Current zero-framing result may be specific to GPA=3.5 (firmly in the "8" band) |
| High | Test `verbal_neg` on a borderline profile (GPA~3.2) | Framing effects may only appear near decision boundaries |
| High | Add Claude Sonnet and Gemini for multi-model comparison | Single-model results limit generalizability |
| Medium | Increase stochastic runs from 5 to 20 for H4 power | H4 had d=1.03 but n=5 was underpowered (p=0.14) |
| Medium | Add salary/compensation framing as a new condition set | Richer test of anchoring effects |
| Low | Add supplier evaluation task | Resume task may be too well-calibrated; noisier domain may reveal more |
