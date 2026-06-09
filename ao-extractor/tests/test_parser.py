import unittest
import struct
import io
import os
import sys

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ao_extractor.rdb.parser import AOParser

class TestAOParser(unittest.TestCase):
    def test_parse_icon(self):
        # [DBType][AOID][Version][PNG DATA]
        # PNG Header: \x89PNG\r\n\x1a\n
        mock_icon_data = struct.pack('<III', 1010008, 12345, 1) + b'\x89PNG\r\n\x1a\nIMAGE_DATA'
        parser = AOParser(mock_icon_data)
        result = parser.parse_icon()

        self.assertEqual(result['aoid'], 12345)
        self.assertEqual(result['data'], b'\x89PNG\r\n\x1a\nIMAGE_DATA')

    def test_parse_item_basic(self):
        # [DBType][AOID][Version][UNK1]
        # Stats: [StatID][Value]... [21][Value]
        # Name/Desc: [NameLen][DescLen][Name][Desc]
        header = struct.pack('<IIII', 1000020, 54321, 1, 0)
        stats = struct.pack('<ii', 76, 1) + struct.pack('<ii', 21, 10) # 76=ItemClass, 21=Psychic (sentinel)
        strings_info = struct.pack('<hh', 4, 4)
        name = b'Test'
        desc = b'Desc'

        mock_item_data = header + stats + strings_info + name + desc

        parser = AOParser(mock_item_data)
        result = parser.parse_item()

        self.assertEqual(result['aoid'], 54321)
        self.assertEqual(result['name'], 'Test')
        self.assertEqual(result['description'], 'Desc')
        self.assertEqual(len(result['stats']), 1)
        self.assertEqual(result['stats'][0]['stat_id'], 76)

if __name__ == '__main__':
    unittest.main()
