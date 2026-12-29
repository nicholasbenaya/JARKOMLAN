import unittest

from verify_chaos import (
    assert_failover,
    assert_round_robin,
    parse_cache_status,
    validate_peer_cert,
)


class VerifyChaosLogicTests(unittest.TestCase):
    def _valid_cert(self) -> dict:
        return {
            "subject": ((("commonName", "netlab.local"),),),
            "subjectAltName": (
                ("DNS", "netlab.local"),
                ("DNS", "nginx-lb"),
                ("DNS", "localhost"),
                ("IP Address", "127.0.0.1"),
            ),
        }

    def test_validate_peer_cert_accepts_expected_cn_and_sans(self) -> None:
        info = validate_peer_cert(self._valid_cert())
        self.assertEqual(info["cn"], "netlab.local")
        self.assertEqual(info["ip_sans"], ["127.0.0.1"])
        self.assertIn("nginx-lb", info["dns_sans"])

    def test_validate_peer_cert_rejects_empty_or_missing_san(self) -> None:
        with self.assertRaises(AssertionError):
            validate_peer_cert({})

        bad_cert = self._valid_cert()
        bad_cert["subjectAltName"] = (("DNS", "netlab.local"),)
        with self.assertRaises(AssertionError):
            validate_peer_cert(bad_cert)

    def test_parse_cache_status_handles_miss_and_hit(self) -> None:
        self.assertEqual(
            parse_cache_status({"X-Cache": "MISS from netlab-squid", "X-Cache-Lookup": "MISS from netlab-squid:3128"}),
            "MISS",
        )
        self.assertEqual(
            parse_cache_status({"x-cache": "HIT from netlab-squid"}),
            "HIT",
        )
        self.assertEqual(
            parse_cache_status({"X-Cache-Lookup": "HIT from netlab-squid:3128"}),
            "HIT",
        )

    def test_parse_cache_status_raises_when_headers_absent(self) -> None:
        with self.assertRaises(ValueError):
            parse_cache_status({"Content-Type": "application/json"})

    def test_assert_round_robin_requires_all_200_and_both_upstreams(self) -> None:
        assert_round_robin(
            [200, 200, 200, 200],
            ["upstream-1", "upstream-2", "upstream-1", "upstream-2"],
        )
        with self.assertRaises(AssertionError):
            assert_round_robin([200, 200], ["upstream-1", "upstream-1"])
        with self.assertRaises(AssertionError):
            assert_round_robin([200, 502], ["upstream-1", "upstream-2"])

    def test_assert_failover_enforces_zero_5xx_and_single_survivor(self) -> None:
        assert_failover([200, 200, 200], ["upstream-2", "upstream-2", "upstream-2"])
        with self.assertRaises(AssertionError):
            assert_failover([200, 502], ["upstream-2", "upstream-2"])
        with self.assertRaises(AssertionError):
            assert_failover([200, 200], ["upstream-1", "upstream-2"])


if __name__ == "__main__":
    unittest.main()
