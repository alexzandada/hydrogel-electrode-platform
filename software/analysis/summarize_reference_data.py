"""Read-only reference-data summary. Never imports or executes legacy programs.

Requires pandas, numpy, matplotlib, openpyxl. CSV intermediates and PNGs are
descriptive summaries, not replacements for raw signals or experiment metadata.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import openpyxl

ROOT = Path(__file__).resolve().parents[2]
SKIP_PARTS = {'.venv', 'venv', 'site-packages', '__pycache__', '.git', 'node_modules'}

def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def kind(name, columns):
    low = name.lower()
    if any(s in low for s in ['compare', 'cosine', 'delta', 'sorted_train']):
        return 'derived_comparison'
    if any(s in low for s in ['smooth', 'truncat', 'extracted', 'segment', 'merged', 'total']):
        return 'processed_signal'
    if columns == ['0', '1', '2', '3', '4'] and any(s in low for s in ['train', 'pulse', 'data']):
        return 'voltage_candidate'
    return 'reference_table_unknown_units'

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', default='data/summaries/T013-v1')
    args = p.parse_args()
    out = (ROOT / args.out).resolve()
    if out == ROOT or not out.is_relative_to(ROOT):
        raise ValueError('Output must be a dedicated directory inside the project.')
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT/'docs/imports/T009-windows-import-manifest.json'
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    entries = [e for e in m['files'] if not e['tracked']]
    inventory = [{'source':e['source_relative_path'], 'local_path':e['repository_path'],
                  'bytes':e['bytes'], 'sha256':e['sha256'], 'extension':Path(e['repository_path']).suffix,
                  'provenance':'predecessor_reference_project'} for e in entries]
    records, stats, aliases, failures, archives, curves = [], [], [], [], [], []
    seen = {}
    plot_candidates = collections.defaultdict(list)

    def process(source, raw, expected=None):
        sha = hashlib.sha256(raw).hexdigest()
        if expected and sha != expected:
            raise ValueError(f'Source SHA256 changed: {source}')
        dataset_id = sha[:16]
        if sha in seen:
            aliases.append({'source':source,'canonical_source':seen[sha], 'dataset_id':dataset_id,'sha256':sha})
            return
        seen[sha] = source
        frame = None
        last_error = None
        for encoding in ['utf-8-sig','gb18030']:
            try:
                frame = pd.read_csv(io.BytesIO(raw), encoding=encoding, low_memory=False)
                break
            except UnicodeDecodeError as e:
                last_error = str(e)
            except Exception as e:
                last_error = str(e)
                break
        if frame is None:
            failures.append({'source':source,'sha256':sha,'error':last_error})
            return
        columns = [str(c) for c in frame.columns]
        frame.columns = columns
        category = kind(source, columns)
        n = len(frame)
        numeric_columns=[]
        nonnumeric=0
        infinite=0
        for col in columns:
            series=pd.to_numeric(frame[col],errors='coerce')
            nonnumeric += int((series.isna() & frame[col].notna()).sum())
            vals=series.to_numpy(dtype=float)
            infinite+=int(np.isinf(vals).sum())
            valid=vals[np.isfinite(vals)]
            if not len(valid):
                continue
            numeric_columns.append(col)
            edge=max(1,int(n*.05))
            first=vals[:edge]; first=first[np.isfinite(first)]
            last=vals[-edge:]; last=last[np.isfinite(last)]
            stats.append({'dataset_id':dataset_id,'source':source,'category':category,
                          'column':col,'unit':'V_candidate_unverified' if category=='voltage_candidate' else 'unverified',
                          'rows':n,'valid_count':len(valid),'missing_or_nonfinite':n-len(valid),
                          'min':float(valid.min()),'max':float(valid.max()),
                          'mean':float(valid.mean()),'std_population':float(valid.std(ddof=0)),
                          'first_5pct_mean':float(first.mean()) if len(first) else '',
                          'last_5pct_mean':float(last.mean()) if len(last) else '',
                          'exact_zero_count':int((valid==0).sum())})
        record={'dataset_id':dataset_id,'source':source,'sha256':sha,'bytes_uncompressed':len(raw),
                'rows':n,'columns':len(columns),'column_names':json.dumps(columns,ensure_ascii=False),
                'numeric_columns':len(numeric_columns),'category':category,
                'non_numeric_cells':nonnumeric,'infinite_cells':infinite,
                'provenance':'predecessor_reference_project',
                'sample_rate_hz':'unknown','time_mapping':'row_index_only',
                'source_location':'archive' if '::' in source else 'expanded'}
        records.append(record)
        # At most one largest signal per folder, later capped to twelve folders.
        if category=='voltage_candidate' and columns==['0','1','2','3','4'] and n>100:
            folder=source.rsplit('/',1)[0]
            existing=plot_candidates[folder]
            if not existing or n>existing[0]['rows']:
                env=[]
                for col in columns:
                    values=pd.to_numeric(frame[col],errors='coerce').to_numpy(dtype=float)
                    for j,ix in enumerate(np.array_split(np.arange(n), min(160,n))):
                        v=values[ix]; v=v[np.isfinite(v)]
                        env.append({'dataset_id':dataset_id,'source':source,'column':col,'bin':j,
                                    'first_row':int(ix[0]),'last_row':int(ix[-1]),'valid_count':len(v),
                                    'min':float(v.min()) if len(v) else '',
                                    'mean':float(v.mean()) if len(v) else '',
                                    'max':float(v.max()) if len(v) else ''})
                plot_candidates[folder]=[{'rows':n,'source':source,'dataset_id':dataset_id,'envelope':env}]
        if len(records)%40==0:
            print(f'Profiled {len(records)} unique CSV tables; duplicate copies {len(aliases)}',flush=True)

    for e in entries:
        if e['repository_path'].lower().endswith('.csv'):
            process(e['source_relative_path'], (ROOT/e['repository_path']).read_bytes(), e['sha256'])
    expanded_unique=len(records)
    for e in entries:
        if not e['repository_path'].lower().endswith('.zip'):
            continue
        with zipfile.ZipFile(ROOT/e['repository_path']) as z:
            members=[i for i in z.infolist() if not i.is_dir()]
            candidates=[i for i in members if Path(i.filename).suffix.lower()=='.csv' and not (set(Path(i.filename).parts)&SKIP_PARTS)]
            archives.append({'archive':e['source_relative_path'],'zip_bytes':e['bytes'],
                             'file_count':len(members),'uncompressed_bytes':sum(i.file_size for i in members),
                             'csv_candidates':len(candidates),'environment_or_cache_files':sum(bool(set(Path(i.filename).parts)&SKIP_PARTS) for i in members)})
            for i in candidates:
                process(e['source_relative_path']+'::'+i.filename, z.read(i))

    # Preserve conditions without inventing matches between similarly dated runs.
    workbook=ROOT/'docs/legacy/physical-neural-network/实验条件表_物理神经网络.xlsx'
    book=openpyxl.load_workbook(workbook,read_only=True,data_only=True)
    sheet=book.worksheets[0]
    values=list(sheet.values)
    headers=[str(v) if v is not None else f'column_{j+1}' for j,v in enumerate(values[1])]
    conditions=[]
    for row_index,row in enumerate(values[2:],3):
        if not any(v is not None for v in row):
            continue
        d={'source_workbook':'docs/legacy/physical-neural-network/实验条件表_物理神经网络.xlsx',
           'sheet':sheet.title,'source_excel_row':row_index,'provenance':'predecessor_reference_project'}
        for col,v in zip(headers,row):
            d[col]=v.isoformat() if hasattr(v,'isoformat') else ('' if v is None else v)
        conditions.append(d)
    book.close()

    chosen=sorted((v[0] for v in plot_candidates.values()),key=lambda x:(not ('1newcode/' in x['source']),-x['rows']))[:12]
    for item in chosen:
        curves.extend(item['envelope'])
    write_csv(out/'source_inventory.csv',inventory)
    write_csv(out/'dataset_summary.csv',records)
    write_csv(out/'channel_statistics.csv',stats)
    write_csv(out/'duplicate_aliases.csv',aliases)
    write_csv(out/'parse_failures.csv',failures)
    write_csv(out/'archive_inventory.csv',archives)
    write_csv(out/'experiment_conditions.csv',conditions)
    write_csv(out/'representative_envelopes.csv',curves)
    font=Path('C:/Windows/Fonts/msyh.ttc')
    fp=FontProperties(fname=str(font)) if font.exists() else FontProperties()
    selected=chosen[:6]
    if selected:
        fig,axs=plt.subplots(len(selected),1,figsize=(11,2.35*len(selected)),squeeze=False)
        for ax,item in zip(axs[:,0],selected):
            env=pd.DataFrame(item['envelope'])
            for col in ['0','1','2','3','4']:
                sub=env[env.column==col]
                x=(sub.first_row.to_numpy()+sub.last_row.to_numpy())/2
                line=ax.plot(x,sub['mean'].to_numpy(),lw=1,label=f'ch{col}')[0]
                ax.fill_between(x,sub['min'].to_numpy(),sub['max'].to_numpy(),alpha=.10,color=line.get_color())
            label=item['source'].split('::')[-1].replace('code/1newcode/','')
            ax.set_title(label,fontproperties=fp,fontsize=9)
            ax.set_ylabel('Stored value')
            ax.grid(alpha=.2); ax.legend(ncol=5,fontsize=8,loc='upper right')
        axs[-1,0].set_xlabel('Source row index (not calibrated time)')
        fig.suptitle('Predecessor reference data: bin mean and min/max envelope',fontsize=12)
        fig.tight_layout(rect=(0,0,1,.98))
        fig.savefig(out/'representative_signals.png',dpi=140)
        plt.close(fig)
    result={'task':'T013','captured':'2026-10-25','provenance':'predecessor_reference_project',
            'local_source_files':len(entries),'local_bytes':sum(e['bytes'] for e in entries),
            'extension_counts':dict(collections.Counter(Path(e['repository_path']).suffix for e in entries)),
            'expanded_unique_parsed_csv':expanded_unique,'unique_parsed_csv_including_archives':len(records),
            'duplicate_csv_aliases':len(aliases),'parse_failures':len(failures),
            'unique_table_rows':sum(r['rows'] for r in records),
            'channel_statistics_rows':len(stats),'categories':dict(collections.Counter(r['category'] for r in records)),
            'condition_rows':len(conditions),'representative_datasets':len(chosen),
            'representative_envelope_rows':len(curves),'archives':archives,
            'limitations':['No legacy program was executed.','No automatic condition-to-CSV join.',
                          'No timestamps/sample-rate assumptions or voltage-to-current conversion.',
                          'Raw and processed tables are separate; row totals are not independent experiments.',
                          'Statistics are exact over finite numeric values; envelopes are lossy bin summaries.',
                          'HTML not used as numerical source. Archives scanned without extracting files.']}
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(result,ensure_ascii=True,indent=2),flush=True)

if __name__=='__main__':
    main()
