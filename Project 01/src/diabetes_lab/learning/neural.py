"""Small tabular MLP, early stopping and deterministic mini-batches on CPU."""

import copy
import numpy as np
import torch
from torch import nn
from sklearn.base import BaseEstimator, ClassifierMixin
from ..settings import SEED


def network(width):
    return nn.Sequential(
        nn.Linear(width, 48),
        nn.ReLU(),
        nn.Dropout(0.15),
        nn.Linear(48, 24),
        nn.ReLU(),
        nn.Linear(24, 1),
    )


class TabularMLP(ClassifierMixin, BaseEstimator):
    def __init__(self, epochs=24, learning_rate=0.001, batch_size=512, seed=SEED):
        self.epochs = epochs
        self.learning_rate = learning_rate
        self.batch_size = batch_size
        self.seed = seed

    def fit(self, X, y):
        from sklearn.model_selection import train_test_split

        torch.set_num_threads(4)
        torch.manual_seed(self.seed)
        X = np.asarray(X, dtype="float32")
        y = np.asarray(y, dtype="float32")
        self.n_features_in_ = X.shape[1]
        self.classes_ = np.array([0, 1])
        tr, va = train_test_split(
            np.arange(len(y)), test_size=0.12, stratify=y, random_state=self.seed
        )
        net = network(X.shape[1])
        opt = torch.optim.AdamW(
            net.parameters(), lr=self.learning_rate, weight_decay=0.001
        )
        criterion = nn.BCEWithLogitsLoss()
        best = float("inf")
        stale = 0
        self.history_ = []
        xt = torch.from_numpy(X)
        yt = torch.from_numpy(y).view(-1, 1)
        for epoch in range(self.epochs):
            net.train()
            order = np.random.default_rng(self.seed + epoch).permutation(tr)
            for start in range(0, len(order), self.batch_size):
                batch = order[start : start + self.batch_size]
                opt.zero_grad()
                loss = criterion(net(xt[batch]), yt[batch])
                loss.backward()
                opt.step()
            net.eval()
            with torch.no_grad():
                v = float(criterion(net(xt[va]), yt[va]))
            self.history_.append({"epoch": epoch + 1, "validation_bce": v})
            if v < best - 1e-5:
                best = v
                weights = copy.deepcopy(net.state_dict())
                stale = 0
            else:
                stale += 1
            if stale >= 4:
                break
        self.weights_ = {k: v.cpu().numpy() for k, v in weights.items()}
        return self

    def predict_proba(self, X):
        torch.set_num_threads(4)
        net = network(self.n_features_in_)
        net.load_state_dict({k: torch.from_numpy(v) for k, v in self.weights_.items()})
        net.eval()
        with torch.no_grad():
            p = (
                torch.sigmoid(net(torch.as_tensor(np.asarray(X, dtype="float32"))))
                .numpy()
                .ravel()
            )
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)
