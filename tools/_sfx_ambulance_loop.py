# -*- coding: utf-8 -*-
"""Сирена скорой: lowpass, зацикливание до нужной длины, тише на N дБ.

  python3 tools/_sfx_ambulance_loop.py [--lowpass 2500] [--peak -25.0]
                                      [--len 18.0] [--xfade 0.50] [--out path]

Читает assets/sfx/sirena_skoraya_raw.mp3 (чистая генерация), пишет
assets/sfx/sirena_skoraya.mp3. Новых трат нет: 10-секундный тейк растягивается
крестфейдом, потому что сирена периодическая.

Почему длиннее 10 с: страница «Коридор был длинный…» (7.49 с) + пауза 0.5 с
съедают почти весь тейк, и на фразах бригады остаётся 2 секунды. 18 с хватает
на всю сцену, а двухсекундный спад в конце приходится ровно на уход со страницы.
"""
import math, os, subprocess, sys, wave, array

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(PROJ))
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
OUT = os.path.join(PROJ, 'assets', 'sfx')
RAW = os.path.join(OUT, 'sirena_skoraya_raw.mp3')
DST = os.path.join(OUT, 'sirena_skoraya.mp3')
TMP = os.path.join(WS, '.tmp', '_amb_loop.wav')
RATE = 44100


def arg(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def arg_s(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def read_pcm(path):
    wav = path + '.wav'
    subprocess.run([FF, '-y', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(RATE),
                    '-c:a', 'pcm_s16le', wav], check=True)
    with wave.open(wav, 'rb') as w:
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
    return a


def db(x):
    return 20 * math.log10(max(1e-9, x))


def rms_db(a):
    return db(math.sqrt(sum(v * v for v in a) / max(1, len(a))) / 32768.0)


def peak_db(a):
    return db(max((abs(v) for v in a), default=1) / 32768.0)


def main():
    lowpass = arg('--lowpass', 2500)
    peak_target = arg('--peak', -25.0)
    total_s = arg('--len', 18.0)
    xf_s = arg('--xfade', 0.50)
    dst = arg_s('--out', DST)
    os.makedirs(os.path.dirname(TMP), exist_ok=True)

    src_wav = os.path.join(WS, '.tmp', '_amb_src.wav')
    subprocess.run([FF, '-y', '-v', 'error', '-i', RAW,
                    '-af', 'lowpass=f=%d:poles=2' % int(lowpass),
                    '-ac', '1', '-ar', str(RATE), '-c:a', 'pcm_s16le', src_wav],
                   check=True)
    with wave.open(src_wav, 'rb') as w:
        a = array.array('h')
        a.frombytes(w.readframes(w.getnframes()))
    src_pk, src_rms = peak_db(a), rms_db(a)
    src_len = len(a) / RATE

    need = int(total_s * RATE)
    xf = int(xf_s * RATE)
    out = array.array('h', a)
    while len(out) < need:
        tail = out[-xf:]
        head = a[:xf]
        # equal-power крестфейд: конец копии уходит, начало новой приходит
        for i in range(xf):
            k = (i + 0.5) / xf
            g1 = math.cos(k * math.pi / 2)
            g2 = math.sin(k * math.pi / 2)
            v = tail[i] * g1 + head[i] * g2
            out[len(out) - xf + i] = int(max(-32768, min(32767, v)))
        out.extend(a[xf:])
    del out[need:]

    fi = int(0.15 * RATE)
    for i in range(fi):
        out[i] = int(out[i] * (i / fi))
    fo = int(2.0 * RATE)
    n = len(out)
    for i in range(fo):
        j = n - fo + i
        out[j] = int(out[j] * (1.0 - i / fo))

    gain = peak_target - peak_db(out)
    for i in range(n):
        out[i] = int(max(-32768, min(32767, out[i] * 10 ** (gain / 20.0))))

    with wave.open(TMP, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(out.tobytes())
    subprocess.run([FF, '-y', '-v', 'error', '-i', TMP,
                    '-ac', '1', '-ar', str(RATE), '-b:a', '96k', dst], check=True)

    print('источник %.2f с: пик %.1f, rms %.1f dBFS' % (src_len, src_pk, src_rms))
    print('итог %.2f с: пик %.1f (гейн %.1f дБ), rms %.1f dBFS, %.0f B'
          % (n / RATE, peak_db(out), gain, rms_db(out), os.path.getsize(dst)))


if __name__ == '__main__':
    main()
