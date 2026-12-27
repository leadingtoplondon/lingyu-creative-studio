import json
import subprocess
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import studio as s


class Checks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.job=json.loads((ROOT/'examples/brief.json').read_text(encoding='utf-8'))
        for name in 'ABC':
            shutil.copyfile(ROOT/('examples/'+name+'.svg'),self.base/(name+'.svg'))

    def run_job(self):
        return s.check(self.job,self.base)

    def block(self,pattern):
        with self.assertRaisesRegex(ValueError,pattern):
            self.run_job()

    def material(self, option='B'):
        # 合成测试记录，仅用于本地回归。
        board=self.run_job()
        self.job.update(stage='material',permissions_checked=True,approved_public_copy=True,
                        pick=option,selected_proof_hash=board['proof_hashes'][option],
                        selection=dict(by='user', board_id=board['board_id'], option=option,
                                       shown_turn=3, reply_turn=4, reply='选 '+option))

    def test_seven_routes(self):
        self.assertEqual(len(s.ROUTES),7)
        all_keys=set()
        for page,keys in s.ROUTES.items():
            contents=s.route(page)
            self.assertIn('Studio Director',contents)
            for k in keys:
                all_keys.add(k)
                self.assertIn('name: '+k+'\n',contents)
        self.assertEqual(all_keys,{x.name for x in (ROOT/'skills').iterdir() if x.is_dir()})
        self.assertEqual(len(all_keys),18)

    def test_demo(self):
        self.assertEqual(self.run_job()['next'],'await_user_selection')
        self.assertFalse(self.run_job()['publish'])

    def test_two_only(self):
        self.job['candidates'].pop()
        self.block('三张小稿')

    def test_first_response_is_not_a_pick(self):
        for page in ('cover','value','topic'):
            self.job['page']=page
            first=self.run_job()
            self.assertIsNone(first['pick'])
            self.assertEqual(first['next'],'await_user_selection')
            self.assertNotIn('image_brief',first)
            self.assertFalse(first['publish'])

    def test_cli_stops(self):
        proc=subprocess.run([sys.executable,'-B',str(ROOT/'tools'/'studio.py'),'check',
                             str(ROOT/'examples'/'brief.json')],capture_output=True,text=True)
        self.assertEqual(proc.returncode,3)
        self.assertEqual(json.loads(proc.stdout)['next'],'await_user_selection')

    def test_prepicked_example_rejected(self):
        self.job['pick']='B'
        self.block('不可预选')

    def test_material_without_reply(self):
        self.job.update(stage='material',permissions_checked=True,approved_public_copy=True)
        self.block('等待用户选择')
        self.job.update(pick='A')
        self.block('用户选择记录')

    def test_review_without_reply(self):
        self.job.update(stage='review',pick='C')
        self.block('用户选择记录')

    def test_ambiguous_not_consent(self):
        self.material()
        for t in ['继续','好的','你决定','B 和 C 都行','B 比较好看','选 B 但先别做','不选B','选 B？','同意','A','B改一下','']:
            self.job['selection']['reply']=t
            self.block('未明确')

    def test_consent_requires_new_user_turn(self):
        self.material()
        receipt=self.job['selection']
        receipt['by']='assistant'
        self.block('用户选择记录')
        receipt['by']='user'
        for n in [1,3,0,-1,False,None]:
            receipt['reply_turn']=n
            self.block('独立的用户回复')

    def test_all_options_can_be_chosen(self):
        for choice,word in [('A','A'),('B','第二张'),('C','按 C 做')]:
            self.job.update(stage='concept',pick='',selection=None)
            self.material(choice)
            self.job['selection']['reply']=word
            self.assertEqual(self.run_job()['pick'],choice)
            self.assertFalse(self.run_job()['publish'])

    def test_round_and_page_binding(self):
        self.material()
        self.job['round_id']='next'
        self.block('失效')
        self.job.update(round_id='sample-cover-r1',page='topic')
        self.block('失效')

    def test_another_thumbnail_changed(self):
        self.material()
        other=self.base/'A.svg'
        other.write_text(other.read_text()+' ')
        self.block('失效')

    def test_invalid_option_label(self):
        self.job['candidates'][0]['id']='D'
        self.block('候选编号')

    def test_explicit_gate_in_every_creative_route(self):
        for page in s.CREATIVE:
            text=s.route(page)
            self.assertIn('await_user_selection',text)
            self.assertNotIn('不需要用户例行选稿',text)
            self.assertNotIn('默认连续完成',text)
            self.assertIn('await_analysis_confirmation',text)

    def test_duplicate_proof(self):
        self.job['candidates'][0]['proof']='B.svg'
        self.block('重复')

    def test_duplicate_idea(self):
        for k in ('mechanism','framing'):
            self.job['candidates'][0][k]=self.job['candidates'][2][k]
        self.block('两稿')

    def test_path_escape(self):
        self.job['candidates'][0]['proof']='../x.svg'
        self.block('越界')

    def test_wrong_shape(self):
        p=self.base/'C.svg'
        p.write_text(p.read_text().replace('0 0 540 960','0 0 540 958'))
        self.block('9:16')

    def test_missing_decision(self):
        self.job['candidates'][0]['decision']=''
        self.block('每稿')

    def test_concept_changed(self):
        self.material()
        p=self.base/'B.svg'
        p.write_text(p.read_text()+' ')
        self.block('失效')

    def test_permissions(self):
        self.material()
        self.job['permissions_checked']=False
        self.block('授权')

    def test_rank_unverified(self):
        self.material()
        self.job['rank_source']=''
        self.block('排名来源')

    def test_rank_omit(self):
        self.material()
        self.job['rank']='omit'
        self.block('残留')

    def test_no_image_needed(self):
        self.material()
        self.assertEqual(self.run_job()['next'],'role_review_required')

    def test_asset(self):
        self.material()
        self.job.update(asset_request='窗边纸张',asset_privacy_reviewed=True)
        result=self.run_job()
        self.assertEqual(result['next'],'role_review_required')
        self.assertNotIn('image_brief',result)

    def test_sensitive(self):
        self.material()
        self.job.update(asset_request='student@example.invalid',asset_privacy_reviewed=True)
        self.block('私人')

    def test_careers(self):
        self.job.update(page='value',jobs='fortune',job_sources=['reference'])
        self.material()
        self.block('集团关系')

    def test_contacts(self):
        self.job.update(page='topic',copy=['咨询电话'])
        self.material()
        self.block('内页')

    def test_review_without_file(self):
        self.material()
        self.job.update(stage='review')
        self.block('本地相对路径')

    def test_review_bound_to_real_file_bytes(self):
        # Only tests header and record handling with artificial bytes. No image claim.
        self.material()
        def chunk(k,d):
            return s.struct.pack('>I',len(d))+k+d+s.struct.pack('>I',s.zlib.crc32(k+d))
        hdr=s.struct.pack('>IIBBBBB',1080,1920,1,0,0,0,0)
        b=bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',hdr)+chunk(b'IDAT',s.zlib.compress(bytes(136*1920)))+chunk(b'IEND',b'')
        with self.assertRaisesRegex(ValueError,'PNG'):
            s.size(b[:-10]+b'xx'+b[-8:])
        (self.base/'case.png').write_bytes(b)
        self.job.update(stage='review',proof_png='case.png',reviewed_sha256='old')
        self.block('SHA-256')
        self.job['reviewed_sha256']=s.h(b)
        remaining=self.run_job()['missing']
        self.assertIn('code_left',remaining)
        self.job['checks']={k:{'result':'pass','evidence':'test-only'} for k in remaining}
        self.job['checks']['privacy']['result']='untested'
        self.assertEqual(self.run_job()['missing'],['privacy'])
        self.job['checks']['privacy']['result']='pass'
        self.assertEqual(self.run_job()['next'],'role_review_required')
        self.assertFalse(self.run_job()['publish'])


if __name__=='__main__':
    unittest.main()
