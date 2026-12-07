from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
d=src/"Diagnostics.kt"
rep(d,'''object RuntimeGuard {
    fun permits(bound:String, active:String?, interactive:Boolean, locked:Boolean):Boolean =
        bound.isNotBlank() && active==bound && interactive && !locked
}''','''object RuntimeGuard {
    fun permits(bound:String, active:String?, interactive:Boolean, locked:Boolean):Boolean =
        bound.isNotBlank() && active==bound && interactive && !locked
    // Refresh the event cache only after independently verifying the active application.
    fun startForeground(bound:String,active:String?,screenReady:Boolean,previous:String):String =
        if(permits(bound,active,screenReady,false))bound else previous
}''')
k=src/"KnightService.kt"
rep(k,'if(!gameActive(p)){val reason=gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN;store.log(DiagnosticCode.BLOCKED);store.log(reason);say(reason.label);toast(reason.label);return}', '''// User explicitly pressed Start. Revalidate the actual active app, not an old map-transition event.
        foreground=RuntimeGuard.startForeground(p.pkg,activePackage(),screenAvailable(),foreground)
        if(!gameActive(p)){val reason=gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN;store.log(DiagnosticCode.BLOCKED);store.log(reason);say(reason.label);toast(reason.label);return}''')
for path in (src/"MainActivity.kt",d):rep(path,"1.0 RC25","1.0 RC26")
rep(src/"MainActivity.kt","RC25: Bar okuma kapalı","RC26: Bar okuma kapalı")
rep(root/"app/build.gradle.kts",'versionCode = 34; versionName = "1.0-rc25"','versionCode = 35; versionName = "1.0-rc26"')
rep(root/"scripts/build-apk.sh","versionCode='34' versionName='1\\.0-rc25'","versionCode='35' versionName='1\\.0-rc26'")
rep(root/"tests/build_guard_test.py","v=34; min=30; target=35","v=35; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc25'","versionName='1.0-rc26'")
t=root/"tests/EngineTest.kt"
rep(t,'    test("runtime permits bound active unlocked app",RuntimeGuard.permits("game","game",true,false))','''    test("runtime permits bound active unlocked app",RuntimeGuard.permits("game","game",true,false))
    test("manual start refreshes stale foreground",RuntimeGuard.startForeground("game","game",true,"other")=="game")
    test("manual start never refreshes to inactive game",RuntimeGuard.startForeground("game","other",true,"other")=="other")
    test("manual start rejects unknown active app",RuntimeGuard.startForeground("game",null,true,"other")=="other")
    test("manual start does not refresh when screen unavailable",RuntimeGuard.startForeground("game","game",false,"other")=="other")
    test("manual start cannot refresh unbound profile",RuntimeGuard.startForeground("","",true,"other")=="other")''')
print("RC26 manual Start foreground refresh only; combo and calibration logic unchanged")
