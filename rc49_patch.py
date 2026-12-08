from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'enum class Kind { SKILL, HP, MP, BUFF, ATTACK, TARGET, LOOT, MOVE_CENTER, MOVE_FORWARD, MOVE_BACK }','enum class Kind { SKILL, HP, MP, BUFF, ATTACK, TARGET, LOOT, MOVE_CENTER, MOVE_FORWARD, MOVE_BACK, CAMERA_LEFT, CAMERA_RIGHT }')
rep(e,'fun isMovement(k:Kind)=k in setOf(Kind.MOVE_CENTER,Kind.MOVE_FORWARD,Kind.MOVE_BACK)','fun isMovement(k:Kind)=k in setOf(Kind.MOVE_CENTER,Kind.MOVE_FORWARD,Kind.MOVE_BACK,Kind.CAMERA_LEFT,Kind.CAMERA_RIGHT)')
rep(e,'    val movementKeys=setOf("W","A","S","D")','''    val movementKeys=setOf("W","A","S","D")
    val cameraKeys=setOf("DPAD_LEFT","DPAD_RIGHT")
    fun addCamera(p:Profile):Profile {
        val defs=listOf(Action("camera_left","Kamera sol ok",Kind.CAMERA_LEFT,enabled=true,timed=true),
            Action("camera_right","Kamera sağ ok",Kind.CAMERA_RIGHT,enabled=true,timed=true))
        return p.copy(actions=p.actions+defs.filter{d->p.actions.none{it.id==d.id}})
    }
    fun camera(p:Profile,key:String):Action? {
        val kind=when(key){
            "DPAD_LEFT"->Kind.CAMERA_LEFT
            "DPAD_RIGHT"->Kind.CAMERA_RIGHT
            else->return null
        }
        return p.actions.singleOrNull{it.kind==kind && calibrated(it)}
    }''')
k=src/"KnightService.kt"
rep(k,'if(key!="F" && key !in KeyboardMap.actionKeys && key !in KeyboardMap.movementKeys)return false','if(key!="F" && key !in KeyboardMap.actionKeys && key !in KeyboardMap.movementKeys && key !in KeyboardMap.cameraKeys)return false')
rep(k,'            val move=key in KeyboardMap.movementKeys','            val move=key in KeyboardMap.movementKeys\n            val camera=key in KeyboardMap.cameraKeys')
rep(k,'val a=if(move)null else KeyboardMap.action(saved,key,custom)','val a=if(move)null else if(camera)KeyboardMap.camera(saved,key) else KeyboardMap.action(saved,key,custom)')
rep(k,') else listOf(a!!.copy(enabled=true))',') else listOf(a!!.copy(enabled=true,kind=if(camera)Kind.ATTACK else a.kind))')
rep(k,'''            if(move){
                val deviceId=event.deviceId''','''            if(move || camera){
                val deviceId=event.deviceId''')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Klavye: tuş eşleştirme")','''        root.addView(button("Klavye: kamera noktalarını ekle"){
            store.save(KeyboardMap.addCamera(store.load()));render()
        })
        root.addView(button("Klavye: tuş eşleştirme")''')
rep(m,'Klavye RC48:','Klavye RC49:')
rep(m,'Aynı anda tek yön ve tek dokunma desteklenir.','Kamera için iki ayrı nokta tanıt: Kamera sol ok ve Kamera sağ ok. Fiziksel sol/sağ ok tuşu basılıyken ilgili kamera noktası tutulur. Aynı anda tek yön ve tek dokunma desteklenir.')
rep(m,'RC48: Bar okuma kapalı','RC49: Bar okuma kapalı')
rep(m,'RC48 Asas Turbo:','RC49 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC48","1.0 RC49")
rep(root/"app/build.gradle.kts",'versionCode = 57; versionName = "1.0-rc48"','versionCode = 58; versionName = "1.0-rc49"')
rep(root/"scripts/build-apk.sh","versionCode='57' versionName='1\\.0-rc48'","versionCode='58' versionName='1\\.0-rc49'")
rep(root/"tests/build_guard_test.py","v=57; min=30; target=35","v=58; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc48'","versionName='1.0-rc49'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val camAdded=KeyboardMap.addCamera(rmSaved)
    test("RC49 camera adds only two points without changing mode",camAdded.actions.size==rmSaved.actions.size+2 && camAdded.mode==rmSaved.mode)
    test("RC49 camera controls idempotent",KeyboardMap.addCamera(camAdded)==camAdded)
    test("RC49 camera requires calibration",KeyboardMap.camera(camAdded,"DPAD_LEFT")==null)
    val camReady=camAdded.copy(actions=camAdded.actions.map{
        when(it.kind){
            Kind.CAMERA_LEFT->it.copy(point=Point(.8,.2),reference=List(81){i->i})
            Kind.CAMERA_RIGHT->it.copy(point=Point(.9,.2),reference=List(81){i->i})
            else->it
        }
    })
    test("RC49 left and right arrow distinct",KeyboardMap.camera(camReady,"DPAD_LEFT")?.point==Point(.8,.2) && KeyboardMap.camera(camReady,"DPAD_RIGHT")?.point==Point(.9,.2))
    test("RC49 camera not in combat modes",Mode.values().none{it.allows(Kind.CAMERA_LEFT)||it.allows(Kind.CAMERA_RIGHT)})
    test("RC49 camera does not change Rogue combo",RogueMove.sequence(camReady)==RogueMove.sequence(rmSaved))
    test("RC49 camera does not change WASD",KeyboardMap.movement(camReady,"W")==KeyboardMap.movement(rmSaved,"W"))
    test("RC49 camera excluded from regular skill bindings",KeyboardMap.available(camReady)==KeyboardMap.available(rmSaved))
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC49 calibrated horizontal camera arrows, held with existing keyboard hold mechanism; combat untouched")
