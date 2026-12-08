from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
xml=root/"app/src/main/res/xml/accessibility.xml"
rep(xml,' android:canRequestTouchExplorationMode="true"',' android:canRequestTouchExplorationMode="true"\n android:canRequestFilterKeyEvents="true"')
e=src/"Engine.kt"
with e.open("a") as f:
    f.write('''
/** Manual keyboard bindings use the saved profile, independently of its auto mode. */
object KeyboardMap {
    val actionKeys=listOf("1","2","3","4","5","6","R","Z","Q","E")
    val movementKeys=setOf("W","A","S","D")
    fun calibrated(a:Action)=a.point?.valid()==true && a.reference.size==81
    fun available(p:Profile)=p.actions.filter{!RogueMove.isMovement(it.kind) && calibrated(it)}
    fun action(p:Profile,key:String,custom:String?=null):Action? {
        if(key !in actionKeys)return null
        val a=available(p)
        if(custom!=null)return a.singleOrNull{it.id==custom}
        val skills=a.filter{it.kind==Kind.SKILL}.sortedWith(compareBy<Action>{it.priority}.thenBy{it.id})
        return when(key){
            "R"->a.firstOrNull{it.kind==Kind.ATTACK}
            "Z"->a.firstOrNull{it.kind==Kind.TARGET}
            "Q"->a.firstOrNull{it.kind==Kind.HP}
            "E"->a.firstOrNull{it.kind==Kind.MP}
            else->skills.getOrNull((key.toIntOrNull()?:0)-1)
        }
    }
    fun center(p:Profile)=p.actions.singleOrNull{it.kind==Kind.MOVE_CENTER && calibrated(it)}?.point
    fun movement(p:Profile,key:String):Point? {
        if(p.width<2 || p.height<2 || key !in movementKeys)return null
        val c=center(p)?:return null
        val up=p.actions.singleOrNull{it.kind==Kind.MOVE_FORWARD && calibrated(it)}?.point?:return null
        val down=p.actions.singleOrNull{it.kind==Kind.MOVE_BACK && calibrated(it)}?.point?:return null
        if(up.y>=c.y || down.y<=c.y)return null
        val dx=minOf(c.y-up.y,down.y-c.y)*(p.height-1).toDouble()/(p.width-1).toDouble()
        val pt=when(key){"W"->up;"S"->down;"A"->Point(c.x-dx,c.y);else->Point(c.x+dx,c.y)}
        return pt.takeIf{it.valid() && it!=c}
    }
}
''')
k=src/"KnightService.kt"
rep(k,'    private var autoTouchWanted=true','''    private var keyboardWanted=false
    private var keyboardBusy=false
    private var keyboardSerial=0L
    private val keyboardConsumed=mutableSetOf<Int>()
    private var keyboardButton:Button?=null
    private var autoTouchWanted=true''')
rep(k,'    private fun autoTouchControl():Button=','''    private fun keyboardControl():Button=btn(if(keyboardWanted)"Klavye: AÇIK" else "Klavye: KAPALI"){
        if(running || testing || busy || fastGesture || keyboardBusy){toast("Önce Durdur");return@btn}
        val info=serviceInfo
        val flag=android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_FILTER_KEY_EVENTS
        keyboardWanted=!keyboardWanted
        info.flags=if(keyboardWanted)info.flags or flag else info.flags and flag.inv()
        serviceInfo=info
        keyboardButton?.text=if(keyboardWanted)"Klavye: AÇIK" else "Klavye: KAPALI"
        say(if(keyboardWanted)"Klavye hazır • F combo • WASD hareket" else "Klavye kapalı")
    }.also{keyboardButton=it}

    override fun onKeyEvent(event:android.view.KeyEvent):Boolean{
        val code=event.keyCode
        if(event.action==android.view.KeyEvent.ACTION_UP)return keyboardConsumed.remove(code)
        if(event.action!=android.view.KeyEvent.ACTION_DOWN || !keyboardWanted)return false
        if(code in keyboardConsumed && event.repeatCount==0)keyboardConsumed.remove(code)
        if(event.isCtrlPressed || event.isAltPressed || event.isMetaPressed || event.isShiftPressed)return code in keyboardConsumed
        val key=android.view.KeyEvent.keyCodeToString(code).removePrefix("KEYCODE_")
        if(key!="F" && key !in KeyboardMap.actionKeys && key !in KeyboardMap.movementKeys)return false
        return try{
            val revision=store.revision()
            val saved=store.load(revision.selected)
            // Only the bound foreground game; never intercept text input.
            val editable=rootInActiveWindow?.findFocus(android.view.accessibility.AccessibilityNodeInfo.FOCUS_INPUT)?.isEditable==true
            if(saved.pkg.isBlank() || !screenAvailable() || activePackage()!=saved.pkg || editable)return code in keyboardConsumed
            if(key=="F"){
                keyboardConsumed.add(code)
                if(event.repeatCount==0 && !keyboardBusy && !testing && !busy){
                    if(running)stop("Klavye F • Durduruldu") else start()
                }
                return true
            }
            // Manual keys and automatic injection must not overlap.
            if(running || testing || busy || fastGesture || picker!=null || dialog!=null)return code in keyboardConsumed
            val move=key in KeyboardMap.movementKeys
            val custom=getSharedPreferences("keyboard_bindings",Context.MODE_PRIVATE).getString("${revision.selected}:$key",null)
            val a=if(move)null else KeyboardMap.action(saved,key,custom)
            val pt=if(move)KeyboardMap.movement(saved,key) else a?.point
            val center=if(move)KeyboardMap.center(saved) else null
            if(pt==null || (move && center==null)){
                keyboardConsumed.add(code)
                if(event.repeatCount==0)say("Klavye $key • tuş/joystick tanıtılmalı")
                return true
            }
            keyboardConsumed.add(code)
            if(keyboardBusy || autoTouchBlocks() || (event.repeatCount>0 && !move))return true
            foreground=RuntimeGuard.startForeground(saved.pkg,activePackage(),screenAvailable(),foreground)
            if(!gameActive(saved) || !revision.matches(store.revision()))return true
            val metrics=android.util.DisplayMetrics()
            @Suppress("DEPRECATION")
            wm.defaultDisplay.getRealMetrics(metrics)
            if(metrics.widthPixels!=saved.width || metrics.heightPixels!=saved.height){say("Klavye • ekran ölçüsü değişti");return true}
            // Reuse the existing overlay path guard for the actual point or swipe.
            val guardActions=if(move)listOf(
                Action("keyboard_center","Joystick merkez",Kind.MOVE_CENTER,enabled=true,timed=true,point=center),
                Action("keyboard_move","Klavye $key",Kind.MOVE_FORWARD,enabled=true,timed=true,point=pt)
            ) else listOf(a!!.copy(enabled=true))
            val guard=saved.copy(mode=if(move)Mode.ROGUE_MOVE else Mode.CUSTOM,actions=guardActions,
                hp=null,mp=null,targetMarker=null,buffMarker=null,autoTarget=false,textConfig=TextConfig(),signals=emptyMap())
            overlayProblem(guard)?.let{say(it);return true}
            val path=Path().apply{
                if(center!=null)moveTo((center.x*(saved.width-1)).toFloat(),(center.y*(saved.height-1)).toFloat())
                else moveTo((pt.x*(saved.width-1)).toFloat(),(pt.y*(saved.height-1)).toFloat())
                if(center!=null)lineTo((pt.x*(saved.width-1)).toFloat(),(pt.y*(saved.height-1)).toFloat())
            }
            val serial=++keyboardSerial
            keyboardBusy=true
            val watchdog=Runnable{if(keyboardSerial==serial){keyboardBusy=false;say("Klavye • dokunuş zaman aşımı")}}
            h.postDelayed(watchdog,1000L)
            val accepted=dispatchGesture(GestureDescription.Builder().addStroke(
                GestureDescription.StrokeDescription(path,0,if(move)160L else 35L)).build(),object:GestureResultCallback(){
                override fun onCompleted(g:GestureDescription){h.removeCallbacks(watchdog);if(keyboardSerial==serial){keyboardBusy=false;if(keyboardWanted)say("Klavye $key • "+(a?.name?:"Hareket"))}}
                override fun onCancelled(g:GestureDescription){h.removeCallbacks(watchdog);if(keyboardSerial==serial){keyboardBusy=false;if(keyboardWanted)say("Klavye $key • dokunuş kesildi")}}
            },h)
            if(!accepted){h.removeCallbacks(watchdog);keyboardBusy=false;say("Klavye • dokunuş reddedildi")}
            true
        }catch(_:Exception){
            keyboardBusy=false
            say("Klavye • işlem başarısız")
            code in keyboardConsumed
        }
    }

    private fun autoTouchControl():Button=''')
# Insert separate control in expanded panel; do not change existing automatic controls.
rep(k,'            l.addView(autoTouchControl())','            l.addView(autoTouchControl())\n            l.addView(keyboardControl())')
rep(k,'autoTouchButton=null}','autoTouchButton=null;keyboardButton=null}')
rep(k,'if(testing || busy || fastGesture || picker!=null || dialog!=null){blockStart','if(testing || busy || fastGesture || keyboardBusy || picker!=null || dialog!=null){blockStart')
m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Mod seç")','''        root.addView(button("Klavye: joystick noktalarını ekle"){
            val p=store.load()
            store.save(RogueMove.addControls(p).copy(mode=p.mode));render()
        })
        root.addView(button("Klavye: tuş eşleştirme"){
            val keys=KeyboardMap.actionKeys
            val prefs=getSharedPreferences("keyboard_bindings",android.content.Context.MODE_PRIVATE)
            val prefix="${store.revision().selected}:"
            val p=store.load()
            val names=keys.map{key->"$key — "+(KeyboardMap.action(p,key,prefs.getString(prefix+key,null))?.name?:"Tanıtılmadı")}.toTypedArray()
            android.app.AlertDialog.Builder(this).setTitle("Klavye tuşları").setItems(names){_,i->
                val key=keys[i]
                val actions=KeyboardMap.available(p)
                val choices=(listOf("Varsayılan","Devre dışı")+actions.map{it.name}).toTypedArray()
                android.app.AlertDialog.Builder(this).setTitle("$key tuşu").setItems(choices){_,j->
                    val edit=prefs.edit()
                    if(j==0)edit.remove(prefix+key)
                    else edit.putString(prefix+key,if(j==1)"" else actions[j-2].id)
                    edit.apply()
                }.show()
            }.show()
        })
        root.addView(text("Klavye RC46: oyuna bağlı profilde geniş panelden Klavye AÇIK seç. 1–6 skill öncelik sırası, R saldırı, Z hedef, Q HP, E MP. Eşleştirmeler değiştirilebilir. WASD için joystick merkez/ileri/geri tanıt; A/D piksel mesafesinden hesaplanır. Basılı yön tuşu klavye tekrarına göre kısa kaydırmalar yapar. F combo başlat/durdur; combo sırasında diğer klavye dokunuşları gönderilmez. Sohbette klavyeyi kapat. Sistem erişilebilirlik iznini yeniden açmayı gerektirebilir.",13f))
        root.addView(button("Mod seç")''')
rep(m,'RC45: Bar okuma kapalı','RC46: Bar okuma kapalı')
rep(m,'RC45 Asas Turbo:','RC46 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC45","1.0 RC46")
rep(root/"app/build.gradle.kts",'versionCode = 54; versionName = "1.0-rc45"','versionCode = 55; versionName = "1.0-rc46"')
rep(root/"scripts/build-apk.sh","versionCode='54' versionName='1\\.0-rc45'","versionCode='55' versionName='1\\.0-rc46'")
rep(root/"tests/build_guard_test.py","v=54; min=30; target=35","v=55; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc45'","versionName='1.0-rc46'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    test("RC46 keyboard default R",KeyboardMap.action(wpSaved,"R")?.id==warriorR.id)
    test("RC46 keyboard default Q",KeyboardMap.action(wpSaved,"Q")?.id==wpHp.id)
    test("RC46 keyboard default E",KeyboardMap.action(wpSaved,"E")?.id==wpMp.id)
    test("RC46 keyboard custom binding",KeyboardMap.action(wpSaved,"1",wpMp.id)?.id==wpMp.id)
    test("RC46 keyboard disabled key",KeyboardMap.action(wpSaved,"1","")==null)
    test("RC46 keyboard unknown binding",KeyboardMap.action(wpSaved,"R","missing")==null)
    test("RC46 keyboard invalid point rejected",KeyboardMap.action(wpSaved.copy(actions=listOf(warriorR.copy(point=null))),"R")==null)
    test("RC46 keyboard W/S use calibrated points",KeyboardMap.movement(rmSaved,"W")==rmForward.point && KeyboardMap.movement(rmSaved,"S")==rmBack.point)
    test("RC46 keyboard horizontal directions",KeyboardMap.movement(rmSaved,"A")!!.x<rmCenter.point!!.x && KeyboardMap.movement(rmSaved,"D")!!.x>rmCenter.point!!.x)
    test("RC46 keyboard missing joystick rejected",KeyboardMap.movement(wpSaved,"W")==null)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC46 manual hardware keyboard mapping, explicit opt-in, calibrated WASD, F toggle; RC45 auto retained")
