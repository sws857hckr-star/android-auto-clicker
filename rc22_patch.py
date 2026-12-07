from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:100]}")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'enum class Mode { CUSTOM, FARM, PVP, BOSS, POT, BUFF, COMBO, LOOT;', 'enum class Mode { CUSTOM, FARM, PVP, BOSS, POT, BUFF, COMBO, LOOT, MANUAL_R;')
rep(e,'        LOOT -> k in setOf(Kind.HP,Kind.MP,Kind.LOOT)', '        LOOT -> k in setOf(Kind.HP,Kind.MP,Kind.LOOT)\n        MANUAL_R -> k in setOf(Kind.HP,Kind.MP,Kind.ATTACK)')
rep(e,'        val targetMissing=profile.targetMarker != null && r.target != Presence.PRESENT', '''        if(profile.mode==Mode.MANUAL_R){
            val pot=candidates.firstOrNull{it.kind==Kind.HP || it.kind==Kind.MP}
            if(pot!=null)return Decision.Tap(pot)
            if(profile.targetMarker==null || r.target!=Presence.PRESENT)return Decision.Wait
            val attack=candidates.firstOrNull{it.kind==Kind.ATTACK && it.id in r.ready}
            return if(attack!=null)Decision.Tap(attack) else Decision.Wait
        }
        val targetMissing=profile.targetMarker != null && r.target != Presence.PRESENT''')
l=src/"Learning.kt"
rep(l,'        if(p.autoTarget && p.mode.allows(Kind.TARGET)', '''        if(p.mode==Mode.MANUAL_R){
            if(!good(p.targetMarker))add("Manuel Z / R: hedef VAR ve YOK örneklerini tanıt")
            if(enabled.none{it.kind==Kind.ATTACK && !it.timed && it.reference.size==81})add("Manuel Z / R: R simgesini tanıt; zamanlı kör tıklama kapalı olmalı")
        }
        if(p.autoTarget && p.mode.allows(Kind.TARGET)''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")', '''        root.addView(button("Manuel Z / R modu"){val q=store.load();store.save(q.copy(mode=Mode.MANUAL_R,autoTarget=false,actions=q.actions.map{a->when(a.kind){Kind.TARGET->a.copy(enabled=false);Kind.ATTACK->a.copy(timed=false);else->a}}));render()})
        root.addView(text("Manuel Z / R: hedefi sen seç. Hedef VAR iken yalnız R tekrarlanır; hedef kaybolursa saldırı bekler. Etkin potlar kendi sürelerinde çalışır. Skill dizisi diğer modlarda korunur.",13f))
        root.addView(button("Mod seç")''')
k=src/"KnightService.kt"
rep(k,'val target=p.targetMarker?.let{Vision.presence(f,it)} ?: Presence.UNKNOWN','val target=p.targetMarker?.let{Vision.presence(f,it)} ?: Presence.UNKNOWN')
rep(k,'                when(val d=e.decide(Reading(hp,mp,ready,target,buff,signals,reading),SystemClock.elapsedRealtime())){','''                if(p.mode==Mode.MANUAL_R && !e.paused(SystemClock.elapsedRealtime())){
                    val status=when(target){Presence.PRESENT->"Hedef VAR • R";Presence.ABSENT->"Z ile hedef seç";Presence.UNKNOWN->"Hedef belirsiz • R bekliyor"}
                    say("$status • ${e.taps} dokunuş")
                }
                when(val d=e.decide(Reading(hp,mp,ready,target,buff,signals,reading),SystemClock.elapsedRealtime())){'''.replace(r'\$', '$'))
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC21","1.0 RC22")
rep(root/"app/build.gradle.kts",'versionCode = 30; versionName = "1.0-rc21"','versionCode = 31; versionName = "1.0-rc22"')
rep(root/"scripts/build-apk.sh","versionCode='30' versionName='1\\.0-rc21'","versionCode='31' versionName='1\\.0-rc22'")
rep(root/"tests/build_guard_test.py","v=30; min=30; target=35","v=31; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc21'","versionName='1.0-rc22'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)', '''    val manualAttack=Action("manual-r","R",Kind.ATTACK,true,30,1000,pt)
    val rp=tp.copy(mode=Mode.MANUAL_R,barless=true,actions=listOf(manualAttack,target,skill,mp))
    val re=Engine(rp,0)
    val rready=setOf("manual-r","t","s")
    test("manual R never selects Z",re.decide(Reading(null,null,rready,Presence.ABSENT),100)==Decision.Wait)
    test("manual R unknown target waits",re.decide(Reading(null,null,rready,Presence.UNKNOWN),600)==Decision.Wait)
    test("manual R confirmed target attacks",re.decide(Reading(null,null,rready,Presence.PRESENT),1100)==Decision.Tap(manualAttack))
    re.completed(manualAttack,1100,true)
    test("manual R respects interval",re.decide(Reading(null,null,rready,Presence.PRESENT),1800)==Decision.Wait)
    test("manual R repeats",re.decide(Reading(null,null,rready,Presence.PRESENT),2100)==Decision.Tap(manualAttack))
    re.completed(manualAttack,2100,true)
    test("manual R stops on target loss",re.decide(Reading(null,null,rready,Presence.ABSENT),3100)==Decision.Wait)
    test("manual R verifies button",re.decide(Reading(null,null,setOf("s","t"),Presence.PRESENT),3100)==Decision.Wait)
    test("manual R mana without target",re.decide(Reading(null,null,setOf("mp"),Presence.ABSENT),3100)==Decision.Tap(mp))
    test("manual R requires target marker",Engine(rp.copy(targetMarker=null),0).decide(Reading(null,null,rready,Presence.PRESENT),100)==Decision.Wait)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC22 manual target / repeated R mode and regression tests applied")
