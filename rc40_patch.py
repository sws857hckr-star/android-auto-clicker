from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'ROGUE_MOVE -> k in setOf(Kind.ATTACK,Kind.SKILL,Kind.MOVE_CENTER,Kind.MOVE_FORWARD,Kind.MOVE_BACK)','ROGUE_MOVE -> k in setOf(Kind.ATTACK,Kind.SKILL,Kind.MP,Kind.MOVE_CENTER,Kind.MOVE_FORWARD,Kind.MOVE_BACK)')
rep(e,'            return Decision.Tap(sequence[rogueMoveIndex % sequence.size])','''            val mana=RogueMove.mana(profile)
            if(mana!=null && now>=(lastSuccessful[mana.id]?:started)+1400L)return Decision.Tap(mana)
            return Decision.Tap(sequence[rogueMoveIndex % sequence.size])''')
rep(e,'    fun center(p:Profile)=p.actions.singleOrNull{it.enabled && it.kind==Kind.MOVE_CENTER}?.point','''    fun center(p:Profile)=p.actions.singleOrNull{it.enabled && it.kind==Kind.MOVE_CENTER}?.point
    fun mana(p:Profile)=p.actions.singleOrNull{it.enabled && it.kind==Kind.MP}''')
rep(e,'        val skills=a.filter{it.kind==Kind.SKILL}.sortedWith(compareBy<Action>{it.priority}.thenBy{it.id})','''        if(a.count{it.kind==Kind.MP}>1)return null
        val skills=a.filter{it.kind==Kind.SKILL}.sortedWith(compareBy<Action>{it.priority}.thenBy{it.id})''')
rep(e,'            actions=p.actions.map{a->if(Mode.ROGUE_MOVE.allows(a.kind))a.copy(timed=true,attackAfter=false,minMana=0) else a})','''            actions=p.actions.map{a->when{
                a.kind==Kind.MP->a.copy(timed=true,intervalMs=1400L,minMana=0,attackAfter=false)
                Mode.ROGUE_MOVE.allows(a.kind)->a.copy(timed=true,attackAfter=false,minMana=0)
                else->a
            }})''')
l=src/"Learning.kt"
rep(l,'Asas Hareketli: merkez, ileri (üst), geri (alt), R ve en az bir skill ayrı noktalara tanıt ve etkinleştir','Asas Hareketli: merkez, ileri (üst), geri (alt), R ve en az bir skill ayrı noktalara tanıt; MP etkinse bir ayrı pot noktası tanıt')
m=src/"MainActivity.kt"
rep(m,'Skill öncelik sırası; Z ve potlar manuel. OCR kapalı.','Skill öncelik sırası; etkin ve tanıtılmış MP potu 1400 ms arayla otomatik. Z ve HP manuel. OCR kapalı.')
rep(m,'RC39: Bar okuma kapalı','RC40: Bar okuma kapalı')
rep(m,'RC39 Asas Turbo:','RC40 Asas Turbo:')
k=src/"KnightService.kt"
rep(k,'Asas • İleri / Geri / R / Skill • OCR kapalı','Asas • İleri / Geri / R / Skill / MP 1.4 sn • OCR kapalı')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC39","1.0 RC40")
rep(root/"app/build.gradle.kts",'versionCode = 48; versionName = "1.0-rc39"','versionCode = 49; versionName = "1.0-rc40"')
rep(root/"scripts/build-apk.sh","versionCode='48' versionName='1\\.0-rc39'","versionCode='49' versionName='1\\.0-rc40'")
rep(root/"tests/build_guard_test.py","v=48; min=30; target=35","v=49; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc39'","versionName='1.0-rc40'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val rmMana=RogueMove.mana(rmRuntime)!!
    test("movement mana runtime 1400ms",rmMana.intervalMs==1400L && rmMana.timed)
    val rmPot=Engine(rmRuntime,0)
    rmPot.completed(rmSeq[0],100,true)
    test("movement before mana deadline",rmPot.decide(wsRead,1399,1399)==Decision.Tap(rmSeq[1]))
    test("movement mana due 1400",rmPot.decide(wsRead,1400,1400)==Decision.Tap(rmMana))
    rmPot.completed(rmMana,1425,true)
    test("movement mana respects gap",rmPot.decide(wsRead,1449,1449)==Decision.Wait)
    test("movement resumes same step after mana",rmPot.decide(wsRead,1450,1450)==Decision.Tap(rmSeq[1]))
    rmPot.completed(rmSeq[1],1475,true)
    test("movement mana not early second time",rmPot.decide(wsRead,2824,2824)==Decision.Tap(rmSeq[2]))
    test("movement second mana due",rmPot.decide(wsRead,2825,2825)==Decision.Tap(rmMana))
    rmPot.completed(rmMana,2850,false)
    test("movement failed mana retried",rmPot.decide(wsRead,2875,2875)==Decision.Tap(rmMana))
    rmPot.completed(rmMana,2900,true)
    test("movement resumes R after retry",rmPot.decide(wsRead,2925,2925)==Decision.Tap(rmSeq[2]))
    test("movement mana not counted as combo",rmPot.sequenceCycles==0)
    val rmNoMana=rmRuntime.copy(actions=rmRuntime.actions.map{if(it.kind==Kind.MP)it.copy(enabled=false) else it})
    test("movement optional disabled mana",RogueMove.mana(rmNoMana)==null && Engine(rmNoMana,0).decide(wsRead,1400,1400)==Decision.Tap(rmSeq[0]))
    test("movement rejects duplicate mana",RogueMove.sequence(rmRuntime.copy(actions=rmRuntime.actions+rmMana.copy(id="extra_mana")))==null)
    test("movement rejects uncalibrated enabled mana",RogueMove.sequence(rmRuntime.copy(actions=rmRuntime.actions.map{if(it.kind==Kind.MP)it.copy(point=null) else it}))==null)
    test("movement saved mana settings unchanged",rmSaved.actions.last()==archerMana)
    test("movement HP remains manual",!Mode.ROGUE_MOVE.allows(Kind.HP))
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC40 Rogue movement automatic MP 1400ms, resume same sequence, preserve permanent signing")
