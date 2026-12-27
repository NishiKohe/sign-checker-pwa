"""Single-writer shadow collector. Never writes to the deployed Pages feed."""
import argparse
import threading
import xstream
import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FIELDS = 'title source url apply_url apply_start apply_end event_start status method'.split()


def connect(root):
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / 'radar.sqlite')
    db.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS runs(at REAL, state TEXT, detail TEXT);
    CREATE TABLE IF NOT EXISTS current_feed(id INTEGER PRIMARY KEY, stamp REAL, payload TEXT);
    CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, body TEXT);
    CREATE TABLE IF NOT EXISTS outbox(seq INTEGER PRIMARY KEY, at REAL, id TEXT, kind TEXT, body TEXT, sent REAL);
    """)
    return db


def ingest(db, feed):
    now = time.time()
    stamp = datetime.fromisoformat(feed['generated_at'])
    if not stamp.tzinfo or not -300 <= now - stamp.timestamp() <= 5400:
        raise ValueError('stale feed or invalid clock')
    rows = feed['items']
    if not rows or len(rows) != feed['count']:
        raise ValueError('empty or partial feed')
    problems = list(feed.get('collection_health', {}).get('needs_review', {}))
    groups = dict(feed.get('publisher_watch', {}), wani=feed.get('wani_watch', {}))
    for group, value in groups.items():
        for key, check in value.get('checks', {}).items():
            if check.get('error'):
                problems.append(group + '/' + key)
    with db:
        prev = db.execute('SELECT stamp FROM current_feed').fetchone()
        if prev and stamp.timestamp() <= prev[0]:
            raise ValueError('timestamp did not advance')
        seen = set()
        for item in rows:
            ident = item['id']
            if not ident:
                raise ValueError('empty id')
            if ident in seen:
                continue
            seen.add(ident)
            body = json.dumps({k: item.get(k) for k in FIELDS}, ensure_ascii=False)
            old = db.execute('SELECT body FROM items WHERE id=?', (ident,)).fetchone()
            if prev and (not old or old[0] != body):
                xstream.enqueue(db, now, ident, 'changed' if old else 'new', body)
            db.execute('INSERT OR REPLACE INTO items VALUES(?,?)', (ident, body))
        db.execute('INSERT OR REPLACE INTO current_feed VALUES(1,?,?)',
                   (stamp.timestamp(), json.dumps(feed, ensure_ascii=False)))
        db.execute('INSERT INTO runs VALUES(?,?,?)',
                   (now, 'degraded' if problems else 'ok', json.dumps(problems, ensure_ascii=False)))
        db.execute('DELETE FROM runs WHERE at < ?', (now - 90*86400,))


def report(root, result):
    line = datetime.fromtimestamp(result[0]).isoformat() + " " + str(result[1:])
    (root / "status.txt").write_text(line, encoding="utf8")
    if sys.stdout is not None:
        print(line, flush=True)


def tick(db, root):
    output = Path('data/items.json')
    previous = db.execute('SELECT payload FROM current_feed').fetchone()
    output.write_text(previous[0] if previous else Path('seed.json' if Path('seed.json').exists() else output).read_text(encoding='utf8'), encoding='utf8')
    subprocess.run([sys.executable, 'collector_v26.py'], check=True, timeout=3000, env={k:v for k,v in os.environ.items() if k != 'SIGN_X_TOKEN'})
    ingest(db, json.loads(output.read_text(encoding='utf8')))
    report(root, db.execute('SELECT * FROM runs ORDER BY rowid DESC LIMIT 1').fetchone())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--health', action='store_true')
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    root = Path(os.environ.get('STATE_DIR', '../state' if os.name == 'nt' else '/state'))
    db = connect(root)
    if args.health:
        row = db.execute('SELECT * FROM runs ORDER BY rowid DESC LIMIT 1').fetchone()
        print(row)
        return int(not row or row[1] == 'failed' or time.time()-row[0] > 5400)
    if not args.once and os.getenv('SIGN_X_ENABLED') == '1':
        threading.Thread(target=xstream.run, args=(root,), daemon=True).start()
    interval = max(900, int(os.environ.get('INTERVAL_SECONDS', '1800')))
    while True:
        start = time.monotonic()
        try:
            tick(db, root)
        except Exception as exc:
            report(root, (time.time(), 'failed', type(exc).__name__))
            with db:
                db.execute('INSERT INTO runs VALUES(?,?,?)', (time.time(), 'failed', type(exc).__name__))
            if args.once:
                return 1
            time.sleep(600)
            continue
        if args.once:
            return 0
        time.sleep(max(60, interval - (time.monotonic()-start)))


if __name__ == '__main__':
    sys.exit(main())

