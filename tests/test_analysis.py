import unittest
import pandas as pd
from analysis import clean_data, summarize

class CleaningTests(unittest.TestCase):
    def test_cleaning(self):
        raw=pd.DataFrame({'AppID':[1,1,2,3,4], 'Name':['Game','Duplicate','Other','Game Demo','Unknown'], 'Release date':['2020-01-01']*5,'Estimated owners':['100 - 200','100 - 200','0 - 0','0 - 0','invalid'],'Price':[0,2,5,0,-1],'Positive':[3,5,0,1,1],'Negative':[1,0,0,0,-1],'Peak CCU':[2,1,0,0,0],'Genres':['Action,Action','RPG','RPG','Action','']})
        df,audit=clean_data(raw)
        self.assertEqual(audit['duplicates_removed'],1)
        self.assertEqual(audit['non_game_name_matches_removed'],1)
        self.assertEqual(len(df),3)
        self.assertAlmostEqual(df.iloc[0].positive_ratio,.75)
        self.assertEqual(df.iloc[0].owners_midpoint,150)
        self.assertTrue(pd.isna(df.iloc[1].positive_ratio))
        self.assertTrue(pd.isna(df.iloc[2].price))
        self.assertEqual(str(df.iloc[0].price_band),'Free-priced')
        self.assertEqual(str(df.iloc[1].price_band),'$5–15')
        _,_,genres,_,_=summarize(df,1)
        self.assertEqual(genres.loc['Action','games'],1)

if __name__=='__main__': unittest.main()
