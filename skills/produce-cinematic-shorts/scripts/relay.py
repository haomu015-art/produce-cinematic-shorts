"""Read an exported storyboard. Only write a new local handoff directory."""
import argparse,json,subprocess,shutil,re,math
from pathlib import Path
from decimal import Decimal as D
parser=argparse.ArgumentParser()
parser.add_argument("project",type=Path)
parser.add_argument("output",type=Path)
parser.add_argument("--media",type=Path)
args=parser.parse_args()
p=json.loads(args.project.read_text(encoding="utf-8-sig"))
shots=p["cards"]
def check(ok,why):
    if not ok: raise SystemExit(why)
def split(s): return [x for x in re.split(r"[,，、\s]+",s.strip()) if x]
done={"成片通过","直接复用"}
by={}
for c in shots:
    k=c["id"].strip()
    for key in ("need","depends","clip"):c[key]=str(c.get(key,""))
    check(k and split(k)==[k] and k not in by,"镜号空白、重复或含分隔符 "+k)
    c.setdefault("pics",[])
    for pic in c["pics"]:
        check(re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+",pic.get("img","")),k+" 请使用画布导出的内嵌缩略图")
    by[k]=c
    check(math.isfinite(float(c["sec"])) and float(c["sec"])>0,k+" 镜长错误")
    check(c["status"] in done|{"待画图","待审图","需修图","分镜通过","待核声音","已提交","待审片"},k+" 进度未知")
check(by,"没有镜头")
seen=set()
def visit(k,trail):
    check(k in by,"未找到依赖镜号 "+k)
    check(k not in trail,"循环依赖 "+" → ".join(trail+[k]))
    if k in seen:return
    for x in split(by[k].get("depends","")): visit(x,trail+[k])
    seen.add(k)
for k in by:visit(k,[])
out=[p["title"],p.get("style",""),p.get("refs",""),"授权需另核，清单不自动提交。",p.get("next","")]
timeline=["剪辑单 · 单位秒，按成片位置排列，素材入出点另见文件栏"]
t=D(0)
for k,c in by.items():
    sec=D(str(c["sec"]))
    need=D(str(c.get("need","") or 0))
    check(need.is_finite() and need>=0,k+" 实读时长错误")
    state=c["status"]
    deps=[x for x in split(c.get("depends","")) if by[x]["status"] not in done or not by[x].get("clip","").strip()]
    issue=[]
    if need>sec:issue.append(f"对白超时 {need-sec} 秒")
    if state in done:
        action="复用，勿重投" if c.get("clip","").strip() else "补成片文件记录，勿重投"
    elif state=="分镜通过":
        if deps:issue.append("等上游 "+",".join(deps))
        for key in ("assets","audio","cut","prompt"):
            if not c.get(key,"").strip():issue.append("补 "+key)
        action="待复核" if issue else "候选，核绑定与授权"
    else:action={"待画图":"准备分镜图","已提交":"查回执，勿重投"}.get(state,state)
    tag=f"{k} {sec} 秒 | {action} | "+"，".join(issue)
    out.extend(["",tag,c.get("view",""),"参考 "+c.get("assets",""),"图序 "+" → ".join(i["name"] for i in c.get("pics",[])),c.get("audio",""),c.get("cut",""),c.get("prompt","")])
    timeline.extend([f"[{t}, {t+sec}) {tag}",c.get("clip","") or "缺成片记录",c.get("cut",""),c.get("audio","")])
    t+=sec
timeline.append(f"总计 {t} 秒")
if args.media:
    check(args.media.is_file(),"需提供本地视频文件")
    check(shutil.which("ffprobe"),"缺少 ffprobe，可省略 --media 仅出制片与剪辑清单")
    raw=subprocess.check_output(["ffprobe","-v","error","-protocol_whitelist","file","-show_entries","format=duration:stream=codec_type,width,height,avg_frame_rate","-of","json",str(args.media.resolve())])
    probe=json.loads(raw)
    dur=D(probe["format"]["duration"])
    timeline.extend([f"文件 {args.media.name} 实测 {dur} 秒，差值 {dur-t} 秒",json.dumps(probe["streams"],ensure_ascii=False),"仅检查技术参数，需核对实际画面与声音。"])
board=Path(__file__).resolve().parent.parent/'assets'/'board.html'
args.output.mkdir(parents=True,exist_ok=False)
for name,lines in [("制片清单",out),("剪辑单",timeline)]:
    (args.output/(name+".txt")).write_text("\n".join(lines),encoding="utf-8")
data=json.dumps(p,ensure_ascii=False,allow_nan=False)
html=board.read_text(encoding="utf-8")
marker='id="data">null</script>'
check(html.count(marker)==1,"画布模板版本不匹配")
safe=data.replace("<",r"\u003c")
(args.output/"分镜画布.html").write_text(html.replace(marker,'id="data">'+safe+'</script>'),encoding="utf-8")
(args.output/"项目.json").write_text(data,encoding="utf-8")
print(f"{len(by)} 镜，{t} 秒。已生成项目快照和带数据的画布。")
