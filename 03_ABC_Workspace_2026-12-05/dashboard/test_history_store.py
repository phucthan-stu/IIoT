import tempfile
import unittest
from pathlib import Path
from history_store import HistoryStore


class StoreTests(unittest.TestCase):
    def test_restart_filter_and_transition_deduplication(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'history.db'
            s = HistoryStore(path)
            snap = {'read_at':'2026-12-06T12:00:00+00:00', 'items':{
                'C':{'ok':True,'quality':{'state':'fresh'}},
                'A':{'ok':True,'quality':{'state':'unknown'}}}}
            row = {'observed_at':snap['read_at'], 'quality':'fresh','temperature_c':31}
            s.append(row, snap)
            s.append(None, snap)
            self.assertEqual(len(s.rows('events')), 2)
            self.assertEqual(s.rows('events')[1]['state'], 'api_available')
            snap['read_at']='2026-12-06T13:00:00+00:00'
            snap['items']['C']['quality']['state']='stale'
            s.append({'observed_at':snap['read_at'],'quality':'stale','temperature_c':None}, snap)
            s.close()
            s = HistoryStore(path)
            self.assertEqual(len(s.rows()), 2)
            self.assertEqual(s.rows(since='2026-12-06T12:30:00+00:00')[0]['quality'], 'stale')
            self.assertEqual(s.rows('events')[-1]['previous'], 'fresh')
            self.assertEqual(len(s.rows(limit=1)), 1)
            s.close()

    def test_invalid_table_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            s=HistoryStore(Path(folder)/'history.db')
            with self.assertRaises(ValueError):
                s.rows('secrets')
            s.close()


if __name__ == '__main__':
    unittest.main()
