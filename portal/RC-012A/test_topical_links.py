import unittest
from topical_links import links,body_targets,link,metrics,EXTERNAL,SECTIONS
from semantic import ROUTES
from links_build import add_ecosystem,ecosystem_parts
class Model:
    class base:
        from html import escape as e
class Context(unittest.TestCase):
    def test_main_not_navigation_or_breadcrumb(self):
        h='<header><a href="/standards">Header</a></header><main><div class="breadcrumb"><a href="/">Home</a></div><a href="/profiles">Profiles <strong>hub</strong></a><script>var x=1</script><a href="/standards#a">Reference</a></main><footer><a href="/about">About</a></footer>'
        self.assertEqual(links(h),[("/profiles","Profiles hub"),("/standards#a","Reference")])
        self.assertEqual(body_targets(h,"/regulations"),{"/profiles","/standards"})
    def test_link_scope_and_escaping(self):
        self.assertEqual(link(Model,"A & B","/standards"),'<a href="/standards">A &amp; B</a>')
        for target in ["https://example.invalid/","javascript:alert(1)","/private","/standards?x=1"]:
            with self.assertRaises(ValueError):link(Model,"test",target)
    def test_ecosystem_hubs_are_scoped_to_research(self):
        expected={"https://openrgd.org/ecosystem","https://italiarobotica.it/ecosistema-openrgd"}
        self.assertEqual(len(EXTERNAL),6)
        self.assertEqual({route for route,(_,_,items) in SECTIONS.items() if any(url in expected for _,url in items)},{"/research"})
        self.assertTrue(expected <= {url for _,url in SECTIONS["/research"][2]})
    def test_canonical_footer_is_bounded_and_idempotent(self):
        src='<html><head><title>Fixture</title></head><body><main>Original</main><footer>Local</footer></body></html>'
        nav,style=ecosystem_parts()
        out=add_ecosystem(src)
        self.assertEqual(out.count(nav),1)
        self.assertEqual(out.count(style),1)
        self.assertEqual(out.replace(nav,"",1).replace(style,"",1),src)
        with self.assertRaises(ValueError):add_ecosystem(out)
    def test_metrics_distinguishes_depth(self):
        docs={r:"<main></main>" for r in ROUTES}
        docs["/"]='<main><a href="/profiles">Hub</a></main>'
        docs["/profiles"]='<main><a href="/profiles/industrial-robots">Industrial</a></main>'
        r=metrics(docs)
        self.assertEqual(r["contextual_edges"],2)
        self.assertEqual(r["profile_depth"]["/profiles/industrial-robots"],2)
        self.assertIsNone(r["profile_depth"]["/profiles/research-robots"])
if __name__=="__main__":unittest.main()
