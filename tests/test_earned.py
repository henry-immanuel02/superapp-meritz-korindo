import unittest
import pandas as pd
import pyarrow as pa
from earned import add_ri, calculate, GROSS, RI_P, RI_C
class TestEarned(unittest.TestCase):
    def test_overlap(self):
        d={c:[0.,0.,0.] for c in GROSS+RI_P+RI_C}
        d.update(COB=['Fire','Fire','Marine'],INCEPTION=['2025-10-01','2026-07-01','2024-02-28'],EXPIRY=['2026-10-01','2027-07-01','2024-03-01'])
        d['PREMIUM_GROSS']=[365.,365.,2.]; d[RI_P[0]]=[-73.,0.,0.];d[RI_C[0]]=[36.5,0.,0.]
        r=calculate(add_ri(pa.table(d)),'2026-06-30',[2025,2026,2024]).set_index(['COB','YEAR'])
        self.assertAlmostEqual(r.loc[('Fire',2025),'GROSS_EARNED_PREMIUM'],92)
        self.assertAlmostEqual(r.loc[('Fire',2026),'GROSS_EARNED_PREMIUM'],181)
        self.assertAlmostEqual(r.loc[('Fire',2026),'RI_EARNED_PREMIUM'],18.1)
        self.assertAlmostEqual(r.loc[('Marine',2024),'GROSS_EARNED_PREMIUM'],2)
if __name__=='__main__': unittest.main()
