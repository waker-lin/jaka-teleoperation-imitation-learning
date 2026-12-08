from pathlib import Path
import ast
root=Path.home()/'projects/jaka-edg8ms-capture-validated-20261126'
out=Path(__file__).resolve().parent
pkg=out/'overlay/episode_dataset';pkg.mkdir(parents=True,exist_ok=True)
(pkg/'__init__.py').write_text('__path__.append('+repr(str(root/'src/episode_dataset'))+')\n')
s=(root/'src/episode_dataset/dh_collection.py').read_text()
needle='        while not stop.is_set():\n'
assert s.count(needle)==1
s=s.replace(needle,"        from shadow_tap import Tap\n        tap = Tap(os.environ['ACT7_SHADOW_DIR'])\n"+needle)
needle='            stop.wait(0.001)'
assert s.count(needle)==1
s=s.replace(needle,"            tap.offer(cameras, root / 'control')\n"+needle)
ast.parse(s);(pkg/'dh_collection.py').write_text(s)
s=(root/'tools/quest_jaka_collect_dh_easy_ready.py').read_text()
s=s.replace('ROOT = Path(__file__).resolve().parents[1]','ROOT = Path('+repr(str(root))+')')
needle='sys.path.insert(0, str(ROOT / "src"))'
assert s.count(needle)==1
s=s.replace(needle,needle+'\nsys.path.insert(0, str(ROOT / "tools"))\nsys.path.insert(0, '+repr(str(out/'overlay'))+')\nsys.path.insert(0, '+repr(str(out))+')')
ast.parse(s);(out/'capture_shadow.py').write_text(s)
s=(root/'scripts/run_capture_easy_ready_once.sh').read_text()
s=s.replace('ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"','ROOT='+repr(str(root)))
s=s.replace('"$PY" tools/quest_jaka_collect_dh_easy_ready.py','"$PY" '+repr(str(out/'capture_shadow.py')))
assert str(out/'capture_shadow.py') in s
(out/'capture_shadow.sh').write_text(s)
for f in out.glob('*.py'):ast.parse(f.read_text(encoding='utf-8-sig'))
print('SHADOW_ISOLATED_BUILD=PASS BASELINE_FILES_WRITTEN=0')
