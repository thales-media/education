"""Build the WeChat copy and offline reader from the same article source."""

import base64
from html import escape
import json
from mimetypes import guess_type
from pathlib import Path
import re
import struct
import wave
import zipfile

from markdown import markdown


ROOT = Path(__file__).resolve().parent
AUDIO_LINK = re.compile(r'<a href="audio/([^"]+)">▶ (.*?)</a>')
IMAGE = re.compile(r'(<img\b[^>]*\bsrc=")(assets/[^"]+)(")')

BODY_STYLE = 'font:16px/1.9 system-ui,Microsoft YaHei,sans-serif'
STYLES = {
    'h1': 'font-size:27px;line-height:1.5;margin:12px 0 24px',
    'h2': 'font-size:22px;line-height:1.5;margin:32px 0 14px',
    'h3': 'font-size:19px;line-height:1.55;margin:18px 0 8px',
    'hr': 'border:0;border-top:1px solid #d9e4dc;margin:20px 0',
    'blockquote': 'margin:16px 0;padding:4px 14px;border-left:3px solid #a14842',
}


def data_uri(relative_path, mime_type):
    encoded = base64.b64encode((ROOT / relative_path).read_bytes()).decode('ascii')
    return f'data:{mime_type};base64,{encoded}'


def embed_image(match):
    path = match[2]
    mime_type, _ = guess_type(path)
    if not mime_type or not mime_type.startswith('image/'):
        raise ValueError(f'Unsupported article image: {path}')
    return match[1] + data_uri(path, mime_type) + match[3]


def checked_audio(relative_path):
    with wave.open(str(ROOT / relative_path), 'rb') as clip:
        frames = clip.readframes(clip.getnframes())
        if clip.getsampwidth() != 2 or clip.getnframes() < clip.getframerate() / 4:
            raise ValueError(f'Unexpected WAV format or duration: {relative_path}')
        if max(abs(sample) for (sample,) in struct.iter_unpack('<h', frames)) < 500:
            raise ValueError(f'Silent WAV: {relative_path}')
    return data_uri(relative_path, 'audio/wav')


def page(title, body, extra_head='', script=''):
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(title)}</title>{extra_head}</head><body>{body}{script}</body></html>'
    )


def wechat_audio(match):
    filename, label = match.groups()
    return (
        f'<span style="color:#394e41">▶ {label}</span><br>'
        f'<span style="font-size:13px;color:#8d3f36">【在此插入音频：{escape(filename)}】</span>'
    )


def reader_audio(match):
    filename, label = match.groups()
    return f'<button type="button" data-track="{escape(filename)}">▶ {label}</button>'


READER_STYLE = '''
* { box-sizing: border-box; }
:root { color-scheme: light dark; }
body { margin: 0; }
main { max-width: 740px; margin: auto; padding: 30px clamp(18px, 5vw, 44px) 56px; }
.controls { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 16px; border-radius: 12px; background: #edf3ef; }
button, select { font: inherit; }
button { padding: 8px 15px; border: 1px solid #1e513b; border-radius: 22px; background: #1e513b; color: white; cursor: pointer; text-align: left; }
button[data-track] { background: #f3f7f4; color: #194832; }
button[aria-pressed="true"] { background: #1e513b; color: white; }
button:focus-visible, select:focus-visible, a:focus-visible { outline: 3px solid #b1493f; outline-offset: 3px; }
#status { font-size: 14px; color: #354b3f; min-height: 1.9em; margin: 8px 0; }
a { overflow-wrap: anywhere; }
'''

PLAYER_SCRIPT = '''
const clips = CLIP_DATA;
const audio = new Audio();
const status = document.getElementById('status');
const rate = document.getElementById('rate');
const buttons = [...document.querySelectorAll('[data-track]')];
let queue = [];
let request = 0;

function markActive(active) {
  for (const button of buttons) button.setAttribute('aria-pressed', String(button === active));
}

function stop(message) {
  request += 1;
  queue = [];
  audio.pause();
  markActive();
  status.textContent = message;
}

function playNext() {
  const button = queue.shift();
  if (!button) {
    stop('播放完毕。');
    return;
  }
  const currentRequest = ++request;
  markActive(button);
  audio.src = clips[button.dataset.track];
  audio.playbackRate = Number(rate.value);
  status.textContent = '正在播放　' + button.textContent.replace('▶ ', '');
  audio.play().catch(() => {
    if (currentRequest === request) stop('播放未成功，请再点一次发音按钮。');
  });
}

function play(selection) {
  stop('');
  queue = [...selection];
  playNext();
}

for (const button of buttons) {
  button.setAttribute('aria-pressed', 'false');
  button.addEventListener('click', () => play([button]));
}
document.getElementById('play-all').addEventListener('click', () => play(buttons));
document.getElementById('stop').addEventListener('click', () => stop('已停止。'));
rate.addEventListener('change', () => { audio.playbackRate = Number(rate.value); });
audio.addEventListener('ended', playNext);
'''


def show_sources(match):
    entry = match.group()
    urls = re.findall(r'<a href="(https?://[^"]+)">', entry)
    entry = re.sub(r'<a href="https?://[^"]+">(.*?)</a>', r'\1', entry)
    for url in urls:
        entry += f'<br><span style="font-size:14px;overflow-wrap:anywhere;word-break:break-all">{url}</span>'
    return entry


def main():
    source = (ROOT / 'index.md').read_text(encoding='utf-8')
    title = source.splitlines()[0].removeprefix('# ')
    manifest = json.loads((ROOT / 'audio-manifest.json').read_text(encoding='utf-8'))
    expected = [entry['file'] for entry in manifest]

    article = markdown(source)
    pictures = IMAGE.findall(article)
    cover = 'assets/cover.png'
    if not pictures or pictures[0][1] != cover:
        raise ValueError('Expected the article cover before the illustrations.')
    for tag, style in STYLES.items():
        article = re.sub(fr'<{tag}(?=[\s>/])', f'<{tag} style="{style}"', article)
    article = re.sub(
        r'(src="assets/vocabulary/[^"]+")',
        r'\1 width="64" height="64" style="width:64px;height:64px;vertical-align:middle;margin-right:8px"',
        article,
    )
    article = re.sub(
        r'(src="assets/[^"/]+\.jpg")',
        r'\1 width="190" style="width:190px;max-width:100%;height:auto"',
        article,
    )
    article = article.replace(
        f'src="{cover}"',
        f'src="{cover}" style="width:100%;height:auto;border-radius:10px"',
    )
    actual = [filename for filename, _ in AUDIO_LINK.findall(article)]
    if len(expected) != 6 or len(set(expected)) != 6 or actual != expected:
        raise ValueError('The article must reference the 6 audio files in manifest order.')
    clips = {filename: checked_audio(f'audio/{filename}') for filename in expected}

    copy = re.sub(r'<p><img [^>]+assets/cover\.png[^>]*></p>\s*', '', article, count=1)
    copy = AUDIO_LINK.sub(wechat_audio, copy)
    copy = re.sub(r'<li>.*?(?=</li>)|<p[^>]*>.*?(?=</p>)', show_sources, copy, flags=re.S)
    copy = f'<article style="max-width:680px;margin:24px auto;padding:18px;{BODY_STYLE}">{copy}</article>'
    (ROOT / 'wechat-copy.html').write_text(page(title, copy), encoding='utf-8')

    toolbar = (
        '<div class="controls"><button type="button" id="play-all">▶ 顺序跟读</button>'
        '<button type="button" id="stop">停止</button>'
        '<label>速度 <select id="rate"><option value="1">正常</option>'
        '<option value="0.8">慢速</option></select></label></div>'
        '<p id="status" role="status" aria-live="polite">点击发音按钮，听一听，再跟读。</p>'
    )
    reader = AUDIO_LINK.sub(reader_audio, article)
    reader = IMAGE.sub(embed_image, reader)
    reader = reader.replace('<h2 ', toolbar + '<h2 ', 1)
    script = '<script>' + PLAYER_SCRIPT.replace('CLIP_DATA', json.dumps(clips)) + '</script>'
    reader = page(title, f'<main style="{BODY_STYLE}">{reader}</main>', f'<style>{READER_STYLE}</style>', script)
    (ROOT / 'read-and-listen.html').write_text(reader, encoding='utf-8')

    files = [
        'index.md', 'wechat-copy.html', 'read-and-listen.html', 'publishing-guide.md',
        'audio-manifest.json', 'build.py',
        *(path for _, path, _ in pictures), *(f'audio/{filename}' for filename in expected),
    ]
    with zipfile.ZipFile(ROOT / 'new-years-day-publish-kit.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for filename in files:
            archive.write(ROOT / filename, filename)
    print('Built WeChat copy, offline reader, and publishing kit with 6 verified WAV files.')


if __name__ == '__main__':
    main()
