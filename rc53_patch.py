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
/** AOSP continuation: only existing pointers at t=0; new pointers join later.
 * A continuing stationary stroke must generate a movement event for completion.
 */
object KeyboardFrame {
    fun joinAt(hasPrevious:Boolean)=if(hasPrevious)5L else 0L
    fun frame(taps:Int)=if(taps>=2)85L else 45L
    fun tapAt(index:Int,hasPrevious:Boolean)=joinAt(hasPrevious)+index*40L
    fun nextY(base:Float,last:Float):Float {
        val rounded=kotlin.math.round(base)
        val alternate=if(rounded>=1f)rounded-1f else rounded+1f
        return if(kotlin.math.round(last)==rounded)alternate else rounded
    }
}
''')
k=src/"KnightService.kt"
rep(k,'private data class KeyboardStroke(val pointer:KeyboardPointer,val stroke:GestureDescription.StrokeDescription)','private data class KeyboardStroke(val pointer:KeyboardPointer,val stroke:GestureDescription.StrokeDescription,val lastY:Float)')
rep(k,'fun stationary(p:KeyboardPointer)=Path().apply{moveTo(p.x,p.y)}','fun stationary(v:KeyboardStroke)=Path().apply{moveTo(v.pointer.x,v.lastY)}')
rep(k,'v.stroke.continueStroke(stationary(v.pointer),0,1L,false)','v.stroke.continueStroke(stationary(v),0,1L,false)')
rep(k,'val frame=if(taps.size==2)80L else 40L','''val frame=KeyboardFrame.frame(taps.size)
            val joinAt=KeyboardFrame.joinAt(previous.isNotEmpty())''')
rep(k,'''                    val continued=old.stroke.continueStroke(stationary(old.pointer),0,if(keep)frame else 1L,keep)
                    builder.addStroke(continued)
                    if(keep)next[channel]=KeyboardStroke(old.pointer,continued)''','''                    val nextY=if(keep)KeyboardFrame.nextY(old.pointer.y,old.lastY) else old.lastY
                    val continuedPath=stationary(old).apply{if(keep)lineTo(old.pointer.x,nextY)}
                    val continued=old.stroke.continueStroke(continuedPath,0,if(keep)frame else 1L,keep)
                    builder.addStroke(continued)
                    if(keep)next[channel]=KeyboardStroke(old.pointer,continued,nextY)''')
rep(k,'''                    val stroke=GestureDescription.StrokeDescription(held.value.path,0,frame,true)
                    builder.addStroke(stroke)
                    next[channel]=KeyboardStroke(held.value,stroke)''','''                    val stroke=GestureDescription.StrokeDescription(held.value.path,joinAt,frame-joinAt,true)
                    builder.addStroke(stroke)
                    next[channel]=KeyboardStroke(held.value,stroke,held.value.y)''')
rep(k,'GestureDescription.StrokeDescription(tap.path,i*40L,35L,false)','GestureDescription.StrokeDescription(tap.path,KeyboardFrame.tapAt(i,previous.isNotEmpty()),35L,false)')
rep(k,'''                    override fun onCancelled(g:GestureDescription){
                        h.removeCallbacks(watchdog)
                        finish("Klavye • hareket kesildi")
                    }''','''                    override fun onCancelled(g:GestureDescription){
                        h.removeCallbacks(watchdog)
                        android.util.Log.w("KnightKeyboard","Gesture cancelled: prior="+previous.keys+" held="+next.keys+" taps="+taps.size)
                        finish("Klavye • Android dokunuşu iptal etti")
                    }''')
rep(k,'// Two consecutive 35 ms taps fit into an 80 ms packet. Held','// Two consecutive 35 ms taps fit into an 85 ms packet. Held')
m=src/"MainActivity.kt"
rep(m,'Klavye RC52:','Klavye RC53:')
rep(m,'RC52: Bar okuma kapalı','RC53: Bar okuma kapalı')
rep(m,'RC52 Asas Turbo:','RC53 Asas Turbo:')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC52","1.0 RC53")
rep(root/"app/build.gradle.kts",'versionCode = 61; versionName = "1.0-rc52"','versionCode = 62; versionName = "1.0-rc53"')
rep(root/"scripts/build-apk.sh","versionCode='61' versionName='1\\.0-rc52'","versionCode='62' versionName='1\\.0-rc53'")
rep(root/"tests/build_guard_test.py","v=61; min=30; target=35","v=62; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc52'","versionName='1.0-rc53'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    test("RC53 continuation starts with old pointers only",KeyboardFrame.joinAt(true)>0L && KeyboardFrame.tapAt(0,true)>0L)
    test("RC53 first pointer can start immediately",KeyboardFrame.joinAt(false)==0L)
    test("RC53 release at 1ms precedes new pointer",KeyboardFrame.joinAt(true)>1L)
    test("RC53 ordered taps do not overlap",KeyboardFrame.tapAt(1,true)>=KeyboardFrame.tapAt(0,true)+35L)
    test("RC53 frame covers all taps",KeyboardFrame.frame(2)>=KeyboardFrame.tapAt(1,true)+35L)
    val jitter53=KeyboardFrame.nextY(100.4f,100.4f)
    test("RC53 continuation produces distinct rounded coordinate",kotlin.math.round(jitter53)!=kotlin.math.round(100.4f))
    test("RC53 next frame returns to calibrated pixel",KeyboardFrame.nextY(100.4f,jitter53)==100f)
    test("RC53 zero edge stays nonnegative",KeyboardFrame.nextY(0f,0f)==1f)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC53 AOSP continuation join offset, nonempty movement frames, independent releases, cancellation logging")
