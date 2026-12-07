from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:100]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
k=src/"KnightService.kt"
rep(k,'    private var panel:LinearLayout?=null','    private var panel:LinearLayout?=null\n    private var movementButton:Button?=null')
rep(k,'    private fun dp(value:Int)=(value*resources.displayMetrics.density+0.5f).toInt()','''    // A deliberate manual hold is reliable even on Android versions where
    // accessibility cannot passively observe the game touchscreen.
    private fun updateMovementButton(){
        val paused=engine?.isManualPaused()==true
        movementButton?.apply{
            text=if(paused)"▶ Devam" else "Ⅱ Hareket"
            setTextColor(Color.WHITE)
            backgroundTintList=android.content.res.ColorStateList.valueOf(if(paused)0xFF15803D.toInt() else 0xFFB45309.toInt())
        }
    }
    private fun movementPause(){
        val e=engine ?:return
        if(!running)return
        e.setManualPaused(true,SystemClock.elapsedRealtime())
        fastFrame=null
        fastDecision="Manuel hareket"
        updateMovementButton()
        say("Manuel hareket • Devam ile combo")
    }
    private fun movementResume(){
        val e=engine ?:return
        if(!running || !e.isManualPaused())return
        e.setManualPaused(false,SystemClock.elapsedRealtime())
        fastFrame=null
        updateMovementButton()
        say("Combo devam • güncel ekran bekleniyor")
        if(profile?.let{fastMode(it)}==true)scheduleFast(80L)
    }
    private fun movementControl():Button{
        var pausedOnDown=false
        var fromTouch=false
        val b=btn("Ⅱ Hareket"){
            val e=engine
            if(e!=null && running){
                if(fromTouch){if(pausedOnDown)movementResume() else movementPause()}
                else if(e.isManualPaused())movementResume() else movementPause()
            }
            fromTouch=false
        }
        b.setOnTouchListener{_,event->
            when(event.actionMasked){
                android.view.MotionEvent.ACTION_DOWN->{
                    fromTouch=true
                    pausedOnDown=engine?.isManualPaused()==true
                    if(!pausedOnDown)movementPause()
                }
                android.view.MotionEvent.ACTION_CANCEL->{fromTouch=false}
            }
            false
        }
        b.contentDescription="Manuel hareket / combo devam"
        movementButton=b
        updateMovementButton()
        return b
    }
    private fun dp(value:Int)=(value*resources.displayMetrics.density+0.5f).toInt()''')
rep(k,'row.addView(btn("Ⅱ"){engine?.let{it.setManualPaused(!it.isManualPaused(),SystemClock.elapsedRealtime());say(if(it.isManualPaused())"Manuel mola" else "Devam")}})','row.addView(movementControl())')
rep(k,'panel=null;status=null;ocrStatus=null}', 'panel=null;status=null;ocrStatus=null;movementButton=null}')
# Never inject another gesture while manually paused; safety checks remain.
rep(k,'            if(fastGesture){scheduleFast();return}\n            val frame=fastFrame','''            if(fastGesture){scheduleFast();return}
            if(e.isManualPaused()){
                fastDecision="Manuel hareket"
                say("Manuel hareket • Devam ile combo")
                scheduleFast(100L);return
            }
            val frame=fastFrame''')
rep(k,'say("Hızlı combo • "+d.action.name+" • ${e.taps} dokunuş")','if(!e.isManualPaused())say("Hızlı combo • "+d.action.name+" • ${e.taps} dokunuş")')
rep(k,'''                                if(p.mode==Mode.MANUAL_SKILL || p.mode==Mode.WARRIOR_RR || p.mode==Mode.ARCHER){fastFrame=null;fastDecision="Manuel dokunuş • ekran yenileniyor";scheduleFast(150L)}
                                else stop("Dokunuş kesildi")''','''                                // Cancellation is not proof of a finger release. Stay paused
                                // until the user explicitly resumes, rather than re-cancel a drag.
                                movementPause()
                                scheduleFast(100L)''')
# Keep legacy path equally safe after a cancelled gesture.
rep(k,'override fun onCancelled(g:GestureDescription){h.removeCallbacks(watchdog);if(t==token && running){e.completed(d.action,SystemClock.elapsedRealtime(),false);stop("Dokunuş kesildi")}}','override fun onCancelled(g:GestureDescription){h.removeCallbacks(watchdog);if(t==token && running){e.completed(d.action,SystemClock.elapsedRealtime(),false);movementPause();schedule()}}')
# Reset visual control with every stopped session.
rep(k,'        if(wasTesting && !destroyed)showPanel()','        updateMovementButton()\n        if(wasTesting && !destroyed)showPanel()')
m=src/"MainActivity.kt"
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC31","1.0 RC32")
rep(m,'RC31: Bar okuma kapalı','RC32: Bar okuma kapalı')
rep(m,'        root.addView(button("Mod seç")','''        root.addView(text("RC32: Panelde Hareket tuşuna basınca bütün otomatik dokunuşlar bekler. Joystick/kamera/Z manuel kullanılabilir. Devam ile yeniden başlar. Dokunuş kesilirse manuel mola uygulanır; otomatik parmak bırakma algılanmaz.",13f))
        root.addView(button("Mod seç")''')
rep(root/"app/build.gradle.kts",'versionCode = 40; versionName = "1.0-rc31"','versionCode = 41; versionName = "1.0-rc32"')
rep(root/"scripts/build-apk.sh","versionCode='40' versionName='1\\.0-rc31'","versionCode='41' versionName='1\\.0-rc32'")
rep(root/"tests/build_guard_test.py","v=40; min=30; target=35","v=41; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc31'","versionName='1.0-rc32'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    for(p in listOf(archerRuntime,warriorRuntime,skillOnlyProfile,fastProfile)){
        val movement=Engine(p,0)
        movement.setManualPaused(true,100)
        test("manual hold blocks all gestures "+p.mode,movement.isManualPaused() && movement.decide(fastReading,100,100)==Decision.Wait)
        test("manual hold does not time out "+p.mode,movement.decide(fastReading,12000,12000)==Decision.Wait)
        movement.setManualPaused(false,12000)
        test("manual hold explicitly releases "+p.mode,!movement.isManualPaused())
    }
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC32 manual movement hold/resume and cancellation pause; existing character timings and profile schema retained")
