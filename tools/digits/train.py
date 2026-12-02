# Trains the small digit CNN (28x28 -> 11 classes: 0-9 and "not a digit") and writes weights for the page.
import sys, glob, json, base64, numpy as np, jax, jax.numpy as jnp, optax
files = sys.argv[1:-1]; OUT = sys.argv[-1]
xs, ys = [], []
for f in files:
    d = np.load(f); xs.append(d['x']); ys.append(d['y'])
X = np.concatenate(xs).astype(np.float32) / 255.; Y = np.concatenate(ys).astype(np.int32)
rng = np.random.default_rng(0); p = rng.permutation(len(X)); X, Y = X[p], Y[p]
nv = min(4000, len(X) // 10); Xv, Yv, Xt, Yt = X[:nv], Y[:nv], X[nv:], Y[nv:]
print('train', len(Xt), 'val', nv, np.bincount(Y))
C = [(1, 16), (16, 32), (32, 64)]
def init(key):
    ks = jax.random.split(key, 6); P = {}
    for i, (a, b) in enumerate(C):
        P[f'c{i}'] = jax.random.normal(ks[i], (b, a, 3, 3)) * np.sqrt(2 / (a * 9)); P[f'b{i}'] = jnp.zeros(b)
    P['f0'] = jax.random.normal(ks[3], (64 * 3 * 3, 64)) * np.sqrt(2 / 576); P['g0'] = jnp.zeros(64)
    P['f1'] = jax.random.normal(ks[4], (64, 11)) * np.sqrt(1 / 64); P['g1'] = jnp.zeros(11)
    return P
def pool(x):  # 2x2 max pool, floor
    n, c, h, w = x.shape; h2, w2 = h // 2, w // 2
    return x[:, :, :h2 * 2, :w2 * 2].reshape(n, c, h2, 2, w2, 2).max(axis=(3, 5))
def fwd(P, x):
    x = x[:, None]
    for i in range(3):
        x = jax.lax.conv_general_dilated(x, P[f'c{i}'], (1, 1), 'SAME') + P[f'b{i}'][None, :, None, None]
        x = pool(jax.nn.relu(x))
    x = x.reshape(x.shape[0], -1)
    x = jax.nn.relu(x @ P['f0'] + P['g0'])
    return x @ P['f1'] + P['g1']
def loss(P, x, y):
    lg = fwd(P, x); return optax.softmax_cross_entropy_with_integer_labels(lg, y).mean()
P = init(jax.random.PRNGKey(0))
E_ = int(__import__('os').environ.get('EPOCHS', 14)); bs = 256; steps = E_ * (len(Xt) // bs)
opt = optax.adam(optax.cosine_decay_schedule(2e-3, steps)); S = opt.init(P)
@jax.jit
def step(P, S, x, y):
    l, g = jax.value_and_grad(loss)(P, x, y); u, S = opt.update(g, S, P); return optax.apply_updates(P, u), S, l
acc = jax.jit(lambda P, x, y: (fwd(P, x).argmax(-1) == y).mean())
for e in range(E_):
    p = rng.permutation(len(Xt)); tl = 0
    for i in range(len(Xt) // bs):
        j = p[i * bs:(i + 1) * bs]
        # small random shifts
        xb = np.roll(Xt[j], shift=(rng.integers(-2, 3), rng.integers(-2, 3)), axis=(1, 2))
        P, S, l = step(P, S, xb, Yt[j]); tl += l
    print(e, float(tl) / (len(Xt) // bs), 'val acc', float(acc(P, Xv, Yv)), flush=True)
pr = np.asarray(fwd(P, Xv).argmax(-1)); cm = np.zeros((11, 11), int)
for a, b in zip(Yv, pr): cm[a, b] += 1
print(cm)
W = {k: {'shape': list(np.asarray(v).shape), 'data': base64.b64encode(np.asarray(v, np.float32).tobytes()).decode()} for k, v in P.items()}
json.dump(W, open(OUT, 'w'))
np.savez(OUT + '.npz', **{k: np.asarray(v) for k, v in P.items()})
