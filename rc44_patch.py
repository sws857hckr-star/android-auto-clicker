from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'if(now<warriorPotsNextAt || (lastAny!=Long.MIN_VALUE && now-lastAny<25L))return Decision.Wait','if(now<warriorPotsNextAt)return Decision.Wait')
rep(e,'warriorPotsNextAt=now+WarriorPots.stepMs(a.kind)-25L','warriorPotsNextAt=now+WarriorPots.stepMs(a.kind)-WarriorPots.tapMs(a.kind)')
rep(e,'''    // Nominal start-to-start step duration, including the 25 ms tap.
    fun stepMs(kind:Kind):Long=when(kind){
        Kind.SKILL->600L
        Kind.HP,Kind.MP->100L
        else->50L
    }''','''    // Nominal start-to-start step duration, including tap.
    fun tapMs(kind:Kind):Long=if(kind==Kind.ATTACK)10L else 25L
    fun stepMs(kind:Kind):Long=when(kind){
        Kind.SKILL->400L
        Kind.HP,Kind.MP->50L
        else->20L
    }''')
k=src/"KnightService.kt"
rep(k,'''if(p.mode==Mode.WARRIOR_POTS)
                        GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,25)).build()''','''if(p.mode==Mode.WARRIOR_POTS)
                        GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,WarriorPots.tapMs(d.action.kind))).build()''')
m=src/"MainActivity.kt"
rep(m,'adım süreleri R 50 ms, skill 600 ms, HP/MP 100 ms (25 ms dokunuş dahil).','adım süreleri R 20 ms, skill 400 ms, HP/MP 50 ms (R dokunuş 10 ms, diğerleri 25 ms dahil).')
rep(m,'RC43: Bar okuma kapalı','RC44: Bar okuma kapalı')
rep(m,'RC43 Asas Turbo:','RC44 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC43","1.0 RC44")
rep(root/"app/build.gradle.kts",'versionCode = 52; versionName = "1.0-rc43"','versionCode = 53; versionName = "1.0-rc44"')
rep(root/"scripts/build-apk.sh","versionCode='52' versionName='1\\.0-rc43'","versionCode='53' versionName='1\\.0-rc44'")
rep(root/"tests/build_guard_test.py","v=52; min=30; target=35","v=53; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc43'","versionName='1.0-rc44'")
t=root/"tests/EngineTest.kt"
rep(t,'fun wpStep(kind:Kind)=when(kind){Kind.SKILL->600L; Kind.HP,Kind.MP->100L; else->50L}','fun wpStep(kind:Kind)=when(kind){Kind.SKILL->400L; Kind.HP,Kind.MP->50L; else->20L}\n    fun wpTap(kind:Kind)=if(kind==Kind.ATTACK)10L else 25L')
rep(t,'wpEngine.completed(action,wpAt+25,true)','wpEngine.completed(action,wpAt+wpTap(action.kind),true)')
rep(t,'test("RC43 nominal cycle 4600ms",wpAt==9300L)','test("RC44 nominal cycle 2840ms",wpAt==5780L)')
rep(t,'wpRetry.completed(wpSequence[i],wpHpAt+25,true)','wpRetry.completed(wpSequence[i],wpHpAt+wpTap(wpSequence[i].kind),true)')
rep(t,'wpManaRetry.completed(wpSequence[i],wpMpAt+25,true)','wpManaRetry.completed(wpSequence[i],wpMpAt+wpTap(wpSequence[i].kind),true)')
rep(t,'test("RC43 Warrior MP 100ms step",wpManaRetry.decide(wsRead,wpMpAt+149,wpMpAt+149)==Decision.Wait)','test("RC44 Warrior MP 50ms step",wpManaRetry.decide(wsRead,wpMpAt+99,wpMpAt+99)==Decision.Wait)')
rep(t,'test("RC43 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,wpMpAt+150,wpMpAt+150)==Decision.Tap(wpSequence[0]))','test("RC44 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,wpMpAt+100,wpMpAt+100)==Decision.Tap(wpSequence[0]))')
print("RC44 Warrior same sequence R20 skill400 HP MP50; R tap10, other taps25")
