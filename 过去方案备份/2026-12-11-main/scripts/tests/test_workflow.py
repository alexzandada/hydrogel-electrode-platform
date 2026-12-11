from pathlib import Path
import tempfile, subprocess, shutil, json, hashlib, sys
BASE=Path(__file__).resolve().parents[2]/'work'
BASE.mkdir(exist_ok=True)
SCRIPT=Path(__file__).resolve().parents[1]/'project.py'
checks=[]
def run(*args,cwd=None,ok=True):
 p=subprocess.run(list(args),cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if ok and p.returncode:raise AssertionError(str(args)+'\n'+p.stderr)
 return p
def git(path,*args,ok=True):return run('git','-C',str(path),*args,ok=ok)
def cli(path,*args,ok=True):return run(sys.executable,'scripts/project.py',*args,cwd=path,ok=ok)
def commit(path,message):
 git(path,'add','.');git(path,'commit','-m',message)
def check(label,cond=True):
 assert cond,label
 checks.append(label)
with tempfile.TemporaryDirectory(prefix='workflow-test-',dir=BASE) as tmp:
 t=Path(tmp);origin=t/'remote.git';a=t/'mac';b=t/'windows'
 run('git','init','--bare',str(origin));run('git','init','-b','main',str(a))
 git(a,'config','user.name','Workflow Test');git(a,'config','user.email','workflow-test@localhost')
 (a/'scripts').mkdir();shutil.copyfile(SCRIPT,a/'scripts/project.py')
 (a/'docs/handoffs').mkdir(parents=True)
 (a/'model.blend').write_bytes(b'original-model')
 (a/'docs/BASELINE_SHA256.json').write_text(json.dumps({'files':{'model.blend':hashlib.sha256(b'original-model').hexdigest()}}))
 (a/'.gitignore').write_text('outputs/handoffs/\n')
 for name in ['README.md','AGENTS.md','PROJECT_STATE.md','TASKS.md','DECISIONS.md','docs/CHATGPT_PROJECT_INSTRUCTIONS.md']:
  (a/name).write_text(name+'\n',encoding='utf-8')
 commit(a,'baseline');git(a,'remote','add','origin',str(origin));git(a,'push','-u','origin','main')
 git(origin,'symbolic-ref','HEAD','refs/heads/main')
 run('git','clone',str(origin),str(b))
 git(b,'config','user.name','Workflow Test');git(b,'config','user.email','workflow-test@localhost')
 check('status and original-file verification',cli(a,'status').returncode==0 and cli(a,'verify').returncode==0)
 branch='task/T005-mac-baseline-review'
 cli(a,'start','--task','T005','--device','mac','--slug','baseline-review')
 check('new task starts from latest origin/main',git(a,'branch','--show-current').stdout.strip()==branch)
 cli(a,'handoff','--task','T005','--device','mac','--summary','几何改动待实测','--next-step','核对厚度')
 record=list((a/'docs/handoffs').glob('*.md'))[0]
 check('handoff records Unicode, base SHA, and next step','核对厚度' in record.read_text() and 'base_commit' in record.read_text())
 p=cli(a,'resume','--branch',branch,ok=False)
 check('dirty workspace rejected without losing files',p.returncode!=0 and record.exists())
 commit(a,'Mac handoff');git(a,'push','-u','origin',branch)
 cli(b,'resume','--branch',branch)
 check('second clone resumes exactly the sent commit',git(a,'rev-parse','HEAD').stdout==git(b,'rev-parse','HEAD').stdout)
 cli(b,'handoff','--task','T005','--device','win','--summary','接收完毕','--next-step','Mac复核')
 commit(b,'Windows receipt');git(b,'push','origin',branch)
 cli(a,'resume','--branch',branch)
 check('return handoff fast-forwards first clone',git(a,'rev-parse','HEAD').stdout==git(b,'rev-parse','HEAD').stdout)
 cli(a,'context');context=list((a/'outputs/handoffs').glob('*.md'))[0]
 check('context generated and ignored by Git',context.exists() and git(a,'status','--porcelain').stdout.strip()=='')
 p=cli(a,'handoff','--task','T006','--device','mac','--summary','x','--next-step','x',ok=False)
 check('mismatched handoff task rejected',p.returncode!=0)
 p=cli(a,'resume','--branch','--bad',ok=False)
 check('invalid branch input rejected',p.returncode!=0)
 (a/'model.blend').write_bytes(b'changed-local');commit(a,'local-only')
 (b/'model.blend').write_bytes(b'changed-remote');commit(b,'remote-only');git(b,'push','origin',branch)
 head=git(a,'rev-parse','HEAD').stdout
 p=cli(a,'resume','--branch',branch,ok=False)
 check('divergent history rejected with HEAD preserved',p.returncode!=0 and git(a,'rev-parse','HEAD').stdout==head)
 check('intentional or accidental original-model changes detected',cli(a,'verify',ok=False).returncode!=0)
 git(b,'switch','main')
 p=cli(b,'start','--task','T005','--device','mac','--slug','baseline-review',ok=False)
 check('existing task branch rejected',p.returncode!=0)
print(json.dumps({'passed':len(checks),'checks':checks,'scope':'two local clones and bare remote, not a real Windows machine or GitHub network'},ensure_ascii=False,indent=2))
