import unittest, tempfile, json, time
from pathlib import Path
from unittest.mock import MagicMock
from worker import connect
from xstream import receive, enqueue, rules, RULES

class StreamTest(unittest.TestCase):
    def test_stream(self):
        with tempfile.TemporaryDirectory() as root:
            db=connect(Path(root))
            url='https://shop.test/event/42'
            def send(i,text):
                receive(db,{'matching_rules':[{'tag':'sc:sign'}],'data':{'id':str(i),'text':text,
                   'entities':{'urls':[{'expanded_url':url+'?utm_source=x'}]}}})
            enqueue(db,time.time(),'web','new',json.dumps({'url':url}))
            send(1,'サイン会 抽選')
            send(2,'追加枠 先着')
            send(2,'追加枠 先着')
            send(3,'先着 完売')
            rows=db.execute('select body from outbox order by seq').fetchall()
            self.assertEqual([json.loads(x[0]).get('priority') for x in rows],[None,'urgent','review'])
            db.close()

    def test_rules(self):
        c=MagicMock()
        c.get.return_value.json.return_value={'data':[{'tag':'other','value':'abc'}]}
        with self.assertRaises(ValueError):
            rules(c,True)
        c.post.assert_not_called()
        c.get.return_value.json.return_value={'data':[dict(tag=k,value=v) for k,v in RULES.items()]}
        rules(c,True)
        c.post.assert_not_called()
