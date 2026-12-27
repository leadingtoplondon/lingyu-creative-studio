#!/usr/bin/env python3
"""工作室 7.0。新单用 start、status、form、send。旧稿 check 仅作结构复核。"""
import argparse
import hashlib
import itertools
import json
import re
import struct
import sys
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT/'routes.json').read_text(encoding='utf8'))
ROUTES = CONFIG['routes']
CREATIVE = ('cover', 'value', 'topic')


def route(page):
    """只拼接本任务要用的角色与技能，输出可传给文字助手的说明。"""
    paths = [CONFIG['roles']] + [CONFIG['profiles'][role]['file'] for role in CONFIG['pipelines'].get(page,{})]
    paths += [CONFIG['reviewer']] + ['skills/'+key+'/SKILL.md' for key in ROUTES[page]]
    return '\n\n'.join((ROOT/path).read_text(encoding='utf8') for path in paths)


def template(page):
    return {'page': page, 'stage': 'concept', 'round_id': '', 'selection': None,
            'brief': '', 'campus_anchor': '',
            'choice': '', 'copy': [], 'evidence_ids': [], 'approved_public_copy': False,
            'candidates': [dict(id=i, proof='', mechanism='', framing='', silhouette='',
                                risk='', decision='') for i in 'ABC'],
            'pick': '', 'asset_request': '', 'permissions_checked': False,
            'rank': 'omit', 'rank_source': '', 'jobs': 'directions', 'job_sources': [],
            'proof_png': '', 'checks': {}}


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def word(s):
    return isinstance(s, str) and bool(s.strip())


def strings(xs):
    return isinstance(xs, list) and bool(xs) and all(map(word, xs))


def artifact(base, name, suffixes):
    require(word(name) and not Path(name).is_absolute(), '须填写本地相对路径')
    p = (base/name).resolve()
    require(base in p.parents and p.suffix.lower() in suffixes and p.is_file(), '缺少受支持的本地文件或路径越界')
    require(0 < p.stat().st_size <= 80000000, '文件为空或太大')
    return p.read_bytes()


def size(data):
    """轻量结构检查，不声称验证图片内容或完整解码。"""
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        require(len(data)>40 and data[12:16]==b'IHDR' and b'IDAT' in data and
                data[-8:-4]==b'IEND', 'PNG 结构不完整')
        pos=8
        while pos<len(data):
            require(len(data)-pos>=12,'PNG 数据截断')
            length=struct.unpack('>I',data[pos:pos+4])[0]
            end=pos+length+8
            require(end+4<=len(data),'PNG 数据块越界')
            require(zlib.crc32(data[pos+4:end])==struct.unpack('>I',data[end:end+4])[0],'PNG 校验错误')
            pos=end+4
        return struct.unpack('>II',data[16:24])
    require(len(data)<1500000 and b'<!DOCTYPE' not in data.upper(), '不接收复杂 XML')
    root=ET.fromstring(data)
    require(root.tag.split('}')[-1]=='svg' and len(list(root.iter()))>=4,'需要非空 SVG 小稿')
    _,_,width,height=map(float,root.attrib['viewBox'].replace(',',' ').split())
    return width,height


def h(data):
    return hashlib.sha256(data).hexdigest()


def chosen_option(text):
    """识别只含明确选择的短答。绝不从句子中截取一个字母当作授权。"""
    if not word(text):
        return None
    label=re.fullmatch(
        r'(?:请|我)?(?:选|选定|选择|确认|就选|按|用)? *(?:方案 *)?'
        r'([ABCabcＡＢＣａｂｃ]|第[一二三123]张) *(?:方案)? *(?:做|制作|出正式稿)?[!！。.]?',
        text.strip())
    if not label:
        return None
    token=label.group(1).upper()
    if token.startswith('第'):
        return 'ABC'['一二三123'.index(token[1]) % 3]
    return 'ABC'['ＡＢＣ'.index(token)] if token in 'ＡＢＣ' else token


def confirm_selection(job, ids, board_id):
    """只验证选稿记录的一致性。真实性仍需以原会话为准。"""
    pick=job.get('pick')
    receipt=job.get('selection')
    require(word(pick) and pick in ids,'请先展示本轮 A、B、C 并等待用户选择')
    require(isinstance(receipt,dict) and receipt.get('by')=='user','缺少用户选择记录')
    require(receipt.get('option')==pick and chosen_option(receipt.get('reply'))==pick,
            '未明确选定唯一方案或与登记不一致')
    shown,reply=receipt.get('shown_turn'),receipt.get('reply_turn')
    require(type(shown) is int and type(reply) is int and 0<shown<reply,
            '请先展示，再等待独立的用户回复')
    require(receipt.get('board_id')==board_id,'本轮选稿记录已失效，须重新展示')
    require(job.get('selected_proof_hash')==ids[pick],'入选小稿摘要不一致')
    return pick


def check(job, base):
    """每次重读实物。声明仅为自报，不能证明读者反应、授权、事实与真伪。"""
    base=Path(base).resolve()
    require(isinstance(job,dict),'任务格式错误')
    page=job.get('page')
    require(page in CREATIVE,'check 仅用于新作 cover/value/topic，局改使用 press.html')
    stage=job.get('stage')
    require(stage in ('concept','material','review'),'阶段未知')
    for k in ('brief','campus_anchor','choice','round_id'):
        require(word(job.get(k)),'缺少 '+k)
    require(strings(job.get('copy')) and strings(job.get('evidence_ids')),'缺少分行文案或证据编号')
    options=job.get('candidates')
    require(isinstance(options,list) and len(options)==3,'需要且仅需三张小稿')
    seen,ids=set(),{}
    fields=('mechanism','framing','silhouette')
    for c in options:
        require(isinstance(c,dict) and all(word(c.get(k)) for k in fields+('id','proof','risk','decision')),'每稿须含风格以外的差异、风险和取舍')
        require(c['id'] in ('A','B','C'), '候选编号必须是 A、B、C')
        data=artifact(base,c['proof'],{'.svg','.png'})
        w,ht=size(data)
        require(w>=144 and w*16==ht*9,'小稿须为 9:16 且宽至少 144')
        digest=h(data)
        require(digest not in seen and c['id'] not in ids,'重复小稿或编号')
        seen.add(digest)
        ids[c['id']]=digest
    for x,y in itertools.combinations(options,2):
        require(sum(x[k].strip().casefold()!=y[k].strip().casefold() for k in fields)>=2,'两稿至少应有两种结构差异')
    # 绑定这一版的三个文件、页型和轮次，避免把其他轮的“B”移用到当前任务。
    meta={k:job[k] for k in ('round_id','page','brief','campus_anchor','choice','copy','evidence_ids','candidates')}
    meta.update(proofs=ids,version=CONFIG['version'])
    board_id=h(json.dumps(meta,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    answer={'stage':stage,'page':page,'round_id':job['round_id'],'board_id':board_id,
            'proof_hashes':ids,'pick':None,'next':'await_user_selection','publish':False,
            'limit':'仅检查文件和登记字段。无法证明已展示或用户身份，须与会话原文核对。'}
    if stage=='concept':
        require(job.get('pick') in (None,'') and job.get('selection') is None,
                '小稿阶段不可预选。请先向用户展示 A、B、C')
        return answer
    answer['pick']=confirm_selection(job,ids,board_id)
    require(job.get('permissions_checked') is True and job.get('approved_public_copy') is True,
            '缺少素材授权与文案核验记录')
    rank=job.get('rank')
    require(rank in ('omit','verified'),'排名须核实或删除')
    if rank=='verified':
        require(word(job.get('rank_source')),'缺少排名来源')
    else:
        require(not re.search(r'\bQS\b|世界大学排名|全球第', ' '.join(job['copy']),re.I),'文案疑似残留未核排名')
    if page!='cover':
        require(job.get('jobs') in ('directions','listings','fortune'),'就业证据状态未知')
        copy=' '.join(job['copy'])
        if re.search(r'500\s*强|Fortune Global',copy,re.I):
            require(job['jobs']=='fortune','500 强表述未核验')
        if job['jobs']!='directions':
            require(strings(job.get('job_sources')),'须提供招聘原页编号')
        if job['jobs']=='fortune':
            require(word(job.get('fortune_source')) and word(job.get('group_link')),'缺少同年榜单或集团关系')
        require(not re.search(r'二维码|咨询电话|\b1[3-9](?:[ -]?\d){9}\b',' '.join(job['copy'])),'内页不能含联系方式')
    req=job.get('asset_request','')
    require(isinstance(req,str),'素材提示词格式不正确')
    if req:
        require(job.get('asset_privacy_reviewed') is True,'对外素材指令需先人工复核隐私')
        require(not re.search(r'https?://|[\w.-]+@[\w.-]+|\d(?:[ -]?\d){7,}|同学|学号|收件人|申请号',req),'素材提示词疑含私人字段或链接')
    # 兼容旧稿验算。即使旧票据有效也绝不签发生产许可。
    answer.pop('image_brief',None)
    if stage=='material':
        answer.update(next='role_review_required',legacy=True)
        return answer
    data=artifact(base,job.get('proof_png'),{'.png'})
    require(data.startswith(b'\x89PNG'),'只接受 PNG 成稿')
    w,ht=size(data)
    require(w>=1080 and w*16==ht*9,'成稿画幅错误或像素不足')
    digest=h(data)
    require(job.get('reviewed_sha256')==digest,'核稿必须绑定当前成稿 SHA-256')
    checks=job.get('checks',{})
    require(isinstance(checks,dict),'检查记录格式错误')
    expect=['facts','rights','privacy','phone_read','typography','manual_visual']
    if page=='cover':
        expect+=['authentic_campus','redacted_letter','pocket','brand','code_left','code_right']
    else:
        expect+=['sources','no_contacts']
    if rank=='verified':
        expect+=['rank_scope']
    # 对于已报告失败、未测和缺少证据的记录，必须明确阻断。
    def passed(k):
        row=checks.get(k)
        return isinstance(row,dict) and row.get('result')=='pass' and word(row.get('evidence'))
    missing=[k for k in expect if not passed(k)]
    answer.pop('image_brief',None)
    answer.update(next='fix_checks' if missing else 'role_review_required',missing=missing,sha256=digest)
    return answer


def main():
    if len(sys.argv)>1 and sys.argv[1] not in ('route','init','check','hash'):
        import workflow
        return workflow.cli()
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='cmd',required=True)
    sub.add_parser('route').add_argument('page',choices=ROUTES)
    sub.add_parser('init').add_argument('page',choices=CREATIVE)
    sub.add_parser('check').add_argument('path',type=Path)
    sub.add_parser('hash').add_argument('path',type=Path)
    a=ap.parse_args()
    try:
        if a.cmd=='route':
            print(route(a.page))
            return 0
        if a.cmd=='hash':
            print(h(a.path.read_bytes()))
            return 0
        obj=template(a.page) if a.cmd=='init' else check(json.loads(a.path.read_text(encoding='utf8')),a.path.parent)
        print(json.dumps(obj,ensure_ascii=False,indent=2))
        if obj.get('next') in ('await_user_selection','role_review_required'):
            return 3
        return 1 if obj.get('next')=='fix_checks' else 0
    except (OSError,ValueError,TypeError,KeyError,ET.ParseError,struct.error) as exc:
        print(json.dumps({'next':'revise','publish':False,'issue':str(exc)},ensure_ascii=False),file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
