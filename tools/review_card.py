"""Build an offline single-decision sheet. Never attach a later-stage item."""
import base64
from html import escape
import json
from pathlib import Path

from studio import artifact, require
from workflow import ANALYSIS, PICK, ACCEPT, USER, form, show

STYLE="""
:root{color-scheme:light;--ink:#23192d;--ac:#9b1536;--rule:#d7ccc2;--dim:#655d63;--bg:#faf8f3}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 "PingFang SC","Microsoft YaHei",system-ui,sans-serif}
main{max-width:1160px;margin:auto;padding:clamp(18px,5vw,60px)}header,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{border-bottom:2px solid var(--ink);padding-bottom:15px;font-size:13px;letter-spacing:.04em}
em{font:italic bold 26px Georgia;color:var(--ac);margin-right:10px}
b{color:var(--ac)}small,footer{color:var(--dim);font-size:14px}
h1,h2{font:700 clamp(25px,4vw,42px)/1.3 Georgia,"Songti SC","Noto Serif CJK SC",serif;margin:16px 0}
h2{font-size:22px}h3{margin:12px 0 3px}p{margin:6px 0 14px;overflow-wrap:anywhere}
.lead{font-size:clamp(18px,2.25vw,23px);max-width:38em}
.eyebrow{display:block;letter-spacing:.1em;margin-top:32px;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px;margin:26px 0}
article,.note{padding:19px 0;border-top:1px solid var(--rule)}
article{display:flex;flex-direction:column;min-width:0}article button{margin-top:auto}
button{background:var(--ink);color:white;cursor:pointer;font:inherit;font-weight:600;padding:11px 20px;border:1px solid var(--ink);border-radius:3px}
button:hover,button:focus-visible{background:var(--ac);color:white;border-color:var(--ac)}
.ghost{background:none;color:var(--ink)}.note{margin:25px 0;max-width:850px}
footer{border-top:1px solid var(--rule);padding-top:18px;margin-top:35px}
img,video,audio{display:block;width:100%;max-height:70vh;object-fit:contain;margin:10px auto}
strong{display:block;font-size:18px}#msg{color:var(--ac);font-size:15px;min-height:1.5em}
details{border-top:1px solid var(--rule);margin:18px 0;padding:12px 0}summary{cursor:pointer}
@media(max-width:740px){.grid{grid-template-columns:1fr;gap:12px}header{font-size:12px}
button{min-height:46px}.eyebrow{margin-top:18px}img,video{max-height:62vh}}
"""
def frame(title,body,js):
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        'img-src data:; media-src data:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">'
        '<title>'+escape(title)+'</title><style>'+STYLE+'</style></head><body><main>'+body+
        '</main><script>'+js+'</script></body></html>')


def medium(base,name):
    typ={'.png':'image/png','.svg':'image/svg+xml','.wav':'audio/wav','.mp4':'video/mp4'}
    mime=typ[Path(name).suffix.lower()]
    raw=artifact(base,name,set(typ))
    url='data:'+mime+';base64,'+base64.b64encode(raw).decode()
    tag=mime.split('/')[0]
    if tag=='image':
        return '<img alt="待比较的画面" src="'+url+'">'
    return '<'+tag+' controls preload="metadata" src="'+url+'"></'+tag+'>'


def btn(text,reply):
    return '<button data-answer="'+escape(reply)+'">'+escape(text)+'</button>'


def render(s,base):
    st=s['stage']
    require(st in USER, '现在没有等待用户的决定')
    status=show(s,base)
    esc=escape
    title=esc(status.get('role_name','成品验收'))
    html='<header><span><em>LT</em>领域国际教育　/　创作审阅</span><span>'
    html+=esc(s['context']['job'])+'　·　'+esc(status['page'])+'　/　第 '+str(s['round'])+' 轮</span></header>'
    html+='<b class="eyebrow">'+title+'　/　'+esc(status['next'])+'</b>'
    if st==ANALYSIS:
        a=status['display']
        html+='<h1>'+esc(a['judgement'])+'</h1><p class="lead">'+esc(a['basis'])+'</p>'
        html+='<p>需要留意　'+esc(a['risk'])+'</p><div class="note"><h2>'+esc(a['question'])+'</h2>'
        html+=btn('确认分析，下一步看三案','确认分析')+'</div>'
    elif st==PICK:
        data=status['display']
        html+='<h1>请选择这一轮的方向</h1><p>'+esc(data.get('variable','选择仅适用于当前角色。'))+'</p><div class="grid">'
        for o in data['options']:
            html+='<article><b>'+o['id']+'</b><h2>'+esc(o['title'])+'</h2>'
            if 'proof' in o:
                html+=medium(base,o['proof'])
            html+='<p>'+esc(o['mechanism'])+'</p>'
            for k in ('evidence','sacrifice','framing','silhouette'):
                if k in o:
                    html+='<p>'+esc(o[k])+'</p>'
            if o.get('copy'):
                html+='<p><strong>'+'<br>'.join(map(esc,o['copy']))+'</strong></p>'
            for shot in o.get('shots',[]):
                html+='<p><b>'+str(shot['start'])+'–'+str(shot['end'])+' 秒</b><br>'
                html+='<br>'.join(esc(shot[k]) for k in ('visual','words','sound','transition'))+'</p>'
            html+='<p><small>取舍　'+esc(o['risk'])+'</small></p>'+btn('选 '+o['id'],'选 '+o['id'])+'</article>'
        html+='</div><details><summary>查看各项工作的依据与结果</summary>'
        for k,item in data['skills'].items():
            html+='<h3>'+esc(k)+'</h3><p>'+'<br>'.join(esc(item[x]) for x in ('input','change','result','check'))+'</p>'
        html+='</details>'
    elif st==ACCEPT:
        html+='<h1>验收当前版本</h1>'+medium(base,status['proof']['file'])
        html+='<p>检查方式　'+esc({'self':'作者自检','independent':'独立审校记录'}[s['review']['mode']])+'</p>'
        html+='<p>'+esc(s['review']['risk'])+'</p><details><summary>核验记录</summary>'
        for k,v in s['review']['checks'].items():
            html+='<p>'+esc(k)+'　'+esc(v['evidence'])+'</p>'
        html+='</details>'+btn('接收本版，不发布','接收本版')
    else:
        html+='<h1>已选 '+esc(status['chosen'])+'，当前暂停</h1>'+btn('恢复推进','恢复推进')
    html+='<p id="msg" role="status"></p><footer>按钮只保存本轮的本地回复文件。如需修改，直接在原对话反馈。请勿公开本页。<small>7.1 · '+esc(s['ticket'][:8])+'</small></footer>'
    js='const ticket='+json.dumps(form(s),ensure_ascii=True).replace('<','\\u003c')+';\n'+"""
document.querySelectorAll('[data-answer]').forEach(button=>button.onclick=()=>{
 const reply=button.dataset.answer;
 const file=new Blob([JSON.stringify({...ticket,reply},null,2)],{type:'application/json'});
 const url=URL.createObjectURL(file),link=document.createElement('a');
 link.href=url;link.download='reply-'+ticket.ticket.slice(0,8)+'.json';link.click();
 setTimeout(()=>URL.revokeObjectURL(url),2000);
 document.getElementById('msg').textContent='已请求下载“'+reply+'”回执。请将该文件交回本次任务。页面不会自动推进。';
});
"""
    return frame('领域创作审阅',html,js)
