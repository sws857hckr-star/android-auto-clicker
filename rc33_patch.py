from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:100]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
xml=root/"app/src/main/res/xml/accessibility.xml"
rep(xml,' android:canPerformGestures="true"',' android:canPerformGestures="true"\n android:canRequestTouchExplorationMode="true"')
k=src/"KnightService.kt"
rep(k,'    private var movementButton:Button?=null','''    private var movementButton:Button?=null
    private var autoTouchWanted=true
    private var touchController:android.accessibilityservice.TouchInteractionController?=null
    private var touchCallback:android.accessibilityservice.TouchInteractionController.Callback?=null
    private var ownsExplorationFlag=false
    private val touchPriority=ManualTouchPriority()
    private var delegatedRequested=false
    private var autoTouchButton:Button?=null''')
rep(k,'    private fun updateMovementButton(){','''    // Only enable exploration for an explicitly started session. Do not
    // record or replay user touch coordinates; pass the original stream through.
    private fun enableAutoTouch():Boolean{
        if(!autoTouchWanted)return true
        if(android.os.Build.VERSION.SDK_INT<33)return false
        return try{
            val info=serviceInfo
            val flag=android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_TOUCH_EXPLORATION_MODE
            // Avoid taking over touch exploration already requested by another service.
            val am=getSystemService(Context.ACCESSIBILITY_SERVICE) as android.view.accessibility.AccessibilityManager
            if(am.isTouchExplorationEnabled || (info.flags and flag)!=0)return false
            val c=getTouchInteractionController(Display.DEFAULT_DISPLAY)
            val cb=object:android.accessibilityservice.TouchInteractionController.Callback{
                override fun onMotionEvent(event:MotionEvent){
                    if(touchController!==c || !running)return
                    if(event.actionMasked==MotionEvent.ACTION_DOWN){
                        val width=profile?.width ?:0
                        touchPriority.begin(event.x,width)
                        say(if(touchPriority.left)"Sol hareket • combo bekliyor" else "Manuel dokunuş • combo bekliyor")
                    }
                    // Once delegating, only state changes are delivered, not UP.
                    // Use STATE_CLEAR, never an arbitrary timeout, to release.
                    if(c.state==android.accessibilityservice.TouchInteractionController.STATE_TOUCH_INTERACTING && !delegatedRequested){
                        delegatedRequested=true
                        try{c.requestDelegating()}catch(_:Exception){stop("Otomatik hareket uyumsuz • kapatıp tekrar başlat")}
                    }
                }
                override fun onStateChanged(state:Int){
                    if(touchController!==c || !running)return
                    if(state==android.accessibilityservice.TouchInteractionController.STATE_CLEAR){
                        delegatedRequested=false
                        touchPriority.clear(SystemClock.elapsedRealtime())
                        if(engine?.isManualPaused()!=true && profile?.let{fastMode(it)}==true)scheduleFast(35L)
                    }else{
                        touchPriority.busy()
                        if(state==android.accessibilityservice.TouchInteractionController.STATE_TOUCH_INTERACTING)delegatedRequested=false
                    }
                }
            }
            touchController=c;touchCallback=cb
            touchPriority.reset();delegatedRequested=false
            c.registerCallback(mainExecutor,cb)
            ownsExplorationFlag=true
            info.flags=info.flags or flag
            serviceInfo=info
            true
        }catch(_:Exception){
            disableAutoTouch()
            false
        }
    }
    private fun disableAutoTouch(){
        val c=touchController;val cb=touchCallback
        touchController=null;touchCallback=null
        if(android.os.Build.VERSION.SDK_INT>=33){
            if(ownsExplorationFlag)runCatching{
                val info=serviceInfo
                info.flags=info.flags and android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_TOUCH_EXPLORATION_MODE.inv()
                serviceInfo=info
            }
            if(c!=null && cb!=null)runCatching{c.unregisterCallback(cb)}
        }
        ownsExplorationFlag=false;delegatedRequested=false;touchPriority.reset()
    }
    private fun autoTouchBlocks():Boolean{
        val c=touchController ?:return false
        if(android.os.Build.VERSION.SDK_INT<33)return false
        return touchPriority.blocks(SystemClock.elapsedRealtime(),c.state==android.accessibilityservice.TouchInteractionController.STATE_CLEAR)
    }
    private fun autoTouchControl():Button=btn(if(autoTouchWanted)"Oto hareket: AÇIK" else "Oto hareket: KAPALI"){
        if(running || testing){toast("Önce Durdur");return@btn}
        autoTouchWanted=!autoTouchWanted
        autoTouchButton?.text=if(autoTouchWanted)"Oto hareket: AÇIK" else "Oto hareket: KAPALI"
    }.also{autoTouchButton=it;it.contentDescription="Deneysel otomatik manuel hareket"}
    private fun updateMovementButton(){''')
rep(k,'row.addView(movementControl())','row.addView(movementControl())')
rep(k,'            val tools=LinearLayout(this);l.addView(tools)','            val tools=LinearLayout(this);l.addView(tools)')
# Separate narrow row to avoid widening RC30 controls.
rep(k,'            tools.addView(btn("Konum"){rebuildPanel(panelLayout.move())})','            tools.addView(btn("Konum"){rebuildPanel(panelLayout.move())})\n            l.addView(autoTouchControl())')
rep(k,'panel=null;status=null;ocrStatus=null;movementButton=null}','panel=null;status=null;ocrStatus=null;movementButton=null;autoTouchButton=null}')
rep(k,'        updateMovementButton()\n        if(wasTesting && !destroyed)showPanel()','        disableAutoTouch()\n        updateMovementButton()\n        if(wasTesting && !destroyed)showPanel()')
rep(k,'running=true;store.log(DiagnosticCode.START);','running=true;if(!enableAutoTouch()){stop("Oto hareket açılamadı • panelden kapatıp tekrar başlat");return};store.log(DiagnosticCode.START);')
rep(k,'            if(fastGesture){scheduleFast();return}','            if(fastGesture){scheduleFast();return}\n            if(autoTouchBlocks()){fastDecision="Manuel dokunuş";scheduleFast(25L);return}')
rep(k,'val d=if(fast)Decision.Wait else e.decide(observed,now)','val d=if(fast || autoTouchBlocks())Decision.Wait else e.decide(observed,now)')
rep(k,'                                movementPause()\n                                scheduleFast(100L)','''                                if(touchController!=null){
                                    // A cancellation can race the DOWN callback. Back off,
                                    // then the controller gate holds until STATE_CLEAR.
                                    scheduleFast(150L)
                                }else{movementPause();scheduleFast(100L)}''')
rep(k,'e.completed(d.action,SystemClock.elapsedRealtime(),false);movementPause();schedule()','e.completed(d.action,SystemClock.elapsedRealtime(),false);if(touchController==null)movementPause();schedule(150L)')
# Recheck immediately before dispatch on both fast and legacy paths, before
# marking the gesture in flight / scheduling its watchdog.
s=k.read_text()
anchor='val gesture=GestureDescription.Builder()'
if s.count(anchor)!=2:raise RuntimeError("gesture anchor mismatch")
s=s.replace(anchor,'if(autoTouchBlocks()){if(fastMode(p))scheduleFast(25L) else schedule(25L);return}\n                    '+anchor)
k.write_text(s)
e=src/"Engine.kt"
with e.open("a") as f:
    f.write('''
/** Local, ephemeral touch gating; no saved profile fields and no touch logs. */
class ManualTouchPriority {
    private var held=false
    private var until=0L
    var left=false
        private set
    fun begin(x:Float,width:Int){held=true;left=width>0 && x<width/2f}
    fun busy(){held=true}
    fun clear(now:Long){held=false;left=false;until=now+35L}
    fun reset(){held=false;left=false;until=0L}
    fun blocks(now:Long,controllerClear:Boolean)=held || !controllerClear || now<until
}
''')
m=src/"MainActivity.kt"
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC32","1.0 RC33")
rep(m,'RC32: Bar okuma kapalı','RC33: Bar okuma kapalı')
rep(m,'        root.addView(button("Mod seç")','''        root.addView(text("RC33 deneysel: Android 13+ Oto hareket. Manuel dokunuş boyunca combo bekler; Android STATE_CLEAR sonrası 35 ms güvenlik arası ile devam eder. Sağ dokunuşlar da korunur. Uyumsuzsa Durdur, geniş panelden Oto hareket KAPALI seç, tekrar Başlat.",13f))
        root.addView(button("Mod seç")''')
rep(root/"app/build.gradle.kts",'versionCode = 41; versionName = "1.0-rc32"','versionCode = 42; versionName = "1.0-rc33"')
rep(root/"scripts/build-apk.sh","versionCode='41' versionName='1\\.0-rc32'","versionCode='42' versionName='1\\.0-rc33'")
rep(root/"tests/build_guard_test.py","v=41; min=30; target=35","v=42; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc32'","versionName='1.0-rc33'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val touch=ManualTouchPriority()
    test("touch gate initially clear",!touch.blocks(0,true))
    touch.begin(100f,320)
    test("left touch blocks",touch.left && touch.blocks(100,true))
    test("held touch never times out",touch.blocks(100000,true))
    touch.clear(100000)
    test("release waits 35ms",touch.blocks(100034,true))
    test("release resumes",!touch.blocks(100035,true))
    test("controller nonclear prevents dispatch",touch.blocks(100035,false))
    touch.begin(280f,320)
    test("right touch also protected",!touch.left && touch.blocks(100040,true))
    touch.reset()
    test("stop resets touch gate",!touch.blocks(100040,true))
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC33 experimental touch delegation, release-driven gesture gate, RC32 manual fallback")
