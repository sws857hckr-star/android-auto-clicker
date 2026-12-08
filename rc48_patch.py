from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
with e.open("a") as f:
    f.write('''
/** Physical key DOWN/UP state, independent of keyboard repeat timing. */
class KeyboardHold {
    private var key:Int?=null
    private var device:Int?=null
    val active:Boolean get()=key!=null
    fun begin(code:Int,id:Int):Boolean {
        if(active)return false
        key=code;device=id
        return true
    }
    fun matches(code:Int,id:Int)=key==code && device==id
    fun release(code:Int,id:Int){if(matches(code,id))clear()}
    fun clear(){key=null;device=null}
}
''')
k=src/"KnightService.kt"
rep(k,'    private var keyboardBusy=false','    private var keyboardBusy=false\n    private val keyboardHold=KeyboardHold()')
rep(k,'if(event.action==android.view.KeyEvent.ACTION_UP)return keyboardConsumed.remove(code)','''if(event.action==android.view.KeyEvent.ACTION_UP){
            keyboardHold.release(code,event.deviceId)
            return keyboardConsumed.remove(code)
        }''')
rep(k,'if(keyboardBusy || autoTouchBlocks() || (event.repeatCount>0 && !move))return true','if(keyboardBusy || autoTouchBlocks() || event.repeatCount>0)return true')
rep(k,'''            val serial=++keyboardSerial
            keyboardBusy=true''','''            if(move){
                val deviceId=event.deviceId
                if(!keyboardHold.begin(code,deviceId))return true
                val endX=(pt.x*(saved.width-1)).toFloat()
                val endY=(pt.y*(saved.height-1)).toFloat()
                keyboardMoveHold(path,endX,endY,key,code,deviceId){
                    val currentMetrics=android.util.DisplayMetrics()
                    @Suppress("DEPRECATION")
                    wm.defaultDisplay.getRealMetrics(currentMetrics)
                    keyboardWanted && !running && !testing && !busy &&
                        picker==null && dialog==null && !autoTouchBlocks() &&
                        screenAvailable() && activePackage()==saved.pkg &&
                        revision.matches(store.revision()) &&
                        currentMetrics.widthPixels==saved.width && currentMetrics.heightPixels==saved.height &&
                        android.view.InputDevice.getDevice(deviceId)!=null &&
                        rootInActiveWindow?.findFocus(android.view.accessibility.AccessibilityNodeInfo.FOCUS_INPUT)?.isEditable!=true &&
                        overlayProblem(guard)==null
                }
                return true
            }
            val serial=++keyboardSerial
            keyboardBusy=true''')
rep(k,'    private fun autoTouchControl():Button=','''    // Chain continued strokes: Android keeps the same finger down between
    // segments. A physical key-up ends the chain, not a keyboard repeat event.
    private fun keyboardMoveHold(initial:Path,x:Float,y:Float,key:String,code:Int,deviceId:Int,valid:()->Boolean){
        val serial=++keyboardSerial
        keyboardBusy=true
        fun finish(message:String){
            if(keyboardSerial!=serial)return
            keyboardSerial++
            keyboardHold.clear()
            keyboardBusy=false
            if(keyboardWanted)say(message)
        }
        fun stationary()=Path().apply{moveTo(x,y)}
        fun send(stroke:GestureDescription.StrokeDescription){
            if(keyboardSerial!=serial)return
            val watchdog=Runnable{
                if(keyboardSerial==serial){
                    // Release the existing pointer only; do not inject another press.
                    if(stroke.willContinue())runCatching{
                        dispatchGesture(GestureDescription.Builder().addStroke(
                            stroke.continueStroke(stationary(),0,1L,false)).build(),null,h)
                    }
                    finish("Klavye $key • hareket zaman aşımı")
                }
            }
            try{
                h.postDelayed(watchdog,1000L)
                val accepted=dispatchGesture(GestureDescription.Builder().addStroke(stroke).build(),object:GestureResultCallback(){
                    override fun onCompleted(g:GestureDescription){
                        h.removeCallbacks(watchdog)
                        if(keyboardSerial!=serial)return
                        if(!stroke.willContinue()){
                            finish("Klavye $key • hareket durdu")
                            return
                        }
                        val hold=keyboardHold.matches(code,deviceId) && runCatching{valid()}.getOrDefault(false)
                        if(!hold)keyboardHold.clear()
                        try{
                            send(stroke.continueStroke(stationary(),0,if(hold)80L else 1L,hold))
                        }catch(_:Exception){finish("Klavye $key • hareket kesildi")}
                    }
                    override fun onCancelled(g:GestureDescription){
                        h.removeCallbacks(watchdog)
                        finish("Klavye $key • hareket kesildi")
                    }
                },h)
                if(!accepted){h.removeCallbacks(watchdog);finish("Klavye $key • hareket reddedildi")}
            }catch(_:Exception){
                h.removeCallbacks(watchdog)
                finish("Klavye $key • hareket başarısız")
            }
        }
        say("Klavye $key • basılı hareket")
        send(GestureDescription.StrokeDescription(initial,0,80L,true))
    }

    private fun autoTouchControl():Button=''')
rep(k,'if(running || testing || busy || fastGesture || keyboardBusy){toast("Önce Durdur");return@btn}','''if(running || testing || busy || fastGesture || (keyboardBusy && !keyboardHold.active)){toast("Önce Durdur");return@btn}
        keyboardHold.clear()''')
rep(k,'running=false;testing=false;token++;h.removeCallbacks(tick);','keyboardHold.clear();running=false;testing=false;token++;h.removeCallbacks(tick);')
rep(k,'''        }catch(_:Exception){
            keyboardBusy=false
            say("Klavye • işlem başarısız")''','''        }catch(_:Exception){
            keyboardHold.clear()
            keyboardBusy=false
            say("Klavye • işlem başarısız")''')
m=src/"MainActivity.kt"
rep(m,'Klavye RC47:','Klavye RC48:')
rep(m,'Basılı yön tuşu klavye tekrarına göre kısa kaydırmalar yapar.','Yön tuşu basılıyken joystick aynı yönde tutulur; tuş bırakılınca durur. Aynı anda tek yön ve tek dokunma desteklenir.')
rep(m,'RC47: Bar okuma kapalı','RC48: Bar okuma kapalı')
rep(m,'RC47 Asas Turbo:','RC48 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC47","1.0 RC48")
rep(root/"app/build.gradle.kts",'versionCode = 56; versionName = "1.0-rc47"','versionCode = 57; versionName = "1.0-rc48"')
rep(root/"scripts/build-apk.sh","versionCode='56' versionName='1\\.0-rc47'","versionCode='57' versionName='1\\.0-rc48'")
rep(root/"tests/build_guard_test.py","v=56; min=30; target=35","v=57; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc47'","versionName='1.0-rc48'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val keyHold=KeyboardHold()
    test("RC48 hold initially inactive",!keyHold.active)
    test("RC48 DOWN starts hold",keyHold.begin(51,7) && keyHold.matches(51,7))
    test("RC48 repeat cannot restart hold",!keyHold.begin(51,7) && keyHold.active)
    test("RC48 second direction cannot interrupt hold",!keyHold.begin(29,7) && keyHold.matches(51,7))
    keyHold.release(29,7)
    test("RC48 unrelated UP preserves hold",keyHold.active)
    keyHold.release(51,8)
    test("RC48 other device UP preserves hold",keyHold.active)
    keyHold.release(51,7)
    test("RC48 matching UP stops hold",!keyHold.active)
    test("RC48 direction can restart after release",keyHold.begin(29,7))
    keyHold.clear()
    test("RC48 stop clears hold",!keyHold.active)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC48 continuous WASD via Android continued strokes and key-up release; RC47 combat/mapping retained")
