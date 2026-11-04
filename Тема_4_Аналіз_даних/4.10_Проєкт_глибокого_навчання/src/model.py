"""MLP на PyTorch і відтворюваний цикл навчання з early stopping."""
import copy
import random
import time

import numpy as np
import torch
from torch import nn

from src.evaluate import scores


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)


class MLP(nn.Module):
    def __init__(self, n_in: int, hidden: list, n_out: int = 3, dropout: float = 0.0):
        super().__init__()
        layers, prev = [], n_in
        for h in hidden:
            layers += [nn.Linear(prev, h), nn.ReLU()]
            if dropout:
                layers.append(nn.Dropout(dropout))
            prev = h
        layers.append(nn.Linear(prev, n_out))
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)


def predict(model, X):
    model.eval()
    with torch.no_grad():
        return model(torch.from_numpy(X)).argmax(1).numpy()


def predict_proba(model, X):
    model.eval()
    with torch.no_grad():
        return torch.softmax(model(torch.from_numpy(X)), 1).numpy()


def train_mlp(data, run: dict, training: dict, seed: int, patience: int = 15):
    """Навчає MLP; повертає (модель, історію, кількість епох, секунди).

    Validation використовується для early stopping і вибору run; test тут не використовується.
    """
    set_seed(seed)
    model = MLP(data.X_train.shape[1], run["hidden"], dropout=run["dropout"])
    opt = torch.optim.Adam(model.parameters(), lr=training["lr"], weight_decay=run["weight_decay"])
    loss_fn = nn.CrossEntropyLoss()

    Xtr, ytr = torch.from_numpy(data.X_train), torch.from_numpy(data.y_train).long()
    Xva, yva = torch.from_numpy(data.X_val), torch.from_numpy(data.y_val).long()
    gen = torch.Generator().manual_seed(seed)

    history = {"train_loss": [], "val_loss": [], "train_f1": [], "val_f1": []}
    best_state, best_val, bad_epochs, best_epoch = None, float("inf"), 0, 0
    t0 = time.time()
    for epoch in range(training["max_epochs"]):
        model.train()
        perm = torch.randperm(len(Xtr), generator=gen)
        for i in range(0, len(Xtr), training["batch_size"]):
            idx = perm[i:i + training["batch_size"]]
            opt.zero_grad()
            loss = loss_fn(model(Xtr[idx]), ytr[idx])
            loss.backward()
            opt.step()

        model.eval()
        with torch.no_grad():
            tr_loss = loss_fn(model(Xtr), ytr).item()
            va_loss = loss_fn(model(Xva), yva).item()
        history["train_loss"].append(tr_loss)
        history["val_loss"].append(va_loss)
        history["train_f1"].append(scores(data.y_train, predict(model, data.X_train))["macro_f1"])
        history["val_f1"].append(scores(data.y_val, predict(model, data.X_val))["macro_f1"])

        if va_loss < best_val - 1e-4:
            best_val, bad_epochs, best_epoch = va_loss, 0, epoch
            best_state = copy.deepcopy(model.state_dict())
        else:
            bad_epochs += 1
        if run["early_stopping"] and bad_epochs >= patience:
            break

    if run["early_stopping"] and best_state is not None:
        model.load_state_dict(best_state)  # повертаємо найкращу за validation епоху
    epochs_used = best_epoch + 1 if run["early_stopping"] else training["max_epochs"]
    return model, history, epochs_used, time.time() - t0
