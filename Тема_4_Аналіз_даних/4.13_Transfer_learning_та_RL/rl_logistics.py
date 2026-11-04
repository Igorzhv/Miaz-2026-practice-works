"""Середовище «логістичний маршрут» і агенти Q-learning / DQN для практичної 4.13 (частина 2).

Карта 10×10: база S (9,0), пункт доставки G (9,9), між ними річка (стовпець 5) з двома мостами.
Ближчий міст (8,5) у зоні загрози, дальній (1,5) безпечний, але маршрут через нього довший.
"""
import heapq
import random
from collections import deque

import numpy as np
import torch
from torch import nn

N = 10
START, GOAL = (9, 0), (9, 9)
RIVER_COL = 5
BRIDGES = {(8, RIVER_COL), (1, RIVER_COL)}
THREAT = {(r, c) for r in range(6, 10) for c in range(3, 8)} - {(r, RIVER_COL) for r in range(N)} | {(8, RIVER_COL)}
ACTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # вгору, вниз, вліво, вправо
ACTION_NAMES = ["↑", "↓", "←", "→"]


def passable(cell):
    r, c = cell
    if not (0 <= r < N and 0 <= c < N):
        return False
    return c != RIVER_COL or cell in BRIDGES


class LogisticsEnv:
    """Сітка 10×10: доставка з бази S до пункту G через річку з двома мостами.

    Нагорода: −1 за крок, −risk_penalty за вхід у зону загрози, −2 за спробу піти в непрохідну клітинку,
    +goal_reward за доставку. Епізод завершується доставкою або після max_steps.
    """

    def __init__(self, risk_penalty=15.0, goal_reward=30.0, max_steps=100, random_start=False, seed=0):
        self.risk_penalty, self.goal_reward, self.max_steps = risk_penalty, goal_reward, max_steps
        self.random_start = random_start
        self.rng = random.Random(seed)
        self.starts = [(r, c) for r in range(N) for c in range(0, 4) if passable((r, c))]

    def reset(self, start=None):
        self.pos = start or (self.rng.choice(self.starts) if self.random_start else START)
        self.steps = 0
        return self.pos

    def step(self, a):
        dr, dc = ACTIONS[a]
        nxt = (self.pos[0] + dr, self.pos[1] + dc)
        reward = -1.0
        if passable(nxt):
            self.pos = nxt
            if nxt in THREAT:
                reward -= self.risk_penalty
        else:
            reward -= 2.0
        self.steps += 1
        done = self.pos == GOAL
        if done:
            reward += self.goal_reward
        return self.pos, reward, done or self.steps >= self.max_steps, done


def optimal_cost(start, risk_penalty):
    """Дейкстра: мінімальна «вартість» маршруту (кроки + штраф за загрозу). Еталон для оцінки агентів."""
    dist, prev = {start: 0.0}, {}
    pq = [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == GOAL:
            break
        if d > dist[u]:
            continue
        for dr, dc in ACTIONS:
            v = (u[0] + dr, u[1] + dc)
            if not passable(v):
                continue
            nd = d + 1 + (risk_penalty if v in THREAT else 0)
            if nd < dist.get(v, 1e9):
                dist[v], prev[v] = nd, u
                heapq.heappush(pq, (nd, v))
    path, cur = [GOAL], GOAL
    while cur != start:
        cur = prev[cur]
        path.append(cur)
    return dist[GOAL], path[::-1]


def shortest_path(start):
    """BFS без урахування загрози — «наївний» планувальник."""
    return optimal_cost(start, 0.0)[1]


def route_stats(path, risk_penalty):
    steps = len(path) - 1
    risk = sum(1 for p in path[1:] if p in THREAT)
    return {"кроків": steps, "клітинок у зоні загрози": risk, "вартість": steps + risk * risk_penalty}


def rollout(policy, env, start, max_steps=100):
    """Жадібний прохід агента; повертає маршрут і чи доставлено."""
    s = env.reset(start)
    path = [s]
    for _ in range(max_steps):
        s, _, end, delivered = env.step(policy(s))
        path.append(s)
        if end:
            return path, delivered
    return path, False


# ---------------------------------------------------------------- Q-learning
def q_learning(env, episodes=3000, alpha=0.2, gamma=0.99, eps_start=1.0, eps_end=0.05, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((N, N, 4))
    returns = []
    for ep in range(episodes):
        eps = max(eps_end, eps_start - (eps_start - eps_end) * ep / (0.7 * episodes))
        s, total, end = env.reset(), 0.0, False
        while not end:
            a = int(rng.integers(4)) if rng.random() < eps else int(Q[s].argmax())
            s2, r, end, delivered = env.step(a)
            target = r + (0 if delivered else gamma * Q[s2].max())
            Q[s][a] += alpha * (target - Q[s][a])
            s, total = s2, total + r
        returns.append(total)
    return Q, returns


# ---------------------------------------------------------------- DQN
def encode(s):
    x = np.zeros(N * N, dtype=np.float32)
    x[s[0] * N + s[1]] = 1.0
    return x


class QNet(nn.Module):
    def __init__(self, hidden=64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(N * N, hidden), nn.ReLU(), nn.Linear(hidden, hidden), nn.ReLU(), nn.Linear(hidden, 4))

    def forward(self, x):
        return self.net(x)


def dqn(env, episodes=700, gamma=0.99, lr=1e-3, batch=64, buffer=10000, target_every=250,
        eps_start=1.0, eps_end=0.05, seed=0, hidden=64):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    q, tgt = QNet(hidden), QNet(hidden)
    tgt.load_state_dict(q.state_dict())
    opt = torch.optim.Adam(q.parameters(), lr=lr)
    mem = deque(maxlen=buffer)
    returns, steps = [], 0
    for ep in range(episodes):
        eps = max(eps_end, eps_start - (eps_start - eps_end) * ep / (0.7 * episodes))
        s, total, end = env.reset(), 0.0, False
        while not end:
            if random.random() < eps:
                a = random.randrange(4)
            else:
                with torch.no_grad():
                    a = int(q(torch.from_numpy(encode(s))).argmax())
            s2, r, end, delivered = env.step(a)
            mem.append((encode(s), a, r, encode(s2), float(delivered)))
            s, total, steps = s2, total + r, steps + 1
            if len(mem) >= batch:
                b = random.sample(mem, batch)
                S = torch.from_numpy(np.stack([x[0] for x in b]))
                A = torch.tensor([x[1] for x in b])
                R = torch.tensor([x[2] for x in b], dtype=torch.float32)
                S2 = torch.from_numpy(np.stack([x[3] for x in b]))
                D = torch.tensor([x[4] for x in b])
                with torch.no_grad():
                    y = R + gamma * tgt(S2).max(1).values * (1 - D)
                loss = nn.functional.smooth_l1_loss(q(S).gather(1, A[:, None]).squeeze(1), y)
                opt.zero_grad(); loss.backward(); opt.step()
            if steps % target_every == 0:
                tgt.load_state_dict(q.state_dict())
        returns.append(total)
    return q, returns


def dqn_policy(q):
    def act(s):
        with torch.no_grad():
            return int(q(torch.from_numpy(encode(s))).argmax())
    return act


def q_policy(Q):
    return lambda s: int(Q[s].argmax())
