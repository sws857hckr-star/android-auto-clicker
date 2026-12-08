from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'''            "Q"->a.firstOrNull{it.kind==Kind.HP}
            "E"->a.firstOrNull{it.kind==Kind.MP}''','''            "1"->skills.firstOrNull()
            "2","Q"->a.firstOrNull{it.kind==Kind.HP}
            "3","E"->a.firstOrNull{it.kind==Kind.MP}''')
m=src/"MainActivity.kt"
rep(m,'Klavye RC46: oyuna bağlı profilde geniş panelden Klavye AÇIK seç. 1–6 skill öncelik sırası, R saldırı, Z hedef, Q HP, E MP.','Klavye RC47: oyuna bağlı profilde geniş panelden Klavye AÇIK seç. 1 skill, 2 HP, 3 MP, R saldırı, Z hedef. Q/E alternatif HP/MP; 4–6 diğer skill yuvaları.')
rep(m,'RC46: Bar okuma kapalı','RC47: Bar okuma kapalı')
rep(m,'RC46 Asas Turbo:','RC47 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC46","1.0 RC47")
rep(root/"app/build.gradle.kts",'versionCode = 55; versionName = "1.0-rc46"','versionCode = 56; versionName = "1.0-rc47"')
rep(root/"scripts/build-apk.sh","versionCode='55' versionName='1\\.0-rc46'","versionCode='56' versionName='1\\.0-rc47'")
rep(root/"tests/build_guard_test.py","v=55; min=30; target=35","v=56; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc46'","versionName='1.0-rc47'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    test("RC47 key 1 skill",KeyboardMap.action(wpSaved,"1")?.id==warriorS.id)
    test("RC47 key 2 HP",KeyboardMap.action(wpSaved,"2")?.id==wpHp.id)
    test("RC47 key 3 MP",KeyboardMap.action(wpSaved,"3")?.id==wpMp.id)
    test("RC47 custom still overrides defaults",KeyboardMap.action(wpSaved,"2",wpMp.id)?.id==wpMp.id)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC47 default key 1 skill, 2 HP, 3 MP; existing manual mappings and combo retained")
