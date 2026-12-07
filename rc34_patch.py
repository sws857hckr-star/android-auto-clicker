from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'            profile.mode.manualCombat() && a.kind==Kind.ATTACK->200L\n            else->250L','            profile.mode.manualCombat() && a.kind==Kind.ATTACK->200L\n            RogueTurbo.active(profile) && a.kind==Kind.SKILL->100L\n            else->250L')
with e.open("a") as f:
    f.write('''
/** Runtime-only tuning. Keep original action coordinates and saved options intact. */
object RogueTurbo {
    fun active(p:Profile)=p.mode.manualCombat() && p.barless
    fun prepare(p:Profile):Profile {
        if(!active(p))return p
        return p.copy(learn=false,autoIntervals=false,actions=p.actions.map{a->
            when(a.kind){
                Kind.SKILL->a.copy(intervalMs=100L)
                Kind.MP->a.copy(intervalMs=1400L)
                else->a
            }
        })
    }
}
''')
k=src/"KnightService.kt"
rep(k,'val p=ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved)))','val p=RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved))))')
# Runtime learn=false prevents cooldown glyph OCR; preserve separately configured inventory text guards.
# Visual ready rules remain exactly the existing yellow/shade/icon checks.
rep(k,'fastMode(p) && a.kind==Kind.SKILL -> visualSkills[a.id]==SkillState.READY && CooldownText.millis(reading.cooldowns[a.id])==null','fastMode(p) && a.kind==Kind.SKILL -> visualSkills[a.id]==SkillState.READY && (RogueTurbo.active(p) || CooldownText.millis(reading.cooldowns[a.id])==null)')
# Use one visual scan per frame for turbo when no separately configured text guard.
# Existing processFrame retains package, resolution, temperature, stop signals and diagnostics.
rep(k,'            if(fastMode(p) && p.textConfig.areas.isEmpty()){','''            if(RogueTurbo.active(p) && p.textConfig.areas.isEmpty()){
                processFrame(b,p,e,t,TextReading(),captured)
                return@capture
            }
            if(fastMode(p) && p.textConfig.areas.isEmpty()){''')
# Do not shorten screenshot intervals below the platform's actual capability.
m=src/"MainActivity.kt"
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC33","1.0 RC34")
rep(m,'RC33: Bar okuma kapalı','RC34: Bar okuma kapalı')
rep(m,'        root.addView(button("Mod seç")','''        root.addView(text("RC34 Asas Turbo: bar okumalı olmayan Manuel Z/R ve Sadece Skill modlarında skill rakam OCR ve öğrenilmiş ek gecikme kapalı. Sarı sayaç, gölge ve simge kontrolü açık. Skill 100 ms, MP 1400 ms, 25 ms dokunuş + 25 ms ara. Ayrı eşya/sayı OCR güvenlik kuralları korunur.",13f))
        root.addView(button("Mod seç")''')
rep(root/"app/build.gradle.kts",'versionCode = 42; versionName = "1.0-rc33"','versionCode = 43; versionName = "1.0-rc34"')
rep(root/"scripts/build-apk.sh","versionCode='42' versionName='1\\.0-rc33'","versionCode='43' versionName='1\\.0-rc34'")
rep(root/"tests/build_guard_test.py","v=42; min=30; target=35","v=43; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc33'","versionName='1.0-rc34'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val turboSaved=skillOnlyProfile.copy(learn=true,autoIntervals=true)
    val turboProfile=RogueTurbo.prepare(turboSaved)
    val turboAction=turboProfile.actions.first{it.id==fastSkill.id}
    val turbo=Engine(turboProfile,0)
    test("turbo disables cooldown OCR and learned delay",!turboProfile.learn && !turboProfile.autoIntervals)
    test("turbo skill interval 100",turbo.minInterval(turboAction)==100L)
    test("turbo mana 1400",turbo.minInterval(turboProfile.actions.first{it.kind==Kind.MP})==1400L)
    test("turbo original profile unchanged",turboSaved.learn && turboSaved.autoIntervals && turboSaved.actions.first{it.id==fastSkill.id}.intervalMs==250L)
    test("turbo preserves skill coordinates",turboAction.point==fastSkill.point && turboAction.reference==fastSkill.reference)
    test("turbo does not modify other modes",RogueTurbo.prepare(archerRuntime)==archerRuntime && RogueTurbo.prepare(warriorRuntime)==warriorRuntime)
    test("turbo uses ready icon",turbo.decide(Reading(null,null,setOf(turboAction.id)),100,100)==Decision.Tap(turboAction))
    turbo.completed(turboAction,100,true)
    test("turbo blocks skill before 100",turbo.decide(Reading(null,null,setOf(turboAction.id)),199,199)==Decision.Wait)
    test("turbo still needs fresh visual proof",turbo.decide(Reading(null,null,setOf(turboAction.id)),200,100)==Decision.Wait)
    test("turbo never taps visually busy skill",turbo.decide(Reading(null,null,emptySet()),201,201)==Decision.Wait)
    test("turbo skill ready after 100",turbo.decide(Reading(null,null,setOf(turboAction.id)),202,202)==Decision.Tap(turboAction))
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC34 Rogue Turbo: runtime skill interval 100ms, no cooldown OCR, visual readiness and manual touch gate retained")
