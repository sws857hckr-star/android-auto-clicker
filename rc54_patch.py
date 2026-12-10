from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'val actionKeys=listOf("1","2","3","4","5","6","R","Z","Q","E")','val actionKeys=listOf("1","2","3","4","5","6","7","8","9","R","Z","Q","E")')
m=src/"MainActivity.kt"
rep(m,'Klavye RC53:','Klavye RC54:')
rep(m,'4–6 diğer skill yuvaları.','4–9 diğer skill yuvaları.')
rep(m,'RC53: Bar okuma kapalı','RC54: Bar okuma kapalı')
rep(m,'RC53 Asas Turbo:','RC54 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC53","1.0 RC54")
rep(root/"app/build.gradle.kts",'versionCode = 62; versionName = "1.0-rc53"','versionCode = 63; versionName = "1.0-rc54"')
rep(root/"scripts/build-apk.sh","versionCode='62' versionName='1\\.0-rc53'","versionCode='63' versionName='1\\.0-rc54'")
rep(root/"tests/build_guard_test.py","v=62; min=30; target=35","v=63; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc53'","versionName='1.0-rc54'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val nineSkills=(1..9).map{n->warriorS.copy(id="skill54_"+n,priority=n)}
    val nineProfile=wpSaved.copy(actions=nineSkills+listOf(warriorR,wpHp,wpMp))
    test("RC54 action keys include all nine digits",KeyboardMap.actionKeys.take(9)==(1..9).map{it.toString()})
    for(n in 7..9){
        test("RC54 default key "+n,KeyboardMap.action(nineProfile,n.toString())?.id=="skill54_"+n)
        test("RC54 custom key "+n,KeyboardMap.action(nineProfile,n.toString(),wpMp.id)?.id==wpMp.id)
        test("RC54 disabled key "+n,KeyboardMap.action(nineProfile,n.toString(),"")==null)
    }
    test("RC54 existing default and custom preserved",KeyboardMap.action(nineProfile,"2")?.id==wpHp.id && KeyboardMap.action(nineProfile,"3",nineSkills[2].id)?.id==nineSkills[2].id)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC54 extend assignable numeric keyboard keys to 1-9; existing mappings and multi-touch unchanged")
