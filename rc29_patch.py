from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'LOOT, MANUAL_R, MANUAL_SKILL;','LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR;')
rep(e,'MANUAL_SKILL -> k in setOf(Kind.MP,Kind.SKILL)','MANUAL_SKILL -> k in setOf(Kind.MP,Kind.SKILL)\n        WARRIOR_RR -> k in setOf(Kind.ATTACK,Kind.SKILL)')
rep(e,'    private var seqIndex=0','    private var warriorIndex=0\n    private var seqIndex=0')
rep(e,'private fun resetSequence(now:Long){seqIndex=0;','private fun resetSequence(now:Long){warriorIndex=0;seqIndex=0;')
rep(e,'        if(fresh)learner.observe(r.ready,now)','''        if(profile.mode==Mode.WARRIOR_RR){
            // Exactly one calibrated R and one calibrated skill; no cooldown or OCR readiness checks.
            val pair=WarriorCombo.pair(profile) ?:return Decision.Stop("Warrior: bir R ve bir skill etkin ve tanıtılmış olmalı")
            if(lastAny!=Long.MIN_VALUE && now-lastAny<25L)return Decision.Wait
            return Decision.Tap(if(warriorIndex==2)pair.second else pair.first)
        }
        if(fresh)learner.observe(r.ready,now)''')
rep(e,'        taps++\n        successful[a.id]','''        taps++
        if(profile.mode==Mode.WARRIOR_RR){
            if(!paused(now)){
                val pair=WarriorCombo.pair(profile)
                val expected=pair?.let{if(warriorIndex==2)it.second else it.first}
                if(expected?.id==a.id){
                    warriorIndex=(warriorIndex+1)%3
                    if(warriorIndex==0)sequenceCycles++
                }else warriorIndex=0
            }else warriorIndex=0
        }
        successful[a.id]''')
# Runtime copy only: never write mode-specific overrides back to the stored profile.
with e.open("a") as f:
    f.write('''
object WarriorCombo {
    fun pair(p:Profile):Pair<Action,Action>? {
        val r=p.actions.filter{it.enabled && it.kind==Kind.ATTACK}
        val s=p.actions.filter{it.enabled && it.kind==Kind.SKILL}
        val a=r.singleOrNull() ?:return null
        val b=s.singleOrNull() ?:return null
        if(a.id==b.id || a.point?.valid()!=true || b.point?.valid()!=true ||
            a.reference.size!=81 || b.reference.size!=81 || p.width<2 || p.height<2)return null
        val x=a.point!!;val y=b.point!!
        if(kotlin.math.round(x.x*(p.width-1))==kotlin.math.round(y.x*(p.width-1)) && kotlin.math.round(x.y*(p.height-1))==kotlin.math.round(y.y*(p.height-1)))return null
        return a to b
    }
    fun prepare(p:Profile):Profile {
        if(p.mode!=Mode.WARRIOR_RR)return p
        return p.copy(barless=true,hp=null,mp=null,autoTarget=false,targetMarker=null,buffMarker=null,
            learn=false,autoIntervals=false,textConfig=TextConfig(),
            signals=p.signals.filterKeys{it!=Signal.HP_EMPTY && it!=Signal.MP_EMPTY && it!=Signal.LOOT},
            actions=p.actions.map{if(it.kind==Kind.ATTACK || it.kind==Kind.SKILL)it.copy(timed=true) else it})
    }
}
''')
l=src/"Learning.kt"
rep(l,'        if(enabled.isEmpty())add("Etkin işlem yok")','''        if(enabled.isEmpty())add("Etkin işlem yok")
        if(p.mode==Mode.WARRIOR_RR && WarriorCombo.pair(p)==null)add("Warrior: yalnız bir R ve bir skill etkinleştir ve ikisini tanıt")''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Warrior / RR + Tek Skill"){val q=store.load();store.save(q.copy(mode=Mode.WARRIOR_RR));render()})
        root.addView(text("Warrior: yalnız bir R ve bir skill etkin olsun. R-R-Skill sürekli tekrar; Z ve potlar manuel. Sayaç/OCR kapalı, 25 ms dokunuş + 25 ms ara. Bu seçim yalnız mevcut profili değiştirir.",13f))
        root.addView(button("Mod seç")''')
rep(m,'RC28: Bar okuma kapalı','RC29: Bar okuma kapalı')
k=src/"KnightService.kt"
rep(k,'private fun fastMode(p:Profile)=p.mode.manualCombat() && p.barless','private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR')
rep(k,'val p=FastCalibration.prepare(saved)','val p=WarriorCombo.prepare(FastCalibration.prepare(saved))')
rep(k,'            val captured=SystemClock.elapsedRealtime()\n            if(fastMode(p) && p.textConfig.areas.isEmpty()){','''            val captured=SystemClock.elapsedRealtime()
            if(p.mode==Mode.WARRIOR_RR){
                // Still require fresh screenshots, bound game, resolution and safety signals;
                // do not invoke OCR or inspect skill cooldowns in this mode.
                try{
                    val f=BFrame(b)
                    val signals=p.signals.mapValues{Vision.presence(f,it.value)}
                    fastFrame=FastFrame(captured,Reading(null,null,emptySet(),signals=signals))
                    ocrLatest="Warrior RR + Skill • OCR ve sayaç kontrolü kapalı"
                    ocrStatus?.text=ocrLatest
                }finally{b.recycle()}
                schedule(80L)
                return@capture
            }
            if(fastMode(p) && p.textConfig.areas.isEmpty()){''')
rep(k,'if(p.mode==Mode.MANUAL_SKILL){fastFrame=null;fastDecision="Manuel dokunuş • ekran yenileniyor";scheduleFast(150L)}','if(p.mode==Mode.MANUAL_SKILL || p.mode==Mode.WARRIOR_RR){fastFrame=null;fastDecision="Manuel dokunuş • ekran yenileniyor";scheduleFast(150L)}')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC28","1.0 RC29")
rep(root/"app/build.gradle.kts",'versionCode = 37; versionName = "1.0-rc28"','versionCode = 38; versionName = "1.0-rc29"')
rep(root/"scripts/build-apk.sh","versionCode='37' versionName='1\\.0-rc28'","versionCode='38' versionName='1\\.0-rc29'")
rep(root/"tests/build_guard_test.py","v=37; min=30; target=35","v=38; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc28'","versionName='1.0-rc29'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val warriorR=fastR.copy(point=Point(.2,.2),reference=List(81){it})
    val warriorS=fastSkill.copy(point=Point(.7,.7),reference=List(81){it})
    val warriorSaved=fastProfile.copy(mode=Mode.WARRIOR_RR,pkg="example.game",width=320,height=100,actions=listOf(warriorR,warriorS,mp,hp,target),learn=true)
    val warriorRuntime=WarriorCombo.prepare(warriorSaved)
    val warriorPair=WarriorCombo.pair(warriorRuntime)!!
    val warrior=Engine(warriorRuntime,0)
    val noCooldownReading=Reading(null,null,emptySet())
    test("warrior starts R without OCR or ready icons",warrior.decide(noCooldownReading,100,100)==Decision.Tap(warriorPair.first))
    warrior.completed(warriorPair.first,100,true)
    test("warrior waits 25ms",warrior.decide(noCooldownReading,124,100)==Decision.Wait)
    test("warrior second R ignores normal R interval",warrior.decide(noCooldownReading,125,100)==Decision.Tap(warriorPair.first))
    warrior.completed(warriorPair.first,125,true)
    test("warrior third step skill",warrior.decide(noCooldownReading,150,100)==Decision.Tap(warriorPair.second))
    warrior.completed(warriorPair.second,150,true)
    test("warrior repeats R",warrior.decide(noCooldownReading,175,100)==Decision.Tap(warriorPair.first))
    test("warrior cycle counted",warrior.sequenceCycles==1)
    warrior.completed(warriorPair.first,175,false)
    test("failed gesture resets warrior cycle",warrior.decide(noCooldownReading,200,100)==Decision.Tap(warriorPair.first))
    test("warrior never allows manual controls",!Mode.WARRIOR_RR.allows(Kind.HP) && !Mode.WARRIOR_RR.allows(Kind.MP) && !Mode.WARRIOR_RR.allows(Kind.TARGET))
    test("warrior rejects two skills",WarriorCombo.pair(warriorRuntime.copy(actions=warriorRuntime.actions+warriorS.copy(id="extra")))==null)
    test("warrior rejects same screen pixel",WarriorCombo.pair(warriorRuntime.copy(actions=listOf(warriorR,warriorS.copy(point=warriorR.point))))==null)
    test("warrior rejects missing R sample",WarriorCombo.pair(warriorRuntime.copy(actions=listOf(warriorR.copy(reference=emptyList()),warriorS)))==null)
    test("warrior does not mutate saved profile",warriorSaved.actions.first()==warriorR && warriorSaved.learn && !warriorSaved.actions.first().timed)
    test("warrior runtime disables OCR and learning",warriorRuntime.textConfig==TextConfig() && !warriorRuntime.learn && !warriorRuntime.autoIntervals)
    test("rogue runtime preparation unchanged",WarriorCombo.prepare(skillOnlyProfile)==skillOnlyProfile && WarriorCombo.prepare(fastProfile)==fastProfile)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC29 independent Warrior RR + one skill cycle; Rogue modes and saved profile fields unchanged")
