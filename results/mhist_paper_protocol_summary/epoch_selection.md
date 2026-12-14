# Epoch selection on MHIST (diagnostic, D41)

Test metrics in % (mean ± std over draws). final = end of training; best_val = epoch with the highest validation accuracy; best_test = epoch with the highest TEST accuracy (invalid selection, shown only to measure the possible inflation); inflation = best_test − final.

| config | runs | final_acc | best_val_acc | best_test_acc | inflation_acc | final_macro_f1 | best_val_macro_f1 | best_test_macro_f1 | inflation_macro_f1 |
|---|---|---|---|---|---|---|---|---|---|
| hsrl_rs | 5 | 83.766 ± 2.023 | 83.644 ± 1.966 | 84.158 ± 1.841 | 0.392 ± 0.342 | 80.766 ± 1.817 | 80.690 ± 1.938 | 80.852 ± 2.069 | 0.086 ± 0.445 |
| no_stage1_rs | 5 | 76.418 ± 1.453 | 77.174 ± 0.892 | 78.240 ± 0.899 | 1.822 ± 1.260 | 73.698 ± 0.909 | 73.602 ± 1.169 | 74.404 ± 1.592 | 0.706 ± 1.315 |
| triplet_rs | 5 | 84.094 ± 1.127 | 84.032 ± 1.147 | 84.422 ± 1.085 | 0.328 ± 0.320 | 81.670 ± 1.045 | 81.600 ± 1.003 | 81.890 ± 1.162 | 0.220 ± 0.370 |

## Per run

| run | fold | seed | cfg | n_epochs | best_test_epoch | best_val_epoch | final_acc | best_val_acc | best_test_acc | inflation_acc | final_macro_f1 | best_val_macro_f1 | best_test_macro_f1 | inflation_macro_f1 | final_bal_acc | best_val_bal_acc | best_test_bal_acc | inflation_bal_acc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| f0s0_hsrl_rs | 0 | 0 | hsrl_rs | 15 | stage3:4 | stage3:9 | 0.832 | 0.832 | 0.833 | 0.001 | 0.799 | 0.799 | 0.797 | -0.002 | 0.791 | 0.791 | 0.786 | -0.005 |
| f0s0_no_stage1_rs | 0 | 0 | no_stage1_rs | 15 | stage2:4 | stage2:4 | 0.770 | 0.780 | 0.780 | 0.010 | 0.742 | 0.744 | 0.744 | 0.002 | 0.753 | 0.743 | 0.743 | -0.009 |
| f0s0_triplet_rs | 0 | 0 | triplet_rs | 15 | stage3:9 | stage3:4 | 0.848 | 0.848 | 0.848 | 0.000 | 0.824 | 0.820 | 0.824 | 0.000 | 0.824 | 0.816 | 0.824 | 0.000 |
| f1s1_hsrl_rs | 1 | 1 | hsrl_rs | 15 | stage3:9 | stage3:7 | 0.864 | 0.860 | 0.864 | 0.000 | 0.833 | 0.833 | 0.833 | 0.000 | 0.816 | 0.824 | 0.816 | 0.000 |
| f1s1_no_stage1_rs | 1 | 1 | no_stage1_rs | 15 | stage2:4 | stage3:9 | 0.766 | 0.766 | 0.794 | 0.029 | 0.735 | 0.735 | 0.761 | 0.027 | 0.741 | 0.741 | 0.762 | 0.021 |
| f1s1_triplet_rs | 1 | 1 | triplet_rs | 15 | stage3:8 | stage3:9 | 0.848 | 0.848 | 0.855 | 0.007 | 0.819 | 0.819 | 0.827 | 0.008 | 0.813 | 0.813 | 0.820 | 0.007 |
| f2s2_hsrl_rs | 2 | 2 | hsrl_rs | 15 | stage3:6 | stage3:9 | 0.849 | 0.849 | 0.853 | 0.004 | 0.816 | 0.816 | 0.820 | 0.005 | 0.802 | 0.802 | 0.806 | 0.004 |
| f2s2_no_stage1_rs | 2 | 2 | no_stage1_rs | 15 | stage3:9 | stage3:9 | 0.782 | 0.782 | 0.782 | 0.000 | 0.749 | 0.749 | 0.749 | 0.000 | 0.750 | 0.750 | 0.750 | 0.000 |
| f2s2_triplet_rs | 2 | 2 | triplet_rs | 15 | stage2:4 | stage3:7 | 0.839 | 0.836 | 0.844 | 0.005 | 0.814 | 0.814 | 0.818 | 0.004 | 0.815 | 0.821 | 0.815 | 0.000 |
| f3s3_hsrl_rs | 3 | 3 | hsrl_rs | 15 | stage3:6 | stage3:9 | 0.834 | 0.834 | 0.842 | 0.008 | 0.807 | 0.807 | 0.813 | 0.006 | 0.806 | 0.806 | 0.806 | 0.001 |
| f3s3_no_stage1_rs | 3 | 3 | no_stage1_rs | 15 | stage2:3 | stage2:3 | 0.742 | 0.770 | 0.770 | 0.028 | 0.725 | 0.718 | 0.718 | -0.006 | 0.752 | 0.709 | 0.709 | -0.043 |
| f3s3_triplet_rs | 3 | 3 | triplet_rs | 15 | stage3:9 | stage3:9 | 0.849 | 0.849 | 0.849 | 0.000 | 0.827 | 0.827 | 0.827 | 0.000 | 0.831 | 0.831 | 0.831 | 0.000 |
| f4s4_hsrl_rs | 4 | 4 | hsrl_rs | 15 | stage2:0 | stage3:6 | 0.810 | 0.808 | 0.816 | 0.006 | 0.784 | 0.780 | 0.779 | -0.005 | 0.791 | 0.785 | 0.771 | -0.019 |
| f4s4_no_stage1_rs | 4 | 4 | no_stage1_rs | 15 | stage2:4 | stage3:9 | 0.761 | 0.761 | 0.786 | 0.025 | 0.735 | 0.735 | 0.748 | 0.013 | 0.747 | 0.747 | 0.744 | -0.002 |
| f4s4_triplet_rs | 4 | 4 | triplet_rs | 15 | stage2:0 | stage3:9 | 0.822 | 0.822 | 0.826 | 0.004 | 0.800 | 0.800 | 0.799 | -0.001 | 0.811 | 0.811 | 0.801 | -0.010 |
