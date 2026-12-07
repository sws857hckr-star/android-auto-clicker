from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
# Accept the existing RC34 runtime-only skill interval in the same narrowly
# scoped Rogue modes; leave every other validation rule and stored field intact.
l=src/"Learning.kt"
rep(l,'it.intervalMs in (if(it.kind==Kind.ATTACK)200L else 250L)..86400000L','it.intervalMs in (when{it.kind==Kind.ATTACK->200L;it.kind==Kind.SKILL && RogueTurbo.active(p)->100L;else->250L})..86400000L')
m=src/"MainActivity.kt"
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC34","1.0 RC35")
rep(m,'RC34: Bar okuma kapalı','RC35: Bar okuma kapalı')
rep(m,'RC34 Asas Turbo:','RC35 Asas Turbo:')
rep(root/"app/build.gradle.kts",'versionCode = 43; versionName = "1.0-rc34"','versionCode = 44; versionName = "1.0-rc35"')
rep(root/"scripts/build-apk.sh","versionCode='43' versionName='1\\.0-rc34'","versionCode='44' versionName='1\\.0-rc35'")
rep(root/"tests/build_guard_test.py","v=43; min=30; target=35","v=44; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc34'","versionName='1.0-rc35'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    for(mode in listOf(Mode.MANUAL_R,Mode.MANUAL_SKILL)){
        val saved=p.copy(pkg="example.game",width=320,height=100,mode=mode,barless=true,autoTarget=false,hp=null,mp=null,actions=listOf(skill.copy(reference=Vision.patch(full,pt),intervalMs=1000L)))
        val runtime=RogueTurbo.prepare(ArcherCombo.prepare(WarriorCombo.prepare(FastCalibration.prepare(saved))))
        val tuned=runtime.actions.single()
        test("RC35 $mode accepts turbo runtime profile",CalibrationCheck.validImport(runtime))
        test("RC35 $mode actual start validation passes",CalibrationCheck.issues(runtime).isEmpty())
        test("RC35 $mode runtime interval exactly 100",tuned.intervalMs==100L)
        test("RC35 $mode rejects skill below 100",!CalibrationCheck.validImport(runtime.copy(actions=listOf(tuned.copy(intervalMs=99L)))))
        test("RC35 $mode rejects attack below 200",!CalibrationCheck.validImport(runtime.copy(actions=listOf(tuned.copy(kind=Kind.ATTACK,intervalMs=199L)))))
        test("RC35 $mode rejects mana below 250",!CalibrationCheck.validImport(runtime.copy(actions=listOf(tuned.copy(kind=Kind.MP,intervalMs=249L)))))
        test("RC35 $mode keeps saved calibration and timing",saved.actions.single().intervalMs==1000L && saved.actions.single().point==tuned.point && saved.actions.single().reference==tuned.reference)
        test("RC35 $mode nonbarless validation unchanged",!CalibrationCheck.validImport(runtime.copy(barless=false)))
        for(other in listOf(Mode.WARRIOR_RR,Mode.ARCHER,Mode.COMBO)){
            test("RC35 $other rejects 100ms stored skill",!CalibrationCheck.validImport(runtime.copy(mode=other)))
        }
        test("RC35 $mode invalid geometry still rejected",!CalibrationCheck.validImport(runtime.copy(actions=listOf(tuned.copy(point=Point(2.0,.5))))))
    }
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC35 startup validator accepts 100ms Rogue Turbo skill only; startup regression tests and unchanged saved profiles")
