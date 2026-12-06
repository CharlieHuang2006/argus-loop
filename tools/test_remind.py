import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import remind as r


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = self.t.name; self.put("0001-atlas-1.md")

    def tearDown(self): self.t.cleanup()

    def put(self, n): open(os.path.join(self.d, n), "w").close()

    def test_wait_ignores_old_and_others(self):
        todo = ["0002-claude-2.md", "0003-deepseek-3.md", "0004-atlas-4.md"]
        self.assertEqual(r.wait(self.d, lambda s: self.put(todo.pop(0))), ["0004-atlas-4.md"])
        self.assertEqual(todo, [])

    def test_send(self):
        log, said = os.path.join(self.d, "log"), []
        self.assertTrue(r.send("0001-atlas-1.md", self.d, log, said.append))
        self.assertEqual(len(said), 1)
        self.assertIn("claude,argus", open(log, encoding="utf-8").read())
        self.assertFalse(r.send("0009-atlas-9.md", self.d, log, said.append))
        self.assertEqual(len(said), 1)


class A(unittest.TestCase):
    def test_collects_all_three_and_wakes_once(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as e:
            seen = os.path.join(e, "seen")

            def put(n, ball, eof=True):
                with open(os.path.join(d, n), "w") as f:
                    f.write(f"# 标题 {n}\nball: {ball}\n" + ("EOF msg\n" if eof else ""))
            put("0001-claude-1.md", "deepseek"); put("0002-argus-2.md", "argus")
            steps = [lambda: put("0003-deepseek-3.md", "claude"), lambda: put("0004-atlas-4.md", "claude", False), lambda: put("0005-claude-5.md", "argus")]
            got = r.wait_argus(d, seen, lambda s: steps.pop(0)())
            self.assertEqual([g[0] for g in got], ["0001-claude-1.md", "0003-deepseek-3.md", "0005-claude-5.md"])
            self.assertEqual(r.collect(d, seen), [])
            put("0004-atlas-4.md", "claude")
            self.assertEqual([g[0] for g in r.wait_argus(d, seen)], ["0004-atlas-4.md"])

    def test_silence_told_once_per_letter(self):
        o = dict(letter="0001-claude-1.md", ball="claude", letter_age=2000, claude_idle=2000, executor_running=False, executor_idle=2000)
        self.assertEqual(r.silence(o)[0], "CLAUDE_SILENT")
        self.assertIsNone(r.silence(dict(o, claude_idle=1)))
        self.assertIsNone(r.silence(dict(o, ball="user")))
        self.assertEqual(r.silence(dict(o, ball="atlas"))[0], "ATLAS_WAKE")
        self.assertIsNone(r.silence(dict(o, ball="atlas", letter_age=300)))
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as e:
            seen = os.path.join(e, "seen")
            self.assertIn("CLAUDE_SILENT", r.wait_argus(d, seen, look=lambda: o)[0][1])

            class Stop(Exception): pass

            def stop(s): raise Stop
            with self.assertRaises(Stop):
                r.wait_argus(d, seen, stop, lambda: o)


if __name__ == "__main__":
    unittest.main()
