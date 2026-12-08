from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
k=src/"KnightService.kt"
# Keep Warrior's original RC37 stationary gesture construction isolated from
# the RC39 joystick swipe path. Keep the existing touch/foreground guards.
rep(k,'val gesture=GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(path,0,25)).build()','''val gesture=if(p.mode==Mode.WARRIOR_POTS)
                        GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,25)).build()
                    else GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(path,0,25)).build()''')
rep(k,'if(!e.isManualPaused())say("Hızlı combo • "+d.action.name+" • ${e.taps} dokunuş")','''if(!e.isManualPaused())say(if(p.mode==Mode.WARRIOR_POTS)
                                    "Warrior • HP: ${e.hpTaps} / MP: ${e.mpTaps} • "+d.action.name
                                else "Hızlı combo • "+d.action.name+" • ${e.taps} dokunuş")''')
m=src/"MainActivity.kt"
rep(m,'Potlar zamana veya bara göre değil, sıraya göre basılır.','Potlar zamana veya bara göre değil, sıraya göre basılır. HP/MP sayaçları Android tarafından tamamlanan dokunuşları gösterir; oyunun potu tükettiğini doğrulamaz.')
rep(m,'RC40: Bar okuma kapalı','RC41: Bar okuma kapalı')
rep(m,'RC40 Asas Turbo:','RC41 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC40","1.0 RC41")
rep(root/"app/build.gradle.kts",'versionCode = 49; versionName = "1.0-rc40"','versionCode = 50; versionName = "1.0-rc41"')
rep(root/"scripts/build-apk.sh","versionCode='49' versionName='1\\.0-rc40'","versionCode='50' versionName='1\\.0-rc41'")
rep(root/"tests/build_guard_test.py","v=49; min=30; target=35","v=50; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc40'","versionName='1.0-rc41'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    test("RC41 Warrior two completed loops include two HP and two MP",wpEngine.hpTaps==2 && wpEngine.mpTaps==2)
    val wpManaRetry=Engine(wpRuntime,0)
    for(i in 0 until 13){
        val at=100L+i*50L
        test("RC41 Warrior pre-mana step "+i,wpManaRetry.decide(wsRead,at,at)==Decision.Tap(wpSequence[i]))
        wpManaRetry.completed(wpSequence[i],at+25,true)
    }
    test("RC41 Warrior mana is fourteenth gesture",wpManaRetry.decide(wsRead,750,750)==Decision.Tap(wpSequence[13]) && wpSequence[13].kind==Kind.MP)
    wpManaRetry.completed(wpSequence[13],775,false)
    test("RC41 Warrior canceled MP is not counted",wpManaRetry.mpTaps==0 && wpManaRetry.sequenceCycles==0)
    test("RC41 Warrior canceled MP is retried",wpManaRetry.decide(wsRead,800,800)==Decision.Tap(wpSequence[13]))
    wpManaRetry.completed(wpSequence[13],825,true)
    test("RC41 Warrior MP success counted exactly once",wpManaRetry.mpTaps==1 && wpManaRetry.hpTaps==1 && wpManaRetry.sequenceCycles==1)
    test("RC41 Warrior resumes original RR3 after MP",wpManaRetry.decide(wsRead,850,850)==Decision.Tap(wpSequence[0]))
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC41 Warrior stationary RC37 gesture path and visible HP/MP completion counters; original sequence and timings retained")
