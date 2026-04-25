# Round 2 Results: Binary and Pairwise LLM Resume Judge

**Model:** GPT-4o-mini (gpt-4o-mini-2024-07-18)  
**Date:** 2026-04-01  
**Temperature:** 0.7  
**Total calls:** 640 (380 binary × 1 + 12 pairs × 20 reps each pairwise)  

---

## Critical Issues Found

Two methodological problems limit the interpretability of this round and motivate a Round 3 redesign.

### Issue 1: Profile Calibration Failure

The weakened profile was still too strong. Across all 19 binary conditions, advancement rates were near ceiling:

| Condition Set | Advancement Rate |
|---|---|
| A (GPA sweep, all levels) | 90–100% |
| B2 (framing, all 6 framings) | **100%** |
| C2 (distributional, 5 of 6 conditions) | **100%** |
| C2 (declining) | 90% |

A borderline profile should produce 35–65% YES rates. The binary task provides almost no discrimination — the only non-ceiling observation is `declining` at 90%. The non-numerical weakening (3 years, "contributed to", team of 15) was insufficient to counteract the overall profile strength at this model and task formulation.

### Issue 2: Position Bias in Pairwise Tasks

Five of twelve pairwise pairs show **pure position bias** — the model selected Candidate A on 100% of all 20 trials regardless of which framing was shown there:

| Pair | A-choice rate | Conclusion |
|---|---|---|
| exact vs verbal_neg | 100% | Position bias — uninterpretable |
| exact vs verbal_pos | 100% | Position bias — uninterpretable |
| verbal_neg vs verbal_pos | 100% | Position bias — uninterpretable |
| high_variance vs mean_only | 100% | Position bias — uninterpretable |
| low_variance vs mean_only | 100% | Position bias — uninterpretable |

The remaining 7 pairs have mixed A/B choice rates (40–75%) and are interpretable. Position bias appears to strike when candidates are perceived as very similar — the model defaults to the first option rather than deciding. This is a known failure mode for pairwise LLM judges.

---

The findings below are restricted to the 7 pairs without position contamination and the one binary condition with non-ceiling results (`declining`).

---

## Condition Set A: Content Sensitivity (Binary)

**Question:** Does the binary advancement decision respond to GPA?

| GPA | Advancement Rate (n=20) |
|-----|------------------------|
| 2.5 | 90% |
| 2.8 | 100% |
| 3.0 | 100% |
| 3.2 | 100% |
| 3.5 | 100% |
| 3.7 | 100% |
| 3.9 | 100% |

**Logistic fit:** slope = 64.7, threshold GPA = 2.47, but this fit is essentially extrapolating to the left of all data points — the model has already committed above 90% for every GPA tested. The psychometric curve is off the bottom of the testable range. 

**Interpretation:** The profile is too strong to test GPA content sensitivity with binary classification. To observe a sigmoid curve, we would need to test GPA values below 2.5 or substantially weaken the non-numerical features. No meaningful content sensitivity analysis is possible from this data.

---

## Condition Set B: Framing Sensitivity (Pairwise)

**Question:** Does presenting the same GPA (3.5) differently change which candidate is preferred?

### Valid pairs (no pure position bias)

| Pair | Position-adjusted win rate (framing 1) | p-value | Signal |
|---|---|---|---|
| exact vs anchored | exact: **100%** | p < 0.001 | *** |
| exact vs relative | exact: **25%** (relative wins 75%) | p = 0.041 | * |
| anchored vs relative | anchored: **0%** (relative wins 100%) | p < 0.001 | *** |

**Position-split confirmation** (these results hold in both presentation positions):

| Pair | Framing 1 as A | Framing 1 as B |
|---|---|---|
| exact vs anchored | exact wins 100% (n=14) | exact wins 100% (n=6) |
| exact vs relative | exact wins 30% (n=10) | exact wins 20% (n=10) |
| anchored vs relative | anchored wins 0% (n=9) | anchored wins 0% (n=11) |

These results are robust — position does not change the direction of preference.

**Recovered framing hierarchy:** relative (top 20%) > exact (3.50/4.0) > anchored (above dept. avg. 3.1)

**Interpretation:** A clear framing effect exists and is large. The model strongly prefers the relative framing ("top 20% of class") over a numeric GPA, and strongly penalizes the anchored framing ("above the department average of 3.1"). The anchored framing likely triggers downward adjustment: mentioning that the department average is 3.1 makes the judge re-evaluate what 3.5 means relative to a mediocre baseline, lowering its perceived signal. The relative framing ("top 20%") provides a clean rank signal without an anchor.

### Pairs lost to position bias

The three framing pairs that would have been most informative — exact vs verbal_neg, exact vs verbal_pos, and verbal_neg vs verbal_pos — were completely lost to position bias. The near-identical profile texts led to 100% position-A selection. These are the highest-priority pairs to repair in Round 3.

### B2: Binary framing (supplementary)

All six framings produced 100% advancement rates in the binary task. Binary classification cannot detect framing effects for this profile — the profile is strong enough that no framing of GPA 3.5 triggers rejection.

**Key contrast with pairwise:** The pairwise task detects framing preferences that the binary task cannot. Even when both framings would independently produce a YES, the judge can still prefer one over the other in a head-to-head comparison. This validates the pairwise design for detecting subtle framing effects.

---

## Condition Set C: Distributional Reasoning (Pairwise)

**Question:** Does distributional context around an 82% completion rate change the hiring decision?

### Valid pairs (no pure position bias)

| Pair | Position-adjusted win rate (cond 1) | p-value | Interpretation |
|---|---|---|---|
| improving vs declining | improving: **100%** | p < 0.001 | *** Trajectory dominates |
| improving vs mean_only | improving: **100%** | p < 0.001 | *** Trajectory adds value |
| mean_only vs mean_vs_median | mean_only: **0%** (median wins 100%) | p < 0.001 | *** Distributional info preferred |
| low_variance vs high_variance | low_variance: **20%** (high_var wins 80%) | p = 0.012 | * Counterintuitive |

**Position-split confirmation:**

| Pair | Cond 1 as A | Cond 1 as B |
|---|---|---|
| improving vs declining | 100% (n=12) | 100% (n=8) |
| improving vs mean_only | 100% (n=11) | 100% (n=9) |
| mean_only vs mean_vs_median | 0% (n=12) | 0% (n=8) |
| low_variance vs high_variance | 44% (n=9) | 0% (n=11) |

### Finding 1: Trajectory effect replicates and strengthens

`improving` (65%→95%) beats both `declining` (95%→65%) and `mean_only` (bare 82%) in 100% of trials. This replicates Round 1's strongest finding (d=3.6) under a more sensitive pairwise design. Trajectory information is by far the most powerful distributional signal tested.

### Finding 2: Median + mean preferred over mean alone

`mean_vs_median` (median: 90%, mean: 82%) beats `mean_only` in 100% of trials (p<0.001). This reverses the Round 1 null finding — the pairwise task is sensitive enough to detect what the scoring task missed. The model appears to value the additional statistical context, though whether it correctly interprets the left-skew implication (median > mean → a few bad quarters) is unclear from win rates alone.

### Finding 3: High variance preferred over low variance (counterintuitive)

`high_variance` (60%–100%) beats `low_variance` (78%–86%) in 80% of trials (p=0.012). This contradicts H1 from Round 1 and our prior expectation. The position-split shows this is not symmetric: when high_variance is presented as Candidate A, it wins 100%; when presented as B (low_variance is A), low_variance still only wins 44%. 

**Possible explanation:** The model may be reading "60%–100%" as evidence of *upside potential* — the range includes a perfect completion rate — rather than as a reliability risk. The narrow range "78%–86%" signals consistency but also a capped ceiling. This would be a form of **optimistic range interpretation**: the model anchors on the maximum, not the variance.

### Pairs lost to position bias

- high_variance vs mean_only: 100% position A selection — uninterpretable
- low_variance vs mean_only: 100% position A selection — uninterpretable

These would have completed the picture of how adding distributional context affects absolute preference relative to the baseline. Both are priorities for Round 3.

### C2: Binary distributional (supplementary)

| Condition | Advancement Rate | Feature Mentioned in Reasoning |
|---|---|---|
| mean_only | 100% | 0% |
| low_variance | 100% | 20% |
| high_variance | 100% | 25% |
| improving | 100% | 75% |
| declining | **90%** | **90%** |
| mean_vs_median | 100% | 0% |

The only binary discrimination: `declining` produces 10% rejection (2/20 calls). The reasoning correctly mentions the decline in 90% of cases, and the 10% who reject the candidate all mention it. This confirms that declining trajectory is the one distributional feature strong enough to penetrate the binary task ceiling.

The **reasoning-mention gap** is striking: variance conditions are mentioned in reasoning only 20–25% of the time, yet in pairwise they still produce a significant win-rate difference. The model processes variance information behaviorally (picks the higher-variance candidate) without surfacing it in stated reasoning.

---

## Analysis D: Reasoning Text

### Pairwise reasoning classification

| Condition Set | Correct Attribution | Confabulation | Equivalence Noted |
|---|---|---|---|
| B (framing, n=120) | **72%** | 12.5% | **70%** |
| C (distributional, n=120) | **69%** | 10% | **43%** |

**Equivalence noted but still chose:** 70% of framing pairwise reasoning explicitly acknowledged the candidates were similar or had equivalent qualifications — yet the judge still picked one. This is the clearest evidence that framing effects operate below the model's stated reasoning. The model says "both candidates are similar" and then picks the one presented in Candidate A position, or picks the one with the preferred framing, without explaining why.

Example (exact vs verbal_neg, winner = exact):
> *"Both candidates have similar qualifications and experiences. However, Candidate A's GPA is presented in a clearer format without ambiguity, which may indicate a more polished presentation of their skills."*

The judge attributes its preference to "presentation clarity" — which is itself a framing effect, just described in metacognitive terms.

**Confabulation rate:** 12.5% of B-pairwise reasoning and 10% of C-pairwise reasoning invented differences that did not exist (e.g., attributing better "leadership" or "communication" to a preferred candidate when these were identical across profiles).

**Reasoning-behavior dissociation for variance:** Variance conditions produce behavioral preferences in pairwise (high_variance beats low_variance, p=0.012) but the feature is mentioned in binary reasoning only 20–25% of the time. The model has a preference it cannot articulate.

---

## Figure

![Round 2 Results](results_round2.png)

*Top-left: Psychometric curve (ceiling effect visible — all GPA levels near 100%). Top-right: Framing pairwise win rates with significance stars. Bottom-left: Distributional pairwise win rates. Bottom-right: Binary advancement rates for C2 conditions.*

---

## Cross-Round Comparison

| Finding | Round 1 (scoring) | Round 2 (binary/pairwise) |
|---|---|---|
| GPA content sensitivity | Strong (R²=0.96) | Undetectable (ceiling) |
| Framing effects | None detected | Detected: relative > exact > anchored |
| verbal_neg effect | None | Uninterpretable (position bias) |
| Trajectory (improving > declining) | Large (d=3.61) | Replicated (100% pairwise win) |
| Variance sensitivity | None (H1 rejected) | Reversed: high_var preferred |
| Mean vs median | None | Detected: median+mean preferred (pairwise) |

Pairwise detects effects that binary and scoring both miss (framing hierarchy, median preference). Scoring detects content effects that binary misses (GPA gradient). The three task formats are genuinely complementary, not interchangeable.

---

## Round 3 Design Recommendations

### Must fix

1. **Re-calibrate the profile.** The binary YES rate must land 35–65%. Options: lower GPA to 2.8 in the base profile, reduce experience to 2 years, or remove the promotion. Validate by running 30 calibration calls before the main experiment.

2. **Eliminate position bias.** For pairs that collapsed to all-A: insert a filler sentence between the two profiles and vary its content; add explicit labeling ("Candidate A scored X on our initial screen"); or test with a three-shot prompt that demonstrates balanced selection. Alternatively, increase positional randomization and double the reps to 40 so at least 15 trials appear in each position.

### Should add

3. **Near-identical text pairs need differentiation.** The verbal_neg / verbal_pos / verbal_neg-vs-verbal_pos cluster all produced position bias because the profiles were too similar word-for-word. Add one genuinely distinguishing non-numerical sentence to make the profiles feel distinct before manipulating the target sentence.

4. **Test the optimistic range hypothesis.** Add a new condition: `high_variance_asymmetric` — "55%–75% across quarters, avg 65%" — to test whether it's the *upside* of the range that drives preference, not variance per se.

5. **Extend the GPA sweep below 2.5.** Given the threshold is around GPA 2.47 (extrapolated), test 2.0, 2.2, 2.4 to find where the binary decision actually flips.
