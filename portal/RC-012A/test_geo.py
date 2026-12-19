import unittest
from urllib.robotparser import RobotFileParser
from geo import SEARCH_AGENTS,PUBLIC_ROBOTS,PREVIEW_ROBOTS,robots,inline,llms,BASE,ROUTES
from semantic import parse
class Discovery(unittest.TestCase):
    def parser(self,text):
        r=RobotFileParser();r.parse(text.splitlines());return r
    def test_exact_baseline_and_training_parity(self):
        new=robots(PUBLIC_ROBOTS,True);old=self.parser(PUBLIC_ROBOTS);now=self.parser(new)
        self.assertTrue(new.startswith(PUBLIC_ROBOTS))
        for bot in [*SEARCH_AGENTS,"GPTBot","ClaudeBot","Google-Extended","CCBot","unknown"]:
            for path in ["/","/profiles/industrial-robots","/llms.txt","/api","/auth"]:
                self.assertEqual(old.can_fetch(bot,BASE+path),now.can_fetch(bot,BASE+path))
        self.assertNotIn("User-agent: GPTBot",new)
        self.assertNotIn("User-agent: ClaudeBot",new)
    def test_preview_remains_closed(self):
        new=robots(PREVIEW_ROBOTS,False);self.assertEqual(new,PREVIEW_ROBOTS)
        for bot in [*SEARCH_AGENTS,"GPTBot","ClaudeBot","Google-Extended","unknown"]:
            self.assertFalse(self.parser(new).can_fetch(bot,BASE+"/llms.txt"))
    def test_policy_drift_fails_closed(self):
        for v in [PUBLIC_ROBOTS+"Disallow: /api\n",PUBLIC_ROBOTS+"User-agent: GPTBot\nDisallow: /\n"]:
            with self.assertRaises(ValueError):robots(v,True)
        with self.assertRaises(ValueError):robots(PUBLIC_ROBOTS,False)
    def test_safe_inline(self):
        self.assertEqual(inline(" hello\n world [x] <a> "),"hello world \\[x\\] \\<a\\>")
        with self.assertRaises(ValueError):inline(" ")
        with self.assertRaises(ValueError):inline("a"*1001)
    def test_scope_and_canonical(self):
        docs={r:parse('<html><head><link rel="canonical" href="'+BASE+r+'"><meta name="description" content="Description"></head><body><h1>Page</h1></body></html>') for r in ROUTES}
        text=llms(docs);self.assertEqual(sum(l.startswith("- [") for l in text.splitlines()),14)
        docs["/about"].canon=["https://example.invalid/about"]
        with self.assertRaises(ValueError):llms(docs)
        docs.pop("/about")
        with self.assertRaises(ValueError):llms(docs)
if __name__=="__main__":unittest.main()
