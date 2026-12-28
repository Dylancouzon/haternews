"""Render the four exported browser cards as a vertical feed video."""

from pathlib import Path
import subprocess, base64, wave, os
from playwright.sync_api import sync_playwright
import numpy as np

os.chdir(Path(__file__).parent)
audio = Path(".local/social/keys.wav")
audio.parent.mkdir(parents=True,exist_ok=True)
rng = np.random.default_rng(13)
duration = 20
rate = 44100
track = np.zeros(rate * duration)


def sound(t, f, decay, level, noise=0):
    x = np.arange(int(0.36 * rate)) / rate
    a = (
        (np.sin(6.283 * f * x) + noise * rng.normal(size=len(x)))
        * np.exp(-decay * x)
        * level
    )
    j = int(t * rate)
    track[j : j + len(a)] += a


for i in range(4):
    for j in range(6):
        sound(i * 5 + 0.12 + j * 0.106, 380 + j * 19, 144, 0.083, 1.5)
    sound(i * 5 + 1.12, 145, 26, 0.24, 0.12)
    sound(i * 5 + 1.16, 620, 22, 0.09)
    sound(i * 5 + 1.23, 930, 21, 0.09)
with wave.open(str(audio), "wb") as w:
    w.setparams((1, 2, rate, 0, "NONE", "NONE"))
    w.writeframes(np.int16(np.clip(track, -1, 1) * 32000).tobytes())
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    t = b.new_page()
    t.goto("http://127.0.0.1:8850")
    t.wait_for_selector(".poster")
    t.evaluate(
        """async srcs=>{
 const imgs=await Promise.all(srcs.map(async s=>{const a=new Image();a.src=s;await a.decode();return a}))
 const [logo,...cards]=imgs
 const canvas=document.createElement("canvas");canvas.width=1080;canvas.height=1350
 const g=canvas.getContext('2d')
 const ink='#201c19',orange='#ff5d2c'
 function rect(x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
 function text(s,x,y,f,c=ink){g.font=f;g.fillStyle=c;g.fillText(s,x,y)}
 const ease=x=>1-(1-Math.min(1,Math.max(0,x)))**4
 window.frame=(i,u)=>{
 rect(0,0,1080,1350,'#f6f3ed')
 text('Hacker News vs.',54,108,'840 78px Mona')
 text('my startup',54,205,'900 88px Mona')
 text('0'+(i+1)+' / 04',858,201,'bold 32px Menlo')
 for(let j=0;j<4;j++)rect(56+245*j,246,232,9,j<=i?orange:'#ded9d0')
 g.save()
 g.translate(53+90*(1-ease(u/.26)),300-70*ease((u-4.87)/.14))
 g.globalAlpha=1-ease((u-4.88)/.12)
 rect(12,14,972,907,ink);rect(-3,-3,978,913,ink)
 g.drawImage(cards[i],0,0,972,907)
 if(u<1.12){
 rect(1,258,970,648,orange)
 text('Searching the archives'+'.'.repeat(Math.floor(4*u)%4),88,578,'bold 45px Menlo')
 rect(77,100,821*(1-ease(u/.8)),0,ink)
 }else if(u<1.4){
 g.globalAlpha=1-ease((u-1.12)/.28)
 rect(1,258,970,648,orange)
 }
 g.restore()
 text('Real comments. Imaginary replies.',54,1293,'630 34px Mona')
 g.drawImage(logo,820,1253,204,54)
 return canvas.toDataURL('image/jpeg',.965).split(',')[1]
 }
}""",
        ["/q.svg"]
        + [
            "data:image/png;base64,"
            + base64.b64encode(Path(f"card{i}.png").read_bytes()).decode()
            for i in [0, 1, 2, 3]
        ],
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "image2pipe",
        "-framerate",
        "30",
        "-vcodec",
        "mjpeg",
        "-i",
        "-",
        "-i",
        str(audio),
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "HaterNews.mp4",
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(4):
        for j in range(150):
            if j <= 43 or j > 145:
                frame = base64.b64decode(t.evaluate(f"frame({i},{j / 30})"))
            proc.stdin.write(frame)
    proc.stdin.close()
    assert proc.wait() == 0
