# Leader-as-proxy robustness under link impairments

Dynamic missions, Leader-as-proxy (both chattering rules), R_L 500, R_f 150, seeds 1-50. Conditions: unpredictable delay d ~ U{0..D} per link and tick with the order kept on each link (jitterD); independent loss on every link incl. leader links (lossP); Gilbert-Elliott intermittent links, mean outage 10 ticks, P% average loss (burstP). Ratios are per-seed means relative to the same seed under `none`, with paired 95% t-intervals; time uses seeds completed under both.

## Hungarian

| condition | impairment | completed | travel | time (completed) | dup fraction | chattering runs (crossings) | travel / none | time / none |
|---|---|---|---|---|---|---|---|---|
| none | no impairment | 50/50 | 3726 | 1955 | 0.883 | 0 (0) | -- | -- |
| jitter3 | delay U{0..3} | 50/50 | 3752 | 1960 | 0.859 | 0 (0) | 1.007 [0.999, 1.014] | 1.002 [1.001, 1.004] |
| jitter5 | delay U{0..5} | 50/50 | 3713 | 1990 | 0.833 | 0 (0) | 0.997 [0.989, 1.005] | 1.014 [0.992, 1.036] |
| jitter10 | delay U{0..10} | 50/50 | 3747 | 1985 | 0.850 | 0 (0) | 1.005 [0.997, 1.014] | 1.012 [0.988, 1.035] |
| loss10 | loss 10% | 50/50 | 3826 | 1984 | 0.896 | 0 (0) | 1.026 [1.013, 1.040] | 1.011 [0.989, 1.032] |
| loss20 | loss 20% | 50/50 | 3872 | 1957 | 0.936 | 0 (0) | 1.039 [1.021, 1.056] | 1.000 [0.999, 1.002] |
| loss30 | loss 30% | 50/50 | 3947 | 1957 | 0.965 | 0 (0) | 1.059 [1.039, 1.078] | 1.000 [0.999, 1.002] |
| burst10 | burst, 10% avg loss | 50/50 | 3982 | 1967 | 0.938 | 1 (9) | 1.069 [1.049, 1.089] | 1.006 [0.994, 1.018] |
| burst20 | burst, 20% avg loss | 50/50 | 4179 | 1968 | 0.973 | 1 (5) | 1.121 [1.096, 1.146] | 1.007 [0.995, 1.018] |
| burst30 | burst, 30% avg loss | 50/50 | 4370 | 1984 | 0.987 | 1 (5) | 1.173 [1.143, 1.203] | 1.011 [0.990, 1.031] |

## CBBA

| condition | impairment | completed | travel | time (completed) | dup fraction | chattering runs (crossings) | travel / none | time / none |
|---|---|---|---|---|---|---|---|---|
| none | no impairment | 50/50 | 5993 | 3137 | 0.415 | 0 (0) | -- | -- |
| jitter3 | delay U{0..3} | 50/50 | 6020 | 3098 | 0.418 | 0 (0) | 1.004 [0.996, 1.012] | 0.988 [0.976, 0.999] |
| jitter5 | delay U{0..5} | 50/50 | 6018 | 3101 | 0.411 | 1 (4) | 1.004 [0.998, 1.011] | 0.990 [0.978, 1.002] |
| jitter10 | delay U{0..10} | 50/50 | 6016 | 3108 | 0.428 | 1 (5) | 1.004 [0.997, 1.011] | 0.992 [0.981, 1.004] |
| loss10 | loss 10% | 50/50 | 5998 | 3128 | 0.422 | 1 (4) | 1.001 [0.994, 1.007] | 0.998 [0.987, 1.009] |
| loss20 | loss 20% | 50/50 | 5983 | 3140 | 0.422 | 0 (0) | 0.998 [0.991, 1.006] | 1.002 [0.991, 1.014] |
| loss30 | loss 30% | 50/50 | 5981 | 3140 | 0.403 | 0 (0) | 0.997 [0.990, 1.005] | 1.001 [0.989, 1.012] |
| burst10 | burst, 10% avg loss | 50/50 | 5988 | 3119 | 0.410 | 0 (0) | 0.999 [0.994, 1.004] | 0.995 [0.984, 1.005] |
| burst20 | burst, 20% avg loss | 50/50 | 5993 | 3113 | 0.422 | 2 (40) | 1.000 [0.992, 1.007] | 0.992 [0.980, 1.005] |
| burst30 | burst, 30% avg loss | 50/50 | 6019 | 3118 | 0.428 | 1 (5) | 1.005 [0.996, 1.013] | 0.994 [0.983, 1.006] |

## GRAPE

| condition | impairment | completed | travel | time (completed) | dup fraction | chattering runs (crossings) | travel / none | time / none |
|---|---|---|---|---|---|---|---|---|
| none | no impairment | 50/50 | 6604 | 709 | 0.998 | 1 (4) | -- | -- |
| jitter3 | delay U{0..3} | 50/50 | 6723 | 720 | 0.998 | 0 (0) | 1.028 [0.993, 1.064] | 1.025 [0.993, 1.057] |
| jitter5 | delay U{0..5} | 50/50 | 6663 | 714 | 0.998 | 1 (4) | 1.014 [0.985, 1.043] | 1.012 [0.985, 1.039] |
| jitter10 | delay U{0..10} | 50/50 | 6651 | 713 | 0.998 | 0 (0) | 1.007 [0.992, 1.023] | 1.007 [0.992, 1.021] |
| loss10 | loss 10% | 50/50 | 6647 | 712 | 0.998 | 2 (8) | 1.005 [0.990, 1.020] | 1.004 [0.989, 1.018] |
| loss20 | loss 20% | 50/50 | 6630 | 710 | 0.998 | 2 (12) | 1.004 [0.990, 1.018] | 1.002 [0.990, 1.015] |
| loss30 | loss 30% | 50/50 | 6657 | 713 | 0.998 | 2 (8) | 1.008 [0.990, 1.026] | 1.005 [0.989, 1.022] |
| burst10 | burst, 10% avg loss | 50/50 | 6630 | 710 | 0.998 | 1 (4) | 1.002 [0.995, 1.009] | 1.000 [0.993, 1.007] |
| burst20 | burst, 20% avg loss | 50/50 | 6668 | 712 | 0.998 | 2 (8) | 1.013 [0.990, 1.035] | 1.008 [0.987, 1.028] |
| burst30 | burst, 30% avg loss | 50/50 | 6650 | 709 | 0.998 | 1 (9) | 1.007 [0.995, 1.020] | 1.001 [0.989, 1.012] |

