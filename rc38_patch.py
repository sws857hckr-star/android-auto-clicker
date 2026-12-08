from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
m=src/"MainActivity.kt"
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC37","1.0 RC38")
rep(m,'RC37: Bar okuma kapalı','RC38: Bar okuma kapalı')
rep(m,'RC37 Asas Turbo:','RC38 Asas Turbo:')
rep(root/"app/build.gradle.kts",'versionCode = 46; versionName = "1.0-rc37"','versionCode = 47; versionName = "1.0-rc38"')
rep(root/"scripts/build-apk.sh","versionCode='46' versionName='1\\.0-rc37'","versionCode='47' versionName='1\\.0-rc38'")
rep(root/"tests/build_guard_test.py","v=46; min=30; target=35","v=47; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc37'","versionName='1.0-rc38'")
print("RC38 version only: all RC37 game behavior and profile schema preserved; CI requires persistent signer")
