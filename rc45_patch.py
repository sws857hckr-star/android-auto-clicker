from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'warriorPotsNextAt=now+WarriorPots.stepMs(a.kind)-WarriorPots.tapMs(a.kind)','''val nextIndex=(warriorPotsIndex+1)%sequence.size
                warriorPotsNextAt=now+WarriorPots.gapMs(a.kind,sequence[nextIndex].kind)''')
rep(e,'''    fun tapMs(kind:Kind):Long=if(kind==Kind.ATTACK)10L else 25L
    fun stepMs(kind:Kind):Long=when(kind){
        Kind.SKILL->400L
        Kind.HP,Kind.MP->50L
        else->20L
    }''','''    fun tapMs(kind:Kind):Long=when(kind){
        Kind.ATTACK->10L
        Kind.MP->100L
        else->25L
    }
    fun gapMs(kind:Kind,next:Kind):Long=when{
        kind==Kind.HP && next==Kind.MP->200L
        kind==Kind.ATTACK->10L
        else->25L
    }''')
m=src/"MainActivity.kt"
rep(m,'adım süreleri R 20 ms, skill 400 ms, HP/MP 50 ms (R dokunuş 10 ms, diğerleri 25 ms dahil).','adım süreleri R 20 ms, skill/HP 50 ms, MP 100 ms dokunuş + 25 ms ara. Son HP bırakıldıktan 200 ms sonra MP.')
rep(m,'RC44: Bar okuma kapalı','RC45: Bar okuma kapalı')
rep(m,'RC44 Asas Turbo:','RC45 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC44","1.0 RC45")
rep(root/"app/build.gradle.kts",'versionCode = 53; versionName = "1.0-rc44"','versionCode = 54; versionName = "1.0-rc45"')
rep(root/"scripts/build-apk.sh","versionCode='53' versionName='1\\.0-rc44'","versionCode='54' versionName='1\\.0-rc45'")
rep(root/"tests/build_guard_test.py","v=53; min=30; target=35","v=54; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc44'","versionName='1.0-rc45'")
t=root/"tests/EngineTest.kt"
rep(t,'''    fun wpStep(kind:Kind)=when(kind){Kind.SKILL->400L; Kind.HP,Kind.MP->50L; else->20L}
    fun wpTap(kind:Kind)=if(kind==Kind.ATTACK)10L else 25L''','''    fun wpStep(kind:Kind,next:Kind)=when{
        kind==Kind.HP && next==Kind.MP->225L
        kind==Kind.MP->125L
        kind==Kind.ATTACK->20L
        else->50L
    }
    fun wpTap(kind:Kind)=when(kind){Kind.ATTACK->10L; Kind.MP->100L; else->25L}
    test("RC45 mana hold",WarriorPots.tapMs(Kind.MP)==100L)
    test("RC45 last HP release to MP gap",WarriorPots.gapMs(Kind.HP,Kind.MP)==200L)
    test("RC45 other HP gap",WarriorPots.gapMs(Kind.HP,Kind.ATTACK)==25L)''')
rep(t,'''        test("RC43 exact post gesture timing "+i,wpEngine.decide(wsRead,wpAt+wpStep(action.kind)-1,wpAt+wpStep(action.kind)-1)==Decision.Wait)
        wpAt+=wpStep(action.kind)''','''        val step=wpStep(action.kind,wpSequence[(i+1)%22].kind)
        test("RC45 exact post gesture timing "+i,wpEngine.decide(wsRead,wpAt+step-1,wpAt+step-1)==Decision.Wait)
        wpAt+=step''')
rep(t,'test("RC44 nominal cycle 2840ms",wpAt==5780L)','test("RC45 nominal cycle 990ms",wpAt==2080L)')
rep(t,'wpHpAt+=wpStep(wpSequence[i].kind)','wpHpAt+=wpStep(wpSequence[i].kind,wpSequence[i+1].kind)')
rep(t,'wpMpAt+=wpStep(wpSequence[i].kind)','wpMpAt+=wpStep(wpSequence[i].kind,wpSequence[i+1].kind)')
rep(t,'''    wpManaRetry.completed(wpSequence[21],wpMpAt+25,false)
    test("RC43 Warrior canceled MP is not counted",wpManaRetry.mpTaps==0 && wpManaRetry.sequenceCycles==0)
    test("RC43 Warrior canceled MP is retried",wpManaRetry.decide(wsRead,wpMpAt+50,wpMpAt+50)==Decision.Tap(wpSequence[21]))
    wpManaRetry.completed(wpSequence[21],wpMpAt+75,true)
    test("RC43 Warrior MP success counted exactly once",wpManaRetry.mpTaps==1 && wpManaRetry.hpTaps==3 && wpManaRetry.sequenceCycles==1)
    test("RC44 Warrior MP 50ms step",wpManaRetry.decide(wsRead,wpMpAt+99,wpMpAt+99)==Decision.Wait)
    test("RC44 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,wpMpAt+100,wpMpAt+100)==Decision.Tap(wpSequence[0]))''','''    wpManaRetry.completed(wpSequence[21],wpMpAt+100,false)
    test("RC45 Warrior canceled MP is not counted",wpManaRetry.mpTaps==0 && wpManaRetry.sequenceCycles==0)
    test("RC45 Warrior canceled MP is retried",wpManaRetry.decide(wsRead,wpMpAt+125,wpMpAt+125)==Decision.Tap(wpSequence[21]))
    wpManaRetry.completed(wpSequence[21],wpMpAt+225,true)
    test("RC45 Warrior MP success counted exactly once",wpManaRetry.mpTaps==1 && wpManaRetry.hpTaps==3 && wpManaRetry.sequenceCycles==1)
    test("RC45 Warrior MP release gap",wpManaRetry.decide(wsRead,wpMpAt+249,wpMpAt+249)==Decision.Wait)
    test("RC45 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,wpMpAt+250,wpMpAt+250)==Decision.Tap(wpSequence[0]))''')
print("RC45 fixed sequence; R20 skill50 HP50; last HP release to MP200; MP hold100")
