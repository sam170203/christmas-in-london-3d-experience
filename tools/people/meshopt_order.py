"""vertex cache + fetch ordering (greedy, good enough for few thousand triangles)"""
import numpy as np
try:
    import meshoptimizer as mo
except ImportError: mo = None


def order(f, n):
    i = f.astype(np.uint32).ravel()
    if mo is not None:
        o = np.zeros_like(i); mo.optimize_vertex_cache(o, i, len(i), n); i = o
    # renumber vertices in first-use order
    first = np.full(n, -1, np.int64); u, k = np.unique(i, return_index=True); s = u[np.argsort(k)]; first[s] = np.arange(len(s)); return first[i].reshape(-1, 3).astype(f.dtype), s
