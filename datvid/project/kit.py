"""DatVid. One handoff per step. Run from any working directory."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
sys.dont_write_bytecode = True
import tempfile
from fractions import Fraction

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
from workflows.engine import (SRC, DOCS, VIDEO, IMAGES, STATE, STEPS, approve, artifact,
    clean, digest, gate, history, load, media_index, next_step, read, require,
    save, source, status, write)

REMOTION = Path('node_modules/.bin')/('remotion.cmd' if os.name=='nt' else 'remotion')

def scenes():
    ids=re.findall(r'(?m)^\|\s*(S[0-9]+)\s*\|',clean(DOCS[1]))
    require(ids and len(ids)==len(set(ids)),'Use one unique S01, S02 ... per timeline row')
    return ids

def probe(f):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
        '-show_format','-of','json',str(f)]))

def has(data,kind):
    return any(s['codec_type']==kind for s in data['streams'])

def validate_transcript(t):
    require(t['unit']=='seconds' and isinstance(t['sources'],list),'Transcript format')
    used=set()
    for item in t['sources']:
        name=item['src']
        require(name not in used and source(name).suffix.lower() in VIDEO,'Duplicate or invalid source')
        used.add(name)
        require(item['status'] in ('speech','no-audio','no-speech') and
                isinstance(item['segments'],list) and
                bool(item['segments'])==(item['status']=='speech'),'Speech status')
        prev=0
        for seg in item['segments']:
            a,b=seg['start'],seg['end']
            require(prev<=a<b and math.isfinite(b) and seg['text'].strip(),'Bad speech interval')
            prev=a
    expected={n for n in media_index() if Path(n).suffix.lower() in VIDEO}
    require(used==expected,'Transcript must account for all video sources')

def transcribe(model,lang,replace):
    require(re.fullmatch(r'[A-Za-z0-9._-]+',model) and re.fullmatch('[a-z]{2,3}',lang),'Model/language')
    require(not DOCS[2].exists() or replace,'Inspect existing transcript before using --replace')
    from workflows.toolchain import model_directory
    model_dir=model_directory(model)
    t={'unit':'seconds','language':lang,'sources':[]}
    with tempfile.TemporaryDirectory() as tmp:
        for j,name in enumerate(media_index()):
            if Path(name).suffix.lower() not in VIDEO:
                continue
            f=source(name)
            segs=[]
            result='no-audio'
            if has(probe(f),'audio'):
                d=Path(tmp)/str(j)
                d.mkdir()
                subprocess.run([shutil.which('whisper') or 'whisper',str(f.resolve()),'--language',lang,'--model',model,
                    '--model_dir',str(model_dir),
                    '--word_timestamps','True','--output_format','json','--output_dir',str(d)],check=True)
                for seg in load(d/(f.stem+'.json'))['segments']:
                    segs.append({k:seg[k] for k in ('start','end','text','words') if k in seg})
                result='speech' if segs else 'no-speech'
            t['sources'].append({'src':name,'status':result,'segments':segs})
    validate_transcript(t)
    save(DOCS[2],t)

def plan():
    text=clean(DOCS[3])
    blocks=re.findall(r'(?ms)^(~~~|'+chr(96)+r'{3})json[ \t]*\n(.*?)^\1[ \t]*$',text)
    require(len(blocks)==1,'Expected one fenced json block in plan.md')
    return json.loads(blocks[0][1])

def stamp(frame,fps):
    seconds,ms=divmod(round(frame*1000/fps),1000)
    minutes,s=divmod(seconds,60)
    h,m=divmod(minutes,60)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def compile_plan(p):
    for key in ('width','height','fps','fontSize','sampleRate'):
        require(type(p[key]) is int and p[key]>0,key)
    require(p['width']%2==p['height']%2==0 and p['fit'] in ('cover','contain'),'Canvas')
    require(0<=p['bottom']<p['height'] and 0<=p['crf']<=51 and p['font'] and p['color']
            and p['background'] and p['clips'],'Style')
    require(type(p['audio']) is bool,'audio must be true or false')
    ids=[]; pos=0; rows=[]; cache={}; audible=False
    for c in p['clips']:
        i=c['id']; a=c['inFrame']; n=c['frames']; f=source(c['src'])
        require(type(a) is int and type(n) is int and a>=0 and n>0 and
                isinstance(c['title'],str) and 0<=c['volume']<=1,i)
        if not ids or ids[-1]!=i:
            ids.append(i)
        if f.suffix.lower() in IMAGES:
            require(a==0,'Images start at frame 0')
        else:
            require(f.suffix.lower() in VIDEO,'Unsupported source')
            if f not in cache:
                cache[f]=probe(f)
            data=cache[f]
            v=next((x for x in data['streams'] if x['codec_type']=='video'),None)
            require(v is not None,'Video stream missing')
            duration=float(v.get('duration') or data['format']['duration'])
            require(a+n<=round(duration*p['fps']),i+' exceeds source duration')
            audible=audible or (has(data,'audio') and c['volume']>0)
        last=0
        for sub in c['captions']:
            x,y,t=sub['start'],sub['end'],sub['text'].strip()
            require(type(x) is int and type(y) is int and last<=x<y<=n and
                    t and len(t.splitlines())<=2,i+' invalid caption')
            last=y
            rows.append(f"{len(rows)+1}\n{stamp(pos+x,p['fps'])} --> {stamp(pos+y,p['fps'])}\n{t}\n\n")
        pos+=n
    require(ids==scenes(),'Scene order or coverage differs from timeline-spec.md')
    require(not p['audio'] or audible,'No audible source for audio=true')
    return pos,''.join(rows)

def tasks(p,replace):
    require(not DOCS[4].exists() or replace,'Review existing task edits before --replace')
    lines=['# Công việc dựng','', '- [ ] T00 | Kiểm tra nguồn, khung hình và quy tắc toàn dự án.']
    pos=0
    for j,c in enumerate(p['clips'],1):
        lines.append(f"- [ ] T{j:02} | {c['id']} | Sau T00 | {c['src']} | Lấy frame "
          f"{c['inFrame']}–{c['inFrame']+c['frames']} → {pos}–{pos+c['frames']}. "
          f"Kiểm tra tiêu đề, {len(c['captions'])} câu phụ đề, âm lượng {c['volume']} và điểm cắt.")
        pos+=c['frames']
    lines+=['- [ ] PREVIEW | Sau mọi cảnh | Xem lại từng điểm nối và vùng chữ.',
            f"- [ ] EXPORT | Sau PREVIEW | Xuất một MP4 dài {pos} frame ở {p['fps']} fps."]
    write(DOCS[4],'\n'.join(lines)+'\n')

def render(p,v):
    n,subs=compile_plan(p)
    target=artifact(5,v)
    require(not target.parent.exists(),'Choose a fresh version')
    require(REMOTION.is_file(),'Install Remotion dependencies first')
    target.parent.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent.parent.resolve()) as temp:
        tmp=Path(temp)
        save(tmp/'props.json',{'p':p})
        subprocess.run([str(REMOTION.resolve()),'render','remotion/index.jsx','Film',str(tmp/'base.mp4'),
            '--public-dir=src','--props='+str(tmp/'props.json'),'--codec=h264','--crf='+str(p['crf']),
            '--pixel-format=yuv420p'],check=True)
        cmd=['ffmpeg','-n','-v','error','-i',str(tmp/'base.mp4')]
        if subs:
            write(tmp/'captions.srt',subs)
            cmd+=['-i',str(tmp/'captions.srt')]
        cmd+=['-map','0:v:0','-c:v','copy']
        if p['audio']:
            cmd+=['-map','0:a:0','-c:a','aac','-ar',str(p['sampleRate'])]
        if subs:
            cmd+=['-map','1:s:0','-c:s','mov_text','-disposition:s:0','0']
        subprocess.run(cmd+['-movflags','+faststart',str(tmp/'video.mp4')],check=True)
        target.parent.mkdir()
        (tmp/'video.mp4').rename(target)
    print(target,n,'frames')

def technical(v):
    p=plan(); n,subs=compile_plan(p)
    f=artifact(5,v); meta=probe(f)
    video=next((x for x in meta['streams'] if x['codec_type']=='video'),None)
    require(video is not None,'Video stream missing')
    a=next((x for x in meta['streams'] if x['codec_type']=='audio'),None)
    return {
        'Dimensions':(video['width'],video['height'])==(p['width'],p['height']),
        'Encoding':video['codec_name']=='h264' and video['pix_fmt']=='yuv420p',
        'FPS':Fraction(video['avg_frame_rate'])==p['fps'],
        'Duration':abs(float(video.get('duration') or meta['format']['duration'])*p['fps']-n)<=1,
        'Audio':(a is not None and a['codec_name']=='aac' and int(a['sample_rate'])==p['sampleRate'])
                   if p['audio'] else a is None,
        'Subtitle stream':has(meta,'subtitle')==bool(subs),
        'Decode':subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(f),'-f','null','-']).returncode==0
    }

def report(v):
    f=artifact(6,v)
    require(not f.exists(),'Update the existing report in place. Use verify for repeat checks.')
    try:
        checks=technical(v)
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError) as exc:
        write(f, '# QC '+v+'\nMP4 SHA256 '+digest(artifact(5,v))+'\nTechnical error '+str(exc)+'\nRESULT: FAIL\n')
        raise
    lines=['# Kiểm tra '+v,'','MP4 SHA256 '+digest(artifact(5,v)),'','## Kỹ thuật']
    lines += ['- '+k+' — '+('PASS' if ok else 'FAIL') for k,ok in checks.items()]
    lines+=['','## Đối chiếu từng cảnh','| ID | Mốc bản dựng | Kết quả | Bằng chứng hình, tiếng, nội dung và phụ đề |',
            '|---|---|---|---|']
    lines += [f'| {i} | — | PENDING | — |' for i in scenes()]
    lines+=['','RESULT: '+('PENDING' if all(checks.values()) else 'FAIL')]
    write(f,'\n'.join(lines)+'\n')
    print(f)
    require(all(checks.values()),'Technical QC failed. See report.')
    
def finish(h,i,note,v):
    gate(h,i)
    require(note.strip(),'Evidence required')
    if i==6:
        v=h['steps'][5]['version']
    f=artifact(i,v)
    require(f.is_file() and f.stat().st_size,'Missing '+str(f))
    if i==0:
        clean(f)
        h.pop('approval',None)
    elif i==1:
        scenes()
        h['media']=media_index()
    elif i==2:
        validate_transcript(load(f))
    elif i==3:
        compile_plan(plan())
    elif i==4:
        txt=clean(f)
        require(all(re.search(r'\b'+i+r'\b',txt) for i in scenes()) and '- [ ]' in txt,'Missing tasks')
    elif i==5:
        require(has(probe(f),'video'),'Invalid MP4')
    elif i==6:
        txt=clean(f)
        require('MP4 SHA256 '+digest(artifact(5,v)) in txt,'QC video mismatch')
        require(re.findall(r'^RESULT: .+$',txt,re.M)==['RESULT: PASS'] and
                not re.search(r'\b(PENDING|FAIL)\b',txt),'QC not passed')
        for key in scenes():
            rows=[[s.strip() for s in row.strip('|').split('|')] for row in txt.splitlines() if row.startswith('|')]
            require(any(len(row)>=4 and row[0]==key and row[2]=='PASS' and row[1] not in ('','—')
                       and row[3] not in ('','—') for row in rows),'Missing timecode/evidence '+key)
        require(all(technical(v).values()),'Technical QC failed')
    row={'step':i,'sha256':digest(f),'evidence':note,'version':v}
    if i==5:
        row['renderer']=digest(Path('remotion/index.jsx'))
    h['steps']=h['steps'][:i]+[row]
    save(STATE,h)
    status(h)

def main():
    from workflows import toolchain
    toolchain.configure()
    args=sys.argv[1:]
    if args and args[0] in ('run','resume'):
        from workflows.runner import run
        return run(sys.modules[__name__],args)
    if args and args[0]=='tools':
        return toolchain.install(args[1:])
    if args and args[0]=='agent':
        return toolchain.agent_cli(args[1:])
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='cmd',required=True)
    for c in ('status','approve','doctor','test','check','qc','verify'):
        commands.add_parser(c)
    for c in ('done','reset'):
        a=commands.add_parser(c)
        a.add_argument('step',type=int,choices=range(7))
        if c=='done':
            a.add_argument('note')
            a.add_argument('--version')
    a=commands.add_parser('transcribe')
    a.add_argument('--model',choices=toolchain.MODELLIST);a.add_argument('--lang')
    a.add_argument('--replace',action='store_true')
    commands.add_parser('tasks').add_argument('--replace',action='store_true')
    commands.add_parser('render').add_argument('version')
    args=parser.parse_args(); cmd=args.cmd
    if cmd=='doctor':
        print('Platform',sys.platform,toolchain.platform.machine(),'Python',sys.version.split()[0])
        toolchain.agent_cli(['list'])
        cfg=toolchain.config()
        missing=toolchain.inspect_tools(cfg['agent'],cfg['whisper_model'])
        require(not missing,'Missing tools. Run datvid tools install --only '+' '.join(missing))
        return
    if cmd=='test':
        subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],check=True)
        return
    h=history()
    if cmd=='status':
        status(h)
    elif cmd=='approve':
        approve(h)
    elif cmd=='reset':
        require(args.step<=len(h['steps']),'Cannot skip steps')
        h['steps']=h['steps'][:args.step]
        if args.step==0:
            h.pop('approval',None)
        save(STATE,h)
        status(h)
    elif cmd=='done':
        finish(h,args.step,args.note,args.version)
    elif cmd=='check':
        n,_=compile_plan(plan())
        print(n,'frames')
    elif cmd=='transcribe':
        gate(h,2);cfg=toolchain.config()
        transcribe(args.model or cfg['whisper_model'],args.lang or cfg['language'],args.replace)
    elif cmd=='tasks':
        gate(h,4);tasks(plan(),args.replace)
    elif cmd=='render':
        gate(h,5);render(plan(),args.version)
    elif cmd in ('qc','verify'):
        gate(h,6)
        v=h['steps'][5]['version']
        if cmd=='qc':
            report(v)
        else:
            checks=technical(v)
            print(checks);require(all(checks.values()),'Technical QC failed')

if __name__=='__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as e:
        raise SystemExit(f'ERROR: {e}')

