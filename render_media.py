"""Render original reusable AI artwork; never generate forecast text."""
import argparse, json, subprocess, unicodedata
from datetime import date
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, features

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
    if invite:
        text=unicodedata.normalize("NFC",text)
        # Sinhala font is not a general-purpose emoji/Latin fallback.
        if any(not (0x0D80 <= ord(ch) <= 0x0DFF or ch in " \n\r\t.,?!:;0123456789-\u200d\u200c") for ch in text):
            raise ValueError("Invitation artwork contains unsupported characters; refusing to publish broken glyphs")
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

def encode_silent(frames,out):
    manifest=out/"scenes.txt"
    manifest.write_text("".join(f"file '{p.name}'\nduration {seconds}\n" for p,seconds in frames)+f"file '{frames[-1][0].name}'\n",encoding="utf-8")
    duration=sum(seconds for _,seconds in frames)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(manifest),"-vf","fps=24,format=yuv420p","-t",str(duration),"-an","-c:v","libx264","-preset","veryfast","-crf","23","-movflags","+faststart",str(out/"reel.mp4")],check=True)

def render(i,text,day,out,invite=False,full=None,make_reel=True):
    out.mkdir(parents=True,exist_ok=True)
    card(i,text,day,1350,out/"post.jpg",invite)
    card(i,text,day,1920,out/"story.jpg",invite)
    if make_reel:
        encode_silent([(out/"story.jpg",18)],out)
    (out/"caption.txt").write_text(full or text,encoding="utf-8")

def render_all_signs(daily,day,out):
    out.mkdir(parents=True,exist_ok=True)
    frames=[]
    for i,slug,sign,short,full in daily:
        # Each sign opens with its own original zodiac artwork and large Sinhala name.
        intro=out/f"{i:02d}-intro.jpg"
        card(i,f"අද දින ලග්න පලාපල | {i+1}/12",day,1920,intro)
        frames.append((intro,3))
        rows=full.splitlines()
        for j in range(0,len(rows),3):
            section=rows[j:j+3]
            frame=out/f"{i:02d}-{j//3:02d}.jpg"
            card(i,"\n".join(section),day,1920,frame)
            # Allow time to read actual text, including the symbolic-number note.
            frames.append((frame,max(6,min(12,round(sum(len(x.split()) for x in section)/2.5)))))
    if len(daily)!=12: raise ValueError("All twelve signs required")
    encode_silent(frames,out)
    return out/"reel.mp4"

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
