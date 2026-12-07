from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'LOOT, MANUAL_R;','LOOT, MANUAL_R, MANUAL_SKILL;\n    fun manualCombat()=this==MANUAL_R || this==MANUAL_SKILL')
rep(e,'MANUAL_R -> k in setOf(Kind.HP,Kind.MP,Kind.ATTACK,Kind.SKILL)','MANUAL_R -> k in setOf(Kind.HP,Kind.MP,Kind.ATTACK,Kind.SKILL)\n        MANUAL_SKILL -> k in setOf(Kind.MP,Kind.SKILL)')
# Route both manual modes through the existing visual, calibration and fast-dispatch pipeline.
for path in src.glob("*.kt"):
    data=path.read_text()
    import re
    data=re.sub(r'(\w+\.mode)==Mode\.MANUAL_R',r'\1.manualCombat()',data)
    data=re.sub(r'(\w+\.mode)!=Mode\.MANUAL_R',r'!\1.manualCombat()',data)
    path.write_text(data)
rep(e,'profile.barless && a.kind==Kind.MP->1800L','profile.barless && a.kind==Kind.MP->1400L')
# 25 ms after completion + 25 ms press, plus scheduler overhead. Keep normal modes unchanged.
rep(e,'(if(profile.mode.manualCombat())100L else 250L)','(if(profile.mode.manualCombat())25L else 250L)')
s=src/"Store.kt"
rep(s,'Action("mp","MP pot",Kind.MP,priority=1,intervalMs=1800)','Action("mp","MP pot",Kind.MP,priority=1,intervalMs=1400)')
rep(s,'.put("rc24Fast",true)','.put("rc24Fast",true).put("rc28Mana",true)')
rep(s,'Kind.MP->a.copy(intervalMs=1800,timed=false)','Kind.MP->a.copy(intervalMs=1400,timed=false)')
rep(s,'if(o.optBoolean("rc23Mana",false))p else p.copy(actions=p.actions.map{a->if(a.kind==Kind.MP)a.copy(intervalMs=1800,timed=false) else a})','if(o.optBoolean("rc28Mana",false))p else p.copy(actions=p.actions.map{a->if(a.kind==Kind.MP)a.copy(intervalMs=1400,timed=false) else a})')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Manuel Z + R / Sadece Skill"){val q=store.load();store.save(q.copy(mode=Mode.MANUAL_SKILL,autoTarget=false,targetMarker=null,actions=q.actions.map{a->when(a.kind){Kind.SKILL->a.copy(timed=false);Kind.MP->a.copy(timed=false,intervalMs=1400L);else->a}}));render()})
        root.addView(text("Manuel Z + R: Z ve R sende. Yalnız hazır skiller ve etkin mana potu otomatik çalışır. R ve diğer tanıtımlar silinmez.",13f))
        root.addView(button("Mod seç")''')
rep(m,'skill geçişi 100 ms + dokunuş süresi, MP 1800 ms','skill geçişi hedefi 50–75 ms, MP 1400 ms')
rep(m,'RC27: Bar okuma kapalı','RC28: Bar okuma kapalı')
rep(m,'MP pot: en az 1800 ms','MP pot: en az 1400 ms')
k=src/"KnightService.kt"
rep(k,'private fun scheduleFast(delay:Long=30L)','private fun scheduleFast(delay:Long=10L)')
rep(k,'GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,40)','GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,25)')
# Manual screen input can cancel a dispatched gesture. Never mark it successful;
# require fresh visual evidence and let the user gesture finish before retrying.
# Scope the replacement to fastStep, leaving the legacy gesture callback intact.
def rep_fast(path,old,new):
    s=path.read_text()
    a=s.index("    private fun fastStep(){")
    b=s.index("    private fun readText(",a)
    chunk=s[a:b]
    if chunk.count(old)!=1: raise RuntimeError("fastStep cancellation anchor mismatch")
    path.write_text(s[:a]+chunk.replace(old,new)+s[b:])
rep_fast(k,'if(t==token && running){e.completed(d.action,SystemClock.elapsedRealtime(),false);stop("Dokunuş kesildi")}','''if(t==token && running){
                                e.completed(d.action,SystemClock.elapsedRealtime(),false)
                                if(p.mode==Mode.MANUAL_SKILL){fastFrame=null;fastDecision="Manuel dokunuş • ekran yenileniyor";scheduleFast(150L)}
                                else stop("Dokunuş kesildi")
                            }''')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC27","1.0 RC28")
rep(root/"app/build.gradle.kts",'versionCode = 36; versionName = "1.0-rc27"','versionCode = 37; versionName = "1.0-rc28"')
rep(root/"scripts/build-apk.sh","versionCode='36' versionName='1\\.0-rc27'","versionCode='37' versionName='1\\.0-rc28'")
rep(root/"tests/build_guard_test.py","v=36; min=30; target=35","v=37; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc27'","versionName='1.0-rc28'")
t=root/"tests/EngineTest.kt"
rep(t,'test("barless mana respects 1800 ms",pe.decide(Reading(null,null,setOf("mp")),1899)==Decision.Wait)','test("configured 1500 ms mana respected",pe.decide(Reading(null,null,setOf("mp")),1599)==Decision.Wait)')
rep(t,'test("barless mana due",pe.decide(Reading(null,null,setOf("mp")),1900)==Decision.Tap(mp))','test("barless mana due",pe.decide(Reading(null,null,setOf("mp")),1600)==Decision.Tap(mp))')
rep(t,'test("manual mana waits",re.decide(Reading(null,null,setOf("mp")),4099)==Decision.Wait)','test("manual mana waits",re.decide(Reading(null,null,setOf("mp")),3799)==Decision.Wait)')
rep(t,'test("manual mana 1800",re.decide(Reading(null,null,setOf("mp")),4100)==Decision.Tap(mp))','test("manual configured mana 1500",re.decide(Reading(null,null,setOf("mp")),3800)==Decision.Tap(mp))')
rep(t,'test("fast gap enforced",fastEngine.decide(fastReading,199,100)==Decision.Wait)','test("fast gap enforced",fastEngine.decide(fastReading,124,100)==Decision.Wait)')
rep(t,'test("fast skill at 100 ms gap",fastEngine.decide(fastReading,200,100)==Decision.Tap(fastSkill))','test("fast skill at 25 ms post-tap gap",fastEngine.decide(fastReading,125,100)==Decision.Tap(fastSkill))')
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val skillOnlyProfile=fastProfile.copy(mode=Mode.MANUAL_SKILL,actions=listOf(fastR,fastSkill,fastSecond,mp.copy(intervalMs=1400),target,hp))
    val skillOnly=Engine(skillOnlyProfile,0)
    test("skill mode excludes R and Z and HP",!Mode.MANUAL_SKILL.allows(Kind.ATTACK) && !Mode.MANUAL_SKILL.allows(Kind.TARGET) && !Mode.MANUAL_SKILL.allows(Kind.HP))
    test("skill mode ignores R Z and HP even when ready",skillOnly.decide(Reading(null,null,setOf(fastR.id,target.id,hp.id)),100,100)==Decision.Wait)
    test("skill mode starts with skill",skillOnly.decide(fastReading,100,100)==Decision.Tap(fastSkill))
    skillOnly.completed(fastSkill,100,true)
    test("skill mode prevents too fast transitions",skillOnly.decide(fastReading,124,100)==Decision.Wait)
    test("skill mode picks second skill after gap",skillOnly.decide(fastReading,125,100)==Decision.Tap(fastSecond))
    skillOnly.completed(fastSecond,150,true)
    test("skill mode blocks old frame repeat",skillOnly.decide(fastReading,500,100)==Decision.Wait)
    val mana1400=mp.copy(intervalMs=1400)
    test("skill mode mana 1400 begins",skillOnly.decide(Reading(null,null,setOf("mp")),600,600)==Decision.Tap(mana1400))
    skillOnly.completed(mana1400,600,true)
    test("skill mode mana waits until 1400",skillOnly.decide(Reading(null,null,setOf("mp")),1999,1999)==Decision.Wait)
    test("skill mode mana ready at 1400",skillOnly.decide(Reading(null,null,setOf("mp")),2000,2000)==Decision.Tap(mana1400))
    test("old mode retains automatic R",Mode.MANUAL_R.allows(Kind.ATTACK))
    test("new mode preserves saved action coordinates",skillOnlyProfile.actions.first()==fastR)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC28 manual Z+R skill-only combat, 25ms gesture and post-completion gap, 1400ms mana migration")
