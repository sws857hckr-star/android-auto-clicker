from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'MOVE_BACK, CAMERA_LEFT, CAMERA_RIGHT }','MOVE_BACK, CAMERA_LEFT, CAMERA_RIGHT, CAMERA_CENTER }')
rep(e,'Kind.MOVE_BACK,Kind.CAMERA_LEFT,Kind.CAMERA_RIGHT)','Kind.MOVE_BACK,Kind.CAMERA_LEFT,Kind.CAMERA_RIGHT,Kind.CAMERA_CENTER)')
rep(e,'val defs=listOf(Action("camera_left","Kamera sol ok",Kind.CAMERA_LEFT,enabled=true,timed=true),','''val defs=listOf(Action("camera_center","Kamera merkez",Kind.CAMERA_CENTER,enabled=true,timed=true),
            Action("camera_left","Kamera sol ok",Kind.CAMERA_LEFT,enabled=true,timed=true),''')
rep(e,'    fun camera(p:Profile,key:String):Action? {','''    fun cameraCenter(p:Profile)=p.actions.singleOrNull{it.kind==Kind.CAMERA_CENTER && calibrated(it)}?.point
    fun camera(p:Profile,key:String):Action? {''')
rep(e,'        return p.actions.singleOrNull{it.kind==kind && calibrated(it)}','''        if(p.width<2 || p.height<2)return null
        val center=cameraCenter(p)?:return null
        val a=p.actions.singleOrNull{it.kind==kind && calibrated(it)}?:return null
        val pt=a.point?:return null
        val correctSide=if(kind==Kind.CAMERA_LEFT)pt.x<center.x else pt.x>center.x
        val distinct=kotlin.math.round(pt.x*(p.width-1))!=kotlin.math.round(center.x*(p.width-1))
        return a.takeIf{correctSide && distinct}''')
k=src/"KnightService.kt"
rep(k,'val center=if(move)KeyboardMap.center(saved) else null','val center=if(move)KeyboardMap.center(saved) else if(camera)KeyboardMap.cameraCenter(saved) else null')
rep(k,'if(pt==null || (move && center==null))','if(pt==null || ((move || camera) && center==null))')
rep(k,'if(event.repeatCount==0)say("Klavye $key • tuş/joystick tanıtılmalı")','if(event.repeatCount==0)say(if(camera)"Kamera • merkez ve ilgili yön tanıtılmalı" else "Klavye $key • tuş/joystick tanıtılmalı")')
rep(k,'val guardActions=if(move)listOf(','val guardActions=if(move || camera)listOf(')
rep(k,'mode=if(move)Mode.ROGUE_MOVE else Mode.CUSTOM','mode=if(move || camera)Mode.ROGUE_MOVE else Mode.CUSTOM')
m=src/"MainActivity.kt"
rep(m,'Klavye RC49:','Klavye RC50:')
rep(m,'Kamera için iki ayrı nokta tanıt: Kamera sol ok ve Kamera sağ ok. Fiziksel sol/sağ ok tuşu basılıyken ilgili kamera noktası tutulur.','Kamera için üç ayrı nokta tanıt: Kamera merkez, Kamera sol ok, Kamera sağ ok. Fiziksel sol/sağ ok tuşu merkezden ilgili yöne kaydırır ve basılıyken tutar.')
rep(m,'RC49: Bar okuma kapalı','RC50: Bar okuma kapalı')
rep(m,'RC49 Asas Turbo:','RC50 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC49","1.0 RC50")
rep(root/"app/build.gradle.kts",'versionCode = 58; versionName = "1.0-rc49"','versionCode = 59; versionName = "1.0-rc50"')
rep(root/"scripts/build-apk.sh","versionCode='58' versionName='1\\.0-rc49'","versionCode='59' versionName='1\\.0-rc50'")
rep(root/"tests/build_guard_test.py","v=58; min=30; target=35","v=59; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc49'","versionName='1.0-rc50'")
t=root/"tests/EngineTest.kt"
rep(t,'test("RC49 camera adds only two points without changing mode",camAdded.actions.size==rmSaved.actions.size+2 && camAdded.mode==rmSaved.mode)','test("RC50 camera adds three points without changing mode",camAdded.actions.size==rmSaved.actions.size+3 && camAdded.mode==rmSaved.mode)')
rep(t,'Kind.CAMERA_LEFT->it.copy(point=Point(.8,.2),reference=List(81){i->i})','''Kind.CAMERA_CENTER->it.copy(point=Point(.85,.2),reference=List(81){i->i})
            Kind.CAMERA_LEFT->it.copy(point=Point(.8,.2),reference=List(81){i->i})''')
rep(t,'test("RC49 camera not in combat modes",Mode.values().none{it.allows(Kind.CAMERA_LEFT)||it.allows(Kind.CAMERA_RIGHT)})','test("RC50 camera not in combat modes",Mode.values().none{it.allows(Kind.CAMERA_LEFT)||it.allows(Kind.CAMERA_RIGHT)||it.allows(Kind.CAMERA_CENTER)})')
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    test("RC50 separate camera center",KeyboardMap.cameraCenter(camReady)==Point(.85,.2) && KeyboardMap.center(camReady)==rmCenter.point)
    val oldCam=camReady.copy(actions=camReady.actions.filter{it.kind!=Kind.CAMERA_CENTER})
    test("RC50 migration keeps prior camera coordinates",KeyboardMap.addCamera(oldCam).actions.filter{it.kind!=Kind.CAMERA_CENTER}==oldCam.actions)
    test("RC50 missing center blocks both arrows",KeyboardMap.camera(oldCam,"DPAD_LEFT")==null && KeyboardMap.camera(oldCam,"DPAD_RIGHT")==null)
    val badCam=camReady.copy(actions=camReady.actions.map{if(it.kind==Kind.CAMERA_LEFT)it.copy(point=Point(.9,.2)) else it})
    test("RC50 rejects wrong direction",KeyboardMap.camera(badCam,"DPAD_LEFT")==null)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC50 camera center plus left/right continued swipes, existing camera coordinates and combat retained")
