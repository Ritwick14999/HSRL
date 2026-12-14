# Aggregate over results/mhist, results/mhist_ext, results/mhist_d10, results/mhist_sampling

Runs: 50; folds [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]; seeds [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]. Test = held-out slides of each fold, non-tie patches. mean ± std over all (fold, seed) runs. 'final' = after Stage III (HSRL variants) or end of training (supervised); 'before_stage3' = after Stage II.

## 1. Final test metrics (mean ± std over runs)

| config | runs | acc | bal_acc | macro_f1 | auroc | brier | acc_unanimous | acc_split |
|---|---|---|---|---|---|---|---|---|
| hsrl_soft | 10 | 0.772 ± 0.021 | 0.768 ± 0.026 | 0.760 ± 0.022 | 0.855 ± 0.019 | 0.163 ± 0.014 | 0.878 ± 0.030 | 0.720 ± 0.025 |
| interval | 10 | 0.788 ± 0.014 | 0.780 ± 0.017 | 0.775 ± 0.014 | 0.866 ± 0.011 | 0.155 ± 0.009 | 0.893 ± 0.020 | 0.736 ± 0.020 |
| supported | 10 | 0.785 ± 0.016 | 0.778 ± 0.016 | 0.773 ± 0.016 | 0.861 ± 0.013 | 0.156 ± 0.011 | 0.888 ± 0.021 | 0.733 ± 0.021 |
| sampled | 10 | 0.772 ± 0.022 | 0.765 ± 0.026 | 0.758 ± 0.023 | 0.852 ± 0.025 | 0.161 ± 0.015 | 0.880 ± 0.028 | 0.718 ± 0.029 |
| sampled_interval | 10 | 0.791 ± 0.015 | 0.783 ± 0.018 | 0.778 ± 0.015 | 0.869 ± 0.012 | 0.152 ± 0.008 | 0.891 ± 0.021 | 0.741 ± 0.020 |

### Per fold (mean ± std over seeds)

| config | fold | seeds | acc | bal_acc | auroc | acc_split |
|---|---|---|---|---|---|---|
| hsrl_soft | 0 | 1 | 0.779 | 0.792 | 0.876 | 0.705 |
| hsrl_soft | 1 | 1 | 0.802 | 0.802 | 0.880 | 0.745 |
| hsrl_soft | 2 | 1 | 0.756 | 0.757 | 0.847 | 0.708 |
| hsrl_soft | 3 | 1 | 0.727 | 0.731 | 0.828 | 0.662 |
| hsrl_soft | 4 | 1 | 0.786 | 0.774 | 0.860 | 0.743 |
| interval | 0 | 1 | 0.778 | 0.791 | 0.875 | 0.705 |
| supported | 0 | 1 | 0.775 | 0.790 | 0.868 | 0.702 |
| interval | 1 | 1 | 0.800 | 0.788 | 0.878 | 0.749 |
| supported | 1 | 1 | 0.813 | 0.804 | 0.882 | 0.757 |
| interval | 2 | 1 | 0.784 | 0.786 | 0.868 | 0.728 |
| supported | 2 | 1 | 0.783 | 0.777 | 0.862 | 0.736 |
| interval | 3 | 1 | 0.776 | 0.763 | 0.848 | 0.722 |
| supported | 3 | 1 | 0.758 | 0.748 | 0.840 | 0.700 |
| interval | 4 | 1 | 0.792 | 0.772 | 0.868 | 0.751 |
| supported | 4 | 1 | 0.778 | 0.762 | 0.854 | 0.734 |
| hsrl_soft | 5 | 1 | 0.782 | 0.788 | 0.873 | 0.731 |
| interval | 5 | 1 | 0.805 | 0.797 | 0.880 | 0.752 |
| supported | 5 | 1 | 0.796 | 0.790 | 0.876 | 0.751 |
| hsrl_soft | 6 | 1 | 0.766 | 0.776 | 0.857 | 0.708 |
| interval | 6 | 1 | 0.762 | 0.762 | 0.859 | 0.708 |
| supported | 6 | 1 | 0.794 | 0.788 | 0.867 | 0.746 |
| hsrl_soft | 7 | 1 | 0.785 | 0.784 | 0.861 | 0.739 |
| interval | 7 | 1 | 0.808 | 0.806 | 0.874 | 0.758 |
| supported | 7 | 1 | 0.785 | 0.775 | 0.861 | 0.745 |
| hsrl_soft | 8 | 1 | 0.776 | 0.742 | 0.846 | 0.729 |
| interval | 8 | 1 | 0.790 | 0.753 | 0.853 | 0.752 |
| supported | 8 | 1 | 0.795 | 0.781 | 0.853 | 0.749 |
| hsrl_soft | 9 | 1 | 0.761 | 0.733 | 0.826 | 0.729 |
| interval | 9 | 1 | 0.782 | 0.777 | 0.860 | 0.734 |
| supported | 9 | 1 | 0.769 | 0.766 | 0.847 | 0.716 |
| sampled | 0 | 1 | 0.754 | 0.775 | 0.869 | 0.671 |
| sampled_interval | 0 | 1 | 0.778 | 0.791 | 0.876 | 0.706 |
| sampled | 1 | 1 | 0.813 | 0.816 | 0.888 | 0.755 |
| sampled_interval | 1 | 1 | 0.803 | 0.799 | 0.881 | 0.757 |
| sampled | 2 | 1 | 0.783 | 0.770 | 0.864 | 0.736 |
| sampled_interval | 2 | 1 | 0.790 | 0.793 | 0.876 | 0.739 |
| sampled | 3 | 1 | 0.732 | 0.724 | 0.802 | 0.674 |
| sampled_interval | 3 | 1 | 0.783 | 0.771 | 0.858 | 0.728 |
| sampled | 4 | 1 | 0.790 | 0.771 | 0.848 | 0.751 |
| sampled_interval | 4 | 1 | 0.808 | 0.791 | 0.872 | 0.766 |
| sampled | 5 | 1 | 0.778 | 0.748 | 0.867 | 0.739 |
| sampled_interval | 5 | 1 | 0.816 | 0.815 | 0.889 | 0.761 |
| sampled | 6 | 1 | 0.762 | 0.773 | 0.855 | 0.703 |
| sampled_interval | 6 | 1 | 0.768 | 0.763 | 0.854 | 0.717 |
| sampled | 7 | 1 | 0.770 | 0.779 | 0.865 | 0.719 |
| sampled_interval | 7 | 1 | 0.783 | 0.782 | 0.869 | 0.736 |
| sampled | 8 | 1 | 0.775 | 0.756 | 0.842 | 0.719 |
| sampled_interval | 8 | 1 | 0.793 | 0.762 | 0.855 | 0.757 |
| sampled | 9 | 1 | 0.758 | 0.734 | 0.824 | 0.714 |
| sampled_interval | 9 | 1 | 0.784 | 0.760 | 0.858 | 0.743 |

## 2. Paired differences (same fold and seed)

CI = t-interval over all pairs. These pairs are not independent (3 folds, so 3 test-slide sets), so the per-fold means and the number of folds agreeing in sign are the conservative view.

| comparison | subset | metric | n_pairs | mean_diff | std | ci95_lo | ci95_hi | a_better | per_fold_mean | folds_same_sign |
|---|---|---|---|---|---|---|---|---|---|---|
| sampled − hsrl_soft | overall | acc | 10 | -0.001 | 0.014 | -0.010 | 0.009 | 4/10 | f0:-0.025 / f1:+0.010 / f2:+0.027 / f3:+0.005 / f4:+0.004 / f5:-0.004 / f6:-0.003 / f7:-0.015 / f8:-0.001 / f9:-0.003 | 6 |
| sampled − hsrl_soft | overall | bal_acc | 10 | -0.003 | 0.017 | -0.015 | 0.009 | 4/10 | f0:-0.017 / f1:+0.014 / f2:+0.013 / f3:-0.007 / f4:-0.004 / f5:-0.040 / f6:-0.003 / f7:-0.005 / f8:+0.015 / f9:+0.002 | 6 |
| sampled − hsrl_soft | overall | auroc | 10 | -0.003 | 0.011 | -0.011 | 0.005 | 3/10 | f0:-0.007 / f1:+0.008 / f2:+0.017 / f3:-0.026 / f4:-0.012 / f5:-0.006 / f6:-0.003 / f7:+0.004 / f8:-0.004 / f9:-0.002 | 7 |
| sampled − hsrl_soft | overall | brier | 10 | -0.001 | 0.011 | -0.009 | 0.007 | 5/10 | f0:+0.016 / f1:-0.006 / f2:-0.026 / f3:+0.007 / f4:+0.003 / f5:-0.010 / f6:-0.001 / f7:+0.004 / f8:+0.002 / f9:-0.001 | 5 |
| sampled − hsrl_soft | split_vote | acc | 10 | -0.002 | 0.018 | -0.015 | 0.011 | 5/10 | f0:-0.034 / f1:+0.011 / f2:+0.028 / f3:+0.012 / f4:+0.008 / f5:+0.008 / f6:-0.005 / f7:-0.020 / f8:-0.011 / f9:-0.015 | 5 |
| sampled − supported | overall | acc | 10 | -0.013 | 0.014 | -0.023 | -0.003 | 1/10 | f0:-0.020 / f1:+0.000 / f2:+0.000 / f3:-0.027 / f4:+0.012 / f5:-0.018 / f6:-0.032 / f7:-0.015 / f8:-0.020 / f9:-0.010 | 7 |
| sampled − supported | overall | bal_acc | 10 | -0.014 | 0.018 | -0.026 | -0.001 | 3/10 | f0:-0.015 / f1:+0.013 / f2:-0.007 / f3:-0.024 / f4:+0.009 / f5:-0.042 / f6:-0.016 / f7:+0.004 / f8:-0.024 / f9:-0.032 | 7 |
| sampled − supported | overall | auroc | 10 | -0.009 | 0.013 | -0.018 | 0.001 | 4/10 | f0:+0.001 / f1:+0.006 / f2:+0.002 / f3:-0.037 / f4:-0.006 / f5:-0.009 / f6:-0.012 / f7:+0.004 / f8:-0.011 / f9:-0.023 | 6 |
| sampled − supported | overall | brier | 10 | 0.006 | 0.008 | -0.000 | 0.011 | 1/10 | f0:+0.001 / f1:+0.004 / f2:-0.006 / f3:+0.023 / f4:+0.003 / f5:+0.001 / f6:+0.017 / f7:+0.006 / f8:+0.003 / f9:+0.003 | 9 |
| sampled − supported | split_vote | acc | 10 | -0.015 | 0.019 | -0.029 | -0.002 | 1/10 | f0:-0.030 / f1:-0.002 / f2:+0.000 / f3:-0.026 / f4:+0.017 / f5:-0.012 / f6:-0.043 / f7:-0.026 / f8:-0.030 / f9:-0.002 | 8 |
| sampled_interval − sampled | overall | acc | 10 | 0.019 | 0.017 | 0.007 | 0.031 | 9/10 | f0:+0.024 / f1:-0.009 / f2:+0.007 / f3:+0.051 / f4:+0.017 / f5:+0.038 / f6:+0.005 / f7:+0.013 / f8:+0.018 / f9:+0.026 | 9 |
| sampled_interval − sampled | overall | bal_acc | 10 | 0.018 | 0.025 | 0.000 | 0.036 | 8/10 | f0:+0.016 / f1:-0.018 / f2:+0.023 / f3:+0.047 / f4:+0.021 / f5:+0.067 / f6:-0.010 / f7:+0.004 / f8:+0.005 / f9:+0.026 | 8 |
| sampled_interval − sampled | overall | auroc | 10 | 0.017 | 0.018 | 0.004 | 0.030 | 8/10 | f0:+0.007 / f1:-0.007 / f2:+0.012 / f3:+0.056 / f4:+0.024 / f5:+0.022 / f6:-0.000 / f7:+0.004 / f8:+0.013 / f9:+0.034 | 8 |
| sampled_interval − sampled | overall | brier | 10 | -0.010 | 0.011 | -0.018 | -0.001 | 9/10 | f0:-0.014 / f1:+0.004 / f2:-0.000 / f3:-0.037 / f4:-0.012 / f5:-0.009 / f6:-0.005 / f7:-0.004 / f8:-0.004 / f9:-0.016 | 9 |
| sampled_interval − sampled | split_vote | acc | 10 | 0.023 | 0.016 | 0.011 | 0.035 | 10/10 | f0:+0.035 / f1:+0.002 / f2:+0.003 / f3:+0.053 / f4:+0.015 / f5:+0.023 / f6:+0.014 / f7:+0.017 / f8:+0.038 / f9:+0.029 | 10 |
| sampled_interval − interval | overall | acc | 10 | 0.003 | 0.011 | -0.005 | 0.010 | 8/10 | f0:+0.000 / f1:+0.003 / f2:+0.006 / f3:+0.007 / f4:+0.015 / f5:+0.010 / f6:+0.005 / f7:-0.025 / f8:+0.003 / f9:+0.002 | 8 |
| sampled_interval − interval | overall | bal_acc | 10 | 0.003 | 0.014 | -0.007 | 0.013 | 7/10 | f0:+0.000 / f1:+0.010 / f2:+0.008 / f3:+0.007 / f4:+0.020 / f5:+0.017 / f6:+0.001 / f7:-0.024 / f8:+0.009 / f9:-0.017 | 7 |
| sampled_interval − interval | overall | auroc | 10 | 0.003 | 0.005 | -0.001 | 0.006 | 7/10 | f0:+0.002 / f1:+0.003 / f2:+0.008 / f3:+0.010 / f4:+0.004 / f5:+0.008 / f6:-0.005 / f7:-0.005 / f8:+0.003 / f9:-0.002 | 7 |
| sampled_interval − interval | overall | brier | 10 | -0.003 | 0.005 | -0.006 | 0.000 | 7/10 | f0:-0.003 / f1:+0.001 / f2:-0.005 / f3:-0.008 / f4:-0.002 / f5:-0.007 / f6:-0.005 / f7:+0.005 / f8:+0.002 / f9:-0.009 | 7 |
| sampled_interval − interval | split_vote | acc | 10 | 0.005 | 0.010 | -0.002 | 0.013 | 9/10 | f0:+0.002 / f1:+0.008 / f2:+0.011 / f3:+0.006 / f4:+0.015 / f5:+0.009 / f6:+0.009 / f7:-0.023 / f8:+0.005 / f9:+0.009 | 9 |

## 3. Effect of Stage III (after − before, paired within run)

| comparison | subset | metric | n_pairs | mean_diff | std | ci95_lo | ci95_hi | a_better | per_fold_mean | folds_same_sign |
|---|---|---|---|---|---|---|---|---|---|---|
| hsrl_soft[final] − hsrl_soft[before_stage3] | overall | acc | 10 | 0.009 | 0.011 | 0.002 | 0.017 | 7/10 | f0:-0.001 / f1:+0.011 / f2:-0.009 / f3:-0.002 / f4:+0.016 / f5:+0.012 / f6:+0.014 / f7:+0.013 / f8:+0.009 / f9:+0.028 | 7 |
| hsrl_soft[final] − hsrl_soft[before_stage3] | overall | bal_acc | 10 | 0.030 | 0.016 | 0.018 | 0.042 | 10/10 | f0:+0.003 / f1:+0.037 / f2:+0.016 / f3:+0.017 / f4:+0.041 / f5:+0.044 / f6:+0.039 / f7:+0.044 / f8:+0.012 / f9:+0.047 | 10 |
| hsrl_soft[final] − hsrl_soft[before_stage3] | overall | auroc | 10 | 0.020 | 0.008 | 0.014 | 0.026 | 10/10 | f0:+0.013 / f1:+0.020 / f2:+0.012 / f3:+0.030 / f4:+0.020 / f5:+0.032 / f6:+0.028 / f7:+0.015 / f8:+0.008 / f9:+0.022 | 10 |
| hsrl_soft[final] − hsrl_soft[before_stage3] | unanimous | acc | 10 | 0.023 | 0.014 | 0.013 | 0.033 | 10/10 | f0:+0.015 / f1:+0.034 / f2:+0.009 / f3:+0.003 / f4:+0.025 / f5:+0.028 / f6:+0.022 / f7:+0.034 / f8:+0.009 / f9:+0.049 | 10 |
| hsrl_soft[final] − hsrl_soft[before_stage3] | split_vote | acc | 10 | 0.002 | 0.011 | -0.005 | 0.010 | 6/10 | f0:-0.009 / f1:+0.000 / f2:-0.018 / f3:-0.005 / f4:+0.012 / f5:+0.005 / f6:+0.011 / f7:+0.003 / f8:+0.009 / f9:+0.017 | 6 |

### Every run: before (pre) / after (post) Stage III

| run | pre_acc | pre_bal_acc | pre_split_vote_acc | pre_unanimous_acc | post_acc | post_bal_acc | post_split_vote_acc | post_unanimous_acc |
|---|---|---|---|---|---|---|---|---|
| f0s0_hsrl_soft | 0.780 | 0.789 | 0.714 | 0.913 | 0.779 | 0.792 | 0.705 | 0.929 |
| f1s1_hsrl_soft | 0.791 | 0.766 | 0.745 | 0.885 | 0.802 | 0.802 | 0.745 | 0.919 |
| f2s2_hsrl_soft | 0.766 | 0.742 | 0.726 | 0.845 | 0.756 | 0.757 | 0.708 | 0.855 |
| f3s3_hsrl_soft | 0.729 | 0.714 | 0.667 | 0.855 | 0.727 | 0.731 | 0.662 | 0.858 |
| f4s4_hsrl_soft | 0.770 | 0.733 | 0.731 | 0.848 | 0.786 | 0.774 | 0.743 | 0.873 |
| f5s5_hsrl_soft | 0.770 | 0.744 | 0.726 | 0.858 | 0.782 | 0.788 | 0.731 | 0.885 |
| f6s6_hsrl_soft | 0.751 | 0.737 | 0.697 | 0.861 | 0.766 | 0.776 | 0.708 | 0.882 |
| f7s7_hsrl_soft | 0.772 | 0.740 | 0.736 | 0.845 | 0.785 | 0.784 | 0.739 | 0.879 |
| f8s8_hsrl_soft | 0.767 | 0.730 | 0.720 | 0.861 | 0.776 | 0.742 | 0.729 | 0.870 |
| f9s9_hsrl_soft | 0.734 | 0.686 | 0.713 | 0.777 | 0.761 | 0.733 | 0.729 | 0.827 |

## 4. Stage III pseudo-labels (vs hidden majority labels)

| config | runs | coverage | precision | prec_unanimous | prec_split | min_coverage |
|---|---|---|---|---|---|---|
| hsrl_soft | 10 | 0.293 ± 0.034 | 0.977 ± 0.007 | 0.996 ± 0.004 | 0.960 ± 0.012 | 0.252 |
| interval | 10 | 0.416 ± 0.037 | 0.967 ± 0.007 | 0.995 ± 0.003 | 0.942 ± 0.014 | 0.363 |
| supported | 10 | 0.314 ± 0.024 | 0.978 ± 0.008 | 0.995 ± 0.005 | 0.962 ± 0.012 | 0.275 |
| sampled | 10 | 0.274 ± 0.038 | 0.980 ± 0.006 | 0.997 ± 0.003 | 0.963 ± 0.012 | 0.210 |
| sampled_interval | 10 | 0.423 ± 0.035 | 0.967 ± 0.008 | 0.995 ± 0.004 | 0.942 ± 0.014 | 0.384 |

## 5. Stage I collapse monitoring (collapse: spread < 0.1·s0; escape: later spread > 0.5·s0)

| config | runs | stage1_epochs | collapsed | escaped | escape_epoch | spread_min | spread_final | knn5_bal_acc_final | t1/t2/t3_active_final |
|---|---|---|---|---|---|---|---|---|---|
| hsrl_soft | 10 | 30 | 2/10 | 2/10 | 29 27 | 0.134 ± 0.043 | 1.507 ± 0.289 | 0.769 ± 0.049 | 0.29/0.36/0.06 |
| interval | 10 | 30 | 0/10 | 0/10 | - | 1.578 ± 0.048 | 1.713 ± 0.064 | 0.779 ± 0.036 | 0.36/0.36/0.11 |
| supported | 10 | 30 | 0/10 | 0/10 | - | 0.228 ± 0.063 | 1.626 ± 0.095 | 0.760 ± 0.046 | 0.06/0.03/0.01 |
| sampled | 10 | 30 | 0/10 | 0/10 | - | 0.218 ± 0.073 | 1.610 ± 0.080 | 0.765 ± 0.046 | 0.17/0.39/0.02 |
| sampled_interval | 10 | 30 | 0/10 | 0/10 | - | 1.555 ± 0.046 | 1.711 ± 0.075 | 0.771 ± 0.042 | 0.19/0.46/0.04 |

Per run:

| run | spread_init | spread_min | epoch_min | collapse_epoch | escape_epoch | spread_final | knn5_bal_acc_final |
|---|---|---|---|---|---|---|---|
| f0s0_hsrl_soft | 0.903 | 0.196 | 8 | nan | nan | 1.697 | 0.826 |
| f1s1_hsrl_soft | 0.882 | 0.170 | 11 | nan | nan | 1.773 | 0.832 |
| f2s2_hsrl_soft | 0.768 | 0.131 | 9 | nan | nan | 1.503 | 0.681 |
| f3s3_hsrl_soft | 0.946 | 0.081 | 19 | 13.000 | 29.000 | 0.792 | 0.724 |
| f4s4_hsrl_soft | 0.998 | 0.153 | 12 | nan | nan | 1.500 | 0.756 |
| f0s0_interval | 0.903 | 1.537 | 0 | nan | nan | 1.735 | 0.788 |
| f0s0_supported | 0.903 | 0.296 | 5 | nan | nan | 1.738 | 0.851 |
| f1s1_interval | 0.882 | 1.588 | 28 | nan | nan | 1.716 | 0.852 |
| f1s1_supported | 0.882 | 0.277 | 6 | nan | nan | 1.769 | 0.800 |
| f2s2_interval | 0.768 | 1.659 | 0 | nan | nan | 1.765 | 0.721 |
| f2s2_supported | 0.768 | 0.243 | 5 | nan | nan | 1.593 | 0.705 |
| f3s3_interval | 0.946 | 1.567 | 18 | nan | nan | 1.752 | 0.793 |
| f3s3_supported | 0.946 | 0.176 | 10 | nan | nan | 1.697 | 0.734 |
| f4s4_interval | 0.998 | 1.545 | 0 | nan | nan | 1.679 | 0.771 |
| f4s4_supported | 0.998 | 0.328 | 5 | nan | nan | 1.591 | 0.755 |
| f5s5_hsrl_soft | 0.883 | 0.107 | 14 | nan | nan | 1.684 | 0.752 |
| f5s5_interval | 0.883 | 1.608 | 17 | nan | nan | 1.639 | 0.776 |
| f5s5_supported | 0.883 | 0.152 | 10 | nan | nan | 1.679 | 0.780 |
| f6s6_hsrl_soft | 0.788 | 0.145 | 10 | nan | nan | 1.727 | 0.818 |
| f6s6_interval | 0.788 | 1.612 | 0 | nan | nan | 1.796 | 0.790 |
| f6s6_supported | 0.788 | 0.220 | 7 | nan | nan | 1.477 | 0.715 |
| f7s7_hsrl_soft | 0.784 | 0.187 | 8 | nan | nan | 1.492 | 0.752 |
| f7s7_interval | 0.784 | 1.487 | 19 | nan | nan | 1.606 | 0.798 |
| f7s7_supported | 0.784 | 0.255 | 6 | nan | nan | 1.626 | 0.796 |
| f8s8_hsrl_soft | 0.867 | 0.096 | 16 | nan | nan | 1.606 | 0.799 |
| f8s8_interval | 0.867 | 1.576 | 24 | nan | nan | 1.779 | 0.732 |
| f8s8_supported | 0.867 | 0.188 | 8 | nan | nan | 1.570 | 0.739 |
| f9s9_hsrl_soft | 0.861 | 0.076 | 17 | 13.000 | 27.000 | 1.295 | 0.747 |
| f9s9_interval | 0.861 | 1.605 | 0 | nan | nan | 1.665 | 0.774 |
| f9s9_supported | 0.861 | 0.141 | 10 | nan | nan | 1.516 | 0.721 |
| f0s0_sampled | 0.903 | 0.309 | 6 | nan | nan | 1.748 | 0.780 |
| f0s0_sampled_interval | 0.903 | 1.544 | 0 | nan | nan | 1.844 | 0.827 |
| f1s1_sampled | 0.882 | 0.247 | 8 | nan | nan | 1.679 | 0.823 |
| f1s1_sampled_interval | 0.882 | 1.638 | 21 | nan | nan | 1.779 | 0.837 |
| f2s2_sampled | 0.768 | 0.194 | 8 | nan | nan | 1.700 | 0.744 |
| f2s2_sampled_interval | 0.768 | 1.535 | 19 | nan | nan | 1.614 | 0.685 |
| f3s3_sampled | 0.946 | 0.154 | 12 | nan | nan | 1.502 | 0.683 |
| f3s3_sampled_interval | 0.946 | 1.501 | 19 | nan | nan | 1.734 | 0.756 |
| f4s4_sampled | 0.998 | 0.310 | 7 | nan | nan | 1.593 | 0.734 |
| f4s4_sampled_interval | 0.998 | 1.545 | 0 | nan | nan | 1.718 | 0.775 |
| f5s5_sampled | 0.883 | 0.154 | 11 | nan | nan | 1.642 | 0.807 |
| f5s5_sampled_interval | 0.883 | 1.547 | 17 | nan | nan | 1.619 | 0.771 |
| f6s6_sampled | 0.788 | 0.235 | 8 | nan | nan | 1.530 | 0.790 |
| f6s6_sampled_interval | 0.788 | 1.613 | 0 | nan | nan | 1.656 | 0.758 |
| f7s7_sampled | 0.784 | 0.307 | 6 | nan | nan | 1.537 | 0.795 |
| f7s7_sampled_interval | 0.784 | 1.494 | 19 | nan | nan | 1.651 | 0.753 |
| f8s8_sampled | 0.867 | 0.156 | 11 | nan | nan | 1.579 | 0.707 |
| f8s8_sampled_interval | 0.867 | 1.545 | 18 | nan | nan | 1.730 | 0.769 |
| f9s9_sampled | 0.861 | 0.119 | 15 | nan | nan | 1.584 | 0.784 |
| f9s9_sampled_interval | 0.861 | 1.590 | 27 | nan | nan | 1.762 | 0.780 |
