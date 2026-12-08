import json,zipfile
from pathlib import Path
p=Path.home()/'data/jaka_dh_merged/merge_20261203_69580527'
d=json.loads((p/'dataset.json').read_text());count=0
for e in d['episodes']:
 if e['batch']=='added_batch_20261203':
  e['trim_prefix_seconds_30hz']=e.get('trim_prefix_samples',0)/30
  e['visual_review_required']=True
  if e['trim_prefix_seconds_30hz']>1:
   count+=1;e['visual_note']='前缀已在派生视图裁去 %.2f 秒；需确认任务起点未丢失。'%e['trim_prefix_seconds_30hz']
(p/'dataset.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
summary=json.loads((p/'summary.json').read_text());summary['added_long_prefix_requires_visual_review']=count
(p/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
(p/'README.txt').write_text('汇聚完成：旧54段+新17段=71段。state7/action7，双RGB640x480。原始文件和既有派生文件均未移动或修改，hdf5目录是汇聚视图的符号链接。\n新批次46次记录中17段成功标签通过技术审核；29次失败、中断或无episode不计入数据集，详见excluded.json。\n旧数据保留原视频审核结果，新数据visual_review=unreviewed，不能把技术通过当作视频审核通过。新数据中7段裁剪了超过1秒的不可用前缀，需确认任务起点仍完整。\n旧43训练/11验证划分保留，新增17段暂未分配。all-hdf5-paths.txt列出71段；previous_train、previous_validation、added_unassigned清单分别列出43/11/17段。不自动重分旧验证集，不自动重训或更新当前模型。\n时长统计是保留样本数/30。新训练划分确定后应重新计算仅训练集归一化统计。\n',encoding='utf-8')
with zipfile.ZipFile(p/'merge_reports.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in sorted(p.glob('*')):
  if f.is_file() and f.suffix in ('.json','.txt'):z.write(f,f.name)
 for f in sorted((p/'reports').glob('*.json')):z.write(f,'reports/'+f.name)
print('MERGED_LINKS',sum(1 for f in (p/'hdf5').iterdir() if f.is_symlink() and f.resolve().is_file()))
print('NEW_LONG_PREFIX_REVIEW',count)
print('REPORT_PACKAGE',p/'merge_reports.zip')
