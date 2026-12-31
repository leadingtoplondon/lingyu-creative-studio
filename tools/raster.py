"""Lossless export of user-prepared RGBA layers. No scene or text synthesis."""
from struct import pack
from zlib import compress, crc32
from studio import h, require

LIMIT = 12_000_000


def canvas(meta):
    w, ht = meta['width'], meta['height']
    require(type(w) is int and type(ht) is int and w >= 1080 and w*16 == ht*9
            and 0 < w*ht <= LIMIT, '画布须为 9∶16，宽至少 1080，最多 1200 万像素')
    return w, ht


def opaque(buf):
    alpha = buf[3::4]
    return alpha.count(255) == len(alpha)


def png(w, ht, buf):
    def part(tag, data):
        return pack('>I', len(data))+tag+data+pack('>I', crc32(tag+data))
    require(len(buf)==4*w*ht and opaque(buf), '导出须完全不透明')
    rows=b''.join(b'\0'+buf[i:i+4*w] for i in range(0,len(buf),4*w))
    return (b'\x89PNG\r\n\x1a\n'+part(b'IHDR',pack('>IIBBBBB',w,ht,8,6,0,0,0))
            +part(b'IDAT',compress(rows,5))+part(b'IEND',b''))


def plain(meta, content):
    w,ht=canvas(meta)
    return png(w,ht,content), {'flat':h(content)}


def cover(meta, content):
    """Input order is base, already-redacted paper and front. No resampling."""
    w,ht=canvas(meta)
    x,y,pw,ph,n=(meta[k] for k in ('x','y','paperW','paperH','protect'))
    require(all(type(i) is int for i in (x,y,pw,ph,n)) and x>=0 and y>=0 and
            pw>0 and x+pw<=w and y+ph<=ht and 0<n<ph,'原信位置或保护行无效')
    length=4*w*ht
    require(len(content)==length*2+4*pw*ph, '三层数据长度不符')
    base=content[:length]
    paper=content[length:-length]
    front=content[-length:]
    require(opaque(base) and opaque(paper),'底图和已脱敏信纸必须完全不透明')
    out=bytearray(base)
    for j in range(ph):
        start=4*((j+y)*w+x)
        stop=start+pw*4
        if j<n:
            require(not any(front[start+3:stop:4]),'前襟遮住了受保护的原件区域')
        if j==ph-1:
            require(opaque(front[start:stop]),'信纸底边没有完全入袋')
        out[start:stop]=paper[j*pw*4:(j+1)*pw*4]
    # Work by row; common opaque and clear scanlines use fast copies.
    for start in range(0,length,4*w):
        stop=start+4*w
        alpha=front[start+3:stop:4]
        if not any(alpha):
            continue
        if alpha.count(255)==w:
            out[start:stop]=front[start:stop]
            continue
        for i,a in enumerate(alpha):
            if a==0:
                continue
            p=start+i*4
            if a==255:
                out[p:p+4]=front[p:p+4]
            else:
                for k in (p,p+1,p+2):
                    out[k]=(a*front[k]+(255-a)*out[k]+127)//255
    for row in range(n):
        p=((y+row)*w+x)*4
        require(out[p:p+pw*4]==paper[row*pw*4:(row+1)*pw*4], '保护区像素不匹配')
    return png(w,ht,bytes(out)), dict(base=h(base),paper=h(paper),front=h(front),
                                      protected_rows=n,bottom='covered')
