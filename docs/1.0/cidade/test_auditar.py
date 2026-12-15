"""Saved city verifier regressions. No game or world folder needed."""

import io
import unittest

import numpy as np
from auditar import (
    AIR,
    compare,
    flood,
    local_routes,
    read_chunk,
    state,
    streets,
    unpack_section,
)


class TestCity(unittest.TestCase):
    def test_last_word_and_signed_long(self):
        # 5-bit entries, 12 values per word, 4 bits of padding.
        values = np.arange(4096) % 31
        words = []
        for start in range(0, 4096, 12):
            words.append(
                sum(int(n) << (5 * k) for k, n in enumerate(values[start : start + 12]))
                - (1 << 63)
            )
        section = {"palette": list(range(31)), "data": words}
        self.assertTrue(np.array_equal(unpack_section(section).ravel(), values))
        words.pop()
        with self.assertRaises(ValueError):
            unpack_section(section)

    def test_absent_chunk_is_unknown(self):
        with self.assertRaisesRegex(ValueError, "absent"):
            read_chunk(io.BytesIO(bytes(8192)), -1, -1, 3955)

    def test_platform_state_keys(self):
        self.assertEqual(
            state({"Name": "minecraft:stone"}), state({"": "minecraft:stone"})
        )
        self.assertEqual(
            state({"id": "minecraft:lantern", "properties": {"hanging": "true"}}),
            state("minecraft:lantern[hanging=true]"),
        )

    def test_undeclared_head_obstruction(self):
        requested = np.zeros((48, 1, 1), dtype=int)
        requested[4] = 1
        actual = requested.copy()
        actual[6] = 2
        states = list(map(state, [AIR, "minecraft:stone_bricks", "minecraft:glass"]))
        free, wrong, extra = compare(actual, states, requested, states)
        self.assertFalse(free.any())
        self.assertFalse(wrong.any())
        self.assertEqual(extra.sum(), 1)

    def test_connected_crossing_needs_all_four_lanes(self):
        walk = np.ones((512, 512), bool)
        self.assertEqual(streets(walk), 112)
        walk[30, 64] = False
        with self.assertRaisesRegex(ValueError, "seam"):
            streets(walk)

    def test_disconnected_room(self):
        walk = np.ones((64, 64), bool)
        plan = {
            "routes": {
                "across": [[0, 0, 32], [63, 0, 32]],
                "along": [[32, 0, 0], [32, 0, 63]],
                "portal": [[10, 0, 32], [10, 0, 15]],
            },
            "rooms": [{"id": "hall", "bounds": [8, 1, 12, 12, 5, 18]}],
        }
        self.assertEqual(local_routes(plan, walk)[1][0]["free"], 35)
        walk[12:19, 11] = False
        with self.assertRaisesRegex(ValueError, "disconnected"):
            local_routes(plan, walk)

    def test_no_diagonal_corner_cut(self):
        self.assertEqual(flood(np.eye(3, dtype=bool), (0, 0))[1, 1], -1)
