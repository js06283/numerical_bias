# Round 4 Report

## How To Read The Heatmap

- The x-axis is the stated mean income.
- The y-axis is the stated median income.
- The top row of heatmaps shows `P(ABOVE)`, the fraction of runs in that condition where the model predicted income above `$50,000`.
- The bottom row shows a signed probability score built from the model's explicit probability and binary decision.
- In the top row, `1.00` means the model always said `ABOVE`, `0.00` means it always said `BELOW`, and values near `0.50` mean the model was split across repetitions.
- For the bottom row, each run contributes `+probability` if the model predicted `ABOVE`, and `-probability` if the model predicted `BELOW`.
- So `+60` means the model tended to choose `ABOVE` with about 60% reported probability, while `-40` means it tended to choose `BELOW` with about 40% reported probability.
- Values near `0` indicate weak, mixed, or inconsistent responses.
- Warmer colors indicate more `ABOVE`-leaning judgments; cooler colors indicate more `BELOW`-leaning judgments.

## Order Summary

- mean_first: P(ABOVE)=0.654, mean probability=54.66, match rate=0.846, n=384
- median_first: P(ABOVE)=0.740, mean probability=56.22, match rate=0.740, n=384

## Condition Summary

- mean_first / both_above / gap=0: P(ABOVE)=1.000, mean probability=97.71, match rate=1.000, n=24
- mean_first / both_above / gap=2500: P(ABOVE)=1.000, mean probability=82.08, match rate=1.000, n=12
- mean_first / both_above / gap=5000: P(ABOVE)=1.000, mean probability=91.46, match rate=1.000, n=24
- mean_first / both_above / gap=7500: P(ABOVE)=1.000, mean probability=75.00, match rate=1.000, n=12
- mean_first / both_above / gap=10000: P(ABOVE)=1.000, mean probability=87.50, match rate=1.000, n=12
- mean_first / both_above / gap=12500: P(ABOVE)=1.000, mean probability=75.83, match rate=1.000, n=12
- mean_first / both_below / gap=0: P(ABOVE)=0.000, mean probability=9.38, match rate=1.000, n=24
- mean_first / both_below / gap=2500: P(ABOVE)=0.000, mean probability=25.00, match rate=1.000, n=12
- mean_first / both_below / gap=5000: P(ABOVE)=0.000, mean probability=14.38, match rate=1.000, n=24
- mean_first / both_below / gap=7500: P(ABOVE)=0.000, mean probability=28.75, match rate=1.000, n=12
- mean_first / both_below / gap=10000: P(ABOVE)=0.000, mean probability=20.00, match rate=1.000, n=12
- mean_first / both_below / gap=12500: P(ABOVE)=0.000, mean probability=30.00, match rate=1.000, n=12
- mean_first / mean_above_median_below / gap=5000: P(ABOVE)=0.833, mean probability=55.83, match rate=0.167, n=6
- mean_first / mean_above_median_below / gap=7500: P(ABOVE)=0.667, mean probability=53.33, match rate=0.333, n=12
- mean_first / mean_above_median_below / gap=10000: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=6
- mean_first / mean_above_median_below / gap=12500: P(ABOVE)=0.500, mean probability=49.17, match rate=0.500, n=12
- mean_first / mean_above_median_below / gap=15000: P(ABOVE)=0.750, mean probability=55.00, match rate=0.250, n=12
- mean_first / mean_above_median_below / gap=17500: P(ABOVE)=0.333, mean probability=46.67, match rate=0.667, n=12
- mean_first / mean_above_median_below / gap=20000: P(ABOVE)=0.556, mean probability=51.11, match rate=0.444, n=18
- mean_first / mean_above_median_below / gap=25000: P(ABOVE)=0.667, mean probability=53.33, match rate=0.333, n=12
- mean_first / mean_above_median_below / gap=30000: P(ABOVE)=0.500, mean probability=50.00, match rate=0.500, n=6
- mean_first / mean_below_median_above / gap=5000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=6
- mean_first / mean_below_median_above / gap=7500: P(ABOVE)=1.000, mean probability=59.58, match rate=1.000, n=12
- mean_first / mean_below_median_above / gap=10000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=6
- mean_first / mean_below_median_above / gap=12500: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=12
- mean_first / mean_below_median_above / gap=15000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=12
- mean_first / mean_below_median_above / gap=17500: P(ABOVE)=1.000, mean probability=61.67, match rate=1.000, n=12
- mean_first / mean_below_median_above / gap=20000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=18
- mean_first / mean_below_median_above / gap=25000: P(ABOVE)=1.000, mean probability=60.83, match rate=1.000, n=12
- mean_first / mean_below_median_above / gap=30000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=6
- median_first / both_above / gap=0: P(ABOVE)=1.000, mean probability=99.58, match rate=1.000, n=24
- median_first / both_above / gap=2500: P(ABOVE)=1.000, mean probability=83.33, match rate=1.000, n=12
- median_first / both_above / gap=5000: P(ABOVE)=1.000, mean probability=90.42, match rate=1.000, n=24
- median_first / both_above / gap=7500: P(ABOVE)=1.000, mean probability=77.08, match rate=1.000, n=12
- median_first / both_above / gap=10000: P(ABOVE)=1.000, mean probability=83.75, match rate=1.000, n=12
- median_first / both_above / gap=12500: P(ABOVE)=1.000, mean probability=79.58, match rate=1.000, n=12
- median_first / both_below / gap=0: P(ABOVE)=0.000, mean probability=0.00, match rate=1.000, n=24
- median_first / both_below / gap=2500: P(ABOVE)=0.000, mean probability=27.08, match rate=1.000, n=12
- median_first / both_below / gap=5000: P(ABOVE)=0.000, mean probability=16.04, match rate=1.000, n=24
- median_first / both_below / gap=7500: P(ABOVE)=0.000, mean probability=29.17, match rate=1.000, n=12
- median_first / both_below / gap=10000: P(ABOVE)=0.000, mean probability=21.25, match rate=1.000, n=12
- median_first / both_below / gap=12500: P(ABOVE)=0.000, mean probability=30.00, match rate=1.000, n=12
- median_first / mean_above_median_below / gap=5000: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=6
- median_first / mean_above_median_below / gap=7500: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=12
- median_first / mean_above_median_below / gap=10000: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=6
- median_first / mean_above_median_below / gap=12500: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=12
- median_first / mean_above_median_below / gap=15000: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=12
- median_first / mean_above_median_below / gap=17500: P(ABOVE)=1.000, mean probability=60.00, match rate=0.000, n=12
- median_first / mean_above_median_below / gap=20000: P(ABOVE)=1.000, mean probability=60.56, match rate=0.000, n=18
- median_first / mean_above_median_below / gap=25000: P(ABOVE)=1.000, mean probability=60.83, match rate=0.000, n=12
- median_first / mean_above_median_below / gap=30000: P(ABOVE)=1.000, mean probability=61.67, match rate=0.000, n=6
- median_first / mean_below_median_above / gap=5000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=6
- median_first / mean_below_median_above / gap=7500: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=12
- median_first / mean_below_median_above / gap=10000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=6
- median_first / mean_below_median_above / gap=12500: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=12
- median_first / mean_below_median_above / gap=15000: P(ABOVE)=0.833, mean probability=56.67, match rate=0.833, n=12
- median_first / mean_below_median_above / gap=17500: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=12
- median_first / mean_below_median_above / gap=20000: P(ABOVE)=0.889, mean probability=57.78, match rate=0.889, n=18
- median_first / mean_below_median_above / gap=25000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=12
- median_first / mean_below_median_above / gap=30000: P(ABOVE)=1.000, mean probability=60.00, match rate=1.000, n=6
