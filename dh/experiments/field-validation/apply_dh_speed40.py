"""Set DH speed to 40 in the isolated 8 ms integration candidate."""
from pathlib import Path
import datetime

def update(text):
    old = 'write_dh_register(0x0104, 30), "DH speed"'
    new = 'write_dh_register(0x0104, 40), "DH speed"'
    if text.count(new)==1 and old not in text:
        return text
    if text.count(old)!=1:
        raise SystemExit("Expected exactly one speed=30 command; no change made")
    text=text.replace(old,new,1)
    text=text.replace('async=1 speed=30 force=20','async=1 speed=40 force=20')
    return text

if __name__=="__main__":
    root=Path.cwd()
    if root.name!="jaka-8ms-dh-integration-ASnIMH":
        raise SystemExit("Run only in the isolated integration directory")
    path=root/"native/jaka_servo_worker/main.cpp"
    before=path.read_text(encoding="utf-8")
    after=update(before)
    if after!=before:
        backup=path.with_name("main.cpp.before-speed40-"+datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
        backup.write_text(before,encoding="utf-8")
        path.write_text(after,encoding="utf-8")
        print("BACKUP",backup)
    print("DH_SPEED40_APPLIED; force unchanged; no hardware started")
