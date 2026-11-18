#!/usr/bin/env python3
"""Publica um Reel no @holy4photo pela API do Instagram.

Uso:
  python3 ig_publish.py prepare <video.mp4> <legenda.txt> <estado.json>   # envia o video e espera ficar pronto (NAO publica)
  python3 ig_publish.py publish <estado.json>                              # publica o container preparado
  python3 ig_publish.py now <video.mp4> <legenda.txt> <estado.json>        # prepare + publish

Le IG_USER_ID e IG_TOKEN de .env.instagram (nunca imprime o token).
O container preparado vale por ~24 h.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
API = 'https://graph.facebook.com/v23.0'


def load_env():
    """Usa variaveis de ambiente (GitHub Actions) ou o arquivo .env.instagram (Mac)."""
    env = {}
    path = os.path.join(HERE, '.env.instagram')
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                k, v = line.split('=', 1)
                env[k.strip()] = v.strip().strip('"\'')
    for k in ('IG_TOKEN', 'IG_USER_ID'):
        if os.environ.get(k):
            env[k] = os.environ[k].strip()
    return env


ENV = load_env()
TOKEN, UID = ENV['IG_TOKEN'], ENV['IG_USER_ID']


def call(method, url, data=None, headers=None, raw=None):
    h = {'Authorization': 'Bearer ' + TOKEN}
    h.update(headers or {})
    body = raw
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        txt = e.read().decode('utf-8', 'replace')
        raise SystemExit(f'ERRO HTTP {e.code} em {url.split("?")[0]}: {txt[:600]}')


def prepare(video, caption_file, state_file):
    caption = open(caption_file, encoding='utf-8').read().strip()
    size = os.path.getsize(video)
    c = call('POST', f'{API}/{UID}/media', data={
        'media_type': 'REELS', 'upload_type': 'resumable',
        'caption': caption, 'share_to_feed': 'true'})
    cid, uri = c['id'], c['uri']
    print('container criado:', cid)
    with open(video, 'rb') as fh:
        r = call('POST', uri, headers={'Authorization': 'OAuth ' + TOKEN, 'offset': '0',
                                       'file_size': str(size)}, raw=fh.read())
    print('upload:', r)
    for _ in range(60):
        st = call('GET', f'{API}/{cid}?fields=status_code,status')
        print('status:', st.get('status_code'))
        if st.get('status_code') == 'FINISHED':
            break
        if st.get('status_code') in ('ERROR', 'EXPIRED'):
            raise SystemExit('Falha no processamento: ' + json.dumps(st))
        time.sleep(10)
    else:
        raise SystemExit('Tempo esgotado esperando o processamento')
    json.dump({'container_id': cid, 'video': video, 'prepared_at': time.time()}, open(state_file, 'w'))
    return cid


def publish(state_file):
    st = json.load(open(state_file))
    r = call('POST', f'{API}/{UID}/media_publish', data={'creation_id': st['container_id']})
    mid = r['id']
    info = call('GET', f'{API}/{mid}?fields=permalink,media_type,timestamp')
    print('PUBLICADO:', json.dumps(info))
    st.update({'media_id': mid, 'permalink': info.get('permalink'), 'published_at': time.time()})
    json.dump(st, open(state_file, 'w'))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prepare':
        prepare(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == 'publish':
        publish(sys.argv[2])
    elif cmd == 'now':
        prepare(sys.argv[2], sys.argv[3], sys.argv[4])
        publish(sys.argv[4])
    else:
        raise SystemExit(__doc__)
