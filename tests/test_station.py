"""Executable acceptance examples, using temporary anonymous orders and inert media only."""
import base64
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import wave

import test_flow as fixtures
import workflow as f
from station import Server
from transit import Desk
from studio import h

ROOT=fixtures.ROOT


def layers():
    # Synthetic RGBA only. The paper is bright and the pocket covers the last row.
    b=bytes((21,29,34,255))*1080*1920
    paper=bytes((240,244,249,255))*30*40
    front=bytearray(len(b))
    k=4*(139*1080+20)
    front[k:k+120]=bytes((33,66,88,255))*30
    return dict(width=1080,height=1920,x=20,y=100,paperW=30,paperH=40,protect=20),b+paper+front


class Station(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp=Path(tmp.name)
        self.desk=Desk(self.tmp)
        self.start()

    def start(self,page='cover'):
        self.s=self.desk.call(dict(action='start',context=fixtures.fixture(page)))

    def query(self,action,**kw):
        return dict(order=self.s['order'],ticket=self.s['ticket'],action=action,**kw)

    def call(self,op,raw=b'',**kw):
        return self.desk.call(self.query(op,**kw),raw)

    def go(self,op,raw=b'',**kw):
        self.s=self.call(op,raw,**kw)

    def permit(self):
        if self.s['stage']==f.PICK:
            for r in self.s['display']['options']:
                if 'proof' in r:
                    self.call('media',name=r['proof'])
        if self.s['stage']==f.ACCEPT:
            self.call('media')
        return self.call('shown',display=self.s['display_id'])['permit']

    def answer(self,a):
        self.go('answer',permit=self.permit(),reply=a)

    def db(self):
        return self.desk.path(self.s['order'])

    def filled(self):
        data=fixtures.fill(f.load(self.db()))['data']
        data.pop('reviewed_sha256',None)
        return data

    def packet(self):
        r=self.call('task')['result']
        data=r['data']=self.filled()
        files={}
        for row in data.get('options',[]):
            if 'proof' not in row:
                continue
            name=row['proof'].replace('detail-','')
            row['proof']=name
            if name.endswith('.svg'):
                b=(ROOT/'examples'/name).read_bytes()
                if self.s['role']=='P2':
                    b=b.replace(b'540 960',b'540 280').replace(b'height="960"',b'height="280"')
            else:
                b=(self.tmp/name).read_bytes()
            files[row['id']]=dict(name=name,bytes=base64.b64encode(b).decode())
        return dict(result=r,files=files)

    def cycle(self):
        if self.s['stage'] in ('analyse','propose'):
            self.go('result',**self.packet())
        elif self.s['stage']==f.ANALYSIS:
            self.answer('确认分析')
        elif self.s['stage']==f.PICK:
            self.answer('选 B')
        else:
            self.fail('wrong test sequence')

    def to(self,role='MASTER',stage='production'):
        for _ in range(26):
            if self.s['role']==role and self.s['stage']==stage:
                return
            self.cycle()
        self.fail('role not reached')

    def plan(self,**kw):
        data=self.filled()
        del data['copy']
        data.update(kw)
        self.go('plan',data=data)

    def make(self):
        self.to()
        self.plan()
        meta,b=layers()
        self.go('render',raw=b,medium='cover',plan=self.s['handoff']['id'],meta=meta)

    def accept(self):
        self.call('media')
        self.go('review',digest=self.s['proof']['sha256'],data=self.filled())
        self.answer('接收本版')

    def test_demo_separated(self):
        self.s=self.desk.call({'action':'demo'})
        with self.assertRaises(ValueError):
            self.call('task')
        self.go('sample')
        self.answer('确认分析')
        self.go('sample')
        self.assertEqual(len(self.s['display']['options']),3)
        self.answer('选 B，先别做')
        self.assertEqual(self.s['stage'],'paused')
        self.answer('恢复推进')
        self.assertEqual((self.s['stage'],self.s['role']),('analyse','S2'))
        with self.assertRaises(ValueError):
            self.call('sample')

    def test_only_current_methods_and_no_approval_in_upload(self):
        task=self.call('task')
        self.assertIn('skills/brief-strategy/SKILL.md',task['methods'])
        self.assertNotIn('agents/art.md',task['methods'])
        self.assertNotIn(self.s['ticket'],json.dumps(task))
        for name in ['reply','ticket','accepted','stage','pick']:
            bad=self.packet()
            bad['result']['data'][name]=True
            with self.assertRaises(ValueError):
                self.call('result',**bad)
        self.assertEqual(len(self.call('history')['history']),1)

    def test_cli_cannot_write(self):
        record=f.load(self.db())
        with self.assertRaisesRegex(ValueError,'工作台'):
            f.load(self.db(),fixtures.fill(record))
        with self.assertRaises(ValueError):
            f.reuse_video(self.db(),self.tmp/'bad.sqlite',{})
        self.assertEqual(self.call('status')['last_turn'],0)

    def test_stale_display_and_restart(self):
        self.cycle()
        for reply in ['确认分析','选 A']:
            with self.assertRaises(ValueError):
                self.call('answer',permit='',reply=reply)
        permit=self.permit()
        self.desk=Desk(self.tmp)
        self.go('status')
        with self.assertRaises(ValueError):
            self.call('answer',permit=permit,reply='确认分析')
        q=self.query('answer',permit=self.permit(),reply='确认分析')
        self.s=self.desk.call(q)
        with self.assertRaises(ValueError):
            self.desk.call(q)
        self.assertEqual(self.s['stage'],'propose')
        self.assertEqual(self.s['locked'],{})

    def test_older_response_other_task_and_premature_choice(self):
        first=self.packet()
        self.start()
        with self.assertRaises(ValueError):
            self.call('result',**first)
        self.cycle()
        for a in ['直接出图','可以，请继续','选 A','确认分析，选 C']:
            with self.assertRaises(ValueError):
                self.answer(a)
        self.cycle()
        old=self.packet()
        self.go('rewind',reason='换一轮',target='S1')
        self.cycle()
        self.cycle()
        with self.assertRaises(ValueError):
            self.call('result',**old)
        self.assertEqual(self.s['round'],2)

    def test_no_early_work_or_export(self):
        for op in ('export','media','render','review','plan','selected'):
            with self.assertRaises(ValueError):
                self.call(op,from_role='P1')
        self.assertEqual(len(self.call('history')['history']),1)

    def test_three_drawings_rollback_and_selected_art(self):
        self.to('P1','propose')
        packet=self.packet()
        for key in ['B','C']:
            partial=copy.deepcopy(packet)
            del partial['files'][key]
            with self.assertRaises(ValueError):
                self.call('result',**partial)
        dup=copy.deepcopy(packet)
        dup['files']['C']['bytes']=dup['files']['B']['bytes']
        with self.assertRaises(ValueError):
            self.call('result',**dup)
        self.assertFalse(list(self.db().parent.glob('*.svg')))
        self.cycle()
        for r in self.s['display']['options']:
            self.assertEqual(self.call('media',name=r['proof'])[0],'image/svg+xml')
        self.cycle()
        self.assertEqual(self.call('selected',from_role='P1')[1],(ROOT/'examples/B.svg').read_bytes())
        self.assertEqual(self.call('task')['required_samples']['P1']['name'],'P1-B.svg')
        with self.assertRaises(ValueError):
            self.call('selected',from_role='P2')
        self.go('rewind',target='P1',reason='更换主场景')
        with self.assertRaises(ValueError):
            self.call('selected',from_role='P1')

    def test_no_selection_on_missing_preview(self):
        self.to('P1',f.PICK)
        for r in self.s['display']['options']:
            with self.assertRaisesRegex(ValueError,'预览'):
                self.call('shown',display=self.s['display_id'])
            self.call('media',name=r['proof'])
        self.assertIn('permit',self.call('shown',display=self.s['display_id']))
        self.desk=Desk(self.tmp)
        with self.assertRaisesRegex(ValueError,'预览'):
            self.call('shown',display=self.s['display_id'])

    def test_only_one_auxiliary_layer_after_permission(self):
        with self.assertRaises(ValueError):
            self.call('asset')
        self.to()
        self.plan()
        plan=self.s['handoff']['id']
        for prompt,allowed in [('https://example.invalid',True),('申请号',True),('剪辑纸',False)]:
            with self.assertRaises(ValueError):
                self.call('asset',plan=plan,description=prompt,reviewed=allowed)
        doc=self.call('asset',plan=plan,description='右边入画一片半透明的剪辑纸',reviewed=True)
        self.assertEqual(set(doc),{'format','ref','instruction','canvas','description'})
        self.assertNotIn(self.s['brief']['school'],json.dumps(doc,ensure_ascii=False))
        self.assertEqual(self.call('status')['stage'],'proof')
        self.go('rewind',target='S2',reason='更换故事')
        with self.assertRaises(ValueError):
            self.call('asset',plan=plan,description='剪辑纸',reviewed=True)

    def test_order_changed_blocks_press(self):
        self.to()
        self.plan()
        proof=self.s['handoff']['selected']['P1']['proof']
        (self.db().parent/proof).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.call('render',plan=self.s['handoff']['id'],medium='cover')
        self.go('status')
        self.assertEqual(self.s['stage'],'blocked')
        self.go('rewind',reason='重交主图',target='P1')
        self.assertEqual(sorted(self.s['locked']),['S1','S2','S3'])

    def test_rewind_invalidates_order_and_old_ticket(self):
        self.to()
        self.plan()
        q=self.query('render',medium='cover',plan=self.s['handoff']['id'])
        self.go('rewind',reason='改变文案',target='S3')
        with self.assertRaises(ValueError):
            self.desk.call(q)
        self.to()
        self.plan()
        q.update(ticket=self.s['ticket'])
        with self.assertRaisesRegex(ValueError,'旧制作单'):
            self.desk.call(q)

    def test_cover_protection_checks(self):
        self.to()
        self.plan()
        m,b=layers()
        args=dict(medium='cover',plan=self.s['handoff']['id'],meta=m)
        for broken in [b[:-1],b[:-(1080*1920*4)]+bytes(1080*1920*4)]:
            with self.assertRaises(ValueError):
                self.call('render',raw=broken,**args)
        arr=bytearray(b)
        arr[-1080*1920*4+4*(100*1080+20)+3]=1
        with self.assertRaisesRegex(ValueError,'遮住'):
            self.call('render',raw=arr,**args)
        self.assertEqual(self.call('status')['stage'],'proof')

    def test_cover_review_and_acceptance(self):
        self.make()
        proof=self.call('media')[1]
        self.assertEqual(h(proof),self.s['proof']['sha256'])
        data=self.filled()
        with self.assertRaises(ValueError):
            self.call('review',digest='previous',data=data)
        with self.assertRaises(ValueError):
            self.call('export')
        data['checks']['brand']['evidence']='待核'
        with self.assertRaises(ValueError):
            self.call('review',digest=h(proof),data=data)
        self.go('review',digest=h(proof),data=self.filled())
        with self.assertRaises(ValueError):
            self.call('export')
        self.answer('接收本版')
        self.assertEqual(self.call('export')[1],proof)
        self.assertFalse(self.s['publish'])
        self.go('rewind',target='QA',reason='重制待审稿')
        with self.assertRaises(ValueError):
            self.call('export')

    def test_parent_revoked_freezes_video(self):
        self.make()
        self.accept()
        parent=self.s
        auth=dict(reply='确认复用共同三项到本次视频',job='vid',rights='test only',seconds=3)
        self.go('transfer',**auth)
        self.assertEqual(self.s['role'],'V1')
        self.assertEqual(set(self.s['locked']),{'S1','S2','S3'})
        self.assertFalse(self.s['samples'])
        old=self.query('task')
        self.s=parent
        self.go('status')
        self.go('rewind',reason='撤销',target='S1')
        with self.assertRaisesRegex(ValueError,'原单'):
            self.desk.call(old)

    def test_mutated_accepted_file_not_released(self):
        self.make()
        self.accept()
        (self.db().parent/self.s['proof']['file']).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.call('export')

    def test_info_pages_and_job_evidence(self):
        for page in ['value','topic']:
            self.start(page)
            self.to()
            with self.assertRaises(ValueError):
                self.plan(source_note='')
            with self.assertRaises(ValueError):
                self.plan(jobs='fortune',job_sources=['synthetic'])
            self.plan(jobs='fortune',job_sources=['synthetic'],fortune_source='fixture list',group_link='fixture group')
            self.go('render',raw=bytes((2,4,8,255))*1080*1920,medium=page,plan=self.s['handoff']['id'],
                    meta=dict(width=1080,height=1920))
            self.assertIn('no_contacts',self.s['review_keys'])
            self.accept()
            self.assertEqual(self.call('export')[0],'image/png')

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'needs local FFmpeg')
    def test_media_handoff(self):
        self.start('video')
        for i,letter in enumerate('ABC'):
            with wave.open(str(self.tmp/(letter+'.wav')),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','not compressed'))
                w.writeframes(bytes((i,0))*8000)
        for n,c,wh in [('A','gray','144x256'),('B','blue','144x256'),('C','yellow','144x256'),('end','gray','1080x1920')]:
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color='+c+':s='+wh+':r=10',
                            '-f','lavfi','-i','anullsrc','-t','3','-c:v','mpeg4','-threads','1','-c:a','aac',
                            str(self.tmp/(n+'.mp4'))],check=True,timeout=45)
        self.to()
        self.plan()
        raw=(self.tmp/'end.mp4').read_bytes()
        self.go('render',raw=raw,plan=self.s['handoff']['id'],medium='video')
        self.assertIn('muted',self.s['review_keys'])
        self.accept()
        self.assertEqual(self.call('export')[1],raw)


class HTTP(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.desk=Server(tmp.name)
        self.addCleanup(self.desk.server_close)
        threading.Thread(target=self.desk.serve_forever,daemon=True).start()
        self.addCleanup(self.desk.shutdown)

    def fetch(self,q,raw=None,**headers):
        opts={'X-Desk-Key':self.desk.key,'Origin':self.desk.origin,'Content-Type':'application/json'}
        if raw is not None:
            opts.update({'X-Request':json.dumps(q),'Content-Type':'application/octet-stream'})
        opts.update(headers)
        with urlopen(Request(self.desk.origin+('/make' if raw is not None else '/do'),
                    data=json.dumps(q).encode() if raw is None else raw,headers=opts),timeout=20) as resp:
            return json.load(resp) if resp.headers.get_content_type()=='application/json' else resp.read()

    def test_header_checks(self):
        with urlopen(self.desk.origin,timeout=10) as html:
            body=html.read()
            self.assertNotIn(self.desk.key.encode(),body)
            self.assertEqual(html.headers['Cache-Control'],'no-store')
        for kw in [{'X-Desk-Key':'wrong'},{'Host':'wrong'},{'Origin':'https://example.invalid'}]:
            with self.assertRaises(HTTPError) as caught:
                self.fetch({'action':'demo'},**kw)
            self.assertEqual(caught.exception.code,403)
        self.assertFalse(self.fetch({'action':'list'})['items'])

    def test_http_cover(self):
        # One complete order over real loopback HTTP, through the same paths as the UI.
        t=Station()
        t.desk=self.desk.desk
        t.s=self.fetch(dict(action='start',context=fixtures.fixture()))
        while t.s['role']!='MASTER':
            st=t.s['stage']
            if st in ('analyse','propose'):
                t.s=self.fetch(t.query('result',**t.packet()))
            else:
                if st==f.PICK:
                    for o in t.s['display']['options']:
                        if 'proof' in o:
                            self.assertTrue(self.fetch(t.query('media',name=o['proof'])))
                nonce=self.fetch(t.query('shown',display=t.s['display_id']))
                t.s=self.fetch(t.query('answer',reply='选 A' if st==f.PICK else '确认分析',**nonce))
        data=t.filled()
        del data['copy']
        t.s=self.fetch(t.query('plan',data=data))
        meta,raw=layers()
        t.s=self.fetch(t.query('render',meta=meta,medium='cover',plan=t.s['handoff']['id']),raw)
        proof=self.fetch(t.query('media'))
        with self.assertRaises(HTTPError):
            self.fetch(t.query('export'))
        t.s=self.fetch(t.query('review',data=t.filled(),digest=h(proof)))
        self.fetch(t.query('media'))
        nonce=self.fetch(t.query('shown',display=t.s['display_id']))
        t.s=self.fetch(t.query('answer',reply='接收本版',**nonce))
        self.assertEqual(proof,self.fetch(t.query('export')))
