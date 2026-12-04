#!/usr/bin/env python3
import asyncio
import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "procedural_250_agents.py"
SPEC = importlib.util.spec_from_file_location("procedural_250_agents", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LocalPrivateAITests(unittest.TestCase):
    def test_loopback_endpoint_is_accepted(self):
        self.assertEqual(MODULE.validate_endpoint("http://127.0.0.1:11434/v1"), "http://127.0.0.1:11434/v1")

    def test_remote_endpoint_is_rejected(self):
        with self.assertRaises(MODULE.SelectionError):
            MODULE.validate_endpoint("http://example.com:11434/v1")

    def test_population_has_requested_size_and_unique_ids(self):
        population = MODULE.initial_population("Solve carefully", 250)
        self.assertEqual(len(population), 250)
        self.assertEqual(len({agent["agent_id"] for agent in population}), 250)

    def test_reproduction_keeps_target_population_size(self):
        survivors = [
            {"agent_id": 1, "score": 9, "temperature": 0.2},
            {"agent_id": 2, "score": 8, "temperature": 0.3},
        ]
        children = MODULE.reproduce(survivors, 250, 2, "Solve carefully")
        self.assertEqual(len(children), 250)
        self.assertTrue(all(child["generation"] == 2 for child in children))

    def test_reproduction_rejects_empty_survivors(self):
        with self.assertRaises(MODULE.SelectionError):
            MODULE.reproduce([], 250, 2, "Solve carefully")

    def test_retry_succeeds_after_transient_failures(self):
        attempts = {"count": 0}

        def unstable():
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise OSError("temporary failure")
            return "ok"

        result = asyncio.run(MODULE.call_with_retry(unstable))
        self.assertEqual(result, "ok")
        self.assertEqual(attempts["count"], 3)


if __name__ == "__main__":
    unittest.main()
