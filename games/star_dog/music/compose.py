"""Offline Star Dog score. Run with numpy and imageio-ffmpeg to rebuild the loops."""
from pathlib import Path
import subprocess
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe

RATE = 22050
# Tempo, tonic, scale, chord degrees, two-bar melody, bass and kick rhythms, voice.
SCORES = {
    "victory": (132, 50, "major", "03540000", "0.2.47..9.87.4..3..57.9.8...4...", "0.704.70", "x..xx.x.", "fanfare"),
    "somnia": (108, 48, "major", "03542614", "4..72.1.0...2.3.5..47...9.8.7...", "0...4.7.", "x...x...", "bell"),
    "liftoff": (144, 45, "major", "05430214", "0.247..6.45.2...3.5.86.54..2.1..", "0.704.70", "x..xx...", "pulse"),
    "aurora": (118, 50, "dorian", "03253064", "7...9.8..4..5...3..47..6..2.0...", "0..74..2", "x....x..", "glass"),
    "salvage": (126, 40, "minor", "00513264", "0..1.4..3...1.6.7..4..1.2.10....", "007.0.41", "x..x..x.", "metal"),
    "afterburn": (158, 43, "minor", "05620354", "4.47.89.6.4..3..2.03.4..754.21..", "070.4707", "x.x.x..x", "saw"),
    "relic": (132, 45, "phrygian", "01035610", "0.1.4..5.4.31...6.57..4.31..0...", "0..740.1", "x..x.x..", "reed"),
    "midnight": (138, 42, "dorian", "03650234", ".2.47.9..8.5.4...3.26.5.4..1.2..", "0.7.04.7", "x.x.x.x.", "glass"),
    "intercept": (170, 46, "minor", "00235634", "00.4.7.6.5.4.21.3..57.9.8.7.4.3.", "00704707", "x.xx.x.x", "pulse"),
    "colossus": (150, 41, "phrygian", "01065031", "7..60.1.0..4..3.55.4.1..0.107...", "0001.470", "xx..x.x.", "metal"),
}
# The last pursuit reprises our title tune over double-time drums.
SCORES.update({
    "fracture":(128,45,"dorian","05260314","7.4.2..05..3.1..2..49.7.6..2.0..","0..47.20","x..xx..x","glass"),
    "armada":(162,43,"minor","00643510","0.037..47.6.43..1.15.78.4..32.1.","07034.70","x.xx.x.x","pulse"),
    "throne":(141,41,"phrygian","01541065","7...81.4.32.1...064.70..1.53..10","0.01.704","xx..x.x.","reed"),
    "eclipse":(156,40,"minor","03651064","035.7..68.754.2.030.1.4.8..75.4.","0007.430","x.x.xx.x","metal"),
    "awaken":(172,48,"major","03542614",SCORES["somnia"][4],"07024704","xx.x.x.x","saw"),
})
SCALES = dict(major=[0,2,4,5,7,9,11], minor=[0,2,3,5,7,8,10],
              dorian=[0,2,3,5,7,9,10], phrygian=[0,1,3,5,7,8,10])


def render(bpm, key, mode, chords, melody, bass, kick, voice):
    rng = np.random.default_rng(bpm)
    step = round(RATE*15/bpm)
    mix = np.zeros(256*step)
    scale = SCALES[mode]
    def tone(at, degree, beats, amp, kind):
        midi = key + scale[degree%7] + 12*(degree//7)
        t = np.arange(round(step*beats))/RATE
        p = 2*np.pi*440*2**((midi-69)/12)*t
        wave = np.sin(p)
        decay = 2
        if kind == "bass":
            wave += .34*np.sin(2*p)+.16*np.sin(3*p)
            decay = 4
        elif kind == "pad":
            wave = (wave+np.sin(p*1.005))/2
            decay = .45
        elif kind in ("bell","glass","metal"):
            ratio = {"bell":3,"glass":2,"metal":2.51}[kind]
            wave = np.sin(p+np.exp(-11*t)*np.sin(p*ratio)*1.65)
            decay = 6
        elif kind == "reed":
            wave = np.sin(p+.12*np.sin(33*t))+.26*np.sin(3*p)
        else:
            wave += sum(np.sin(p*j)/j for j in ([3,5,7] if kind=="pulse" else [2,3,4,5]))
        env = np.minimum(1,t*(8 if kind=="pad" else 250))*np.minimum(1,(t[-1]-t)*60)
        put(at,amp*wave*env*np.exp(-decay*t))

    def put(at,samples):
        i = round(at*step)%len(mix)
        n = min(len(samples),len(mix)-i)
        mix[i:i+n] += samples[:n]
        mix[:len(samples)-n] += samples[n:]

    for bar in range(16):
        root = int(chords[bar%8])
        start = bar*16
        for k in (0,2,4):
            tone(start,root+k,17,.046,"pad")
        for j in range(8):
            at = start+2*j
            if bass[j]!=".":
                tone(at,root+int(bass[j])-7,1.9,.185,"bass")
            if bar%8>=2 or voice in ("metal","saw"):
                arp = [0,4,2,7,4,2,4,7][j]
                tone(at+1,root+arp+7,1.65,.053,"bell")
            t = np.arange(round(RATE*.24))/RATE
            if kick[j]=="x":
                put(at,.34*np.sin(2*np.pi*(52*t+2.8*(1-np.exp(-45*t))))*np.exp(-16*t))
            if j in (2,6) or (bar%4==3 and j==7):
                put(at,(.13*rng.normal(size=len(t))+.11*np.sin(t*1180))*np.exp(-21*t))
            noise = np.diff(rng.normal(size=len(t)+1))
            put(at+1,noise*(.021 if j%2 else .035)*np.exp(-70*t))
        for j,ch in enumerate(melody[bar%2*16:bar%2*16+16]):
            if ch==".": continue
            degree = int(ch)+7+[0,2,0,-2,4,2,0,-1][bar//2]
            if bar%4==3 and j>=10: degree=root+7+(4 if j<13 else 0)
            span = next((k for k in range(1,5) if melody[(bar*16+j+k)%32]!="."),5)
            tone(start+j,degree,span*.96,.145,voice)
            tone(start+j+3,degree,span,.036,"glass")
            if bar>=8 and j%4==0:
                tone(start+j,degree-2,span,.067,"reed")
    if voice=="fanfare":
        # Four answering phrases, then a ringing tonic with a high fifth.
        mix[64*step:]=0
        for degree in (-7,0,2,4,7,11):
            tone(64,degree,23,.13,"reed" if degree<7 else "bell")
        mix=mix[:88*step]
    mix = np.tanh(mix*.135/np.std(mix))
    return mix.astype("<f4")


def undertow():
    """48-second loop. The distant answering signal slips out of tune."""
    tau=2*np.pi
    t=np.arange(48*RATE)/RATE
    cycle=tau*t/48
    mix=np.zeros_like(t)
    # Whole-cycle oscillators keep the drone continuous across the loop.
    for j,(hz,level) in enumerate(((41.25,.65),(82.5,.44),(82.75,.25),(123.5,.25),(165,.14))):
        breath=.65+.31*np.sin((j+2)*cycle+j)
        mix+=level*breath*np.sin(tau*hz*t+.48*np.sin(5*cycle+j))

    def place(at,signal):
        idx=(round(at*RATE)+np.arange(len(signal)))%len(mix)
        mix[idx]+=signal

    # Swelling, slightly detuned clusters above the pedal tone.
    u=np.arange(12*RATE)/RATE
    for bar,notes in enumerate(((52,59,65),(53,58,64),(48,55,66),(47,53,62),
                                (52,58,65),(53,59,64),(45,52,63),(47,54,60))):
        for j,n in enumerate(notes):
            p=tau*440*2**((n-69)/12)*u
            drift=.75*np.sin(tau*.23*u+j)
            pad=np.sin(p+drift)+.7*np.sin(p*1.003-drift)+.18*np.sin(3*p)
            place(6*bar-4+j*.3,.116*pad*np.sin(np.pi*u/12)**2)

    u=np.arange(5*RATE)/RATE
    for at,n in ((3.4,76),(4.15,75),(8.65,65),(14,70),(14.5,64),
                 (21.3,76),(22.05,75),(24.8,58),(30,71),(31.25,77),
                 (35,65),(39.5,75),(40.25,74),(43.75,64)):
        p=tau*440*2**((n-69)/12)*(u-.005*u**2)
        ping=np.sin(p+.9*np.sin(2.41*p)*np.exp(-4*u))
        ping*=.29*(1-np.exp(-35*u))*np.exp(-1.55*u)
        for delay,level in ((0,1),(.55,.38),(1.32,.22),(2.6,.11)):
            place(at+delay,level*ping)
        place(at-2,.26*ping[::-1])
    # A heartbeat that occasionally skips a pair.
    u=np.arange(RATE)/RATE
    beat=np.sin(tau*(52*u-.82*np.exp(-34*u)))*np.exp(-9*u)*np.minimum(1,100*u)
    for i in range(24):
        if i%8 in (0,7):continue
        place(i*2,.62*beat)
        place(i*2+.32,.35*beat)
    return np.tanh(mix*.104/np.std(mix)).astype("<f4")


def write_track(name,pcm):
    subprocess.run([get_ffmpeg_exe(),"-loglevel","error","-y","-f","f32le","-ar",str(RATE),
                    "-ac","1","-i","-","-c:a","libvorbis","-q:a","5",
                    str(Path(__file__).with_name(name+".ogg"))],input=pcm.tobytes(),check=True)


if __name__=="__main__":
    write_track("undertow",undertow())
    for name,score in SCORES.items():
        assert len(score[4])==32, name
        write_track(name,render(*score))
