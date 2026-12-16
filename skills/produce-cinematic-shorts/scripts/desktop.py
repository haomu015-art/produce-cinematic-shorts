"""Local production utilities. Python 3.9+, no network or package installation."""
import argparse, base64, hashlib, html, json, math, os, re, shutil, subprocess, sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal

HOME = Path(__file__).resolve().parent
DIRS = "00_项目管理 01_参考素材 02_剧本策划 03_角色资产 04_场景资产 05_分镜画布 06_视频素材 07_审核返修 08_后期制作 09_成片交付".split()
def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def stamp():
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def save(p, data):
    tmp = p.with_name(p.name+"."+stamp()+".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf8")
    os.replace(tmp, p)

def run(*cmd):
    return subprocess.run(list(map(str, cmd)), check=True, stdout=subprocess.PIPE,env=dict(os.environ,PYTHONIOENCODING="utf-8")).stdout

def tool(name):
    found = shutil.which(name)
    check(found, "未找到 "+name+"，请检查 PATH")
    return str(Path(found).resolve())

def probe(path):
    info = json.loads(run(tool("ffprobe"), "-v","error","-protocol_whitelist","file",
        "-show_entries","format=duration:stream=codec_type,width,height,avg_frame_rate,duration",
        "-of","json",path))
    video = next((s for s in info["streams"] if s["codec_type"]=="video"),None)
    check(video,"没有视频轨 "+str(path))
    dur = float(video.get("duration",info["format"].get("duration",0)))
    check(math.isfinite(dur) and dur>0,"视频时长异常")
    return dict(video,seconds=dur,audio=any(s["codec_type"]=="audio" for s in info["streams"]))

def ff(*args):
    run(tool("ffmpeg"),"-nostdin","-v","error","-n",*args)

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):
            h.update(b)
    return h.hexdigest()

def ledger():
    return read(book) if book.exists() else {}

def summary(rows):
    for key in ("quote","paid"):
        vals=[r[key] for r in rows.values() if r[key] is not None]
        print(key, sum(map(Decimal,vals),Decimal(0)), "未记录",len(rows)-len(vals))
    for k,r in rows.items():
        print(k,r["shot"],r["status"],r.get("file",""))

def record(p,cards):
    rows=ledger()
    r=rows.setdefault(a.task,dict(shot=a.shot,quote=None,paid=None,status="待核"))
    check(r["shot"]==a.shot,"同一回执不能改绑镜号")
    for key in ("quote","paid"):
        value=getattr(a,key)
        if value is not None:
            n=Decimal(value)
            check(n.is_finite() and n>=0,"积分必须为非负数")
            r[key]=str(n)
    if a.status:
        r["status"]=a.status
    if a.media:
        src=a.media.resolve(strict=True)
        check(src.suffix.lower() in (".mp4",".mov",".mkv",".webm",".m4v"),"请传入本地视频")
        info=probe(src)
        sha=digest(src)
        check(r.get("sha",sha)==sha,"同一回执已有不同素材，请核对版本")
        dest=dirs[6]/(a.shot+"-"+sha[:16]+src.suffix.lower())
        if not dest.exists():
            with src.open("rb") as i,dest.open("xb") as o:
                shutil.copyfileobj(i,o)
        check(digest(dest)==sha,"拷贝校验失败")
        r.update(file=dest.name,sha=sha,media=info,status=a.status or "已下载待审")
    r["updated"]=stamp()
    if book.exists():
        shutil.copyfile(book,dirs[0]/("回执-"+stamp()+".json"))
    save(book,rows)
    if a.media:
        c=next(c for c in cards if c["id"]==a.shot)
        if not c.get("clip") and c["status"] in ("分镜通过","已提交","待审片"):
            shutil.copyfile(project,dirs[0]/("项目-"+stamp()+".json"))
            c.update(clip=dest.name,status="待审片")
            save(project,p)
    summary(rows)

def relay(out):
    run(sys.executable,HOME/"relay.py",project,out)

def inspect_project(p):
    cards=p["cards"]
    check(cards,"未排镜。请先补充分镜或导入画布 JSON")
    for c in cards:
        check(isinstance(c["sec"],(int,float)) and math.isfinite(c["sec"]) and c["sec"]>0,"镜长须为正数")
        check(re.fullmatch(r"[\w.-]+",c["id"]) and c["id"] not in (".",".."),"镜号仅用文字、数字、点、横线、下划线")
    return cards

def render(p, cards, out):
    preview=a.action=="preview"
    sizes={"16/9":(1280,720),"9/16":(720,1280),"1/1":(960,960),"4/3":(960,720)}
    w,h=sizes[p["ratio"]]
    cuts=read(dirs[0]/"入点.json") if (dirs[0]/"入点.json").exists() else {}
    inputs,filters,pairs,report=[],[],[],[]
    clock=0.
    for idx,c in enumerate(cards):
        k=c["id"]
        sec=float(c["sec"])
        check(sec>=.04 and float(c.get("need") or 0)<=sec,k+" 镜长不足")
        if preview:
            pics=c.get("pics",[])
            check(pics and sec/len(pics)>=.04,k+" 缺图或图序过密")
            sources=[]
            for j,pic in enumerate(pics):
                f=out/f"{idx+1:03}-{j+1}.jpg"
                f.write_bytes(base64.b64decode(pic["img"].split(",",1)[1],validate=True))
                sources.append((f,0.,sec/len(pics),False))
        else:
            name=c.get("clip","").strip()
            check(name and Path(name).name==name and ":" not in name,k+" 的 clip 应为素材文件名")
            f=(dirs[6]/name).resolve(strict=True)
            check(f.parent==dirs[6].resolve() and f.suffix.lower() in (".mp4",".mov",".mkv",".webm",".m4v"),"请核对视频目录和文件类型")
            check(c["status"] in ("成片通过","直接复用","待审片"),k+" 尚未到审片阶段")
            start=float(cuts.get(k,0))
            info=probe(f)
            check(start>=0 and start+sec<=info["seconds"]+.001,k+" 素材不足，禁止截断或变速")
            sources=[(f,start,sec,info["audio"])]
            row=dict(id=k,timeline=round(clock,3),source=name,start=start,end=start+sec,status=c["status"],**info)
            for label,offset in [("head",start),("tail",start+max(0,sec-.08))]:
                image=out/f"{idx+1:03}-{label}.jpg"
                ff("-protocol_whitelist","file","-ss",offset,"-i",f,"-frames:v","1","-vf","scale=480:-2",image)
                check(image.exists(),k+" 无法抽帧，请复查源文件")
                row[label]=image.name
            report.append(row)
            save(out/"技术检查.json",report)
        for f,start,length,audio in sources:
            i=len(pairs)
            inputs+=["-protocol_whitelist","file"]+ (["-loop","1","-framerate","25"] if preview else ["-ss",start])+["-t",length,"-i",f]
            filters.append(f"[{i}:v:0]setpts=PTS-STARTPTS,fps=25,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v{i}]")
            if not preview:
                src=f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,apad" if audio else "anullsrc=r=48000:cl=stereo"
                filters.append(f"{src},atrim=duration={length},asetpts=PTS-STARTPTS[a{i}]")
            pairs.append(f"[v{i}]"+("" if preview else f"[a{i}]"))
        clock+=sec
    if report:
        page='<meta charset="utf-8"><title>接缝检查</title><style>body{font:16px sans-serif}img{width:46%}</style><h1>相邻镜头 · 左尾右首</h1>'
        for u,v in zip(report,report[1:]):
            page+=f'<p>{v["timeline"]} 秒　{html.escape(u["id"])} → {html.escape(v["id"])}</p><img src="{u["tail"]}"> <img src="{v["head"]}">'
        (out/"接缝检查.html").write_text(page,encoding="utf8")
    if a.action=="check":
        return
    filters.append("".join(pairs)+f"concat=n={len(pairs)}:v=1:a={int(not preview)}[video]"+("" if preview else "[sound]"))
    target=out/("分镜预览.mp4" if preview else "粗剪待审.mp4")
    ff(*inputs,"-filter_complex",";".join(filters),"-map","[video]",*([] if preview else ["-map","[sound]","-c:a","aac"]),"-c:v","libx264","-preset","veryfast","-movflags","+faststart",target)
    result=probe(target)
    save(out/"输出检查.json",dict(result,expected=clock))
    check(abs(result["seconds"]-clock)<=.08 and result["audio"]== (not preview),"输出时长或音轨异常，需检查图序和切点")
    print(target)

def main():
    if a.action=="doctor":
        print(sys.executable,sys.version.split()[0])
        missing=[]
        for n in ("ffmpeg","ffprobe"):
            try:
                print(run(tool(n),"-version").splitlines()[0].decode(errors="replace")[:100])
                if n=="ffmpeg":
                    check(b"libx264" in run(tool(n),"-v","error","-encoders"),"缺少 libx264")
            except (ValueError,OSError,subprocess.CalledProcessError) as e:
                missing.append(str(e))
        check(not missing," / ".join(missing))
        return
    if a.action=="init":
        check(not project.exists() and not book.exists(),"项目已存在，使用 resume")
        for d in dirs:
            d.mkdir(parents=True,exist_ok=True)
        template=next(x for x in (HOME.parent/"references"/"relay.md").read_text(encoding="utf8").splitlines() if x.startswith('{"title"'))
        p=json.loads(template)
        p.update(title=root.name,style="",refs="",ratio=a.ratio,next="确认主景及首镜")
        c=p["cards"][0]
        for k in ("view","audio","cut","assets","prompt"):
            c[k]=""
        c["scene"]="场景一"
        save(project,p)
    check(project.is_file(),"请先 init，或指定含项目.json 的目录")
    for d in dirs:
        d.mkdir(parents=True,exist_ok=True)
    if a.action=="import":
        incoming=read(a.board)
        inspect_project(incoming)
        candidate=dirs[0]/("导入-"+stamp()+".json")
        save(candidate,incoming)
        run(sys.executable,HOME/"relay.py",candidate,dirs[5]/stamp())
        shutil.copyfile(project,dirs[0]/("项目-"+stamp()+".json"))
        os.replace(candidate,project)
    p=read(project)
    cards=inspect_project(p)
    if a.action=="record":
        check(a.task and a.shot in [c["id"] for c in cards],"需要真实回执和有效镜号")
        record(p,cards)
        return
    out=dirs[{"check":7,"rough":8}.get(a.action,5)]/stamp()
    relay(out)
    print(out)
    if a.action in ("preview","check","rough"):
        render(p,cards,out)
    else:
        print((out/"制片清单.txt").read_text(encoding="utf8"))
        summary(ledger())

if __name__=="__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices="doctor init import resume record preview check rough".split())
    parser.add_argument("project",type=Path)
    parser.add_argument("--ratio",choices=["16/9","9/16","1/1","4/3"],default="16/9")
    parser.add_argument("--board",type=Path)
    for key in ("shot","task","status","quote","paid"):
        parser.add_argument("--"+key)
    parser.add_argument("--media",type=Path)
    a=parser.parse_args()
    root=a.project.resolve()
    if a.action!="doctor" and (root==HOME.parent or HOME.parent in root.parents):
        parser.error("请在技能安装目录之外建立项目")
    dirs=[root/x for x in DIRS]
    project=root/"项目.json"
    book=dirs[0]/"回执.json"
    if a.action=="import" and not a.board:
        parser.error("需要 --board")
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError,subprocess.CalledProcessError) as e:
        sys.exit("未完成，请检查输入与工具："+str(e))
