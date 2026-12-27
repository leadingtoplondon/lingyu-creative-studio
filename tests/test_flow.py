"""Protocol examples only. No real identities, approvals, admissions or published files."""
import copy
import json
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import workflow as f
from proofs import pipeline,signature
from review_card import render


def fixture(page='cover'):
    ctx=f.read(ROOT/'examples/start.json')
    ctx.update(page=page,rights_version='test-fixture',campus_anchor='test-only',
               evidence_ids=['test-only'])
    if page=='video':
        ctx['seconds']=3
    return ctx


def submit(s,base,op):
    d=f.form(s)
    if d['by']=='user':
        d['reply']=op
    else:
        d['data'].update(op)
    return f.event(copy.deepcopy(s),d,base)


def png():
    # A zero-filled technical fixture, never a customer image.
    def chunk(k,d):
        return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
    header=struct.pack('>IIBBBBB',1080,1920,1,0,0,0,0)
    return (bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',header)+
            chunk(b'IDAT',zlib.compress(bytes(136*1920)))+chunk(b'IEND',b''))


def fill(s):
    """Build synthetic per-role receipts to exercise the verifier."""
    d=f.form(s)
    stage=s['stage']
    if stage in f.USER:
        d['reply']={f.ANALYSIS:'确认分析',f.PICK:'选 B','paused':'恢复推进',f.ACCEPT:'验收通过'}[stage]
    elif stage=='analyse':
        d['data']=f.read(ROOT/'examples/analysis.json')
    elif stage=='propose':
        body=d['data']
        if 'variable' in body:
            body['variable']='范围测试'
        for k,v in body['skills'].items():
            v.update(input='synthetic input',result=k+' synthetic output',change=k+' synthetic change',
                     check='synthetic only',status='demonstrated')
        for i,row in enumerate(body['options']):
            letter=row['id']
            for field,val in list(row.items()):
                if val=='':
                    row[field]='sample '+field+' '+letter
            if 'copy' in row:
                row['copy']=['仅测试 '+letter]
            if 'proof' in row:
                row['proof']=('detail-' if s['role']=='P2' else '')+letter+{'V2':'.wav','V3':'.mp4'}.get(s['role'],'.svg')
            if 'centres' in row:
                row['centres']=[[15+i*25,20],[20,15+i*27],[50,80]]
            for j,shot in enumerate(row.get('shots',[])):
                shot.update(start=j,end=j+1,visual='镜头 '+letter,words='示意字幕',sound='环境',transition='切')
    elif stage=='production':
        d['data'].update(permissions_checked=True,approved_public_copy=True,source_note='example references',
                         facts_evidence='fixture only',rights_evidence='fixture only',
                         redaction_evidence='fixture only',layer_plan='no production')
    elif stage=='proof':
        d['data']['file']='end.mp4' if s['context']['page']=='video' else 'end.png'
    elif stage=='review':
        d['data'].update(reviewer='fixture',risk='测试数据无实际业务效力')
        for v in d['data']['checks'].values():
            v.update(result='pass',evidence='synthetic only')
    return d


class Controls(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.path=self.base/'studio.sqlite'
        for n in 'ABC':
            shutil.copy(ROOT/'examples'/(n+'.svg'),self.base)
            detail=(self.base/(n+'.svg')).read_text().replace('0 0 540 960','0 0 540 280')
            (self.base/('detail-'+n+'.svg')).write_text(detail)
        (self.base/'end.png').write_bytes(png())
        self.s=f.initial(fixture())

    def step(self,d=None):
        self.s=f.event(copy.deepcopy(self.s),d or fill(self.s),self.base)
        return self.s

    def reach(self,role,stage):
        for _ in range(40):
            if (self.s['role'],self.s['stage'])==(role,stage):
                return
            self.step()
        self.fail('unreachable')

    def expect_fail(self,d):
        start=signature(self.s)
        with self.assertRaises(ValueError):
            self.step(d)
        self.assertEqual(start,signature(self.s))

    def back(self,role,**patch):
        return dict(by='studio',role=self.s['role'],op='rewind',reason='test reset',
                    ticket=self.s['ticket'],target=role,turn=self.s['turn']+1,**patch)

    def test_four_openings_no_previews(self):
        for k in ('cover','value','topic','video'):
            self.s=f.initial(fixture(k))
            self.step()
            r=f.show(self.s,self.base)
            self.assertEqual((r['role'],r['stage']),('S1',f.ANALYSIS))
            self.assertNotIn('options',r['display'])
            self.assertFalse(r['production_open'])
            self.assertFalse(r['publish'])

    def test_cannot_seed_pick(self):
        with self.assertRaises(ValueError):
            f.initial(dict(fixture(),pick='A'))
        doc=fill(self.s)
        doc['data']['options']=[]
        self.expect_fail(doc)

    def test_wrong_op_or_wrong_role(self):
        d=fill(self.s)
        for change in [dict(op='production'),dict(role='P1'),dict(op='proposals'),dict(op='reply'),dict(pick='B')]:
            self.expect_fail(dict(d,**change))

    def test_analysis_before_ideas(self):
        self.step()
        d=fill(self.s)
        for change in [dict(reply='同意'),dict(reply='继续'),dict(reply='选B'),dict(reply='确认分析，直接做'),
                       dict(by='studio'),dict(turn=1),dict(turn=True),dict(display_id='old')]:
            self.expect_fail(dict(d,**change))
        self.step()
        self.assertEqual(self.s['stage'],'propose')
        self.expect_fail(d)

    def test_choice_only_unlocks_next_analysis(self):
        self.reach('S1',f.PICK)
        d=fill(self.s)
        for x in ('继续','确认分析','A 和 C','偏向 B','都可以','B 但改一下','先拿 A 的字试试看'):
            self.expect_fail(dict(d,reply=x))
        self.step()
        self.assertEqual((self.s['role'],self.s['stage']),('S2','analyse'))
        self.expect_fail(d)
        self.step()
        self.expect_fail(dict(d,ticket=self.s['ticket'],role='S2',turn=9))

    def test_pause_resume(self):
        self.reach('S2',f.PICK)
        self.step(dict(fill(self.s),reply='选 B，先别做'))
        self.assertEqual(self.s['stage'],'paused')
        self.expect_fail(dict(fill(self.s),reply='继续'))
        self.step()
        self.assertEqual(self.s['role'],'S3')

    def test_no_missing_skill(self):
        self.reach('S1','propose')
        d=fill(self.s)
        d['data']['skills'].pop('evidence-desk')
        self.expect_fail(d)
        for x in ({'status':'unverified'},{'change':'已读'},{'check':''}):
            d=fill(self.s)
            d['data']['skills']['brief-strategy'].update(x)
            self.expect_fail(d)

    def test_avoid_duplicate_receipts(self):
        self.reach('S1','propose')
        d=fill(self.s)
        d['data']['skills']['brief-strategy']=d['data']['skills']['evidence-desk']
        self.expect_fail(d)

    def test_stale_proposal_round(self):
        self.reach('S1',f.PICK)
        old=fill(self.s)
        self.step(self.back('S1'))
        self.reach('S1',f.PICK)
        self.expect_fail(dict(old,ticket=self.s['ticket'],turn=15))

    def test_evidence_or_permission_change(self):
        self.reach('P2','analyse')
        for change in [dict(evidence_ids=['next']),dict(asset_version='new'),dict(rights_version='new'),
                       dict(campus_anchor='new'),dict(source_version='new')]:
            self.expect_fail(self.back('P2',context=dict(self.s['context'],**change)))
        self.step(self.back('S1',context=dict(self.s['context'],evidence_ids=['next'])))
        self.assertFalse(self.s['records'])

    def test_keep_upstream_brand_only(self):
        self.reach('MASTER','production')
        self.step(self.back('P2',context=dict(self.s['context'],brand_version='brand-next')))
        self.assertEqual(list(self.s['records']),['S1','S2','S3','P1'])
        self.assertEqual(self.s['round'],2)

    def test_skip_via_rewind(self):
        self.expect_fail(self.back('P2'))
        self.expect_fail(self.back('MASTER'))
        self.expect_fail(self.back('QA'))

    def test_three_different_artifacts_and_geometry(self):
        self.reach('P1','propose')
        for change in [{'proof':'A.svg'},{'proof':'end.png','centres':[[40,20],[20,42],[50,80]]},
                       {'centres':[[15,20],[20,15],[50,80]]}]:
            d=fill(self.s)
            d['data']['options'][2].update(change)
            self.expect_fail(d)
        d=fill(self.s)
        d['data']['options'].pop()
        self.expect_fail(d)
        d=fill(self.s)
        d['data']['pick']='C'
        self.expect_fail(d)

    def test_changed_even_unchosen_file(self):
        self.reach('P2','analyse')
        a=self.base/'A.svg'
        a.write_bytes(a.read_bytes()+b'\n')
        self.expect_fail(fill(self.s))
        self.step(self.back('P1'))
        self.assertEqual(self.s['role'],'P1')

    def test_all_poster_routes(self):
        for page in ('cover','value','topic'):
            self.s=f.initial(fixture(page))
            self.reach('MASTER','production')
            self.assertEqual(self.s['turn'],20)
            self.assertEqual(len(self.s['records']),5)
            self.step()
            self.assertTrue(f.show(self.s,self.base)['production_open'])
            self.reach('QA','accepted')
            self.assertFalse(f.show(self.s,self.base)['publish'])

    def test_content_is_locked(self):
        self.reach('MASTER','production')
        for change in [dict(copy=['new']),dict(permissions_checked=False),dict(rank='verified'),
                       dict(jobs='fortune'),dict(redaction_evidence=''),dict(asset_request='录取信',asset_privacy_reviewed=True)]:
            d=fill(self.s)
            d['data'].update(change)
            self.expect_fail(d)

    def test_review_one_failure_not_averaged(self):
        self.reach('QA','review')
        for change in ('privacy','code_left','code_right'):
            d=fill(self.s)
            d['data']['checks'][change]['result']='untested'
            self.expect_fail(d)
        self.step()
        self.expect_fail(dict(fill(self.s),reply='继续'))
        (self.base/'end.png').write_bytes(b'changed')
        self.expect_fail(fill(self.s))

    def test_storage_reopen_duplicate_and_recover(self):
        f.start(self.path,fixture())
        s=f.load(self.path)
        d=fill(s)
        a=f.load(self.path,d)
        self.assertEqual(a,f.load(self.path))
        with self.assertRaises(ValueError):
            f.load(self.path,d)
        self.assertEqual(a,f.load(self.path))
        with self.assertRaises(FileExistsError):
            f.start(self.path,fixture())
        with sqlite3.connect(self.path) as con:
            con.execute("update log set state='{}' where seq=1")
        with self.assertRaises(ValueError):
            f.load(self.path)

    def test_fork_requires_approval(self):
        f.start(self.path,fixture())
        s=f.load(self.path)
        for _ in range(24):
            s=f.load(self.path,fill(s))
        self.assertEqual(s['stage'],'accepted')
        dest=self.base/'movie.sqlite'
        permit=dict(by='user',ticket=s['ticket'],turn=40,job='CLIP',seconds=3,
                    rights_evidence='fixture only',reply='确认复用共同三项到本次视频')
        with self.assertRaises(ValueError):
            f.reuse_video(self.path,dest,dict(permit,reply='继续'))
        out=f.reuse_video(self.path,dest,permit)
        self.assertEqual(out['role'],'V1')
        self.assertEqual(list(out['locked']),['S1','S2','S3'])
        self.assertFalse(out['production_open'])
        with self.assertRaises(ValueError):
            f.reuse_video(self.path,self.base/'again.sqlite',permit)

    def test_storyboard_timing(self):
        self.s=f.initial(fixture('video'))
        self.reach('V1','propose')
        d=fill(self.s)
        d['data']['options'][0]['shots'][1]['start']=.5
        self.expect_fail(d)
        self.reach('V2','propose')
        with self.assertRaises((ValueError,OSError)):
            self.step()

    def test_real_wav_lengths(self):
        self.s=f.initial(fixture('video'))
        self.reach('V2','propose')
        for i,l in enumerate('ABCC'):
            with wave.open(str(self.base/(l+'.wav')),'wb') as fobj:
                fobj.setparams((1,2,8000,0,'NONE','not compressed'))
                fobj.writeframes(bytes([i,0])*(4000 if i==2 else 8000))
            if i==2:
                self.expect_fail(fill(self.s))
        self.step()
        self.assertEqual(self.s['stage'],f.PICK)
        self.assertEqual(render(self.s,self.base).count('<audio '),3)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'needs local FFmpeg')
    def test_real_mp4(self):
        self.test_real_wav_lengths()
        self.step()
        self.step()
        for name,color,wh in [('A','gray','144x256'),('B','blue','144x256'),
                              ('C','yellow','144x256'),('end','gray','1080x1920')]:
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color='+color+':s='+wh+':r=10',
                            '-f','lavfi','-i','anullsrc','-t','3','-c:v','mpeg4','-threads','1','-c:a','aac',
                            str(self.base/(name+'.mp4'))],check=True,timeout=45)
        self.reach('QA','accepted')
        self.assertIn('frame_privacy',self.s['review']['checks'])

    def test_card_only_current_choice(self):
        a=fill(self.s)
        a['data']['risk']='<script>alert(1)</script>'
        self.step(a)
        card=render(self.s,self.base)
        self.assertNotIn('<script>alert',card)
        self.assertNotIn('选 A',card)
        self.assertIn('确认分析',card)
        self.reach('P1',f.PICK)
        card=render(self.s,self.base)
        self.assertEqual(card.count('data:image/svg+xml;base64,'),3)
        self.assertNotIn('end.png',card)

    def test_no_extra_routes_or_runtime_aliases(self):
        self.assertEqual(set(f.CONFIG['pipelines']),{'cover','value','topic','video'})
        for key in f.CONFIG['pipelines']:
            stages=pipeline(fixture(key))
            self.assertEqual({k for group in stages.values() for k in group}|{'finish-review'},
                             set(f.CONFIG['routes'][key]))
        self.assertEqual(len(f.CONFIG['profiles']),8)
        self.assertTrue(all((ROOT/p['file']).is_file() for p in f.CONFIG['profiles'].values()))

    def test_no_whole_layout_as_detail(self):
        self.reach('P2','propose')
        d=fill(self.s)
        for r in d['data']['options']:
            r['proof']=r['id']+'.svg'
        self.expect_fail(d)

    def test_legacy_change_evidence(self):
        import studio as old
        job=f.read(ROOT/'examples/brief.json')
        a=old.check(job,self.base)
        job['evidence_ids']=['replacement']
        self.assertNotEqual(a['board_id'],old.check(job,self.base)['board_id'])

    def test_job_press_release(self):
        cli=[sys.executable,'-B',str(ROOT/'tools/studio.py')]
        f.start(self.path,fixture())
        target=self.base/'table.html'
        cmd=cli+['press',str(self.path),str(target)]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
        self.assertFalse(target.exists())
        s=f.load(self.path)
        for _ in range(21):
            s=f.load(self.path,fill(s))
        subprocess.run(cmd,capture_output=True,check=True)
        self.assertIn(s['production_id'],target.read_text())
        self.assertNotIn(s['context']['brief'],target.read_text())
        self.assertIn("const orderID = ''",(ROOT/'tools/press.html').read_text())

    def test_one_turn_one_action(self):
        self.reach('S1',f.ANALYSIS)
        self.expect_fail(dict(fill(self.s),pick='A'))
        self.step()
        d=fill(self.s)
        d['data']['options'][0]['proof']='../../secret.png'
        self.expect_fail(d)

    def test_reverse_to_evidence_after_qa(self):
        self.reach('QA',f.ACCEPT)
        self.step(self.back('S1',context=dict(self.s['context'],source_version='rev')))
        self.assertNotIn('proof',self.s)
        self.assertNotIn('production',self.s)
        self.assertNotIn('review',self.s)
        self.assertEqual(self.s['stage'],'analyse')

    def test_stale_final_review(self):
        self.reach('QA','review')
        d=fill(self.s)
        d['data']['reviewed_sha256']='stale'
        self.expect_fail(d)
        self.step(self.back('QA'))
        self.assertEqual(self.s['stage'],'proof')
        self.expect_fail(d)

    @unittest.skipUnless(shutil.which('node'),'Node is optional')
    def test_walkthrough_interactions(self):
        js=(ROOT/'examples/walkthrough.html').read_text().split('<script>')[1].split('</script>')[0]
        before="""const assert=require('assert');
let click; const target={},hint={};
const document={getElementById:id=>id==='page'?target:hint,
  querySelectorAll:()=>Array.from({length:3},()=>({dataset:{}})),addEventListener:(_,fn)=>click=k=>fn({target:{dataset:{do:k}}})};
const window={scrollTo(){}};"""
        after="""
assert(!target.innerHTML.includes('选 A'));click('B');assert.equal(state,0);
click('hold');assert.equal(state,0);click('confirm');assert.equal(state,1);
click('reject');assert.equal(state,1);assert(!target.innerHTML.includes('创意总监'));
for(let k of ['A','B','C']){
 click(k);assert.equal(state,2);assert.equal(selected[0],k);
 assert(target.innerHTML.includes('创意总监'));assert(!target.innerHTML.includes('选 A</button>'));
 click('end');assert.equal(state,2);click('back');assert.equal(state,1);assert.equal(selected,null);
}
click('reset');assert.equal(state,0);
"""
        subprocess.run(['node','-e',before+js+after],check=True,timeout=15)

    @unittest.skipUnless(shutil.which('node'),'Node is optional')
    def test_generated_card_answer_round_trip(self):
        self.step()
        self.step()
        self.step()
        js=render(self.s,self.base).split('<script>')[1].split('</script>')[0]
        before="""const buttons=['选 A','选 B','选 C'].map(answer=>({dataset:{answer}}));
let receipt; const URL={createObjectURL:r=>{receipt=r;return 'blob:test'},revokeObjectURL:()=>{}};
const document={querySelectorAll:()=>buttons,createElement:()=>({click(){}}),getElementById:()=>({})};
const setTimeout=()=>{};"""
        after="buttons[2].onclick();receipt.text().then(r=>console.log(r));"
        out=subprocess.run(['node','-e',before+js+after],check=True,capture_output=True,text=True,timeout=15)
        d=json.loads(out.stdout)
        self.step(d)
        self.assertEqual(f.picked(self.s,'S1')['id'],'C')
        self.assertEqual(self.s['role'],'S2')
        self.expect_fail(d)


    def test_evidence_report_distinguishes_claim_and_file(self):
        self.reach('P1',f.PICK)
        rows={i['skill']:i for i in f.evidence(self.s,self.base)['methods']}
        self.assertEqual(rows['type-rank']['status'],'待交付')
        self.assertEqual(len(rows['key-art']['files']),3)
        self.assertIsNone(rows['key-art']['pick'])
        self.assertEqual(rows['concept-lab']['pick'],'B')
        self.assertFalse(rows['concept-lab']['files'])
        self.assertIn('待核内容',rows['concept-lab']['status'])

    def test_unresolved_source_never_unlocks(self):
        self.s=f.initial(f.read(ROOT/'examples/start.json'))
        self.reach('MASTER','production')
        self.expect_fail(fill(self.s))
