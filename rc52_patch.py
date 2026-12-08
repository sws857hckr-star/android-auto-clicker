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
/** Bounded FIFO for discrete physical key-down taps. Old inputs never replay. */
class KeyboardTapQueue<T:Any>(private val capacity:Int=32,private val maxAgeMs:Long=600L) {
    private data class Entry<T>(val value:T,val at:Long)
    private val items=java.util.ArrayDeque<Entry<T>>()
    val active:Boolean get()=items.isNotEmpty()
    fun offer(value:T,now:Long):Boolean {
        expire(now)
        if(items.size>=capacity)return false
        items.addLast(Entry(value,now))
        return true
    }
    private fun expire(now:Long){
        while(items.isNotEmpty() && now-items.first.at>maxAgeMs)items.removeFirst()
    }
    fun poll(now:Long):T? {
        expire(now)
        return items.pollFirst()?.value
    }
    fun clear(){items.clear()}
}
''')
k=src/"KnightService.kt"
rep(k,'    private var keyboardMultiRunning=false','''    private var keyboardMultiRunning=false
    private val keyboardTaps=KeyboardTapQueue<KeyboardPointer>()''')
rep(k,'if((keyboardBusy && !(keyboardMultiRunning && (move || camera))) || autoTouchBlocks() || event.repeatCount>0)return true','if((keyboardBusy && !keyboardMultiRunning) || autoTouchBlocks() || event.repeatCount>0)return true')
# All manual keys are routed to the same guarded gesture pump, not a separate
# dispatchGesture call. Keep the original foreground and geometry checks.
s=k.read_text()
a=s.index('            if(move || camera){\n                val deviceId=event.deviceId')
b=s.index('        }catch(_:Exception){\n            keyboardHold.clear()',a)
s=s[:a]+'''            val deviceId=event.deviceId
            val endX=(pt.x*(saved.width-1)).toFloat()
            val endY=(pt.y*(saved.height-1)).toFloat()
            val pointer=KeyboardPointer(path,endX,endY){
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
            if(move || camera){
                keyboardHold.begin(if(move)"movement" else "camera",code,deviceId,pointer)
            }else{
                if(!keyboardTaps.offer(pointer,android.os.SystemClock.uptimeMillis())){
                    say("Klavye • dokunuş kuyruğu dolu")
                    return true
                }
            }
            if(!keyboardMultiRunning)keyboardMoveHold()
            true
'''+s[b:]
k.write_text(s)
rep(k,'if(keyboardBusy || keyboardMultiRunning || !keyboardHold.active)return','if(keyboardBusy || keyboardMultiRunning || (!keyboardHold.active && !keyboardTaps.active))return')
rep(k,'''            keyboardHold.clear()
            keyboardMultiRunning=false''','''            keyboardHold.clear()
            keyboardTaps.clear()
            keyboardMultiRunning=false''')
rep(k,'''            val wanted=keyboardHold.snapshot()
            if(previous.isEmpty() && wanted.isEmpty()){''','''            val wanted=keyboardHold.snapshot()
            // Discrete actions preserve physical key-down order (including RR3).
            // Two consecutive 35 ms taps fit into an 80 ms packet. Held
            // joystick/camera pointers continue throughout the entire packet.
            val taps=mutableListOf<KeyboardPointer>()
            while(taps.size<2){
                val tap=keyboardTaps.poll(android.os.SystemClock.uptimeMillis())?:break
                if(runCatching{tap.valid()}.getOrDefault(false))taps.add(tap)
            }
            val frame=if(taps.size==2)80L else 40L
            if(previous.isEmpty() && wanted.isEmpty() && taps.isEmpty()){''')
rep(k,'if(keep)80L else 1L,keep','if(keep)frame else 1L,keep')
rep(k,'GestureDescription.StrokeDescription(held.value.path,0,80L,true)','GestureDescription.StrokeDescription(held.value.path,0,frame,true)')
rep(k,'''                val watchdog=Runnable{
                    if(keyboardSerial==serial){
                        release(next)''','''                for((i,tap) in taps.withIndex()){
                    // If a held pointer and a tap share the same pixel,
                    // avoid injecting an ambiguous second finger there.
                    if(next.values.any{it.pointer.x==tap.x && it.pointer.y==tap.y})continue
                    builder.addStroke(GestureDescription.StrokeDescription(tap.path,i*40L,35L,false))
                }
                if(previous.isEmpty() && next.isEmpty() && taps.isEmpty()){
                    finish("Klavye • hareket durdu")
                    return
                }
                val watchdog=Runnable{
                    if(keyboardSerial==serial){
                        release(next)''')
rep(k,'say("Klavye • çift dokunma hazır")','say("Klavye • çoklu dokunma hazır")')
rep(k,'''            keyboardHold.clear()
            if(!keyboardMultiRunning)keyboardBusy=false''','''            keyboardHold.clear()
            keyboardTaps.clear()
            if(!keyboardMultiRunning)keyboardBusy=false''')
rep(k,'(keyboardBusy && !keyboardHold.active)','(keyboardBusy && !keyboardMultiRunning)')
rep(k,'''        keyboardHold.clear()
        val info=serviceInfo''','''        keyboardHold.clear()
        keyboardTaps.clear()
        val info=serviceInfo''')
rep(k,'keyboardHold.clear();running=false;testing=false;token++;','keyboardHold.clear();keyboardTaps.clear();running=false;testing=false;token++;')
m=src/"MainActivity.kt"
rep(m,'Klavye RC51:','Klavye RC52:')
rep(m,'Her kontrol için aynı anda tek yön desteklenir; basılı hareket sırasında skill/pot tuşları ayrı gönderilmez.','Her kontrol için aynı anda tek yön desteklenir. Skill, HP, MP, R, Z ve diğer eşleştirilmiş tuşlar yürüyüş ve kamera sürerken aynı çoklu dokunma paketinde sırayla işlenir. Hızlı USB pedal komutları sınırlı sıraya alınır. Otomatik combo ve manuel klavye modu ayrı kalır.')
rep(m,'RC51: Bar okuma kapalı','RC52: Bar okuma kapalı')
rep(m,'RC51 Asas Turbo:','RC52 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC51","1.0 RC52")
rep(root/"app/build.gradle.kts",'versionCode = 60; versionName = "1.0-rc51"','versionCode = 61; versionName = "1.0-rc52"')
rep(root/"scripts/build-apk.sh","versionCode='60' versionName='1\\.0-rc51'","versionCode='61' versionName='1\\.0-rc52'")
rep(root/"tests/build_guard_test.py","v=60; min=30; target=35","v=61; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc51'","versionName='1.0-rc52'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val taps52=KeyboardTapQueue<String>(3,600L)
    test("RC52 RR3 ordered queue",taps52.offer("R",0L)&&taps52.offer("R",1L)&&taps52.offer("3",2L))
    test("RC52 bounded queue",!taps52.offer("extra",3L))
    test("RC52 movement can remain held with queued taps",channels.begin("movement",51,7,"W") && channels.begin("camera",22,7,"RIGHT"))
    test("RC52 tap order preserves repeated R",taps52.poll(40L)=="R" && taps52.poll(80L)=="R" && taps52.poll(120L)=="3")
    test("RC52 taps do not release held channels",channels.get("movement")=="W" && channels.get("camera")=="RIGHT")
    test("RC52 stale input discarded",taps52.offer("old",0L) && taps52.poll(601L)==null)
    taps52.offer("HP",700L);taps52.clear()
    test("RC52 stop clears taps",!taps52.active)
    channels.clear()
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC52 unified manual keyboard gesture stream for held movement/camera and FIFO skill/pot/attack/target taps")
