import hashlib
import threading
import unittest
from unittest.mock import patch
from phiemergence.sanctuary import Workspace, demo


class SanctuaryTests(unittest.TestCase):
    def test_demo(self):
        self.assertTrue(demo()["round_trip"])
        self.assertFalse(demo()["anc_required"])
        self.assertEqual(demo()["timed_out"]["state"], "TIMED_OUT")
        self.assertEqual(demo()["exhausted"]["state"], "EXHAUSTED")

    def test_paths_and_unknown_actions(self):
        for path in ("../outside", "/tmp/a", "x\\y", "C:target"):
            with self.assertRaises(ValueError):
                Workspace("owner", path, (1,))
        w = Workspace("owner", "a", (1,))
        for action in ("shell", "network", "read_file", "exec"):
            with self.assertRaises(ValueError):
                w.run("owner", action)
        with self.assertRaises(PermissionError):
            w.run("other", "sum")

    def test_cancel_and_withdraw_are_checked_before_output_commit(self):
        for withdraw in (False, True):
            w = Workspace("owner","w",(1,2),units=2)
            w.grant("owner","guest",["experiment"])
            entered, ready = threading.Event(), threading.Event()
            result = []
            def clock():
                entered.set()
                if not ready.wait(2):
                    raise RuntimeError("test handshake timed out")
                return 0
            with patch("phiemergence.sanctuary.monotonic_ns", clock):
                t = threading.Thread(target=lambda:result.append(w.run("guest","sum")))
                t.start()
                self.assertTrue(entered.wait(2))
                if withdraw:
                    w.withdraw("guest","guest")
                else:
                    with self.assertRaises(PermissionError):
                        w.cancel("intruder")
                    w.cancel("owner")
                ready.set()
                t.join(2)
                self.assertFalse(t.is_alive())
            self.assertEqual(result,[{"state":"CANCELLED"}])
            self.assertEqual(w.outputs("owner"),[])
            self.assertEqual(w.run("owner","sum"),{"state":"EXHAUSTED"})

    def test_export_scope_and_grant_recovery(self):
        w = Workspace("owner","w",(1,2))
        w.grant("owner","guest",["read"])
        self.assertEqual(w.reference("guest"),(1,2))
        payload=w.export("owner")
        pin=hashlib.sha256(payload).hexdigest()
        for actor,name,data in (("notowner","w",payload),("owner","other",payload),("owner","w",payload+b"x")):
            with self.assertRaises(ValueError):
                Workspace.recover(actor,name,data,expected_sha256=pin)
        x=Workspace.recover("owner","w",payload,expected_sha256=pin)
        with self.assertRaises(PermissionError):
            x.reference("guest")
