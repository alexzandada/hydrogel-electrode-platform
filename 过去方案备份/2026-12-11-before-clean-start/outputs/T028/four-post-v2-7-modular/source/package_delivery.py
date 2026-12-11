from pathlib import Path
import hashlib,json,zipfile,re
from pypdf import PdfReader
O=Path(__file__).resolve().parents[1]
R=json.loads((O/'checks/independent_checks.json').read_text());B=json.loads((O/'checks/blend_readback.json').read_text());T=json.loads((O/'checks/rebuild_check.json').read_text())
assert len(R['print_files'])==8 and len(R['reused_files'])==6 and len(R['static'])==48 and len(R['service'])==4 and T['passed']
assert len(B['scenes'])==7
assert not any(q['hits'] for q in R['static'])
assert not any(q['hits'] for g in R['service'] for q in g['sweeps'])
assert len(list((O/'images').glob('*.png')))==10
for name,count in [('装配与使用手册.pdf',5),('尺寸图册.pdf',3)]:
 p=PdfReader(O/name);assert len(p.pages)==count
 assert all(len(page.extract_text())>20 for page in p.pages)
for f in (O/'source').glob('*.py'):compile(f.read_text(),str(f),'exec')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=O/'SHA256SUMS.txt'
files=sorted(p for p in O.rglob('*') if p.is_file() and p!=manifest and p.suffix not in {'.log','.zip','.blend1'} and not p.name.startswith('.') and 'assembly_meshes' not in p.parts and '__pycache__' not in p.parts)
manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(O).as_posix()}\n' for p in files))
full=O.parent/'水凝胶平台_V2.7_75x25_75x50_完整包.zip'
prints=O.parent/'水凝胶平台_V2.7_整套STL_mm.zip'
upgrade=O.parent/'水凝胶平台_V2.7_旧机升级_加宽托片.zip'
with zipfile.ZipFile(full,'w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[manifest]:z.write(p,O.name+'/'+p.relative_to(O).as_posix())
for target in [prints,upgrade]:
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted((O/'STL_mm').glob('*.stl')):
   if target==prints or p.name.startswith(('P04_WIDE','P07_')):z.write(p,p.name)
  note='V2.7 / mm / 100%\n两种水凝胶75x25x1、75x50x1，共用旧上14下5电极板和机架。\n'
  note+=('全套：P01/P02/两种P04各1，P06共8；P03/P05可选，P07仅1.6板使用。\n' if target==prints else '已有V2.6只需加打P04_WIDE一片；P07是1.6板条件补偿件，2mm板不装。\n')
  note+='原75x25托片继续使用。开口9，水平直抬7，再向前95。1mm湿厚为参考，勿强压。\n'
  z.writestr('先读_mm.txt',note);z.write(O/'打印与装配说明.md','打印与装配说明.md');z.write(O/'旧PCB适配与尺寸链.md','旧PCB适配与尺寸链.md')
  if target==upgrade:z.write(O/'装配与使用手册.pdf','装配与使用手册.pdf')
records=[]
for target in [full,prints,upgrade]:
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  if target==full:
   for p in files+[manifest]:assert hashlib.sha256(z.read(O.name+'/'+p.relative_to(O).as_posix())).hexdigest()==sha(p)
  records.append({'file':target.name,'bytes':target.stat().st_size,'sha256':sha(target),'members':len(z.infolist()),'zip_crc_ok':True})
(O.parent/'T028_交付校验.json').write_text(json.dumps({'payload_files':len(files)+1,'manual_pages':5,'drawing_pages':3,'packages':records,'all_checks_passed':True},ensure_ascii=False,indent=2))
print(json.dumps(records,ensure_ascii=False,indent=2));print('PACKAGE_ALL_PASS')
