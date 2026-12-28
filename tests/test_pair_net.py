"""The small network. Needs requirements-research.txt, so a light install skips it."""
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import pair_net


def test_fast_scoring_equals_the_network_itself():
    torch.manual_seed(0)
    net = pair_net.PairNet(8)
    q, d = np.random.default_rng(0).normal(size=(2, 8)).astype("f4"), np.random.default_rng(1).normal(size=(5, 8)).astype("f4")
    slow = net(torch.from_numpy(q).unsqueeze(1), torch.from_numpy(d).unsqueeze(0)).detach().numpy()
    assert np.allclose(pair_net.pair_scores(net, q, d), slow, atol=1e-6)
