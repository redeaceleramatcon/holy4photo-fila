#!/usr/bin/env python3
"""Transforma uma foto em Reel 9:16 (1080x1920, H.264, 30 fps, com trilha de audio silenciosa).

Uso: python3 make_reel.py <foto> <saida.mp4> [segundos=8]

- Foto vertical (quase 9:16): ocupa a tela toda (corte minimo).
- Foto em paisagem ou outra proporcao: fica inteira no centro, com o fundo desfocado da propria foto.
- Movimento: zoom lento e suave (1.00 -> 1.08) durante o video.
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageFilter, ImageOps

W, H = 2160, 3840  # compoe em 2x e o ffmpeg reduz para 1080x1920 (zoom sem tremor)
TARGET = 9 / 16


def compose(src, dst):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    w, h = im.size
    ratio = w / h
    if abs(ratio - TARGET) / TARGET < 0.05:
        # quase 9:16: preenche a tela (corte minimo)
        scale = max(W / w, H / h)
        im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
        left, top = (im.width - W) // 2, (im.height - H) // 2
        im.crop((left, top, left + W, top + H)).save(dst, quality=95)
        return
    # fundo desfocado + foto inteira no centro
    scale_bg = max(W / w, H / h)
    bg = im.resize((round(w * scale_bg), round(h * scale_bg)), Image.LANCZOS)
    left, top = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(60))
    bg = Image.blend(bg, Image.new('RGB', (W, H), (0, 0, 0)), 0.25)
    scale_fg = min(W / w, H / h)
    fg = im.resize((round(w * scale_fg), round(h * scale_fg)), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    bg.save(dst, quality=95)


def main():
    src, out = sys.argv[1], sys.argv[2]
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
    frames = int(secs * 30)
    with tempfile.TemporaryDirectory() as tmp:
        still = os.path.join(tmp, 'still.jpg')
        compose(src, still)
        zoom = f"1+0.08*on/{frames}"
        vf = (f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
              f":d={frames}:s=1080x1920:fps=30,format=yuv420p")
        cmd = ['ffmpeg', '-y', '-loglevel', 'error',
               '-i', still,
               '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
               '-vf', vf, '-t', str(secs),
               '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high',
               '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', out]
        subprocess.run(cmd, check=True)
    print('ok', out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    main()
