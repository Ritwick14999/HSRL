"""D60 (post-hoc presentation analyses, no training): the exact sign test, agreement with a pathologist panel, the
single-pathologist reference, and why a temperature cannot change the flagging AUROC. CPU only."""
from pathlib import Path

import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from analysis.posthoc_stats import panel_agreement, pathologist_agreement, sign_p

ROOT = Path(__file__).resolve().parents[1]


def test_sign_test_values_quoted_in_the_deck():
    assert sign_p([1] * 10) == pytest.approx(2 / 2 ** 10)                    # 10 of 10: 0.002
    assert sign_p([1] * 9 + [-1]) == pytest.approx(22 / 2 ** 10)             # 9 of 10: 0.021
    assert sign_p([1] * 5) == pytest.approx(2 / 2 ** 5)                      # 5 of 5: 0.0625, the smallest with 5 draws
    assert sign_p([1] * 7 + [-1] * 3) == pytest.approx(352 / 2 ** 10)        # 7 of 10: 0.344
    assert sign_p([1] * 8 + [-1] * 2) == pytest.approx(112 / 2 ** 10)        # 8 of 10: 0.109
    assert sign_p([1, 1, 0, 0]) == sign_p([1, 1])                            # ties are dropped
    assert sign_p([0, 0]) == 1.0


def test_panel_agreement_by_hand():
    # k = 4 of 7 say SSA, model says SSA. Left-out reader is SSA (prob 4/7): the other six split 3-3, a tie, counts 0.5.
    # Left-out reader is HP (prob 3/7): the other six are 4-2 SSA, the model agrees. 4/7 * 0.5 + 3/7 * 1 = 5/7.
    assert panel_agreement([4], [1]) == pytest.approx(5 / 7)
    assert panel_agreement([4], [0]) == pytest.approx(4 / 7 * 0.5)
    assert panel_agreement([7, 0], [1, 0]) == 1.0
    assert panel_agreement([7, 0], [0, 1]) == 0.0
    # the left-out pathologist's own vote: tie half when they are SSA, disagreement when they are the HP minority
    assert pathologist_agreement([4]) == pytest.approx(4 / 7 * 0.5)
    assert pathologist_agreement([7, 0]) == 1.0


@pytest.mark.skipif(not (ROOT / "data" / "mhist" / "annotations.csv").exists(), reason="MHIST data not present")
def test_single_pathologist_reference_on_the_official_test_set():
    from analysis.posthoc_stats import mhist_test_votes
    k = mhist_test_votes()["k"].to_numpy()
    assert len(k) == 977
    assert 100 * pathologist_agreement(k) == pytest.approx(78.125, abs=1e-3)   # REPORT §12.17: 78.1%


def test_flag_auroc_does_not_change_under_temperature():
    rng = np.random.default_rng(0)
    z = rng.normal(0, 3, 500)                                                   # logits
    disputed = (np.abs(z) + rng.normal(0, 2, 500) < 2).astype(int)            # disputed images tend to have small |z|
    aucs = []
    for T in (1.0, 2.0, 4.0, 8.0):
        p = 1 / (1 + np.exp(-z / T))
        conf = np.maximum(p, 1 - p)
        aucs.append(roc_auc_score(disputed, -conf))
    assert max(aucs) - min(aucs) < 1e-12                                        # confidence is monotone in |z| for any T > 0
