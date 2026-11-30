"""Render original reusable AI artwork; never generate forecast text."""
import argparse, json, math, wave, subprocess, shutil
from datetime import date
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, features
import numpy as np

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/"assets"
SIGNS=["මේෂ","වෘෂභ","මිථුන","කටක","සිංහ","කන්‍යා","තුලා","වෘශ්චික","ධනු","මකර","කුම්භ","මීන"]
SLUGS="aries taurus gemini cancer leo virgo libra scorpio sagittarius capricorn aquarius pisces".split()
GOLD="#ffdc8a"
WHITE="#fff9ed"

def font(size,bold=False):
    if not features.check("raqm"):
        raise RuntimeError("Pillow RAQM Sinhala shaping required")
    name="NotoSansSinhala-"+("Bold" if bold else "Regular")+".ttf"
    files=list(Path("/usr/share/fonts").rglob(name))
    if not files: raise RuntimeError("Install fonts-noto-core")
    return ImageFont.truetype(str(files[0]),size,layout_engine=ImageFont.Layout.RAQM)

def artwork(i):
    individual=ASSETS/"zodiac"/(SLUGS[i]+".png")
    if individual.is_file():
        with Image.open(individual) as im:
            return im.convert("RGB")
    atlas=ASSETS/"zodiac-atlas.png"
    if not atlas.is_file():
        raise FileNotFoundError("Upload the generated 12-sign chart to assets/zodiac-atlas.png")
    im=Image.open(atlas).convert("RGB")
    # Coordinates refer to the approved 1408 x 1056 artwork, scaled to actual size.
    xs=[64,393,719,1044]; ys=[180,443,707]
    x,y=xs[i%4],ys[i//4]
    # Exclude embedded Sinhala labels and decorative gutters.
    box=tuple(round(v*s) for v,s in zip((x,y,x+298,y+180),(im.width/1408,im.height/1056,im.width/1408,im.height/1056)))
    return im.crop(box)

def wrap(draw,text,f,width):
    lines=[]
    for para in text.splitlines():
        line=""
        for word in para.split():
            nextline=(line+" "+word).strip()
            if draw.textlength(nextline,font=f)>width:
                if not line: raise ValueError("Text contains an overlong word")
                lines.append(line); line=word
            else: line=nextline
        if line: lines.append(line)
    return lines

def card(i,text,day,height,output,invite=False):
    w=1080
    art=artwork(i)
    bg=ImageOps.fit(art,(w,height)).filter(ImageFilter.GaussianBlur(55)).convert("RGBA")
    bg=Image.alpha_composite(bg,Image.new("RGBA",bg.size,(9,8,35,205)))
    d=ImageDraw.Draw(bg)
    d.rounded_rectangle((26,26,w-26,height-26),radius=36,outline=GOLD,width=4)
    d.text((w/2,100),"කේන්දරය",font=font(64,True),fill=GOLD,anchor="mm")
    d.text((w/2,180),day,font=font(32),fill=WHITE,anchor="mm")
    pic_h=250 if height==1350 else 360
    pic=ImageOps.contain(art,(940,pic_h))
    bg.paste(pic,((w-pic.width)//2,222))
    d=ImageDraw.Draw(bg)
    y=222+pic.height+35
    d.text((w/2,y),"කේන්දරය සමඟ එක්වන්න" if invite else SIGNS[i]+" ලග්නය",font=font(54,True),fill=GOLD,anchor="mt")
    y+=100
    bottom=height-150
    for size in range(44,26,-2):
        f=font(size)
        lines=wrap(d,text,f,870)
        step=int(size*1.45)
        if len(lines)*step<=bottom-y: break
    else: raise ValueError("Content too long for card; provide a concise reviewed excerpt")
    for line in lines:
        d.text((w/2,y),line,font=f,fill=GOLD if ":" in line else WHITE,anchor="mt")
        y+=step
    d.text((w/2,height-110),"දිනපතා අප සමඟ එක්වන්න",font=font(31,True),fill=GOLD,anchor="mm")
    bg.convert("RGB").save(output,quality=94)

def music(path,duration,variant):
    sr=44100
    t=np.arange(sr*duration)/sr
    sound=np.zeros_like(t)
    chords=[(130.81,155.56,196),(110,130.81,164.81),(116.54,146.83,174.61),(98,123.47,146.83)]
    for j in range(4):
        start=j*duration/4; end=(j+1)*duration/4
        mask=(t>=start)&(t<end); u=t[mask]-start
        env=np.sin(np.pi*u/(end-start))**0.7
        for f in chords[(j+variant)%4]:
            sound[mask]+=0.045*env*(np.sin(2*np.pi*f*u)+.15*np.sin(4*np.pi*f*u))
    for k in range(duration*2):
        start=k*.5; mask=(t>=start)&(t<start+1.5); u=t[mask]-start
        f=[392,466.16,523.25,587.33,698.46][(k+variant)%5]
        sound[mask]+=.025*np.sin(2*np.pi*f*u)*np.exp(-3*u)*np.minimum(u*30,1)
    sound*=np.minimum(t/1.2,1)*np.minimum((duration-t)/1.2,1)
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(sound,-1,1)*32767).astype("<i2").tobytes())

def render(i,text,day,out,invite=False,full=None):
    out.mkdir(parents=True,exist_ok=True)
    card(i,text,day,1350,out/"post.jpg",invite)
    card(i,text,day,1920,out/"story.jpg",invite)
    if full and not invite:
        rows=full.splitlines()
        sections=[rows[j:j+3] for j in range(0,len(rows),3)]
        sections=[section for section in sections if section]
        frames=[]
        for j,section in enumerate(sections):
            frame=out/f"scene-{j:02d}.jpg"
            card(i,"\n".join(section),day,1920,frame)
            frames.append(frame)
        duration=8*len(frames)
        music(out/"music.wav",duration,i)
        manifest=out/"scenes.txt"
        manifest.write_text("".join(f"file '{p.name}'\nduration 8\n" for p in frames)+f"file '{frames[-1].name}'\n",encoding="utf-8")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(manifest),"-i",str(out/"music.wav"),"-vf","fps=30,format=yuv420p","-t",str(duration),"-c:v","libx264","-preset","fast","-c:a","aac","-b:a","128k","-movflags","+faststart",str(out/"reel.mp4")],check=True)
        (out/"caption.txt").write_text(full,encoding="utf-8")
        return
    music(out/"music.wav",18,i)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-i",str(out/"story.jpg"),"-i",str(out/"music.wav"),"-vf","scale=2160:3840,zoompan=z='1+0.025*on/540':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,fade=t=in:d=0.6,fade=t=out:st=17.3:d=0.7","-t","18","-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-movflags","+faststart",str(out/"reel.mp4")],check=True)
    (out/"caption.txt").write_text(("කේන්දරය සමඟ එක්වන්න" if invite else SIGNS[i]+" ලග්නය")+"\n"+day+"\n"+text,encoding="utf-8")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",required=True)
    p.add_argument("--sign",choices=SLUGS)
    p.add_argument("--invite",action="store_true")
    args=p.parse_args()
    date.fromisoformat(args.date)
    if args.invite:
        data=json.loads((ROOT/"content/invitation.json").read_text())
        render(4,data["text"],args.date,ROOT/"output/invitation",True)
        return
    source=ROOT/"content"/(args.date+".json")
    if not source.exists():
        print("No reviewed forecast for this date; no media generated.")
        return
    data=json.loads(source.read_text())
    if data.get("date")!=args.date or data.get("reviewed") is not True or not data.get("source","").startswith("https://") or set(data.get("forecasts",{}))!=set(SIGNS):
        raise ValueError("Dated reviewed forecasts for all signs and source required")
    for i,slug in enumerate(SLUGS):
        if args.sign and slug!=args.sign: continue
        text=data["forecasts"][SIGNS[i]]
        if not isinstance(text,str) or not text.strip(): raise ValueError("Empty forecast")
        render(i,text,args.date,ROOT/"output"/args.date/slug)

if __name__=="__main__": main()
