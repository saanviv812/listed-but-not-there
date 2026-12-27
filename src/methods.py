"""The search steps that are compared. Each takes scores or vectors and gives one score per question and dataset."""
import numpy as np
import torch
from scipy.sparse import csr_matrix


def spread(scores):
    """Bring each question's scores to 0..1, so keyword and meaning scores can be mixed."""
    low, high = scores.min(1, keepdims=True), scores.max(1, keepdims=True)
    return (scores - low) / np.maximum(high - low, 1e-9)


def mix(a, b, share_a):
    return share_a * spread(a) + (1 - share_a) * spread(b)


def from_similar_questions(near, known_answers, size, neighbours=50, power=4):
    """Trained steps (a) and (c). Take the most similar training questions and add up the datasets their papers cited.
    "near" has one row per new question and one column per training question."""
    best = np.argpartition(-near, neighbours, axis=1)[:, :neighbours]
    likeness = np.maximum(np.take_along_axis(near, best, axis=1), 0)
    weight = (likeness / np.maximum(likeness.max(1, keepdims=True), 1e-9)) ** power
    rows = np.repeat(np.arange(len(near)), neighbours)
    votes = csr_matrix((weight.ravel(), (rows, best.ravel())), shape=near.shape)
    pairs = [(i, d) for i, a in enumerate(known_answers) for d in a]
    cited = csr_matrix((np.ones(len(pairs), dtype=np.float32), tuple(zip(*pairs))), shape=(len(known_answers), size))
    return (votes @ cited).toarray().astype(np.float32)


class PairNet(torch.nn.Module):
    """Trained step (b). Same shape as the paper's NN-SSC: 1536 to 256 to 256 to 1."""

    def __init__(self, width=768):
        super().__init__()
        self.question = torch.nn.Linear(width, 256)             # the first layer is split in two parts, which
        self.dataset = torch.nn.Linear(width, 256, bias=False)  # equals one layer on the joined 1536 numbers
        self.middle = torch.nn.Linear(256, 256)
        self.last = torch.nn.Linear(256, 1)

    def forward(self, q, d):
        x = torch.relu(self.question(q) + self.dataset(d))
        return torch.sigmoid(self.last(torch.relu(self.middle(x)))).squeeze(-1)


def train_pair_net(ask, answers, data, epochs, seed=42, report=None):
    """InfoNCE loss as in the paper: 10 close wrong datasets and 10 random wrong ones for each correct one."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    close = np.concatenate([np.argpartition(-(part @ data.T), 60, axis=1)[:, :60]      # in blocks, to save memory
                            for part in np.array_split(ask, len(ask) // 500 + 1)])
    pairs = np.array([(i, d) for i, a in enumerate(answers) for d in sorted(a)])
    hard = np.array([rng.permutation([d for d in close[i] if d not in answers[i]])[:10] for i, _ in pairs])
    q, d = torch.from_numpy(ask), torch.from_numpy(data)
    net = PairNet(ask.shape[1])
    step = torch.optim.Adam(net.parameters(), lr=1e-4)
    for epoch in range(epochs):
        order = rng.permutation(len(pairs))
        for part in np.array_split(order, len(order) // 144):
            wrong = np.concatenate([hard[part], rng.integers(0, len(data), (len(part), 10))], axis=1)
            options = torch.from_numpy(np.concatenate([pairs[part, 1:], wrong], axis=1))
            score = net(q[pairs[part, 0]].unsqueeze(1), d[options])
            loss = -torch.log_softmax(score, dim=1)[:, 0].mean()
            step.zero_grad()
            loss.backward()
            step.step()
        if report and (epoch + 1) % 10 == 0:
            report(epoch + 1, net)
    return net


@torch.no_grad()
def pair_scores(net, ask, data):
    d = net.dataset(torch.from_numpy(data))
    rows = [torch.sigmoid(net.last(torch.relu(net.middle(torch.relu(net.question(q) + d))))).squeeze(-1)
            for q in torch.from_numpy(ask)]
    return torch.stack(rows).numpy()
