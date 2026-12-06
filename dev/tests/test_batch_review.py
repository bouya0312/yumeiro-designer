import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from batch_review import candidate_cases, REGIONS, STYLES

class ReviewCasesTest(unittest.TestCase):
    def test_all_categories_and_styles(self):
        counts=dict.fromkeys(("top","bottom","dress","shoes","hair","wrist"),2)
        for category in counts:
            cases=list(candidate_cases(category,2,counts))
            self.assertEqual(len({label for label,_ in cases}),len(cases))
            self.assertEqual({p[category]["pattern"] for _,p in cases[:len(STYLES)]},set(range(6)))
            self.assertTrue(all(p[category]["visible"] and p[category]["design"]==2 for _,p in cases))
    def test_crop_bounds(self):
        for x,y,r,b in REGIONS.values():
            self.assertTrue(0<=x<r<=1200 and 0<=y<b<=2400)

if __name__=="__main__": unittest.main()
