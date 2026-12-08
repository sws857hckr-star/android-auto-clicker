from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR, ARCHER, ARCHER_WS;','LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR, ARCHER, ARCHER_WS, WARRIOR_POTS;')
rep(e,'ARCHER_WS -> k in setOf(Kind.SKILL,Kind.MP)','ARCHER_WS -> k in setOf(Kind.SKILL,Kind.MP)\n        WARRIOR_POTS -> k in setOf(Kind.ATTACK,Kind.SKILL,Kind.HP,Kind.MP)')
rep(e,'    private var wsIndex=0','    private var warriorPotsIndex=0\n    private var wsIndex=0')
rep(e,'        if(fresh)learner.observe(r.ready,now)','''        if(profile.mode==Mode.WARRIOR_POTS){
            val sequence=WarriorPots.sequence(profile) ?:return Decision.Stop("Warrior Pot: R, tek skill, HP ve MP pot tanıt")
            if(lastAny!=Long.MIN_VALUE && now-lastAny<25L)return Decision.Wait
            return Decision.Tap(sequence[warriorPotsIndex])
        }
        if(fresh)learner.observe(r.ready,now)''')
rep(e,'        if(profile.mode==Mode.ARCHER_WS && a.kind==Kind.SKILL){','''        if(profile.mode==Mode.WARRIOR_POTS){
            val sequence=WarriorPots.sequence(profile)
            if(sequence?.get(warriorPotsIndex)?.id==a.id){
                warriorPotsIndex=(warriorPotsIndex+1)%14
                if(warriorPotsIndex==0)sequenceCycles++
            }
        }
        if(profile.mode==Mode.ARCHER_WS && a.kind==Kind.SKILL){''')
with e.open("a") as f:
    f.write('''
/** Fixed fourteen successful gestures, independent of wall-clock potion cooldowns. */
object WarriorPots {
    fun sequence(p:Profile):List<Action>? {
        if(p.width<2 || p.height<2)return null
        val active=p.actions.filter{it.enabled && Mode.WARRIOR_POTS.allows(it.kind)}
        val r=active.singleOrNull{it.kind==Kind.ATTACK} ?:return null
        val s=active.singleOrNull{it.kind==Kind.SKILL} ?:return null
        val hp=active.singleOrNull{it.kind==Kind.HP} ?:return null
        val mp=active.singleOrNull{it.kind==Kind.MP} ?:return null
        val all=listOf(r,s,hp,mp)
        if(all.any{it.point?.valid()!=true || it.reference.size!=81} || all.map{it.id}.distinct().size!=4)return null
        val pixels=all.map{a->val pt=a.point!!;kotlin.math.round(pt.x*(p.width-1)) to kotlin.math.round(pt.y*(p.height-1))}
        if(pixels.distinct().size!=4)return null
        return listOf(r,r,s,r,r,s,r,r,s,hp,r,r,s,mp)
    }
    fun prepare(p:Profile):Profile {
        if(p.mode!=Mode.WARRIOR_POTS)return p
        return p.copy(barless=true,hp=null,mp=null,autoTarget=false,targetMarker=null,buffMarker=null,
            learn=false,autoIntervals=false,textConfig=TextConfig(),
            signals=p.signals.filterKeys{it!=Signal.HP_EMPTY && it!=Signal.MP_EMPTY && it!=Signal.LOOT},
            actions=p.actions.map{a->if(Mode.WARRIOR_POTS.allows(a.kind))a.copy(timed=true,attackAfter=false,minMana=0) else a})
    }
}
''')
l=src/"Learning.kt"
rep(l,'        if(p.mode==Mode.ARCHER_WS && ArcherWs.controls(p)==null)add("Okçu WS: yalnız iki skill ve MP pot etkin olsun; üç ayrı nokta ve farklı skill öncelikleri gerekli")','''        if(p.mode==Mode.ARCHER_WS && ArcherWs.controls(p)==null)add("Okçu WS: yalnız iki skill ve MP pot etkin olsun; üç ayrı nokta ve farklı skill öncelikleri gerekli")
        if(p.mode==Mode.WARRIOR_POTS && WarriorPots.sequence(p)==null)add("Warrior Pot: bir R, bir skill, HP ve MP pot etkin ve dört farklı noktaya tanıtılmış olmalı")''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Warrior / RR + Otomatik Pot"){val q=store.load();store.save(q.copy(mode=Mode.WARRIOR_POTS));render()})
        root.addView(text("Warrior Pot: ayrı profil kullan. R, tek skill (3), HP ve MP pot tanıt. RR3-RR3-RR3-HP-RR3-MP döngüsü; 25 ms dokunuş ve 25 ms ara. Z manuel. Potlar zamana veya bara göre değil, sıraya göre basılır.",13f))
        root.addView(button("Mod seç")''')
rep(m,'RC36: Bar okuma kapalı','RC37: Bar okuma kapalı')
rep(m,'RC36 Asas Turbo:','RC37 Asas Turbo:')
k=src/"KnightService.kt"
rep(k,'private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS','private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS || p.mode==Mode.WARRIOR_POTS')
rep(k,'val p=ArcherWs.prepare(RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved)))))','val p=WarriorPots.prepare(ArcherWs.prepare(RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved))))))')
rep(k,'            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS){\n                // Still require fresh screenshots','            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS || p.mode==Mode.WARRIOR_POTS){\n                // Still require fresh screenshots')
rep(k,'                        Mode.ARCHER_WS->"Okçu WS • 3-5 / MP 1.5 sn • OCR kapalı"','                        Mode.WARRIOR_POTS->"Warrior • RR3 x3 / HP / RR3 / MP • OCR kapalı"\n                        Mode.ARCHER_WS->"Okçu WS • 3-5 / MP 1.5 sn • OCR kapalı"')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC36","1.0 RC37")
rep(root/"app/build.gradle.kts",'versionCode = 45; versionName = "1.0-rc36"','versionCode = 46; versionName = "1.0-rc37"')
rep(root/"scripts/build-apk.sh","versionCode='45' versionName='1\\.0-rc36'","versionCode='46' versionName='1\\.0-rc37'")
rep(root/"tests/build_guard_test.py","v=45; min=30; target=35","v=46; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc36'","versionName='1.0-rc37'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val wpHp=hp.copy(point=Point(.2,.8),reference=List(81){it})
    val wpMp=archerMana
    val wpSaved=p.copy(pkg="example.game",width=320,height=100,mode=Mode.WARRIOR_POTS,actions=listOf(warriorR,warriorS,wpHp,wpMp,target))
    val wpRuntime=WarriorPots.prepare(wpSaved)
    val wpSequence=WarriorPots.sequence(wpRuntime)!!
    test("warrior pots startup validation",CalibrationCheck.validImport(wpRuntime) && CalibrationCheck.issues(wpRuntime).isEmpty())
    val wpExpected=listOf(Kind.ATTACK,Kind.ATTACK,Kind.SKILL,Kind.ATTACK,Kind.ATTACK,Kind.SKILL,Kind.ATTACK,Kind.ATTACK,Kind.SKILL,Kind.HP,Kind.ATTACK,Kind.ATTACK,Kind.SKILL,Kind.MP)
    test("warrior pots fixed fourteen actions",wpSequence.map{it.kind}==wpExpected)
    val wpEngine=Engine(wpRuntime,0)
    for(i in 0 until 28){
        val at=100L+i*50L
        val action=wpSequence[i%14]
        test("warrior pots exact sequence "+i,wpEngine.decide(wsRead,at,at)==Decision.Tap(action))
        wpEngine.completed(action,at+25,true)
        test("warrior pots 25ms post gesture gap "+i,wpEngine.decide(wsRead,at+49,at+49)==Decision.Wait)
    }
    test("warrior pots completed two loops",wpEngine.sequenceCycles==2)
    val wpRetry=Engine(wpRuntime,0)
    for(i in 0 until 9)wpRetry.completed(wpSequence[i],100L+i*50L,true)
    test("warrior HP at tenth gesture",wpRetry.decide(wsRead,550,550)==Decision.Tap(wpSequence[9]))
    wpRetry.completed(wpSequence[9],575,false)
    test("warrior failed HP does not skip",wpRetry.decide(wsRead,600,600)==Decision.Tap(wpSequence[9]))
    wpRetry.setManualPaused(true,600)
    test("warrior pots manual pause",wpRetry.decide(wsRead,700,700)==Decision.Wait)
    wpRetry.setManualPaused(false,700)
    test("warrior pots resume retains sequence",wpRetry.decide(wsRead,725,725)==Decision.Tap(wpSequence[9]))
    test("warrior pots no Z or buff",!Mode.WARRIOR_POTS.allows(Kind.TARGET) && !Mode.WARRIOR_POTS.allows(Kind.BUFF))
    test("warrior pots duplicate position rejected",WarriorPots.sequence(wpRuntime.copy(actions=listOf(warriorR,warriorS,wpHp.copy(point=wpMp.point),wpMp)))==null)
    test("warrior pots missing calibration rejected",WarriorPots.sequence(wpRuntime.copy(actions=listOf(warriorR,warriorS,wpHp,wpMp.copy(reference=emptyList()))))==null)
    test("warrior pots previous modes unchanged",WarriorPots.prepare(warriorRuntime)==warriorRuntime && WarriorPots.prepare(archerRuntime)==archerRuntime && WarriorPots.prepare(wsProfile)==wsProfile && WarriorPots.prepare(turboProfile)==turboProfile)
    test("warrior pots saved profile untouched",wpSaved.actions.first()==warriorR && wpSaved.hp==bar)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC37 isolated Warrior fourteen-step fixed HP/MP combo; existing modes, profiles and touch guard retained")
