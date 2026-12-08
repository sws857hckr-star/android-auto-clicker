from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR, ARCHER;','LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR, ARCHER, ARCHER_WS;')
rep(e,'ARCHER -> k in setOf(Kind.SKILL,Kind.MP,Kind.BUFF)','ARCHER -> k in setOf(Kind.SKILL,Kind.MP,Kind.BUFF)\n        ARCHER_WS -> k in setOf(Kind.SKILL,Kind.MP)')
rep(e,'    private var warriorIndex=0','    private var wsIndex=0\n    private var warriorIndex=0')
rep(e,'        if(fresh)learner.observe(r.ready,now)','''        if(profile.mode==Mode.ARCHER_WS){
            val controls=ArcherWs.controls(profile) ?:return Decision.Stop("Okçu WS: iki farklı öncelikli skill ve MP pot tanıt")
            if(lastAny!=Long.MIN_VALUE && now-lastAny<25L)return Decision.Wait
            if(now>=(lastSuccessful[controls.third.id]?:started)+1500L)return Decision.Tap(controls.third)
            return Decision.Tap(if(wsIndex==0)controls.first else controls.second)
        }
        if(fresh)learner.observe(r.ready,now)''')
rep(e,'        if(profile.mode==Mode.WARRIOR_RR){\n            if(!paused(now)){','''        if(profile.mode==Mode.ARCHER_WS && a.kind==Kind.SKILL){
            val controls=ArcherWs.controls(profile)
            val expected=controls?.let{if(wsIndex==0)it.first else it.second}
            if(expected?.id==a.id){
                wsIndex=(wsIndex+1)%2
                if(wsIndex==0)sequenceCycles++
            }
        }
        if(profile.mode==Mode.WARRIOR_RR){
            if(!paused(now)){''')
with e.open("a") as f:
    f.write('''
/** Only WS: two calibrated skill points ordered by distinct priorities. */
object ArcherWs {
    fun controls(p:Profile):Triple<Action,Action,Action>? {
        if(p.width<2 || p.height<2)return null
        val enabled=p.actions.filter{it.enabled && Mode.ARCHER_WS.allows(it.kind)}
        val skills=enabled.filter{it.kind==Kind.SKILL}.sortedBy{it.priority}
        if(skills.size!=2 || skills[0].priority==skills[1].priority)return null
        val mana=enabled.singleOrNull{it.kind==Kind.MP} ?:return null
        val all=skills+mana
        if(all.any{it.point?.valid()!=true || it.reference.size!=81} || all.map{it.id}.distinct().size!=3)return null
        val pixels=all.map{a->val pt=a.point!!;kotlin.math.floor(pt.x*(p.width-1)+.5) to kotlin.math.floor(pt.y*(p.height-1)+.5)}
        if(pixels.distinct().size!=3)return null
        return Triple(skills[0],skills[1],mana)
    }
    fun prepare(p:Profile):Profile {
        if(p.mode!=Mode.ARCHER_WS)return p
        return p.copy(barless=true,hp=null,mp=null,autoTarget=false,targetMarker=null,buffMarker=null,
            learn=false,autoIntervals=false,textConfig=TextConfig(),
            signals=p.signals.filterKeys{it!=Signal.HP_EMPTY && it!=Signal.LOOT},
            actions=p.actions.map{a->when(a.kind){
                Kind.SKILL->a.copy(timed=true,attackAfter=false,minMana=0)
                Kind.MP->a.copy(timed=true,intervalMs=1500L,minMana=0)
                else->a
            }})
    }
}
''')
l=src/"Learning.kt"
rep(l,'        if(p.mode==Mode.ARCHER && ArcherCombo.controls(p)==null)add("Okçu: yalnız bir ok skill, MP pot ve Light Feet etkinleştir ve üç ayrı noktaya tanıt")','''        if(p.mode==Mode.ARCHER && ArcherCombo.controls(p)==null)add("Okçu: yalnız bir ok skill, MP pot ve Light Feet etkinleştir ve üç ayrı noktaya tanıt")
        if(p.mode==Mode.ARCHER_WS && ArcherWs.controls(p)==null)add("Okçu WS: yalnız iki skill ve MP pot etkin olsun; üç ayrı nokta ve farklı skill öncelikleri gerekli")''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Archer WS / 3 + 5 Ok"){val q=store.load();store.save(q.copy(mode=Mode.ARCHER_WS));render()})
        root.addView(text("Okçu WS: ayrı profil kullan. Yalnız 3'lü ok (öncelik 11), 5'li ok (öncelik 12) ve MP pot etkin/tanıtılmış olsun. Küçük öncelik önce basılır. 3-5 sürekli tekrar; MP 1500 ms. R/Z/HP/Light Feet manuel; OCR ve sayaç kapalı.",13f))
        root.addView(button("Mod seç")''')
rep(m,'RC35: Bar okuma kapalı','RC36: Bar okuma kapalı')
rep(m,'RC35 Asas Turbo:','RC36 Asas Turbo:')
k=src/"KnightService.kt"
rep(k,'private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER','private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS')
rep(k,'val p=RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved))))','val p=ArcherWs.prepare(RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved)))))')
rep(k,'            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER){\n                // Still require fresh screenshots','            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS){\n                // Still require fresh screenshots')
rep(k,'ocrLatest=if(p.mode==Mode.ARCHER)"Okçu • Tek ok / MP 1.5 sn / Light Feet 10 sn • OCR kapalı" else "Warrior RR + Skill • OCR ve sayaç kontrolü kapalı"','''ocrLatest=when(p.mode){
                        Mode.ARCHER_WS->"Okçu WS • 3-5 / MP 1.5 sn • OCR kapalı"
                        Mode.ARCHER->"Okçu • Tek ok / MP 1.5 sn / Light Feet 10 sn • OCR kapalı"
                        else->"Warrior RR + Skill • OCR ve sayaç kontrolü kapalı"
                    }''')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC35","1.0 RC36")
rep(root/"app/build.gradle.kts",'versionCode = 44; versionName = "1.0-rc35"','versionCode = 45; versionName = "1.0-rc36"')
rep(root/"scripts/build-apk.sh","versionCode='44' versionName='1\\.0-rc35'","versionCode='45' versionName='1\\.0-rc36'")
rep(root/"tests/build_guard_test.py","v=44; min=30; target=35","v=45; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc35'","versionName='1.0-rc36'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val ws3=archerArrow.copy(id="ws3",name="3'lü ok",priority=11,intervalMs=1000L)
    val ws5=archerArrow.copy(id="ws5",name="5'li ok",priority=12,point=Point(.85,.7),intervalMs=1000L)
    val wsSaved=p.copy(pkg="example.game",width=320,height=100,mode=Mode.ARCHER_WS,actions=listOf(ws5,archerMana,ws3,archerFeet,warriorR,hp,target))
    val wsProfile=ArcherWs.prepare(wsSaved)
    val wsControls=ArcherWs.controls(wsProfile)!!
    val ws=Engine(wsProfile,0)
    val wsRead=Reading(null,null,emptySet())
    test("WS runtime startup validation",CalibrationCheck.validImport(wsProfile) && CalibrationCheck.issues(wsProfile).isEmpty())
    test("WS starts with three irrespective of list order",ws.decide(wsRead,100,100)==Decision.Tap(wsControls.first))
    ws.completed(wsControls.first,100,true)
    test("WS respects 25ms gap",ws.decide(wsRead,124,100)==Decision.Wait)
    test("WS five follows three",ws.decide(wsRead,125,100)==Decision.Tap(wsControls.second))
    ws.completed(wsControls.second,125,true)
    test("WS repeats three",ws.decide(wsRead,150,150)==Decision.Tap(wsControls.first))
    ws.completed(wsControls.first,150,true)
    test("WS mana not due early",ws.decide(wsRead,1499,1499)==Decision.Tap(wsControls.second))
    test("WS mana due 1500",ws.decide(wsRead,1500,1500)==Decision.Tap(wsControls.third))
    ws.completed(wsControls.third,1500,true)
    test("WS mana does not change next arrow",ws.decide(wsRead,1525,1500)==Decision.Tap(wsControls.second))
    ws.completed(wsControls.second,1525,false)
    test("WS cancelled arrow is retried",ws.decide(wsRead,1550,1550)==Decision.Tap(wsControls.second))
    ws.completed(wsControls.second,1550,true)
    test("WS next three after success",ws.decide(wsRead,1575,1575)==Decision.Tap(wsControls.first))
    test("WS mana next deadline",ws.decide(wsRead,3000,3000)==Decision.Tap(wsControls.third))
    test("WS no R Z HP Feet",listOf(Kind.ATTACK,Kind.TARGET,Kind.HP,Kind.BUFF).none{Mode.ARCHER_WS.allows(it)})
    test("WS OCR disabled",!wsProfile.learn && wsProfile.textConfig==TextConfig())
    test("WS does not modify saved settings",wsSaved.actions.first()==ws5 && wsSaved.hp==bar)
    test("WS rejects equal priorities",ArcherWs.controls(wsProfile.copy(actions=listOf(ws3,ws5.copy(priority=11),archerMana)))==null)
    test("WS rejects duplicate points",ArcherWs.controls(wsProfile.copy(actions=listOf(ws3,ws5.copy(point=ws3.point),archerMana)))==null)
    test("WS rejects third skill",ArcherWs.controls(wsProfile.copy(actions=wsProfile.actions+ws3.copy(id="extra")))==null)
    test("WS leaves previous modes identical",ArcherWs.prepare(archerRuntime)==archerRuntime && ArcherWs.prepare(warriorRuntime)==warriorRuntime && ArcherWs.prepare(turboProfile)==turboProfile)
    ws.setManualPaused(true,3000)
    test("WS manual pause",ws.decide(wsRead,3100,3100)==Decision.Wait)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC36 isolated Archer WS 3-5 sequence, independent mana, preserved previous modes and touch gate")
