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
/** Separate held keys for movement and camera, no reliance on key repeat. */
class KeyboardChannels<T:Any> {
    data class Held<T>(val code:Int,val device:Int,val value:T)
    private val keys=linkedMapOf<String,Held<T>>()
    val active:Boolean get()=keys.isNotEmpty()
    fun begin(channel:String,code:Int,device:Int,value:T):Boolean {
        if(channel in keys)return false
        keys[channel]=Held(code,device,value)
        return true
    }
    fun get(channel:String)=keys[channel]?.value
    fun snapshot():Map<String,Held<T>> = keys.toMap()
    fun release(code:Int,device:Int){keys.entries.removeAll{it.value.code==code && it.value.device==device}}
    fun discard(channel:String,value:T){if(keys[channel]?.value===value)keys.remove(channel)}
    fun clear(){keys.clear()}
}
''')
k=src/"KnightService.kt"
rep(k,'    private val keyboardHold=KeyboardHold()','''    private data class KeyboardPointer(val path:Path,val x:Float,val y:Float,val valid:()->Boolean)
    private data class KeyboardStroke(val pointer:KeyboardPointer,val stroke:GestureDescription.StrokeDescription)
    private val keyboardHold=KeyboardChannels<KeyboardPointer>()
    private var keyboardMultiRunning=false''')
rep(k,'if(keyboardBusy || autoTouchBlocks() || event.repeatCount>0)return true','if((keyboardBusy && !(keyboardMultiRunning && (move || camera))) || autoTouchBlocks() || event.repeatCount>0)return true')
rep(k,'''                if(!keyboardHold.begin(code,deviceId))return true
                val endX=(pt.x*(saved.width-1)).toFloat()
                val endY=(pt.y*(saved.height-1)).toFloat()
                keyboardMoveHold(path,endX,endY,key,code,deviceId){''','''                val endX=(pt.x*(saved.width-1)).toFloat()
                val endY=(pt.y*(saved.height-1)).toFloat()
                val pointer=KeyboardPointer(path,endX,endY){''')
rep(k,'''                        overlayProblem(guard)==null
                }
                return true
            }
            val serial=++keyboardSerial''','''                        overlayProblem(guard)==null
                }
                if(keyboardHold.begin(if(move)"movement" else "camera",code,deviceId,pointer)){
                    if(!keyboardMultiRunning)keyboardMoveHold()
                }
                return true
            }
            val serial=++keyboardSerial''')
# Replace the old single-pointer pump, leaving all foreground/profile guards intact.
s=k.read_text()
a=s.index('    // Chain continued strokes:')
b=s.index('    private fun autoTouchControl():Button=',a)
s=s[:a]+'''    // A single gesture packet owns both pointers. Every previously held
    // pointer is explicitly continued or released, including when a second
    // pointer joins. Never dispatch independent overlapping gesture packets.
    private fun keyboardMoveHold(){
        if(keyboardBusy || keyboardMultiRunning || !keyboardHold.active)return
        val serial=++keyboardSerial
        keyboardMultiRunning=true
        keyboardBusy=true
        fun finish(message:String){
            if(keyboardSerial!=serial)return
            keyboardSerial++
            keyboardHold.clear()
            keyboardMultiRunning=false
            keyboardBusy=false
            if(keyboardWanted)say(message)
        }
        fun stationary(p:KeyboardPointer)=Path().apply{moveTo(p.x,p.y)}
        fun release(strokes:Map<String,KeyboardStroke>){
            if(strokes.isEmpty())return
            runCatching{
                val builder=GestureDescription.Builder()
                for(v in strokes.values)builder.addStroke(v.stroke.continueStroke(stationary(v.pointer),0,1L,false))
                dispatchGesture(builder.build(),null,h)
            }
        }
        fun send(previous:Map<String,KeyboardStroke>){
            if(keyboardSerial!=serial)return
            for((channel,held) in keyboardHold.snapshot()){
                if(!runCatching{held.value.valid()}.getOrDefault(false))keyboardHold.discard(channel,held.value)
            }
            val wanted=keyboardHold.snapshot()
            if(previous.isEmpty() && wanted.isEmpty()){
                finish("Klavye • hareket durdu")
                return
            }
            val builder=GestureDescription.Builder()
            val next=linkedMapOf<String,KeyboardStroke>()
            try{
                for((channel,old) in previous){
                    val keep=wanted[channel]?.value===old.pointer
                    val continued=old.stroke.continueStroke(stationary(old.pointer),0,if(keep)80L else 1L,keep)
                    builder.addStroke(continued)
                    if(keep)next[channel]=KeyboardStroke(old.pointer,continued)
                }
                for((channel,held) in wanted){
                    if(channel in previous)continue
                    val stroke=GestureDescription.StrokeDescription(held.value.path,0,80L,true)
                    builder.addStroke(stroke)
                    next[channel]=KeyboardStroke(held.value,stroke)
                }
                val watchdog=Runnable{
                    if(keyboardSerial==serial){
                        release(next)
                        finish("Klavye • hareket zaman aşımı")
                    }
                }
                h.postDelayed(watchdog,1000L)
                val accepted=dispatchGesture(builder.build(),object:GestureResultCallback(){
                    override fun onCompleted(g:GestureDescription){
                        h.removeCallbacks(watchdog)
                        if(keyboardSerial==serial)send(next)
                    }
                    override fun onCancelled(g:GestureDescription){
                        h.removeCallbacks(watchdog)
                        finish("Klavye • hareket kesildi")
                    }
                },h)
                if(!accepted){h.removeCallbacks(watchdog);release(previous);finish("Klavye • hareket reddedildi")}
            }catch(_:Exception){
                release(previous)
                finish("Klavye • hareket başarısız")
            }
        }
        say("Klavye • çift dokunma hazır")
        send(emptyMap())
    }

'''+s[b:]
k.write_text(s)
# The existing general exception handler must not clear the in-flight busy flag
# while a multi-pointer packet is still completing; its callback releases it.
rep(k,'''            keyboardHold.clear()
            keyboardBusy=false
            say("Klavye • işlem başarısız")''','''            keyboardHold.clear()
            if(!keyboardMultiRunning)keyboardBusy=false
            say("Klavye • işlem başarısız")''')
m=src/"MainActivity.kt"
rep(m,'Klavye RC50:','Klavye RC51:')
rep(m,'Aynı anda tek yön ve tek dokunma desteklenir.','WASD ve kamera okları aynı anda iki ayrı dokunuş olarak çalışır. Her kontrol için aynı anda tek yön desteklenir; basılı hareket sırasında skill/pot tuşları ayrı gönderilmez.')
rep(m,'RC50: Bar okuma kapalı','RC51: Bar okuma kapalı')
rep(m,'RC50 Asas Turbo:','RC51 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC50","1.0 RC51")
rep(root/"app/build.gradle.kts",'versionCode = 59; versionName = "1.0-rc50"','versionCode = 60; versionName = "1.0-rc51"')
rep(root/"scripts/build-apk.sh","versionCode='59' versionName='1\\.0-rc50'","versionCode='60' versionName='1\\.0-rc51'")
rep(root/"tests/build_guard_test.py","v=59; min=30; target=35","v=60; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc50'","versionName='1.0-rc51'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val channels=KeyboardChannels<String>()
    test("RC51 independent movement and camera DOWN",channels.begin("movement",51,7,"W") && channels.begin("camera",22,7,"RIGHT"))
    test("RC51 both channels retained",channels.snapshot().size==2 && channels.get("movement")=="W" && channels.get("camera")=="RIGHT")
    test("RC51 duplicate movement not replace held direction",!channels.begin("movement",29,7,"A"))
    channels.release(22,7)
    test("RC51 camera UP preserves movement",channels.get("camera")==null && channels.get("movement")=="W")
    test("RC51 camera rejoin",channels.begin("camera",21,7,"LEFT"))
    channels.release(51,8)
    test("RC51 other device UP ignored",channels.snapshot().size==2)
    channels.release(51,7)
    test("RC51 movement UP preserves camera",channels.get("movement")==null && channels.get("camera")=="LEFT")
    channels.clear()
    test("RC51 stop clears both channels",!channels.active)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC51 synchronized two-pointer WASD and camera gesture stream with independent key release")
