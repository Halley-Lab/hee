"""Deterministic regression tests for the optional NumPy reference search."""

import unittest
from unittest import mock

from hee.optimize import _integer_lists, _reference_score

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "NumPy not installed")
class ReferenceArrayTests(unittest.TestCase):
    def test_supported_shapes_and_types(self):
        for value in (np.array(1), np.array([]), np.array([1]), np.array([True, False]),
                      np.arange(4).reshape(2, 2), np.ones(2), np.array([1, 2], dtype=object)):
            self.assertEqual(_integer_lists(value), [])
        self.assertEqual(_integer_lists(np.arange(2)), [(None, None)])
        out = {"x": np.arange(3, dtype=np.uint8), "y": np.ones(2)}
        [(holder, key)] = _integer_lists(out)
        self.assertIs(holder, out)
        self.assertEqual(key, "x")

    def test_same_moves_and_rollbacks_as_lists(self):
        def run(vector):
            seen = []
            types = []

            def verify(inp, out, ref):
                x = out["x"]
                types.append((type(x), getattr(x, "dtype", None)))
                seen.append(tuple(map(int, x)))
                return len(seen) % 3 != 0

            def score(inp, out):
                return sum(k * int(v) for k, v in enumerate(out["x"]))

            # One initial clock read, then exactly 80 moves, independent of CPU speed.
            with mock.patch("hee.optimize.time.perf_counter", side_effect=range(82)):
                best = _reference_score(None, {"x": vector}, score, verify, "maximize", 81, 7)
            self.assertEqual(types, [(type(vector), getattr(vector, "dtype", None))] * 80)
            self.assertEqual(list(vector), [3, 2, 1, 0])
            return best, seen

        self.assertEqual(run(np.array([3, 2, 1, 0], dtype=np.int16)), run([3, 2, 1, 0]))

    def test_nudges_never_wrap_and_rejected_moves_are_undone(self):
        for dtype in (np.int8, np.uint8, np.int64, np.uint64):
            bounds = np.iinfo(dtype)
            initial = [bounds.min, bounds.max]
            seen = []

            def verify(inp, out, ref):
                seen.append(list(map(int, out)))
                return False

            with mock.patch("hee.optimize.time.perf_counter", side_effect=range(6)), \
                    mock.patch("hee.optimize.random.Random") as rng:
                # Decrement min, increment max, increment min, then swap.
                rng.return_value.randrange.side_effect = [0, 2, 0, 1, 0, 2, 1, 0, 0, 2, 0, 1, 0, 0, 0, 1]
                rng.return_value.choice.side_effect = [-1, 1, 1, 1]
                best = _reference_score(None, np.array(initial, dtype=dtype), lambda *_: 0,
                                        verify, "minimize", 5, 1)
            self.assertEqual(best, 0)
            self.assertEqual(seen, [[bounds.min + 1, bounds.max], initial[::-1]])
