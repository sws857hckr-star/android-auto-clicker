from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
d=src/"Diagnostics.kt"
with d.open("a") as f:
    f.write('''
/** A map transition is not a new screen layout. Preserve the complete saved profile. */
object BindingRefresh {
    fun sameLayout(p:Profile,pkg:String,width:Int,height:Int):Boolean =
        pkg.isNotBlank() && p.pkg==pkg && width>=2 && height>=2 && p.width==width && p.height==height
    fun update(p:Profile,pkg:String,width:Int,height:Int):Profile {
        if(sameLayout(p,pkg,width,height))return p
        return p.copy(pkg=pkg,width=width,height=height,actions=p.actions.map{it.copy(enabled=false,point=null,reference=emptyList())},hp=null,mp=null,targetMarker=null,buffMarker=null,autoTarget=false,autoIntervals=false,signals=emptyMap(),textConfig=p.textConfig.copy(areas=emptyMap(),allow=emptyList(),valuable=emptyList()))
    }
}
''')
k=src/"KnightService.kt"
rep(k,'// Rebinding clears coordinates and references; no gestures on an uncalibrated app.','// Refresh the same game/layout without clearing any calibration. Different bindings still need new calibration.')
rep(k,'val updated=p.copy(pkg=pkg,width=b.width,height=b.height,actions=p.actions.map{it.copy(enabled=false,point=null,reference=emptyList())},hp=null,mp=null,targetMarker=null,buffMarker=null,autoTarget=false,autoIntervals=false,signals=emptyMap(),textConfig=p.textConfig.copy(areas=emptyMap(),allow=emptyList(),valuable=emptyList()))','val retained=BindingRefresh.sameLayout(p,pkg,b.width,b.height);val updated=BindingRefresh.update(p,pkg,b.width,b.height)')
rep(k,'saveCalibration(p,updated,ready,"Bağlandı: $pkg")','saveCalibration(p,updated,ready,if(retained)"Bağlantı yenilendi • Tanıtımlar korundu" else "Yeni oyun/ekran • Yeniden tanıtım gerekli")')
m=src/"MainActivity.kt"
for path in (m,d):rep(path,"1.0 RC26","1.0 RC27")
rep(m,"RC26: Bar okuma kapalı","RC27: Bar okuma kapalı")
rep(root/"app/build.gradle.kts",'versionCode = 35; versionName = "1.0-rc26"','versionCode = 36; versionName = "1.0-rc27"')
rep(root/"scripts/build-apk.sh","versionCode='35' versionName='1\\.0-rc26'","versionCode='36' versionName='1\\.0-rc27'")
rep(root/"tests/build_guard_test.py","v=35; min=30; target=35","v=36; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc26'","versionName='1.0-rc27'")
t=root/"tests/EngineTest.kt"
rep(t,'    test("calibration unchanged permitted",CalibrationWriteGuard.permits(valid,valid.name,valid.copy(),true))','''    test("calibration unchanged permitted",CalibrationWriteGuard.permits(valid,valid.name,valid.copy(),true))
    val savedBinding=valid.copy(autoIntervals=true,mode=Mode.MANUAL_R,barless=true)
    val refreshedBinding=BindingRefresh.update(savedBinding,savedBinding.pkg,savedBinding.width,savedBinding.height)
    test("same game and screen preserve complete profile",refreshedBinding==savedBinding)
    test("same game and screen keep action coordinates",refreshedBinding.actions==savedBinding.actions)
    test("repeated refresh is idempotent",BindingRefresh.update(refreshedBinding,savedBinding.pkg,savedBinding.width,savedBinding.height)==savedBinding)
    test("different game does not reuse gestures",BindingRefresh.update(savedBinding,"other.game",savedBinding.width,savedBinding.height).actions.all{!it.enabled && it.point==null && it.reference.isEmpty()})
    test("different resolution requires calibration",BindingRefresh.update(savedBinding,savedBinding.pkg,savedBinding.width+1,savedBinding.height).actions.all{!it.enabled && it.point==null && it.reference.isEmpty()})
    test("blank binding never matches",!BindingRefresh.sameLayout(savedBinding.copy(pkg=""),"",savedBinding.width,savedBinding.height))''')
print("RC27 preserves the full existing profile when rebinding the same game and screen dimensions")
