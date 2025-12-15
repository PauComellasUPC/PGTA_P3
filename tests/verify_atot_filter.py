
import pandas as pd
import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import constants
from functions.compute_distance import compute_distance

class TestATOTFilter(unittest.TestCase):
    def setUp(self):
        # Create dummy radar data
        # ATOT for A: 10:00:04 (36004s)
        # ATOT for B: 10:00:08 (36008s)
        
        self.radar_data = pd.DataFrame({
            'Time': ['10:00:00', '10:00:04', '10:00:08', '10:00:12', '10:00:00', '10:00:04', '10:00:08', '10:00:12'],
            'callsign': ['A', 'A', 'A', 'A', 'B', 'B', 'B', 'B'],
            'X': [0]*8, 'Y': [0]*8, 'lat': [41]*8, 'lon': [2]*8,
            'H(ft)': [100]*8, # Always airborne check passes
        })
        
        # Mock plan with ATOT
        self.mock_plan_df = pd.DataFrame({
            'Indicativo': ['A', 'B'],
            'id': [1, 2],
            'PistaDesp': ['LEBL-24L', 'LEBL-24L'],
            'ProcDesp': ['SID1', 'SID1'],
            'TipoAeronave': ['B738', 'A320'],
            'Estela': ['M', 'M'],
            'ATOT': ['10:00:04', '10:00:08'] # A departs at 04, B at 08
        })

    @patch('pandas.read_excel')
    def test_filter_before_atot(self, mock_read_excel):
        mock_read_excel.return_value = self.mock_plan_df
        
        df_result = compute_distance(
            df_xy=self.radar_data,
            excel_path="dummy.xlsx",
            threshold_twr_nm=0
        )
        
        print("\nResult DataFrame Time Seconds:")
        times = df_result['time_seconds'].tolist()
        print(times)
        
        # A's data valid >= 10:00:04
        # B's data valid >= 10:00:08
        # Overlap should be >= 10:00:08
        
        # 10:00:00 (36000): A invalid (before ATOT), B invalid (before ATOT) -> Should not exist
        self.assertNotIn(36000.0, times)
        
        # 10:00:04 (36004): A valid (==ATOT), B invalid (<ATOT) -> Should not exist (inner join)
        self.assertNotIn(36004.0, times)
        
        # 10:00:08 (36008): A valid, B valid (==ATOT) -> Should exist
        self.assertIn(36008.0, times)
        
        # 10:00:12 (36012): Both valid -> Should exist
        self.assertIn(36012.0, times)

if __name__ == '__main__':
    unittest.main()
