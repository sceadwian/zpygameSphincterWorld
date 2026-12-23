"""Generated sounds (no sound files): built from noise and tones with short envelopes, standard library
only, played through pygame's mixer. Deep lows are cut on every sound. M mutes. If there is no audio
device the game runs silent.
"""
import array
import math
import random
import time

RATE = 22050
MIN_GAP = .04


class Wave:
    def __init__(self, seconds):
        self.n = max(1, int(RATE * seconds))
        self.data = [0.0] * self.n

    def tone(self, f0, f1, gain, start=0.0, length=None, curve=4.0, attack=.003):
        a = int(start * RATE)
        n = min(self.n - a, int((length or self.n / RATE - start) * RATE))
        phase = 0.0
        for i in range(max(0, n)):
            t = i / max(1, n - 1)
            phase += 2 * math.pi * (f0 * (f1 / f0) ** t) / RATE
            env = min(1.0, i / max(1, attack * RATE)) * math.exp(-curve * t)
            self.data[a + i] += math.sin(phase) * env * gain
        return self

    def noise(self, gain, start=0.0, length=None, smooth=0.0, curve=5.0, seed=1, grains=0.0, attack=.002):
        rng = random.Random(seed)
        a = int(start * RATE)
        n = min(self.n - a, int((length or self.n / RATE - start) * RATE))
        y = 0.0
        for i in range(max(0, n)):
            t = i / max(1, n - 1)
            y += (1 - smooth) * (rng.uniform(-1, 1) - y)
            gate = 1.0 if not grains or rng.random() < grains else .1
            env = min(1.0, i / max(1, attack * RATE)) * math.exp(-curve * t)
            self.data[a + i] += y * env * gain * gate
        return self

    def drive(self, k):
        peak = max(1e-6, max(abs(v) for v in self.data))
        self.data = [math.tanh(k * v / peak) for v in self.data]
        return self

    def highpass(self, hz=140):
        k = 1 - math.exp(-2 * math.pi * hz / RATE)
        y = 0.0
        for i, v in enumerate(self.data):
            y += k * (v - y)
            self.data[i] = v - y
        return self

    def echo(self, delay, feedback):
        d = int(delay * RATE)
        y = 0.0
        for i in range(d, self.n):
            y += .35 * (self.data[i - d] - y)
            self.data[i] += feedback * y
        return self

    def pcm(self, level):
        peak = max(1e-6, max(abs(v) for v in self.data))
        scale = 32767 * level / peak
        out = array.array('h', [0]) * (2 * self.n)
        for i, v in enumerate(self.data):
            s = int(max(-32767, min(32767, v * scale)))
            out[2 * i] = out[2 * i + 1] = s
        return out


def recipes():
    W = Wave
    return {
        'rifle': (W(.7).noise(1.2, length=.02, curve=3, seed=2).tone(190, 90, .5, length=.18)
                  .noise(.9, smooth=.75, length=.5, curve=4, seed=22).drive(1.9).highpass(150).echo(.11, .3), .6),
        'bolt': (W(.22).tone(1500, 1400, .5, length=.03, curve=8).noise(.5, length=.02, seed=4)
                 .tone(1200, 1100, .6, start=.12, length=.04, curve=8).noise(.4, start=.12, length=.03, seed=5), .35),
        'pick': (W(.16).tone(2300, 2100, .5, curve=7).tone(3400, 3300, .25, curve=9)
                 .noise(.8, length=.04, smooth=.2, seed=9), .4),
        'axle': (W(.17).tone(195,121,.6,curve=6).noise(.6,smooth=.87,curve=6)
                 .tone(365,320,.32,start=.068,length=.075),.105),
        'slosh': (W(.45).noise(.8,smooth=.91,curve=4,attack=.07)
                  .tone(330,565,.055,start=.13,length=.12).tone(255,390,.045,start=.23,length=.1),.13),
        'crumble': (W(.5).noise(1, smooth=.7, curve=3, seed=11, grains=.3).highpass(160), .55),
        'pickup': (W(.08).tone(520, 640, .6, curve=6).noise(.2, length=.02, seed=12), .25),
        'drop': (W(.1).tone(300, 220, .7, curve=6).noise(.3, smooth=.6, length=.05, seed=13).highpass(150), .3),
        'plant': (W(.12).noise(.8, smooth=.75, curve=5, seed=14).highpass(150), .25),
        'rustle': (W(.25).noise(1, smooth=.25, curve=3, seed=15, grains=.4), .2),
        'hit': (W(.12).noise(.9, smooth=.6, curve=5, seed=16).tone(260, 160, .5, curve=6).highpass(140), .5),
        'thud': (W(.3).tone(200, 120, .7, curve=4).noise(.6, smooth=.8, length=.12, seed=17).highpass(140), .5),
        'ricochet': (W(.3).tone(2600, 1200, .5, curve=3).noise(.3, length=.02, seed=18), .3),
        'chop': (W(.18).tone(520, 300, .6, curve=7).noise(.9, length=.05, smooth=.45, seed=31)
                 .tone(900, 760, .25, length=.05, curve=8).highpass(170), .45),
        'creak': (W(.9).tone(330, 250, .25, curve=1.2, attack=.2).tone(347, 262, .18, curve=1.2, attack=.25)
                  .noise(.25, smooth=.85, curve=1.5, seed=32, grains=.5).highpass(180), .35),
        'timber': (W(.8).noise(1, smooth=.7, curve=3, seed=33, grains=.35).noise(.7, length=.2, smooth=.3, seed=34)
                   .tone(240, 140, .4, length=.25, curve=5).highpass(170), .55),
        'motor': (W(.28).tone(260,170,.45,length=.18,curve=3)
                  .noise(.42,length=.14,smooth=.65,seed=68)
                  .tone(355,215,.3,start=.11,length=.14,curve=3).highpass(170),.21),
        'click': (W(.035).tone(1050, 1000, .8, curve=6), .3),
        # v0.5 hits: weight comes from a sharp crack, a crunchy middle and a wet tail, not from bass.
        'stab': (W(.14).noise(.8, length=.03, smooth=.1, seed=41).noise(.7, start=.02, smooth=.55, curve=6, seed=42,
                                                                       grains=.5).highpass(220), .4),
        'thwack': (W(.26).noise(1.2, length=.025, seed=43).tone(480, 260, .6, length=.12, curve=6)
                   .noise(.8, start=.02, smooth=.5, curve=5, seed=44, grains=.45).drive(1.6).highpass(180), .55),
        'bonk': (W(.42).noise(1.3, length=.02, seed=45).tone(720, 360, .8, length=.2, curve=5)
                 .tone(1080, 560, .35, length=.12, curve=6).noise(1.0, start=.015, length=.22, smooth=.35, curve=4,
                                                                  seed=46, grains=.3).drive(2.0).highpass(190), .7),
        'splat': (W(.4).noise(1, smooth=.55, curve=3.5, seed=47, grains=.55).tone(420, 300, .25, curve=5)
                  .noise(.5, start=.12, length=.2, smooth=.7, curve=4, seed=48, grains=.3).highpass(200), .5),
        'whoosh': (W(.5).noise(.9, smooth=.82, curve=2.5, seed=49, attack=.25).highpass(400), .3),
        'boing': (W(.5).tone(300, 700, .7, curve=2.5).tone(600, 1400, .25, curve=3).highpass(200), .35),
    }


class Audio:
    def __init__(self, pg, enabled=True, volume=.7):
        self.pg = pg
        self.ok = False
        self.muted = False
        self.volume = volume
        self.sounds = {}
        self.last = {}
        if not enabled:
            return
        try:
            if pg.mixer.get_init():
                pg.mixer.quit()
            pg.mixer.init(RATE, -16, 2, 512, allowedchanges=0)
            if pg.mixer.get_init() != (RATE, -16, 2):
                return
            pg.mixer.set_num_channels(16)
            for name, (wave, level) in recipes().items():
                self.sounds[name] = pg.mixer.Sound(buffer=wave.pcm(level).tobytes())
            self.ok = True
        except Exception:
            self.sounds, self.ok = {}, False

    def play(self, name, pan=.5):
        if not self.ok or self.muted or name not in self.sounds:
            return
        now = time.monotonic()
        if now - self.last.get(name, -1.0) < MIN_GAP:
            return
        ch = self.pg.mixer.find_channel()
        if ch is None:
            return
        self.last[name] = now
        v = self.volume
        pan = max(0.0, min(1.0, pan))
        ch.set_volume(min(1.0, v * (1.4 - .8 * pan)), min(1.0, v * (.6 + .8 * pan)))
        ch.play(self.sounds[name])
