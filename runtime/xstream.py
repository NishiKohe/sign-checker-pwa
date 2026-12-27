"""Opt-in filtered stream. Use a dedicated X application."""
import json
import os
import re
import time
from urllib.parse import urlsplit, parse_qsl, urlencode

API = 'https://api.x.com/2/tweets/search/stream'
RULES = {
    'sc:shops': '(from:melon_akiba_R18 OR from:melon_akiba_01 OR from:melonbooks_ec OR from:melon_adult OR from:wanimagazine OR from:melon_ikebukuro) (サイン OR 直筆 OR 色紙 OR 整理券 OR 在廊 OR 再販) -is:retweet',
    'sc:sign': '(サイン会 OR サイン本 OR 直筆色紙 OR 為書き) (先着 OR 販売開始 OR 受付開始 OR 追加枠 OR 再入荷 OR キャンセル分 OR 抽選) lang:ja -is:retweet',
    'sc:artist': '(在廊します OR 本日在廊 OR サイン対応) (個展 OR 原画展 OR 秋葉原 OR 池袋) lang:ja -is:retweet',
}


def links(row):
    result = set()
    for value in [row.get('url'), row.get('apply_url'), *row.get('links', [])]:
        try:
            u = urlsplit(value or '')
            if u.scheme not in ('http', 'https') or not u.hostname or not u.path.strip('/'):
                continue
            args = sorted((k,v) for k,v in parse_qsl(u.query) if not k.startswith('utm_'))
            result.add((u.netloc.lower(), u.path.rstrip('/'), urlencode(args)))
        except ValueError:
            pass
    return result


def enqueue(db, now, ident, kind, body):
    obj = json.loads(body)
    urls = links(obj)
    if urls and kind in ('new','x'):
        other = 'new' if kind == 'x' else 'x'
        for (raw,) in db.execute('SELECT body FROM outbox WHERE at>? AND kind=?', (now-3600,other)):
            if urls & links(json.loads(raw)):
                return
    db.execute('INSERT INTO outbox(at,id,kind,body) VALUES(?,?,?,?)', (now,ident,kind,body))


def receive(db, msg):
    if not any(r.get('tag') in RULES for r in msg.get('matching_rules', [])):
        return
    post = msg['data']
    ident = 'x:' + post['id']
    text = post['text']
    update = re.search('追加枠|追加募集|キャンセル分|再入荷|販売再開|受付再開|当日券', text)
    urgent = update or re.search('先着|本日在廊|整理券', text)
    closed = re.search('完売|受付終了|配布終了|募集終了|中止', text)
    row = dict(url='https://x.com/i/web/status/'+post['id'], source='X',
               priority='review' if closed else 'urgent' if urgent else 'normal',
               links=[u['expanded_url'] for u in post.get('entities',{}).get('urls',[]) if u.get('expanded_url')],
               created_at=post.get('created_at'))
    with db:
        db.execute('CREATE TABLE IF NOT EXISTS x_seen(id TEXT PRIMARY KEY, at REAL)')
        now = time.time()
        db.execute('DELETE FROM x_seen WHERE at<?',(now-7*86400,))
        if db.execute('INSERT OR IGNORE INTO x_seen VALUES(?,?)',(ident,now)).rowcount:
            enqueue(db,now,ident,'x_update' if update or urgent or closed else 'x',json.dumps(row))


def session():
    import requests
    client = requests.Session()
    client.headers['Authorization'] = 'Bearer ' + os.environ['SIGN_X_TOKEN']
    return client


def rules(client, add=False):
    response = client.get(API+'/rules',timeout=20)
    response.raise_for_status()
    data = response.json()
    if data.get('errors') or data.get('meta',{}).get('next_token'):
        raise ValueError('Incomplete rules')
    existing = data.get('data',[])
    if any(RULES.get(x.get('tag')) != x['value'] for x in existing):
        raise ValueError('Use a dedicated app. Existing rules left unchanged.')
    missing = [{'tag':k,'value':v} for k,v in RULES.items() if not any(x['tag']==k for x in existing)]
    if missing and add:
        result = client.post(API+'/rules',json={'add':missing},timeout=20)
        result.raise_for_status()
        return rules(client)
    if missing:
        raise ValueError('Rules missing')


def run(root):
    from worker import connect
    db = connect(root)
    status = root / 'x-status.txt'
    delay = 15
    while True:
        try:
            with session() as client:
                rules(client)
                with client.get(API, params={'tweet.fields':'created_at,entities'},stream=True,timeout=(10,45)) as resp:
                    resp.raise_for_status()
                    for line in resp.iter_lines(chunk_size=1):
                        if line:
                            msg = json.loads(line)
                            if msg.get('errors') or 'data' not in msg:
                                raise ValueError('stream error')
                            receive(db,msg)
                        status.write_text(time.ctime()+' connected',encoding='utf8')
                        delay = 15
                    raise EOFError()
        except Exception as exc:
            code = getattr(getattr(exc,'response',None),'status_code',0)
            status.write_text(f'{time.ctime()} {type(exc).__name__} {code}',encoding='utf8')
            if code in (400,401,402,403) or isinstance(exc,KeyError):
                return
            time.sleep(max(delay,900 if code==429 else 0))
            delay = min(900,delay*2)


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--register']:
        with session() as client:
            rules(client,True)
        print('Rules verified')
    else:
        print(json.dumps(RULES,ensure_ascii=False,indent=2))
