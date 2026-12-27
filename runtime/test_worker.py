import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from worker import connect, ingest


class TestWorker(unittest.TestCase):
    def test_cycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = connect(Path(tmp))
            start = datetime.now(timezone.utc)
            def feed(i, items):
                return dict(generated_at=(start+timedelta(seconds=i)).isoformat(),
                            count=len(items), items=items)
            def pending():
                return db.execute('SELECT kind FROM outbox ORDER BY seq').fetchall()
            a = [{'id':'a', 'title':'old'}]
            ingest(db, feed(0,a))
            db.close()
            db = connect(Path(tmp))
            ingest(db, feed(1,a))
            self.assertEqual(pending(), [])
            with self.assertRaises(KeyError):
                ingest(db, feed(2,[{'id':'b'},{}]))
            with self.assertRaises(ValueError):
                ingest(db, feed(3,[]))
            with self.assertRaises(ValueError):
                ingest(db, feed(-7200,a))
            self.assertEqual(pending(), [])
            self.assertEqual(json.loads(db.execute('select payload from current_feed').fetchone()[0]), feed(1,a))
            ingest(db, feed(4,[{'id':'a','title':'new'}, {'id':'b'}]))
            self.assertEqual(pending(), [('changed',),('new',)])
            db.close()


if __name__ == '__main__':
    unittest.main()

