from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'    private var warriorPotsIndex=0','    private var warriorPotsIndex=0\n    private var warriorPotsNextAt=Long.MIN_VALUE')
rep(e,'''            val sequence=WarriorPots.sequence(profile) ?:return Decision.Stop("Warrior Pot: R, tek skill, HP ve MP pot tanıt")
            if(lastAny!=Long.MIN_VALUE && now-lastAny<25L)return Decision.Wait
            return Decision.Tap(sequence[warriorPotsIndex])''','''            val sequence=WarriorPots.sequence(profile) ?:return Decision.Stop("Warrior Pot: R, tek skill, HP ve MP pot tanıt")
            if(now<warriorPotsNextAt || (lastAny!=Long.MIN_VALUE && now-lastAny<25L))return Decision.Wait
            return Decision.Tap(sequence[warriorPotsIndex])''')
rep(e,'                warriorPotsIndex=(warriorPotsIndex+1)%sequence.size','''                warriorPotsNextAt=now+WarriorPots.stepMs(a.kind)-25L
                warriorPotsIndex=(warriorPotsIndex+1)%sequence.size''')
rep(e,'object WarriorPots {','''object WarriorPots {
    // Nominal start-to-start step duration, including the 25 ms tap.
    fun stepMs(kind:Kind):Long=when(kind){
        Kind.SKILL->600L
        Kind.HP,Kind.MP->100L
        else->50L
    }''')
m=src/"MainActivity.kt"
rep(m,'(RR3-RR3-HP) x3, ardından MP döngüsü; 25 ms dokunuş ve 25 ms ara.','(RR3-RR3-HP) x3, ardından MP döngüsü; adım süreleri R 50 ms, skill 600 ms, HP/MP 100 ms (25 ms dokunuş dahil).')
rep(m,'RC42: Bar okuma kapalı','RC43: Bar okuma kapalı')
rep(m,'RC42 Asas Turbo:','RC43 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC42","1.0 RC43")
rep(root/"app/build.gradle.kts",'versionCode = 51; versionName = "1.0-rc42"','versionCode = 52; versionName = "1.0-rc43"')
rep(root/"scripts/build-apk.sh","versionCode='51' versionName='1\\.0-rc42'","versionCode='52' versionName='1\\.0-rc43'")
rep(root/"tests/build_guard_test.py","v=51; min=30; target=35","v=52; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc42'","versionName='1.0-rc43'")
t=root/"tests/EngineTest.kt"
rep(t,'''    for(i in 0 until 44){
        val at=100L+i*50L
        val action=wpSequence[i%22]
        test("warrior pots exact sequence "+i,wpEngine.decide(wsRead,at,at)==Decision.Tap(action))
        wpEngine.completed(action,at+25,true)
        test("warrior pots 25ms post gesture gap "+i,wpEngine.decide(wsRead,at+49,at+49)==Decision.Wait)
    }''','''    fun wpStep(kind:Kind)=when(kind){Kind.SKILL->600L; Kind.HP,Kind.MP->100L; else->50L}
    var wpAt=100L
    for(i in 0 until 44){
        val action=wpSequence[i%22]
        test("warrior pots exact sequence "+i,wpEngine.decide(wsRead,wpAt,wpAt)==Decision.Tap(action))
        wpEngine.completed(action,wpAt+25,true)
        test("RC43 exact post gesture timing "+i,wpEngine.decide(wsRead,wpAt+wpStep(action.kind)-1,wpAt+wpStep(action.kind)-1)==Decision.Wait)
        wpAt+=wpStep(action.kind)
    }
    test("RC43 nominal cycle 4600ms",wpAt==9300L)
    test("RC43 starts third cycle on time",wpEngine.decide(wsRead,wpAt,wpAt)==Decision.Tap(wpSequence[0]))''')
rep(t,'''    for(i in 0 until 6)wpRetry.completed(wpSequence[i],100L+i*50L,true)
    test("warrior HP at seventh gesture",wpRetry.decide(wsRead,400,400)==Decision.Tap(wpSequence[6]))
    wpRetry.completed(wpSequence[6],425,false)
    test("warrior failed HP does not skip",wpRetry.decide(wsRead,450,450)==Decision.Tap(wpSequence[6]))
    wpRetry.setManualPaused(true,450)
    test("warrior pots manual pause",wpRetry.decide(wsRead,550,550)==Decision.Wait)
    wpRetry.setManualPaused(false,550)
    test("warrior pots resume retains sequence",wpRetry.decide(wsRead,575,575)==Decision.Tap(wpSequence[6]))''','''    var wpHpAt=100L
    for(i in 0 until 6){
        wpRetry.completed(wpSequence[i],wpHpAt+25,true)
        wpHpAt+=wpStep(wpSequence[i].kind)
    }
    test("warrior HP at seventh gesture",wpRetry.decide(wsRead,wpHpAt,wpHpAt)==Decision.Tap(wpSequence[6]))
    wpRetry.completed(wpSequence[6],wpHpAt+25,false)
    test("warrior failed HP does not skip",wpRetry.decide(wsRead,wpHpAt+50,wpHpAt+50)==Decision.Tap(wpSequence[6]))
    wpRetry.setManualPaused(true,wpHpAt+50)
    test("warrior pots manual pause",wpRetry.decide(wsRead,wpHpAt+150,wpHpAt+150)==Decision.Wait)
    wpRetry.setManualPaused(false,wpHpAt+150)
    test("warrior pots resume retains sequence",wpRetry.decide(wsRead,wpHpAt+175,wpHpAt+175)==Decision.Tap(wpSequence[6]))''')
rep(t,'''    for(i in 0 until 21){
        val at=100L+i*50L
        test("RC42 Warrior pre-mana step "+i,wpManaRetry.decide(wsRead,at,at)==Decision.Tap(wpSequence[i]))
        wpManaRetry.completed(wpSequence[i],at+25,true)
    }''','''    var wpMpAt=100L
    for(i in 0 until 21){
        test("RC43 Warrior pre-mana step "+i,wpManaRetry.decide(wsRead,wpMpAt,wpMpAt)==Decision.Tap(wpSequence[i]))
        wpManaRetry.completed(wpSequence[i],wpMpAt+25,true)
        wpMpAt+=wpStep(wpSequence[i].kind)
    }''')
rep(t,'''    test("RC42 Warrior mana is twenty-second gesture",wpManaRetry.decide(wsRead,1150,1150)==Decision.Tap(wpSequence[21]) && wpSequence[21].kind==Kind.MP)
    wpManaRetry.completed(wpSequence[21],1175,false)
    test("RC42 Warrior canceled MP is not counted",wpManaRetry.mpTaps==0 && wpManaRetry.sequenceCycles==0)
    test("RC42 Warrior canceled MP is retried",wpManaRetry.decide(wsRead,1200,1200)==Decision.Tap(wpSequence[21]))
    wpManaRetry.completed(wpSequence[21],1225,true)
    test("RC42 Warrior MP success counted exactly once",wpManaRetry.mpTaps==1 && wpManaRetry.hpTaps==3 && wpManaRetry.sequenceCycles==1)
    test("RC42 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,1250,1250)==Decision.Tap(wpSequence[0]))''','''    test("RC43 Warrior mana waits after third HP",wpManaRetry.decide(wsRead,wpMpAt-1,wpMpAt-1)==Decision.Wait)
    test("RC43 Warrior mana is twenty-second gesture",wpManaRetry.decide(wsRead,wpMpAt,wpMpAt)==Decision.Tap(wpSequence[21]) && wpSequence[21].kind==Kind.MP)
    wpManaRetry.completed(wpSequence[21],wpMpAt+25,false)
    test("RC43 Warrior canceled MP is not counted",wpManaRetry.mpTaps==0 && wpManaRetry.sequenceCycles==0)
    test("RC43 Warrior canceled MP is retried",wpManaRetry.decide(wsRead,wpMpAt+50,wpMpAt+50)==Decision.Tap(wpSequence[21]))
    wpManaRetry.completed(wpSequence[21],wpMpAt+75,true)
    test("RC43 Warrior MP success counted exactly once",wpManaRetry.mpTaps==1 && wpManaRetry.hpTaps==3 && wpManaRetry.sequenceCycles==1)
    test("RC43 Warrior MP 100ms step",wpManaRetry.decide(wsRead,wpMpAt+149,wpMpAt+149)==Decision.Wait)
    test("RC43 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,wpMpAt+150,wpMpAt+150)==Decision.Tap(wpSequence[0]))''')
print("RC43 Warrior fixed 22-step sequence R50 skill600 HP100 MP100, 25ms taps retained")
