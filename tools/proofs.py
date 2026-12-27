"""Validate deliverables, never infer consent or artistic quality from file metadata."""
import itertools
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from xml.etree import ElementTree as ET

from studio import CONFIG, ROOT, artifact, h, require, size, strings, word


def txts(row, keys):
    require(isinstance(row, dict) and all(word(row.get(k)) for k in keys.split()),
            '须填写 ' + keys)


def signature(obj):
    return h(json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False).encode())


def source_id():
    """A changed handbook needs explicit migration, not silent replay."""
    paths = ['VERSION', 'AGENTS.md', 'routes.json', CONFIG['roles'], CONFIG['reviewer']]
    paths += [p['file'] for p in CONFIG['profiles'].values()]
    paths += ['skills/'+s+'/SKILL.md' for s in sorted(set(sum(CONFIG['routes'].values(), [])))]
    paths += ['tools/'+s for s in ['studio.py','workflow.py','proofs.py','press.html','review_card.py','raster.py','transit.py','station.py','station.html']]
    return signature({p: h((ROOT/p).read_bytes()) for p in paths})


def context(row):
    require(isinstance(row, dict) and row.get('page') in CONFIG['pipelines'], '仅接收创作任务')
    txts(row, 'job page brief audience school campus_anchor programme source_version rights_version asset_version brand_version')
    require(strings(row.get('evidence_ids')), '缺证据索引，未知时写明待核')
    require(type(row.get('careers', False)) is bool and type(row.get('letter', False)) is bool,
            '选项类型错误')
    if row['page'] in ('value','topic'):
        require(not row.get('letter'), '内页禁止个人信件')
    if row['page']=='video':
        require(type(row.get('seconds')) is int and 1<=row['seconds']<=300, '请给出目标片长秒数')
    # Scope is deliberately narrow, so copy, proofs and approvals cannot be prefilled.
    allowed=set('job page brief audience school campus_anchor programme source_version rights_version asset_version brand_version evidence_ids careers letter seconds'.split())
    require(set(row)<=allowed,'任务中含未声明或预选字段')
    if row['page']!='video':
        require('seconds' not in row,'仅视频任务有片长')


def pipeline(ctx):
    flow={r:list(arr) for r,arr in CONFIG['pipelines'][ctx['page']].items()}
    if ctx.get('careers') and 'value-careers' not in flow['S1']:
        flow['S1'].append('value-careers')
    if ctx['page']=='video' and ctx.get('letter'):
        flow['V3'].append('letter-press')
    return flow


def trace(entries, keys):
    require(isinstance(entries,dict) and set(entries)==set(keys), '贡献项与当前角色不符')
    seen=set()
    for key,row in entries.items():
        txts(row,'input change result check')
        require(set(row)==set('input change result check status'.split()),'贡献字段不符')
        require(row.get('status')=='demonstrated', key+' 缺可检验的工作结果')
        reject={'待测','未测','未做','未完成','待核','todo','n/a','通过','已阅读','已读','ok','同上','-','无'}
        for field in ['input','change','result','check']:
            require(row[field].strip().lower() not in reject, '请给出可复核内容')
        pair=tuple(row[k].strip() for k in ('change','result'))
        require(pair not in seen, '不能整段复用其他技能的结果')
        seen.add(pair)


def visual(base, name, final=False):
    data=artifact(base,name,{'.png'} if final else {'.png','.svg'})
    if Path(name).suffix.lower()=='.svg':
        require(data.lstrip().startswith(b'<') and b'<!DOCTYPE' not in data.upper(), 'SVG 头错误')
        w,height=size(data)
        for el in ET.fromstring(data).iter():
            require(el.tag.split('}')[-1] not in ('script','foreignObject','image','iframe'),
                    '仅接收独立静态 SVG')
            for key,v in el.attrib.items():
                k=key.split('}')[-1].lower()
                require(not k.startswith('on') and (k!='href' or v.startswith('#')), 'SVG 引用了外部资源')
    else:
        require(data.startswith(b'\x89PNG\r\n\x1a\n'), '请使用 PNG')
        w,height=size(data)
    require(0<w<=16384 and 0<height<=16384, '图像尺寸越界')
    if final:
        require(w>=1080 and w*16==height*9, '正式图须 9:16 且至少 1080 宽')
    return h(data),(w,height)


def media(base, name, audio=False, final=False):
    """Short local WAV/MP4 samples. No remote playlists or background uploads."""
    blob=artifact(base,name,{'.wav'} if audio else {'.mp4'})
    path=(base/name).resolve()
    if audio:
        with wave.open(str(path),'rb') as src:
            n=src.getnframes()
            rate=src.getframerate()
            require(src.getcomptype()=='NONE' and rate>0 and n>0,'需要 PCM WAV')
            require(len(src.readframes(n))==n*src.getsampwidth()*src.getnchannels(),'音频截断')
            return h(blob),(round(n/rate,3),rate,src.getnchannels())
    require(shutil.which('ffprobe') and blob[4:8]==b'ftyp', '需要 ffprobe 及本地 MP4')
    out=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file','-f','mov',
        '-show_entries','stream=codec_type,width,height,duration:format=duration','-of','json',
        str(path)],capture_output=True,timeout=25,check=True)
    meta=json.loads(out.stdout)
    tracks=meta['streams']
    vid=next((v for v in tracks if v['codec_type']=='video'),None)
    require(vid and any(v['codec_type']=='audio' for v in tracks),'需要视频和声音两条流')
    w,height=vid['width'],vid['height']
    require(w*16==height*9 and w>=(1080 if final else 144),'短片须为竖屏 9:16')
    sec=float(vid.get('duration',meta['format']['duration']))
    require(math.isfinite(sec) and sec>0,'片长错误')
    return h(blob),(round(sec,3),w,height)


def layout(row):
    pts=row.get('centres')
    require(isinstance(pts,list) and len(pts)==3 and all(
        isinstance(p,list) and len(p)==2 and all(type(v) in (int,float) and 0<=v<=100 for v in p)
        for p in pts),'重心须按标题、场景、证据顺序填写三组百分坐标')
    txts(row,'framing silhouette')


def timeline(shots, duration):
    require(isinstance(shots,list) and 3<=len(shots)<=5,'每案需 3 至 5 格')
    t=0
    for shot in shots:
        require(set(shot)==set('start end visual words sound transition'.split()), '分镜字段不符')
        txts(shot,'visual words sound transition')
        for k in ('start','end'):
            require(type(shot.get(k)) in (int,float) and math.isfinite(shot[k]),'时间错误')
        require(shot['start']==t and t<shot['end']<=duration,'镜头缺口或重叠')
        t=shot['end']
    require(t==duration, '镜头时长不符')


def proposals(ctx,role,doc,base):
    opts=doc.get('options')
    require(isinstance(opts,list) and len(opts)==3 and
            all(isinstance(o,dict) for o in opts) and
            [o.get('id') for o in opts]==list('ABC'), '按顺序恰好交 A、B、C 三案')
    trace(doc.get('skills'),pipeline(ctx)[role])
    files={}
    sizes=[]
    if role in ('P2','V2','V3'):
        txts(doc,'variable')
    allowed={'id','title','mechanism','risk'}
    allowed.update({'S1':'evidence sacrifice','S2':'framing silhouette','S3':'copy',
                    'P1':'framing silhouette centres proof','P2':'proof','V1':'shots',
                    'V2':'proof','V3':'proof'}[role].split())
    for row in opts:
        require(set(row)==allowed,'候选项存在越级或缺失字段')
        txts(row,'title mechanism risk')
        if role=='S1':
            txts(row,'evidence sacrifice')
        if role in ('S2','P1'):
            txts(row,'framing silhouette')
        if role=='S3':
            require(strings(row.get('copy')), '缺少逐行文案')
        if role=='V1':
            timeline(row.get('shots'),ctx['seconds'])
        if role in ('P1','P2','V2','V3'):
            txts(row,'proof')
            if role.startswith('P'):
                digest,shape=visual(base,row['proof'])
                w,ht=shape
                if role=='P1':
                    layout(row)
                    require(w>=144 and w*16==ht*9, '三份独立小稿须 9:16')
                else:
                    require(min(w,ht)>=96,'局部样太小')
            else:
                digest,shape=media(base,row['proof'],role=='V2')
                require(0<shape[0]<=ctx['seconds']+.1,'试听或片段超出片长')
            require(digest not in files.values(),'重复媒体')
            files[row['proof']]=digest
            sizes.append(shape)
    require(len(set(sizes))<=1,'样稿须同尺寸，音视频须同长度及规格')
    for a,b in itertools.combinations(opts,2):
        norm=lambda x:re.sub(r'\s+','',x.casefold())
        require(norm(a['title'])!=norm(b['title']) and
                norm(a['mechanism'])!=norm(b['mechanism']), '选项重复')
        if role in ('S2','P1'):
            require(any(norm(a[k])!=norm(b[k]) for k in ['framing','silhouette']),
                    '视点与主轮廓未改变')
        if role=='P1':
            # Geometry is a declared aid, never a substitute for viewing the images.
            moves=sum(math.dist(p,q)>=12 for p,q in zip(a['centres'],b['centres']))
            require(moves>=2, '至少两个重心有明显位移，不能只换照片')
        if role=='S3':
            require(a['copy']!=b['copy'],'文案重复')
        if role=='V1':
            require(a['shots']!=b['shots'],'分镜重复')
    return files


def production(ctx, data, lines):
    evidence=ctx['evidence_ids']+[ctx[k] for k in ('source_version','rights_version','asset_version','campus_anchor')]
    require(not any(re.search(r'待核|未核|待补|未授权|demo-only|^unknown$',x,re.I) for x in evidence),
            '基础证据仍待核或仅为演示，回到 S1 更新依据')
    require(data.get('copy')==lines,'须沿用 S3 逐字文案')
    txts(data,'rights_evidence facts_evidence layer_plan')
    require(data.get('permissions_checked') is True and data.get('approved_public_copy') is True,
            '缺授权或文案复核')
    msg=' '.join(lines)
    require(data.get('rank') in ('omit','verified'), '排名必须核实或移除')
    if data['rank']=='verified':
        txts(data,'rank_source rank_scope')
    else:
        require(not re.search(r'QS|世界大学排名|全球(?:并列)?第',msg,re.I),'残留未核排名')
    jobs=data.get('jobs')
    require(jobs in ('directions','listings','fortune'), '岗位证据状态未知')
    if re.search(r'500\s*强|五百强|Fortune Global',msg,re.I):
        require(jobs=='fortune','缺榜单证据')
    if jobs!='directions':
        require(strings(data.get('job_sources')), '需要雇主原始招聘页')
    if jobs=='fortune':
        txts(data,'fortune_source group_link')
    if ctx['page'] in ('value','topic'):
        require(not re.search(r'二维码|咨询电话|领域国际|胡老师|1[3-9](?:[ -]?\d){9}',msg), '内页不能含联系方式')
        txts(data,'source_note')
    if ctx['page']=='cover' or ctx.get('letter'):
        txts(data,'redaction_evidence')
    if data.get('asset_request'):
        txts(data,'asset_request')
        require(data.get('asset_privacy_reviewed') is True,'先复核隐私')
        require(not re.search(r'https?://|[\w.-]+@[\w.-]+|(?:\d[ -]?){7}|同学|学号|申请号|二维码|录取信|offer',
                              data['asset_request'],re.I), '素材提示疑含私人数据或原件')
    return signature(data)


def review_keys(ctx,data):
    keys=['facts','rights','privacy','phone_read','typography','manual_visual']
    if ctx['page']=='cover':
        keys+=['authentic_campus','redacted_letter','pocket','brand','code_left','code_right']
    elif ctx['page']=='video':
        keys+=['timing','muted','captions','frame_privacy','music_rights','sync','end_frame']
        if ctx.get('letter'):
            keys+=['redacted_letter']
    else:
        keys+=['sources','no_contacts']
    if data['rank']=='verified':
        keys+=['rank_scope']
    if data['jobs']!='directions':
        keys+=['employer_and_status']
    return keys
