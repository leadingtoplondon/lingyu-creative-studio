#!/usr/bin/env python3
"""Loopback-only, single-operator desk. No hosted services, telemetry or external calls."""
import argparse
import json
import os
from pathlib import Path
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from transit import Desk


class Server(ThreadingHTTPServer):
    def __init__(self, root, port=0):
        self.desk=Desk(root)
        self.key=secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1',port),Handler)
        self.host='127.0.0.1:'+str(self.server_port)
        self.origin='http://'+self.host
        self.url=self.origin+'/#'+self.key

    def handle_error(self,*args):
        # The console must not contain client input, file paths or tokens.
        print('请求中止，请刷新检查本单进度。')


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(120)

    def send(self,code,mime,body):
        self.send_response(code)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Security-Policy',
            "default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';"
            "img-src blob: data:;media-src blob:;connect-src 'self';base-uri 'none';"
            "frame-ancestors 'none';form-action 'none';object-src 'none'")
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def obj(self,data,code=200):
        self.send(code,'application/json; charset=utf-8',
                  json.dumps(data,ensure_ascii=False,allow_nan=False).encode())

    def deny(self):
        self.obj(dict(error='请用本次启动的本机窗口操作。'),403)

    def do_GET(self):
        if self.headers.get('Host')!=self.server.host or self.path!='/':
            return self.deny()
        self.send(200,'text/html; charset=utf-8',Path(__file__).with_suffix('.html').read_bytes())

    def do_POST(self):
        if (self.path not in ('/do','/make') or self.headers.get('Host')!=self.server.host
                or self.headers.get('Origin')!=self.server.origin
                or not secrets.compare_digest(self.headers.get('X-Desk-Key','').encode(),self.server.key.encode())):
            return self.deny()
        making=self.path=='/make'
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=(144_000_000 if making else 322_000_000):
                raise ValueError('输入为空或超过容量')
            if self.headers.get_content_type()!=('application/octet-stream' if making else 'application/json'):
                raise ValueError('文件类型错误')
            blob=self.rfile.read(n)
            if len(blob)!=n:
                raise ValueError('输入不完整')
            req=json.loads(self.headers['X-Request'] if making else blob,
                           parse_constant=lambda _:None)
            if not isinstance(req,dict) or (req.get('action')=='render')!=making:
                raise ValueError('步骤和入口不符')
            result=self.server.desk.call(req,blob if making else b'')
        except ValueError as exc:
            msg=str(exc)
            if len(msg)>180 or any(i in msg for i in ('/','\\','\n')):
                msg='数据错误，请核对本轮任务、格式和文件。'
            return self.obj(dict(error=msg),400)
        except Exception:
            return self.obj(dict(error='请求未完成，请检查当前任务、附件、版本与本机依赖后刷新。'),400)
        if isinstance(result,tuple):
            return self.send(200,*result)
        self.obj(result)


def main():
    p=argparse.ArgumentParser(description='领域创作工作室 7.1 · 本机审批与制作')
    p.add_argument('--root',type=Path,default=Path.home()/'LingyuStudio'/'orders-7.1')
    p.add_argument('--port',type=int,default=0)
    p.add_argument('--no-open',action='store_true')
    args=p.parse_args()
    if os.name=='posix':
        os.umask(0o077)
    with Server(args.root,args.port) as http:
        print('领域创作工作室  7.1   |   仅限本机   |   结束请按 Ctrl+C')
        print('请保留此窗口。启动链接仅本次有效，不要分享或上传。')
        print(http.url,flush=True)
        if not args.no_open:
            webbrowser.open(http.url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=='__main__':
    main()
