import json
import unittest
from semantic import script,parse,BASE,HOME,breadcrumb,item,list_node,public_ref
class Boundary(unittest.TestCase):
    def test_inert_script(self):
        raw={"@context":"https://schema.org","@graph":[{"name":"</script><img src=x onerror=alert(1)> & text"}]}
        h=script(raw)
        self.assertEqual(h.count("</script>"),1)
        self.assertNotIn("<img",h)
        self.assertEqual(json.loads(h.split(">",1)[1].split("</script>",1)[0]),raw)
    def test_visible_source_required(self):
        p=parse('<body><a href="/standards">Standards</a></body>')
        self.assertEqual(public_ref(p,"/profiles",BASE+"/standards"),BASE+"/standards")
        with self.assertRaises(ValueError):public_ref(p,"/profiles","https://example.invalid/")
    def test_list_order_and_uniqueness(self):
        r=list_node("/profiles",[item("A",HOME),item("B",BASE+"/standards")])
        self.assertEqual([x["position"] for x in r["itemListElement"]],[1,2])
        with self.assertRaises(ValueError):list_node("/profiles",[item("A",HOME),item("B",HOME)])
    def test_breadcrumb_hierarchy(self):
        pages={p:parse("<body><h1>"+n+"</h1></body>") for p,n in [("/","Robot Compliance"),("/profiles","Profiles"),("/profiles/research-robots","Research Robots")]}
        x=breadcrumb("/profiles/research-robots",pages)
        self.assertEqual([v["item"] for v in x["itemListElement"]],[HOME,BASE+"/profiles",BASE+"/profiles/research-robots"])
if __name__=="__main__":unittest.main()
