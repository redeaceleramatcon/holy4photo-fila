#!/usr/bin/env python3
"""Posta o proximo Reel da fila no @holy4photo (roda no GitHub Actions).

Regras:
- so posta as segundas, quartas, sextas e domingos (horario de Brasilia), a partir de INICIO;
- uma foto por dia, nunca repete (status 'postada' no fila.json);
- monta o Reel, envia ao Instagram, espera ate 20:00 e publica;
- DRY_RUN=true: monta o video e confere a conta, sem enviar nem publicar nada;
- FORCAR=true: ignora o dia da semana e a data de inicio (so para testes manuais).
"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ig_publish as ig  # noqa: E402

TZ = ZoneInfo('America/Sao_Paulo')
INICIO = datetime.date(2026, 11, 18)
DIAS = (0, 2, 4, 6)  # segunda, quarta, sexta, domingo
HORA, MINUTO = 20, 0
# Credito do aparelho em todos os posts: 'Foto:' abaixo da legenda em portugues, 'Photo:' abaixo da em ingles.
CREDITO_PT = 'Foto: Iphone 17 Pro Max'
CREDITO_EN = 'Photo: Iphone 17 Pro Max'
DRY = os.environ.get('DRY_RUN', '').lower() == 'true'
FORCAR = os.environ.get('FORCAR', '').lower() == 'true'


def agora():
    return datetime.datetime.now(TZ)


def postou_hoje_no_instagram():
    """True se o perfil ja tem um Reel publicado hoje (horario de Brasilia). Consulta o proprio Instagram,
    entao vale mesmo que o fila.json desta execucao esteja desatualizado."""
    r = ig.call('GET', f"{ig.API}/{ig.UID}/media?fields=timestamp&limit=5")
    hoje = agora().date()
    for x in r.get('data', []):
        t = datetime.datetime.strptime(x['timestamp'], '%Y-%m-%dT%H:%M:%S%z').astimezone(TZ)
        if t.date() == hoje:
            return True
    return False


def carregar():
    fila = json.load(open(os.path.join(HERE, 'fila.json'), encoding='utf-8'))
    ordem = json.load(open(os.path.join(HERE, 'ordem.json')))
    return fila, ordem


def salvar(fila):
    with open(os.path.join(HERE, 'fila.json'), 'w', encoding='utf-8') as fh:
        json.dump(fila, fh, ensure_ascii=False, indent=1)


def main():
    hoje = agora()
    print('agora (Brasilia):', hoje.strftime('%Y-%m-%d %H:%M %A'), '| dry_run:', DRY, '| forcar:', FORCAR)
    if not FORCAR:
        if hoje.date() < INICIO:
            print('Ainda nao comecou (inicio em', INICIO, '). Nada a fazer.')
            return
        if hoje.weekday() not in DIAS:
            print('Hoje nao e dia de postagem. Nada a fazer.')
            return
    if not FORCAR and not DRY and postou_hoje_no_instagram():
        print('O Instagram ja tem um post de hoje. Nada a fazer.')
        return
    fila, ordem = carregar()
    por_id = {m['id']: m for m in fila}
    if not FORCAR and not DRY:
        for m in fila:
            if m.get('postada_em', '')[:10] == hoje.strftime('%Y-%m-%d'):
                print('Ja houve uma postagem hoje (', m['id'], '). Nada a fazer.')
                return
    pendentes = [i for i in ordem if por_id[i]['status'] == 'aprovada']
    print('aprovadas na fila:', len(pendentes))
    if not pendentes:
        raise SystemExit('FILA VAZIA: nao ha mais fotos aprovadas. Mande mais fotos!')
    m = por_id[pendentes[0]]
    for campo in ('legenda_pt', 'legenda_en', 'hashtags'):
        if not m.get(campo):
            raise SystemExit(f"Foto {m['id']} sem {campo}")
    pt = m['legenda_pt'] if 'Iphone 17 Pro Max' in m['legenda_pt'] else f"{m['legenda_pt']}\n{CREDITO_PT}"
    en = m['legenda_en'] if 'Iphone 17 Pro Max' in m['legenda_en'] else f"{m['legenda_en']}\n{CREDITO_EN}"
    caption = f"{pt}\n\n{en}\n\n{m['hashtags']}"
    print('proxima:', m['id'], m['original'], '| legenda com', len(caption), 'caracteres')

    with tempfile.TemporaryDirectory() as tmp:
        video = os.path.join(tmp, 'reel.mp4')
        subprocess.run([sys.executable, os.path.join(HERE, 'make_reel.py'),
                        os.path.join(HERE, 'fotos', m['arquivo']), video, '8'], check=True)
        print('video montado:', os.path.getsize(video) // 1024, 'KB')
        if DRY:
            conta = ig.call('GET', f"{ig.API}/{ig.UID}?fields=username,media_count")
            cota = ig.call('GET', f"{ig.API}/{ig.UID}/content_publishing_limit?fields=quota_usage,config")
            print('conta:', conta, '| cota:', cota)
            print('DRY RUN concluido: nada foi enviado nem publicado.')
            return
        capfile = os.path.join(tmp, 'legenda.txt')
        open(capfile, 'w', encoding='utf-8').write(caption)
        estado = os.path.join(tmp, 'estado.json')
        ig.prepare(video, capfile, estado)
        alvo = agora().replace(hour=HORA, minute=MINUTO, second=0, microsecond=0)
        while agora() < alvo:
            falta = (alvo - agora()).total_seconds()
            print(f'aguardando {int(falta)} s ate as {HORA:02d}:{MINUTO:02d}')
            time.sleep(min(60, max(1, falta)))
        # Ultima conferencia: se outra execucao ja publicou enquanto esperavamos, nao publica de novo.
        if not FORCAR and postou_hoje_no_instagram():
            print('Outra execucao ja publicou hoje. Abortando sem postar.')
            return
        ig.publish(estado)
        st = json.load(open(estado))
    m['status'] = 'postada'
    m['postada_em'] = agora().isoformat(timespec='seconds')
    m['media_id'] = st.get('media_id')
    m['permalink'] = st.get('permalink')
    salvar(fila)
    print('OK. Postada:', m['id'], m['permalink'])


if __name__ == '__main__':
    main()
