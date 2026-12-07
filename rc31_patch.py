from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR;','LOOT, MANUAL_R, MANUAL_SKILL, WARRIOR_RR, ARCHER;')
rep(e,'WARRIOR_RR -> k in setOf(Kind.ATTACK,Kind.SKILL)','WARRIOR_RR -> k in setOf(Kind.ATTACK,Kind.SKILL)\n        ARCHER -> k in setOf(Kind.SKILL,Kind.MP,Kind.BUFF)')
rep(e,'        if(fresh)learner.observe(r.ready,now)','''        if(profile.mode==Mode.ARCHER){
            val controls=ArcherCombo.controls(profile) ?:return Decision.Stop("Okçu: bir ok skill, MP pot ve Light Feet tanıt")
            if(lastAny!=Long.MIN_VALUE && now-lastAny<25L)return Decision.Wait
            val manaDue=(lastSuccessful[controls.second.id]?:started)+1500L
            val feetDue=(lastSuccessful[controls.third.id]?:started)+10000L
            // Both timers use successful completions, independently of arrow spam.
            if(now>=feetDue && (now<manaDue || feetDue<=manaDue))return Decision.Tap(controls.third)
            if(now>=manaDue)return Decision.Tap(controls.second)
            return Decision.Tap(controls.first)
        }
        if(fresh)learner.observe(r.ready,now)''')
with e.open("a") as f:
    f.write('''
object ArcherCombo {
    fun controls(p:Profile):Triple<Action,Action,Action>? {
        if(p.width<2 || p.height<2)return null
        val enabled=p.actions.filter{it.enabled && Mode.ARCHER.allows(it.kind)}
        val arrow=enabled.singleOrNull{it.kind==Kind.SKILL} ?:return null
        val mana=enabled.singleOrNull{it.kind==Kind.MP} ?:return null
        val feet=enabled.singleOrNull{it.kind==Kind.BUFF} ?:return null
        val all=listOf(arrow,mana,feet)
        if(all.any{it.point?.valid()!=true || it.reference.size!=81} || all.map{it.id}.distinct().size!=3)return null
        val pixels=all.map{a->val pt=a.point!!;kotlin.math.round(pt.x*(p.width-1)) to kotlin.math.round(pt.y*(p.height-1))}
        if(pixels.distinct().size!=3)return null
        return Triple(arrow,mana,feet)
    }
    fun prepare(p:Profile):Profile {
        if(p.mode!=Mode.ARCHER)return p
        return p.copy(barless=true,hp=null,mp=null,autoTarget=false,targetMarker=null,buffMarker=null,
            learn=false,autoIntervals=false,textConfig=TextConfig(),
            signals=p.signals.filterKeys{it!=Signal.HP_EMPTY && it!=Signal.LOOT},
            actions=p.actions.map{a->when(a.kind){
                Kind.SKILL->a.copy(timed=true,attackAfter=false)
                Kind.MP->a.copy(timed=true,intervalMs=1500L)
                Kind.BUFF->a.copy(timed=true,intervalMs=10000L)
                else->a
            }})
    }
}
''')
l=src/"Learning.kt"
rep(l,'        if(p.mode==Mode.WARRIOR_RR && WarriorCombo.pair(p)==null)add("Warrior: yalnız bir R ve bir skill etkinleştir ve ikisini tanıt")','''        if(p.mode==Mode.WARRIOR_RR && WarriorCombo.pair(p)==null)add("Warrior: yalnız bir R ve bir skill etkinleştir ve ikisini tanıt")
        if(p.mode==Mode.ARCHER && ArcherCombo.controls(p)==null)add("Okçu: yalnız bir ok skill, MP pot ve Light Feet etkinleştir ve üç ayrı noktaya tanıt")''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Archer / Tek Ok + Light Feet"){val q=store.load();store.save(q.copy(mode=Mode.ARCHER,actions=q.actions.map{a->if(a.kind==Kind.BUFF)a.copy(name="Light Feet") else a}));render()})
        root.addView(text("Okçu: bir skill, MP pot ve Light Feet tanıt. Tek ok sürekli, mana 1500 ms, Light Feet 10000 ms. Z/R/HP manuel. OCR kapalı. Yalnız mevcut profili etkiler.",13f))
        root.addView(button("Mod seç")''')
rep(m,'RC30: Bar okuma kapalı','RC31: Bar okuma kapalı')
k=src/"KnightService.kt"
rep(k,'private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR','private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER')
rep(k,'val p=WarriorCombo.prepare(FastCalibration.prepare(saved))','val p=ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved)))')
rep(k,'            if(p.mode==Mode.WARRIOR_RR){\n                // Still require fresh screenshots','            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER){\n                // Still require fresh screenshots')
rep(k,'ocrLatest="Warrior RR + Skill • OCR ve sayaç kontrolü kapalı"','ocrLatest=if(p.mode==Mode.ARCHER)"Okçu • Tek ok / MP 1.5 sn / Light Feet 10 sn • OCR kapalı" else "Warrior RR + Skill • OCR ve sayaç kontrolü kapalı"')
rep(k,'if(p.mode==Mode.MANUAL_SKILL || p.mode==Mode.WARRIOR_RR){fastFrame=null;','if(p.mode==Mode.MANUAL_SKILL || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER){fastFrame=null;')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC30","1.0 RC31")
rep(root/"app/build.gradle.kts",'versionCode = 39; versionName = "1.0-rc30"','versionCode = 40; versionName = "1.0-rc31"')
rep(root/"scripts/build-apk.sh","versionCode='39' versionName='1\\.0-rc30'","versionCode='40' versionName='1\\.0-rc31'")
rep(root/"tests/build_guard_test.py","v=39; min=30; target=35","v=40; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc30'","versionName='1.0-rc31'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val archerArrow=warriorS
    val archerMana=mp.copy(point=Point(.4,.3),reference=List(81){it})
    val archerFeet=Action("buff","Light Feet",Kind.BUFF,true,5,60000,Point(.8,.4),List(81){it})
    val archerSaved=warriorSaved.copy(mode=Mode.ARCHER,actions=listOf(archerArrow,archerMana,archerFeet,warriorR,hp,target))
    val archerRuntime=ArcherCombo.prepare(archerSaved)
    val controls=ArcherCombo.controls(archerRuntime)!!
    val archer=Engine(archerRuntime,0)
    test("archer starts with arrow and no OCR",archer.decide(noCooldownReading,100,100)==Decision.Tap(controls.first))
    archer.completed(controls.first,100,true)
    test("archer waits 25ms",archer.decide(noCooldownReading,124,100)==Decision.Wait)
    test("archer repeats arrow without cooldown",archer.decide(noCooldownReading,125,100)==Decision.Tap(controls.first))
    archer.completed(controls.first,125,true)
    test("archer mana not due at 1499",archer.decide(noCooldownReading,1499,1499)==Decision.Tap(controls.first))
    test("archer mana due at 1500",archer.decide(noCooldownReading,1500,1500)==Decision.Tap(controls.second))
    archer.completed(controls.second,1500,true)
    test("archer resumes arrow after mana",archer.decide(noCooldownReading,1525,1500)==Decision.Tap(controls.first))
    test("archer mana independent second deadline",archer.decide(noCooldownReading,3000,3000)==Decision.Tap(controls.second))
    archer.completed(controls.second,3000,true)
    for(at in listOf(4500L,6000L,7500L,9000L))archer.completed(controls.second,at,true)
    test("archer feet not due at 9999",archer.decide(noCooldownReading,9999,9999)==Decision.Tap(controls.first))
    test("archer feet due at 10000",archer.decide(noCooldownReading,10000,10000)==Decision.Tap(controls.third))
    archer.completed(controls.third,10000,true)
    test("archer resumes arrow after feet",archer.decide(noCooldownReading,10025,10000)==Decision.Tap(controls.first))
    test("archer mana unaffected by feet",archer.decide(noCooldownReading,10500,10500)==Decision.Tap(controls.second))
    for(at in listOf(10500L,12000L,13500L,15000L,16500L,18000L,19500L))archer.completed(controls.second,at,true)
    test("archer feet repeats after 10 sec",archer.decide(noCooldownReading,20000,20000)==Decision.Tap(controls.third))
    test("archer excludes manual controls",!Mode.ARCHER.allows(Kind.ATTACK) && !Mode.ARCHER.allows(Kind.HP) && !Mode.ARCHER.allows(Kind.TARGET))
    test("archer runtime intervals only",controls.second.intervalMs==1500L && controls.third.intervalMs==10000L && archerSaved.actions[2].intervalMs==60000L)
    test("archer rejects duplicate points",ArcherCombo.controls(archerRuntime.copy(actions=listOf(archerArrow,archerMana,archerFeet.copy(point=archerArrow.point))))==null)
    test("archer rejects missing mana calibration",ArcherCombo.controls(archerRuntime.copy(actions=listOf(archerArrow,archerMana.copy(reference=emptyList()),archerFeet)))==null)
    test("archer runtime no effect on existing modes",ArcherCombo.prepare(warriorRuntime)==warriorRuntime && ArcherCombo.prepare(skillOnlyProfile)==skillOnlyProfile && ArcherCombo.prepare(fastProfile)==fastProfile)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC31 separate Archer mode, independent 1500/10000 ms timers, same fast dispatcher and profile retention")
