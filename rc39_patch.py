from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'ARCHER_WS, WARRIOR_POTS;','ARCHER_WS, WARRIOR_POTS, ROGUE_MOVE;')
rep(e,'enum class Kind { SKILL, HP, MP, BUFF, ATTACK, TARGET, LOOT }','enum class Kind { SKILL, HP, MP, BUFF, ATTACK, TARGET, LOOT, MOVE_CENTER, MOVE_FORWARD, MOVE_BACK }')
rep(e,'CUSTOM, FARM -> true','CUSTOM, FARM -> !RogueMove.isMovement(k)')
rep(e,'PVP, BOSS -> k != Kind.TARGET && k != Kind.LOOT','PVP, BOSS -> k != Kind.TARGET && k != Kind.LOOT && !RogueMove.isMovement(k)')
rep(e,'WARRIOR_POTS -> k in setOf(Kind.ATTACK,Kind.SKILL,Kind.HP,Kind.MP)','WARRIOR_POTS -> k in setOf(Kind.ATTACK,Kind.SKILL,Kind.HP,Kind.MP)\n        ROGUE_MOVE -> k in setOf(Kind.ATTACK,Kind.SKILL,Kind.MOVE_CENTER,Kind.MOVE_FORWARD,Kind.MOVE_BACK)')
rep(e,'    private var warriorPotsIndex=0','    private var rogueMoveIndex=0\n    private var warriorPotsIndex=0')
rep(e,'        if(fresh)learner.observe(r.ready,now)','''        if(profile.mode==Mode.ROGUE_MOVE){
            val sequence=RogueMove.sequence(profile) ?:return Decision.Stop("Asas Hareketli: joystick merkez, ileri, geri, R ve skill tanıt")
            if(lastAny!=Long.MIN_VALUE && now-lastAny<25L)return Decision.Wait
            return Decision.Tap(sequence[rogueMoveIndex % sequence.size])
        }
        if(fresh)learner.observe(r.ready,now)''')
rep(e,'        if(profile.mode==Mode.WARRIOR_POTS){\n            val sequence=WarriorPots.sequence(profile)','''        if(profile.mode==Mode.WARRIOR_POTS){
            val sequence=WarriorPots.sequence(profile)''') if False else None
rep(e,'        if(profile.mode==Mode.WARRIOR_POTS){\n            val sequence=WarriorPots.sequence(profile)\n            if(sequence?.get(warriorPotsIndex)?.id==a.id){','''        if(profile.mode==Mode.ROGUE_MOVE){
            val sequence=RogueMove.sequence(profile)
            if(sequence!=null && sequence[rogueMoveIndex % sequence.size].id==a.id){
                rogueMoveIndex=(rogueMoveIndex+1)%sequence.size
                if(rogueMoveIndex%4==0)sequenceCycles++
            }
        }
        if(profile.mode==Mode.WARRIOR_POTS){
            val sequence=WarriorPots.sequence(profile)
            if(sequence?.get(warriorPotsIndex)?.id==a.id){''')
with e.open("a") as f:
    f.write('''
object RogueMove {
    fun isMovement(k:Kind)=k in setOf(Kind.MOVE_CENTER,Kind.MOVE_FORWARD,Kind.MOVE_BACK)
    fun addControls(p:Profile):Profile {
        val defs=listOf(Action("move_center","Joystick merkez",Kind.MOVE_CENTER,enabled=true,timed=true),
            Action("move_forward","Joystick ileri",Kind.MOVE_FORWARD,enabled=true,timed=true),
            Action("move_back","Joystick geri",Kind.MOVE_BACK,enabled=true,timed=true))
        return p.copy(mode=Mode.ROGUE_MOVE,actions=p.actions+defs.filter{d->p.actions.none{it.id==d.id}})
    }
    fun center(p:Profile)=p.actions.singleOrNull{it.enabled && it.kind==Kind.MOVE_CENTER}?.point
    fun sequence(p:Profile):List<Action>? {
        if(p.width<2 || p.height<2)return null
        val a=p.actions.filter{it.enabled && Mode.ROGUE_MOVE.allows(it.kind)}
        val c=a.singleOrNull{it.kind==Kind.MOVE_CENTER} ?:return null
        val f=a.singleOrNull{it.kind==Kind.MOVE_FORWARD} ?:return null
        val b=a.singleOrNull{it.kind==Kind.MOVE_BACK} ?:return null
        val r=a.singleOrNull{it.kind==Kind.ATTACK} ?:return null
        val skills=a.filter{it.kind==Kind.SKILL}.sortedWith(compareBy<Action>{it.priority}.thenBy{it.id})
        if(skills.isEmpty() || a.any{it.point?.valid()!=true || it.reference.size!=81} || a.map{it.id}.distinct().size!=a.size)return null
        val pixels=a.map{val pt=it.point!!;kotlin.math.round(pt.x*(p.width-1)) to kotlin.math.round(pt.y*(p.height-1))}
        if(pixels.distinct().size!=a.size)return null
        if(f.point!!.y>=c.point!!.y || b.point!!.y<=c.point!!.y)return null
        return skills.flatMap{listOf(f,b,r,it)}
    }
    fun prepare(p:Profile):Profile {
        if(p.mode!=Mode.ROGUE_MOVE)return p
        return p.copy(barless=true,hp=null,mp=null,autoTarget=false,targetMarker=null,buffMarker=null,
            learn=false,autoIntervals=false,textConfig=TextConfig(),
            signals=p.signals.filterKeys{it!=Signal.HP_EMPTY && it!=Signal.MP_EMPTY && it!=Signal.LOOT},
            actions=p.actions.map{a->if(Mode.ROGUE_MOVE.allows(a.kind))a.copy(timed=true,attackAfter=false,minMana=0) else a})
    }
}
''')
l=src/"Learning.kt"
rep(l,'        if(p.mode==Mode.WARRIOR_POTS && WarriorPots.sequence(p)==null)add("Warrior Pot: bir R, bir skill, HP ve MP pot etkin ve dört farklı noktaya tanıtılmış olmalı")','''        if(p.mode==Mode.WARRIOR_POTS && WarriorPots.sequence(p)==null)add("Warrior Pot: bir R, bir skill, HP ve MP pot etkin ve dört farklı noktaya tanıtılmış olmalı")
        if(p.mode==Mode.ROGUE_MOVE && RogueMove.sequence(p)==null)add("Asas Hareketli: merkez, ileri (üst), geri (alt), R ve en az bir skill ayrı noktalara tanıt ve etkinleştir")''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Asas / İleri + Geri + R + Skill"){store.save(RogueMove.addControls(store.load()));render()})
        root.addView(text("Asas Hareketli: ayrı profil kullan. Joystick merkez, ileri ve geri noktalarını, R ve istediğin skilleri tanıt ve etkinleştir. Merkezden yukarı/aşağı 25 ms kaydırma, R ve skill 25 ms, her işlem arası 25 ms. Skill öncelik sırası; Z ve potlar manuel. OCR kapalı.",13f))
        root.addView(button("Mod seç")''')
rep(m,'RC38: Bar okuma kapalı','RC39: Bar okuma kapalı')
rep(m,'RC38 Asas Turbo:','RC39 Asas Turbo:')
k=src/"KnightService.kt"
rep(k,'private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS || p.mode==Mode.WARRIOR_POTS','private fun fastMode(p:Profile)=(p.mode.manualCombat() && p.barless) || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS || p.mode==Mode.WARRIOR_POTS || p.mode==Mode.ROGUE_MOVE')
rep(k,'val p=WarriorPots.prepare(ArcherWs.prepare(RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved))))))','val p=RogueMove.prepare(WarriorPots.prepare(ArcherWs.prepare(RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved)))))))')
rep(k,'            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS || p.mode==Mode.WARRIOR_POTS){\n                // Still require fresh screenshots','            if(p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER || p.mode==Mode.ARCHER_WS || p.mode==Mode.WARRIOR_POTS || p.mode==Mode.ROGUE_MOVE){\n                // Still require fresh screenshots')
rep(k,'                        Mode.WARRIOR_POTS->','                        Mode.ROGUE_MOVE->"Asas • İleri / Geri / R / Skill • OCR kapalı"\n                        Mode.WARRIOR_POTS->')
rep(k,'val gesture=GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,25)).build()','''val motion=p.mode==Mode.ROGUE_MOVE && d.action.kind in setOf(Kind.MOVE_FORWARD,Kind.MOVE_BACK)
                    val center=if(motion)RogueMove.center(p) else null
                    if(motion && center==null){stop("Joystick merkezi eksik");return}
                    val path=Path().apply{
                        if(center!=null){moveTo((center.x*(p.width-1)).toFloat(),(center.y*(p.height-1)).toFloat());lineTo(x,y)}
                        else moveTo(x,y)
                    }
                    val gesture=GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(path,0,25)).build()''')
d=src/"Diagnostics.kt"
# Preserve the existing target marker guard, including RC28's manualCombat predicate.
diag=d.read_text()
anchors=[line for line in diag.splitlines() if 'check("Hedef",area(it.point,it.point,radius))' in line]
if len(anchors)!=1: raise RuntimeError("Expected one existing target marker overlay check")
rep(d,anchors[0],'''        if(p.mode==Mode.ROGUE_MOVE)RogueMove.center(p)?.let{c->
            for(a in p.actions.filter{it.enabled && it.kind in setOf(Kind.MOVE_FORWARD,Kind.MOVE_BACK)})a.point?.let{check(a.name+" hareket yolu",area(c,it,1.0))}
        }
'''+anchors[0])
for path in (m,d):rep(path,"1.0 RC38","1.0 RC39")
rep(root/"app/build.gradle.kts",'versionCode = 47; versionName = "1.0-rc38"','versionCode = 48; versionName = "1.0-rc39"')
rep(root/"scripts/build-apk.sh","versionCode='47' versionName='1\\.0-rc38'","versionCode='48' versionName='1\\.0-rc39'")
rep(root/"tests/build_guard_test.py","v=47; min=30; target=35","v=48; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc38'","versionName='1.0-rc39'")
t=root/"tests/EngineTest.kt"
# Preserve the original FARM contract for every original kind; new joystick kinds are exclusive to ROGUE_MOVE.
rep(t,'test("farm allows all",Kind.values().all{Mode.FARM.allows(it)})','test("farm allows all original kinds",Kind.values().filterNot{RogueMove.isMovement(it)}.all{Mode.FARM.allows(it)} && Kind.values().filter{RogueMove.isMovement(it)}.none{Mode.FARM.allows(it)})')
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val rmCenter=Action("move_center","Joystick merkez",Kind.MOVE_CENTER,true,point=Point(.1,.5),reference=List(81){it})
    val rmForward=rmCenter.copy(id="move_forward",kind=Kind.MOVE_FORWARD,point=Point(.1,.3))
    val rmBack=rmCenter.copy(id="move_back",kind=Kind.MOVE_BACK,point=Point(.1,.7))
    val rmSaved=p.copy(pkg="example.game",width=320,height=100,mode=Mode.ROGUE_MOVE,actions=listOf(rmCenter,rmForward,rmBack,warriorR,ws3,ws5,archerMana))
    val rmRuntime=RogueMove.prepare(rmSaved)
    val rmSeq=RogueMove.sequence(rmRuntime)!!
    test("movement startup validates",CalibrationCheck.validImport(rmRuntime) && CalibrationCheck.issues(rmRuntime).isEmpty())
    test("movement two skills in priority order",rmSeq.map{it.id}==listOf(rmForward.id,rmBack.id,warriorR.id,ws3.id,rmForward.id,rmBack.id,warriorR.id,ws5.id))
    val rm=Engine(rmRuntime,0)
    for(i in 0 until 16){
        val at=100L+i*50L
        val a=rmSeq[i%rmSeq.size]
        test("movement exact action "+i,rm.decide(wsRead,at,at)==Decision.Tap(a))
        rm.completed(a,at+25,true)
        test("movement gap "+i,rm.decide(wsRead,at+49,at+49)==Decision.Wait)
    }
    test("movement four cycles",rm.sequenceCycles==4)
    val rmRetry=Engine(rmRuntime,0)
    rmRetry.completed(rmSeq[0],100,false)
    test("movement canceled retry",rmRetry.decide(wsRead,125,125)==Decision.Tap(rmSeq[0]))
    rmRetry.setManualPaused(true,125)
    test("movement manual pause",rmRetry.decide(wsRead,200,200)==Decision.Wait)
    rmRetry.setManualPaused(false,200)
    test("movement resumes pending action",rmRetry.decide(wsRead,250,250)==Decision.Tap(rmSeq[0]))
    test("movement rejects invalid direction",RogueMove.sequence(rmRuntime.copy(actions=rmRuntime.actions.map{if(it.id==rmForward.id)it.copy(point=Point(.1,.9)) else it}))==null)
    test("movement old modes ignore movement",Mode.values().filter{it!=Mode.ROGUE_MOVE}.none{it.allows(Kind.MOVE_CENTER)||it.allows(Kind.MOVE_FORWARD)||it.allows(Kind.MOVE_BACK)})
    test("movement runtime leaves existing modes",RogueMove.prepare(wpRuntime)==wpRuntime && RogueMove.prepare(wsProfile)==wsProfile && RogueMove.prepare(turboProfile)==turboProfile)
    test("movement add controls idempotent",RogueMove.addControls(RogueMove.addControls(warriorSaved))==RogueMove.addControls(warriorSaved))
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC39 isolated forward/back/R/skill movement combo with persistent signing required")
