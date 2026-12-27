"""One explicit event per transaction. Local handoff checks, no identity provider or publishing."""
import argparse
import copy
import json
import re
import secrets
import sqlite3
import struct
import subprocess
import sys
import wave
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from studio import CONFIG, ROOT, artifact, chosen_option, h, require, word
from proofs import (context, media, pipeline, production, proposals, review_keys,
                    signature, source_id, txts, visual)

ANALYSIS='await_analysis_confirmation'
PICK='await_user_selection'
ACCEPT='await_acceptance'
USER=(ANALYSIS,PICK,'paused',ACCEPT)
NAMES={'analyse':'只做当前角色分析','propose':'只做当前角色三案',ANALYSIS:'等用户确认分析',
       PICK:'等用户选一案','paused':'已选，等用户明确恢复','production':'准备制作单',
       'proof':'仅按已核制作单做待审稿','review':'提交审校证据',ACCEPT:'等用户接收成品',
       'accepted':'已接收，未发布'}
LABELS={'analyse':'analysis','propose':'proposals','production':'production','proof':'proof','review':'review'}


def now():
    return datetime.now(timezone.utc).isoformat()


def initial(ctx):
    context(ctx)
    return dict(version=CONFIG['version'],handbook=source_id(),context=ctx,order=secrets.token_hex(12),
                stage='analyse',role='S1',round=1,turn=0,records={},ticket=secrets.token_hex(12))


def picked(state,role):
    r=state['records'][role]
    return next(x for x in r['offer']['options'] if x['id']==r['pick']['option'])


def current(s):
    return s['records'].get(s['role'],{})


def valid_files(s,base):
    for name,digest in [(n,d) for rec in s['records'].values() for n,d in rec.get('files',{}).items()]:
        require(h(artifact(base,name,{'.svg','.png','.wav','.mp4'}))==digest,'样稿已变，退回相应角色重新展示')
    if s.get('proof'):
        p=s['proof']
        require(h(artifact(base,p['file'],{'.png','.mp4'}))==p['sha256'], '待审文件已变，需另交新稿')


def identity(s):
    return dict(order=s['order'],job=s['context']['job'],page=s['context']['page'],
                role=s['role'],round=s['round'],ticket=s['ticket'],scope=signature(s['context']))


def show(s,base,check=True):
    if check:
        valid_files(s,base)
    rec=current(s)
    stage=s['stage']
    r={**identity(s),'version':s['version'],'stage':stage,'next':NAMES[stage],
       'last_turn':s['turn'],'publish':False,'production_open':stage=='proof',
       'locked':{k:v['pick']['option'] for k,v in s['records'].items() if 'pick' in v},
       'limit':'本地记录校验。展示、身份、事实与创意需对照用户原话、实际文件和审校证据。'}
    if s['role'] in CONFIG['profiles']:
        prof=CONFIG['profiles'][s['role']]
        r.update(role_name=prof['name'],manual=prof['file'],skills=pipeline(s['context'])[s['role']])
    if stage in USER:
        r['display_id']=s['display_id']
    if stage==ANALYSIS:
        r['display']=rec['analysis']
    if stage==PICK:
        r['display']=rec['offer']
    if stage=='paused':
        r['chosen']=rec['pick']['option']
    if stage=='review':
        r.update(review_keys=review_keys(s['context'],s['production']),proof=s['proof'])
    if stage==ACCEPT:
        r.update(proof=s['proof'],review=s['review'])
    if stage=='proof':
        r['handoff']={'id':s['production_id'],'plan':s['production'],
                      'selected':{k:picked(s,k) for k in s['records']}}
    if s.get('return_note'):
        r['revision']=s['return_note']
    return r


def await_user(s,stage,payload):
    s.update(stage=stage,display_id=signature([identity(s),stage,payload,s['turn']]))


def advance_role(s):
    order=list(pipeline(s['context']))
    i=order.index(s['role'])+1
    if i==len(order):
        s.update(role='MASTER', stage='production')
    else:
        s.update(role=order[i],stage='analyse')
    s.pop('return_note',None)


def reply(s,d):
    require(s['stage'] in USER and d.get('by')=='user','当前不接受代选或提前确认')
    require(d.get('display_id') and d['display_id']==s['display_id'],'不是当前展示版本')
    txts(d,'reply')
    raw=d['reply'].strip()
    rec=current(s)
    stamp=dict(by='user',reply=raw,turn=d['turn'],display_id=s['display_id'],at=now())
    if s['stage']==ANALYSIS:
        require(raw.rstrip('。！!') in ('确认分析','确认判断','确认这个判断','同意分析','同意这个判断'),
                '请只确认分析。含混答复或提前选案不能推进')
        rec['confirmed']=stamp
        s['stage']='propose'
    elif s['stage']==PICK:
        pause=re.fullmatch(r'(.*?)(?:，|,| +|但)(?:但)?(?:先别做|暂停|先暂停)',raw.rstrip('。！!'))
        opt=chosen_option(pause.group(1) if pause else raw)
        require(opt in ('A','B','C'),'须明确选择单案。混搭或修改请开新轮')
        rec['pick']=dict(stamp,option=opt)
        if pause:
            await_user(s,'paused',rec['pick'])
            return
        advance_role(s)
    elif s['stage']=='paused':
        require(raw.rstrip('。！!') in ('恢复推进','按已选方案继续','恢复制作'),'须明确恢复')
        rec['resume']=stamp
        advance_role(s)
    else:
        require(raw.rstrip('。！!') in ('验收通过','接收本版'),'需要明确验收')
        s.update(stage='accepted',accepted=stamp)
    s.pop('display_id',None)


def rewind(s,d):
    """Keep only decisions strictly upstream of a revision."""
    txts(d,'reason target')
    order=list(pipeline(s['context']))+['MASTER','QA']
    target=d['target']
    require(target in order and order.index(target)<=order.index(s['role']),'禁止跳到未到达的角色')
    ctx=d.get('context',s['context'])
    context(ctx)
    old=s['context']
    changed={k for k in set(ctx)|set(old) if old.get(k)!=ctx.get(k)}
    require(not changed.intersection({'job','page','school','programme'}),'换单、换校、换专业或换页请新建')
    if changed:
        earliest='S1'
        if changed=={'brand_version'}:
            earliest='V3' if ctx['page']=='video' else 'P2'
        require(order.index(target)<=order.index(earliest),'变更涉及更早环节，请退回 '+earliest)
    keep=set(order[:order.index(target)])
    s['records']={k:v for k,v in s['records'].items() if k in keep}
    if target!='QA':
        s.pop('production',None)
        s.pop('production_id',None)
    for k in ['proof','review','accepted','display_id']:
        s.pop(k,None)
    s.update(role=target,stage={'MASTER':'production','QA':'proof'}.get(target,'analyse'),
             context=ctx,round=s['round']+1,return_note=d['reason'])
    if target=='QA':
        s['role']='MASTER'


def event(s,d,base):
    """Apply only to a private snapshot; errors roll back the outer transaction."""
    require(isinstance(d,dict),'需一个事件')
    require(d.get('ticket')==s['ticket'],'票据失效或已处理，请读取最新状态')
    require(d.get('role')==s['role'],'角色不匹配')
    require(type(d.get('turn')) is int and d['turn']>s['turn'],'必须是后续独立消息')
    op=d.get('op')
    if op=='rewind':
        require(d.get('by') in ('user','studio'),'缺修改来源')
        rewind(s,d)
        valid_files(s,base)
    else:
        valid_files(s,base)
        if op=='reply':
            require(set(d)=={'by','role','turn','op','ticket','display_id','reply'},'一次只允许一个决定')
            reply(s,d)
        else:
            require(LABELS.get(s['stage'])==op and op, '当前阶段不允许该操作或还在等用户')
            require(d.get('by')==('reviewer' if op=='review' else 'studio'),'操作人不符')
            require(set(d)=={'by','role','turn','op','ticket','data'},'不接收额外选择或动作')
            data=d['data']
            require(isinstance(data,dict),'须提交对象')
            s['turn']=d['turn']
            if op=='analysis':
                txts(data,'judgement basis risk question')
                require(set(data)=={'judgement','basis','risk','question'},'本轮只能展示分析')
                s['records'][s['role']]={'analysis':data,'analysis_turn':d['turn']}
                await_user(s,ANALYSIS,data)
            elif op=='proposals':
                require(set(data)<= {'options','skills','variable'},'提案不允许预选')
                require('confirmed' in current(s),'分析未确认')
                files=proposals(s['context'],s['role'],data,base)
                if s['role']=='P2':
                    require(not set(files.values()).intersection(s['records']['P1']['files'].values()),
                            '局部实样不能照搬整页小图')
                current(s).update(offer=data,files=files,proposal_turn=d['turn'])
                await_user(s,PICK,[data,files])
            elif op=='production':
                require(all('pick' in s['records'].get(k,{}) for k in pipeline(s['context'])), '缺少逐角色选择')
                production(s['context'],data,picked(s,'S3')['copy'])
                s.update(production=data,production_id=signature([identity(s),s['records'],data]),stage='proof')
            elif op=='proof':
                txts(data,'file production_id')
                require(data['production_id']==s.get('production_id'),'制作单已失效')
                if s['context']['page']=='video':
                    digest,shape=media(base,data['file'],final=True)
                    require(abs(shape[0]-s['context']['seconds'])<=.1,'成片时长不符')
                else:
                    digest,_=visual(base,data['file'],final=True)
                require(all(digest not in rec.get('files',{}).values() for rec in s['records'].values()),
                        '已交样稿不能直接充当待审文件')
                s.update(proof=dict(file=data['file'],sha256=digest),role='QA',stage='review')
            elif op=='review':
                require(s['proof']['sha256']==data.get('reviewed_sha256'),'须绑定本版文件')
                txts(data,'reviewer risk')
                require(data.get('mode') in ('self','independent'),'要标明审校方式')
                checks=data.get('checks')
                required=set(review_keys(s['context'],s['production']))
                require(isinstance(checks,dict) and required<=set(checks),'审校缺项')
                for key,row in checks.items():
                    require(isinstance(row,dict) and row.get('result')=='pass' and word(row.get('evidence')),
                            '退修或待测 '+key)
                s['review']=data
                await_user(s,ACCEPT,[s['proof'],data])
    s.update(turn=d['turn'],ticket=secrets.token_hex(12))
    return s


def form(s):
    """Empty fields have no approval effect. Fill only after actually showing the item."""
    st=s['stage']
    require(st!='accepted','本单已结束')
    d=dict(ticket=s['ticket'],turn=s['turn']+1,role=s['role'])
    if st in USER:
        return dict(d,by='user',op='reply',display_id=s['display_id'],reply='')
    role=s['role']
    data={}
    if st=='analyse':
        data=dict(judgement='',basis='',risk='',question='')
    elif st=='propose':
        keys={'S1':'evidence sacrifice','S2':'framing silhouette','S3':'','P1':'proof framing silhouette',
              'P2':'proof','V1':'','V2':'proof','V3':'proof'}[role]
        data['skills']={k:dict(input='',change='',result='',check='',status='unverified')
                        for k in pipeline(s['context'])[role]}
        if role in ('P2','V2','V3'):
            data['variable']=''
        data['options']=[]
        for opt in 'ABC':
            row=dict(id=opt,title='',mechanism='',risk='',**dict.fromkeys(keys.split(),''))
            if role=='S3':
                row.update(copy=[])
            if role=='P1':
                row.update(centres=[])
            if role=='V1':
                row.update(shots=[dict(start=0,end=0,visual='',words='',sound='',transition='') for _ in range(3)])
            data['options'].append(row)
    elif st=='production':
        data=dict(copy=picked(s,'S3')['copy'],rights_evidence='',facts_evidence='',layer_plan='',
                  permissions_checked=False,approved_public_copy=False,rank='omit',rank_source='',
                  rank_scope='',jobs='directions',job_sources=[],source_note='',redaction_evidence='')
    elif st=='proof':
        data=dict(file='',production_id=s['production_id'])
    elif st=='review':
        data=dict(reviewed_sha256=s['proof']['sha256'],reviewer='',mode='self',risk='',
                  checks={k:dict(result='untested',evidence='') for k in review_keys(s['context'],s['production'])})
    return dict(d,op=LABELS[st],by='reviewer' if st=='review' else 'studio',data=data)

def session(path, create=False):
    path=Path(path).resolve()
    require(path.suffix=='.sqlite','使用独立 .sqlite 文件')
    if create:
        path.parent.mkdir(parents=True,exist_ok=True)
        # Exclusive creation keeps an existing order untouched.
        with path.open('xb'):
            pass
        path.chmod(0o600)
    require(path.is_file(), '找不到本地订单')
    conn=sqlite3.connect(path,timeout=5)
    conn.execute("BEGIN IMMEDIATE")
    if create:
        conn.execute('CREATE TABLE log(seq INTEGER PRIMARY KEY, at TEXT, event TEXT, state TEXT, digest TEXT)')
    return conn


def snapshots(db):
    prior=''
    last=None
    for stamp,action,body,digest in db.execute('SELECT at,event,state,digest FROM log ORDER BY seq'):
        require(signature([prior,stamp,action,body])==digest, '历史记录损坏')
        last=json.loads(body)
        prior=digest
    require(last and last.get('handbook')==source_id(),'手册或版本变化，请在原版本恢复，或新开单复核')
    return last,prior


def save(db,s,d,prior=''):
    stamp=now()
    event_text=json.dumps(d,ensure_ascii=False,allow_nan=False)
    body=json.dumps(s,ensure_ascii=False,allow_nan=False)
    db.execute('INSERT INTO log(at,event,state,digest) VALUES(?,?,?,?)',
               (stamp,event_text,body,signature([prior,stamp,event_text,body])))
    db.commit()


def start(path,ctx):
    s=initial(ctx)
    db=session(path,True)
    try:
        save(db,s,dict(op='start',context=ctx))
        return show(s,Path(path).resolve().parent)
    finally:
        db.close()


def load(path,action=None):
    base=Path(path).resolve().parent
    db=session(path)
    try:
        s,prior=snapshots(db)
        if action is not None:
            s=event(s,action,base)
            save(db,s,action,prior)
        return s
    finally:
        db.close()


def reuse_video(src,dst,permission):
    """Explicit, one-use transfer. No visual choices or raw files follow the copy."""
    db=session(src)
    try:
        parent,prior=snapshots(db)
        valid_files(parent,Path(src).resolve().parent)
        require(parent['context']['page']!='video' and parent['stage']=='accepted','原图尚未接收或已是短片')
        require(permission.get('by')=='user' and permission.get('reply')=='确认复用共同三项到本次视频'
                and permission.get('ticket')==parent['ticket'],'需要针对本次视频的明确授权')
        require(type(permission.get('turn')) is int and permission['turn']>parent['turn'],'须后续确认')
        txts(permission,'job rights_evidence')
        require(permission['job']!=parent['context']['job'],'新视频使用独立编号')
        ctx=dict(parent['context'],page='video',job=permission['job'],seconds=permission['seconds'],
                 careers=parent['context'].get('careers',False) or parent['context']['page']=='value',
                 letter=parent['context'].get('letter',False) or parent['context']['page']=='cover')
        new=initial(ctx)
        new.update(stage='analyse',role='V1',transfer=dict(parent=parent['order'],scope=signature(parent['context']),
                   parent_proof=parent['proof']['sha256'],rights=permission['rights_evidence'],at=now()))
        for k in ('S1','S2','S3'):
            selected=copy.deepcopy(picked(parent,k))
            new['records'][k]={'offer':{'options':[selected]},'pick':{'option':selected['id']},
                               'from':signature(parent['records'][k]),'transfer_only':True}
        # Consume before writing a new order. If interrupted, a fresh permit is needed.
        dest=session(dst,True)
        try:
            parent.update(ticket=secrets.token_hex(12),turn=permission['turn'])
            save(db,parent,dict(op='transfer',permission=permission,order=new['order']),prior)
            save(dest,new,dict(op='reuse',permission=permission))
        finally:
            dest.close()
        return show(new,Path(dst).resolve().parent)
    finally:
        db.close()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def evidence(s,base):
    """Separate a method's contributions from actual file and human checks."""
    valid_files(s,base)
    methods=[]
    for role,keys in pipeline(s['context']).items():
        rec=s['records'].get(role,{})
        offer=rec.get('offer',{})
        files=list(rec.get('files',{}))
        for key in keys:
            entry=offer.get('skills',{}).get(key)
            mode='待交付'
            if rec.get('transfer_only'):
                mode='沿用原单决定，未重新执行'
            elif entry:
                mode='有贡献记录，实物摘要已复核' if files else '有贡献记录，待核内容'
            methods.append(dict(role=role,skill=key,status=mode,contribution=entry,
                                pick=rec.get('pick',{}).get('option'),files=files))
    methods.append(dict(role='QA',skill='finish-review',
                        status='待交付' if not s.get('review') else '有审校记录',
                        contribution=s.get('review')))
    return {'order':s['order'],'round':s['round'],'methods':methods,
            'limit':'记录不证明独立执行或艺术效果。复用范围以原单为准。', 'publish':False}


def cli():
    parser=argparse.ArgumentParser(description='领域 7.0 本地交接。旧版检查另用 check 文件，不签发许可。')
    sub=parser.add_subparsers(dest='cmd',required=True)
    for k in ('start','status','form','send','back','history','evidence','guide','card','press','reuse-video'):
        cmd=sub.add_parser(k)
        cmd.add_argument('db',type=Path)
        if k=='reuse-video':
            cmd.add_argument('new_db',type=Path)
        if k in ('start','send','reuse-video','card','press'):
            cmd.add_argument('file',type=Path)
    a=parser.parse_args()
    try:
        base=a.db.resolve().parent
        if a.cmd=='start':
            result=start(a.db,read(a.file))
        elif a.cmd=='reuse-video':
            result=reuse_video(a.db,a.new_db,read(a.file))
        else:
            s=load(a.db,read(a.file) if a.cmd=='send' else None)
            if a.cmd=='form':
                valid_files(s,base)
                result=form(s)
            elif a.cmd=='back':
                result=dict(op='rewind',by='studio',role=s['role'],turn=s['turn']+1,
                            target='',ticket=s['ticket'],reason='')
            elif a.cmd=='evidence':
                result=evidence(s,base)
            elif a.cmd=='history':
                db=session(a.db)
                try:
                    result=[dict(seq=i,at=t,op=json.loads(e)['op'],stage=json.loads(st)['stage'],
                                 role=json.loads(st)['role'],turn=json.loads(st)['turn'],digest=dig)
                            for i,t,e,st,dig in db.execute('SELECT * FROM log ORDER BY seq')]
                finally:
                    db.close()
            elif a.cmd=='guide':
                valid_files(s,base)
                flow=pipeline(s['context'])
                if s['stage']=='review':
                    paths=[CONFIG['reviewer'],'skills/finish-review/SKILL.md']
                    if s['context']['page']=='video':
                        paths.append('skills/roughcut-review/SKILL.md')
                else:
                    require(s['role'] in flow and s['stage'] in ('analyse','propose'),'当前不可召集下一位')
                    paths=[CONFIG['roles'],CONFIG['profiles'][s['role']]['file']]
                    paths+=['skills/'+k+'/SKILL.md' for k in flow[s['role']]]
                print(json.dumps({'context':s['context'],'stage':s['stage'],'role':s['role'],
                                  'previous':{k:picked(s,k) for k,r in s['records'].items() if 'pick' in r},
                                  'analysis':current(s).get('analysis'),'revision':s.get('return_note')},
                                 ensure_ascii=False,indent=2))
                for p in paths:
                    print((ROOT/p).read_text(encoding='utf-8'))
                return 0
            elif a.cmd=='press':
                valid_files(s,base)
                require(s['stage']=='proof' and s['context']['page']=='cover', '仅获准制作的封面可以开合成台')
                require(a.file.suffix.lower()=='.html','请使用 .html')
                raw=(ROOT/'tools/press.html').read_text(encoding='utf-8')
                marker="const orderID = ''"
                require(raw.count(marker)==1,'合成台版本不符')
                html=raw.replace(marker,"const orderID = '"+s['production_id']+"'")
                with a.file.open('x',encoding='utf-8') as fp:
                    fp.write(html)
                result=dict(press=a.file.name,production_id=s['production_id'],publish=False)
            elif a.cmd=='card':
                from review_card import render
                valid_files(s,base)
                require(a.file.suffix.lower()=='.html','请使用 .html')
                html=render(s,base)
                with a.file.open('x',encoding='utf-8') as fp:
                    fp.write(html)
                result={'card':a.file.name,'stage':s['stage'],'publish':False}
            else:
                result=show(s,base)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0
    except (KeyError,TypeError,ValueError,IndexError,OSError,sqlite3.Error,ET.ParseError,
            subprocess.SubprocessError,struct.error,EOFError,wave.Error,OverflowError) as err:
        print(json.dumps(dict(next='stop',issue=str(err),publish=False),ensure_ascii=False),file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(cli())
