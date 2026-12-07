from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} (found {s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'val configured=a.intervalMs.coerceAtLeast(if(profile.barless && a.kind==Kind.MP)1800L else 250L)','''val configured=a.intervalMs.coerceAtLeast(when{
            profile.barless && a.kind==Kind.MP->1800L
            profile.mode==Mode.MANUAL_R && a.kind==Kind.ATTACK->200L
            else->250L
        })''')
rep(e,'    fun decide(r: Reading, now: Long): Decision {','''    private var lastObservedFrame:Long?=null
    private var cachedCountDecision:Decision?=null
    fun decide(r: Reading, now: Long, frameAt:Long?=null): Decision {
        val fresh=frameAt==null || frameAt!=lastObservedFrame
        if(fresh)lastObservedFrame=frameAt''')
rep(e,'uncertainFrames=if(uncertain) uncertainFrames+1 else 0','if(fresh)uncertainFrames=if(uncertain) uncertainFrames+1 else 0')
rep(e,'        countGuard.evaluate(r.text)?.let{learner.resetPending();comboAt=null;resetSequence(now);return it}','''        if(fresh)cachedCountDecision=countGuard.evaluate(r.text)
        cachedCountDecision?.let{learner.resetPending();comboAt=null;resetSequence(now);return it}''')
rep(e,'        learner.observe(r.ready,now)','        if(fresh)learner.observe(r.ready,now)')
rep(e,'if(lastAny != Long.MIN_VALUE && now-lastAny < 250) return Decision.Wait','if(lastAny != Long.MIN_VALUE && now-lastAny < (if(profile.mode==Mode.MANUAL_R)100L else 250L)) return Decision.Wait')
rep(e,'val skill=candidates.filter{it.kind==Kind.SKILL && it.id in r.ready}','''val skill=candidates.filter{it.kind==Kind.SKILL && it.id in r.ready &&
                (frameAt==null || lastSuccessful[it.id]?.let{at->at<frameAt}!=false)}''')
# Pure snapshot and runtime-only calibration functions; no existing saved coordinates are changed.
with e.open("a") as f:
    f.write('''
data class FastFrame(val at:Long,val reading:Reading){
    fun fresh(now:Long)=now>=at && now-at<=2000L
}
object FastCalibration {
    fun prepare(p:Profile):Profile {
        if(p.mode!=Mode.MANUAL_R)return p
        val normalized=p.actions.map{a->
            val valid=a.point?.valid()==true && a.reference.size==81 && !a.timed
            if(a.enabled && p.mode.allows(a.kind) && !valid)a.copy(enabled=false)
            else a
        }
        val enabled=normalized.filter{it.enabled && p.mode.allows(it.kind) && it.point?.valid()==true}
        val duplicates=enabled.groupBy{a->
            val pt=a.point!!
            kotlin.math.round(pt.x*(p.width-1)).toInt() to kotlin.math.round(pt.y*(p.height-1)).toInt()
        }.values.filter{it.size>1}.flatten().map{it.id}.toSet()
        return p.copy(autoTarget=false,targetMarker=null,buffMarker=null,hp=if(p.barless)null else p.hp,mp=if(p.barless)null else p.mp,
            actions=normalized.map{if(it.id in duplicates)it.copy(enabled=false)else it})
    }
}
''')
l=src/"Learning.kt"
rep(l,'it.intervalMs in 250..86400000','it.intervalMs in (if(it.kind==Kind.ATTACK)200L else 250L)..86400000L')
rep(l,'            if(enabled.none{it.kind==Kind.ATTACK && !it.timed && it.reference.size==81})add("Manuel Z / R: R simgesini tanıt; zamanlı kör tıklama kapalı olmalı")','            if(enabled.none{it.kind in setOf(Kind.ATTACK,Kind.SKILL,Kind.MP,Kind.HP)})add("Manuel Z / R: en az bir geçerli işlem tanıt")')
s=src/"Store.kt"
rep(s,'Action("attack","Normal saldırı (R)",Kind.ATTACK,priority=30,intervalMs=1000)','Action("attack","Normal saldırı (R)",Kind.ATTACK,priority=30,intervalMs=200)')
rep(s,'.put("rc23Mana",true)','.put("rc23Mana",true).put("rc24Fast",true)')
rep(s,'Kind.SKILL,Kind.ATTACK->a.copy(timed=false)','Kind.ATTACK->a.copy(timed=false,intervalMs=if(o.optBoolean("rc24Fast",false))a.intervalMs else 200L)\n                Kind.SKILL->a.copy(timed=false)')
m=src/"MainActivity.kt"
rep(m,'intervalMs=(interval.text.toString().toLongOrNull()?:1500).coerceIn(250,86400000)','intervalMs=(interval.text.toString().toLongOrNull()?:1500).coerceIn(if(a.kind==Kind.ATTACK)200L else 250L,86400000L)')
rep(m,'Kind.ATTACK,Kind.SKILL->a.copy(timed=false)','Kind.ATTACK->a.copy(timed=false,intervalMs=200L);Kind.SKILL->a.copy(timed=false)')
rep(m,'Manuel Z / R + Skill: Z sende. Hedef okuması kapalı; R ve etkin skiller durdurana kadar çalışır. Canlı OCR düğmesi oyundaki panelde. MP pot alt aralığı 1800 ms.','Hızlı Manuel Z / R + Skill: ayrı dokunma döngüsü, R alt aralığı 200 ms, skill geçişi 100 ms + dokunuş süresi, MP 1800 ms. OCR beklerken güncel simge gözlemi kullanılır. Hedef yokken de çalışır.')
rep(m,'RC23: Bar okuma kapalı','RC24: Bar okuma kapalı')
k=src/"KnightService.kt"
rep(k,'    private val tick=Runnable { step() }','''    private val tick=Runnable { step() }
    private val fastTick=Runnable { fastStep() }
    private var fastFrame:FastFrame?=null
    private var fastText=TextReading()
    private var fastGesture=false
    private var fastDecision="Ekran bekleniyor"
    private var fastSkipped=""
    private fun fastMode(p:Profile)=p.mode==Mode.MANUAL_R && p.barless
    private fun scheduleFast(delay:Long=30L){
        if(running && profile?.let{fastMode(it)}==true){
            h.removeCallbacks(fastTick);h.postDelayed(fastTick,delay)
        }
    }
    private fun blockStart(reason:String){
        say("Başlatılamadı: $reason");toast(reason);runCatching{store.log(DiagnosticCode.BLOCKED)}
    }''')
rep(k,'running=false;testing=false;token++;h.removeCallbacks(tick);engine=null;profile=null;sessionRevision=null','running=false;testing=false;token++;h.removeCallbacks(tick);h.removeCallbacks(fastTick);fastFrame=null;fastText=TextReading();engine=null;profile=null;sessionRevision=null')
rep(k,'if(destroyed || running || testing || busy || picker!=null || dialog!=null)return','''if(destroyed || running)return
        if(testing || busy || fastGesture || picker!=null || dialog!=null){blockStart("Test/kalibrasyon işlemi sürüyor; kapatıp yeniden Başlat");return}''')
rep(k,'val revision=store.revision();val p=store.load(revision.selected)','''val revision=store.revision();val saved=store.load(revision.selected)
        val p=FastCalibration.prepare(saved)
        fastSkipped=saved.actions.filter{a->a.enabled && saved.mode.allows(a.kind) && p.actions.none{it.id==a.id && it.enabled}}.joinToString(", "){it.name}''')
rep(k,'if(!revision.matches(store.revision())){toast("Profil değişti; yeniden başlat");return}','if(!revision.matches(store.revision())){blockStart("Profil değişti; yeniden başlat");return}')
rep(k,'overlayProblem(p)?.let{toast(it);return}','overlayProblem(p)?.let{blockStart(it);return}')
rep(k,'val problems=CalibrationCheck.issues(p);if(problems.isNotEmpty()){store.log(DiagnosticCode.BLOCKED);toast(problems.first());return}','val problems=CalibrationCheck.issues(p);if(problems.isNotEmpty()){blockStart(problems.joinToString(" • "));return}')
# All other start guard messages must persist in the panel.
data=k.read_text()
a=data.index('    private fun start(){')
b=data.index('    private fun schedule(',a)
start=data[a:b]
import re
start=re.sub(r'\{toast\((".*?")\);return\}',r'{blockStart(\1);return}',start)
start=start.replace('say("Çalışıyor");schedule(0)','fastFrame=null;fastText=TextReading();fastDecision="Ekran bekleniyor";say(if(fastSkipped.isBlank())"Çalışıyor" else "Çalışıyor • Atlandı: $fastSkipped");schedule(0);scheduleFast(0)')
data=data[:a]+start+data[b:]
k.write_text(data)
rep(k,'            val captured=SystemClock.elapsedRealtime()\n            readText(b,p,t){ reading ->','''            val captured=SystemClock.elapsedRealtime()
            if(fastMode(p) && p.textConfig.areas.isEmpty()){
                // Fast visual readiness is available immediately; the OCR callback refines it.
                // If inventory OCR guards are configured, wait for that frame's text before publishing.
                val f=BFrame(b)
                val ready=p.actions.filter{a->a.enabled && p.mode.allows(a.kind) && !a.timed && a.point?.valid()==true &&
                    Vision.similarity(a.reference,Vision.patch(f,a.point!!))>=a.threshold &&
                    (!CooldownText.supports(a.kind) || a.kind==Kind.MP || !p.learn ||
                        CooldownText.ready(fastText.cooldowns[a.id],true,a.kind==Kind.SKILL))
                }.map{it.id}.toSet()
                val signals=p.signals.mapValues{Vision.presence(f,it.value)}
                fastFrame=FastFrame(captured,Reading(null,null,ready,signals=signals,text=fastText))
            }
            readText(b,p,t){ reading ->''')
rep(k,'if(SystemClock.elapsedRealtime()-captured>2500){b.recycle();stop("OCR çok yavaş");return@readText}','if(SystemClock.elapsedRealtime()-captured>2500){b.recycle();if(fastMode(p))schedule(0) else stop("OCR çok yavaş");return@readText}')
rep(k,'processFrame(b,p,e,t,reading)','processFrame(b,p,e,t,reading,captured)')
rep(k,'private fun processFrame(b:Bitmap,p:Profile,e:Engine,t:Int,reading:TextReading){','private fun processFrame(b:Bitmap,p:Profile,e:Engine,t:Int,reading:TextReading,captured:Long){')
rep(k,'                val d=e.decide(Reading(hp,mp,ready,target,buff,signals,reading),now)','''                val observed=Reading(hp,mp,ready,target,buff,signals,reading)
                val fast=fastMode(p)
                if(fast){fastText=reading;fastFrame=FastFrame(captured,observed)}
                val d=if(fast)Decision.Wait else e.decide(observed,now)''')
rep(k,'append("Son karar: "+when(d){is Decision.Tap->d.action.name;is Decision.Stop->d.reason;Decision.Wait->"Bekle"}+"\\n")','append("Son karar: "+(if(fast)fastDecision else when(d){is Decision.Tap->d.action.name;is Decision.Stop->d.reason;Decision.Wait->"Bekle"})+"\\n")\n                    if(fastSkipped.isNotBlank())append("Atlanan kalibrasyon: $fastSkipped\\n")')
rep(k,'                ocrStatus?.text=ocrLatest\n                when(d){','''                ocrStatus?.text=ocrLatest
                if(fast){
                    schedule(if(thermal>=3)350L else 80L)
                    return
                }
                when(d){''')
rep(k,'    private fun readText(b:Bitmap,p:Profile,t:Int,done:(TextReading)->Unit){','''    // The tap clock is independent of screenshot/OCR completion, but uses only recent visual evidence.
    // A gesture is never overlapped with another gesture.
    private fun fastStep(){
        if(!running)return
        val p=profile?:return
        val e=engine?:return
        if(!fastMode(p))return
        val t=token
        try{
            if(!profileUnchanged()){stopWith(DiagnosticCode.PROFILE_CHANGED,"Profil değişti; yeniden başlat");return}
            if(!gameActive(p)){stopWith(gameIssue(p)?:DiagnosticCode.ACTIVE_UNKNOWN);return}
            overlayProblem(p)?.let{stopWith(DiagnosticCode.OVERLAY_CONFLICT,it);return}
            val now=SystemClock.elapsedRealtime()
            if(fastGesture){scheduleFast();return}
            val frame=fastFrame
            if(frame==null || !frame.fresh(now)){
                fastDecision="Güncel ekran bekleniyor"
                if(!e.paused(now))say("Ekran bekleniyor • ${e.taps} dokunuş")
                scheduleFast(60L);return
            }
            val d=e.decide(frame.reading,now,frame.at)
            when(d){
                is Decision.Stop->stop(d.reason)
                Decision.Wait->{fastDecision=if(e.paused(now))"Mola" else "Hazır işlem / süre bekleniyor";scheduleFast()}
                is Decision.Tap->{
                    if(e.paused(now)){scheduleFast();return}
                    val pt=d.action.point ?: run{scheduleFast();return}
                    val x=(pt.x*(p.width-1)).toFloat();val y=(pt.y*(p.height-1)).toFloat()
                    // The overlay and package checks above are repeated for each actual dispatch.
                    val gesture=GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(Path().apply{moveTo(x,y)},0,40)).build()
                    val serial=++gestureSerial
                    fastGesture=true;fastDecision=d.action.name
                    val watchdog=Runnable{
                        if(gestureSerial==serial){fastGesture=false;if(running && token==t)stop("Dokunuş geri bildirimi zaman aşımı")}
                    }
                    h.postDelayed(watchdog,3000)
                    val accepted=dispatchGesture(gesture,object:GestureResultCallback(){
                        override fun onCompleted(g:GestureDescription){
                            h.removeCallbacks(watchdog)
                            if(gestureSerial==serial)fastGesture=false
                            if(t==token && running){
                                e.completed(d.action,SystemClock.elapsedRealtime(),true)
                                say("Hızlı combo • "+d.action.name+" • ${e.taps} dokunuş")
                                scheduleFast(0)
                            }
                        }
                        override fun onCancelled(g:GestureDescription){
                            h.removeCallbacks(watchdog)
                            if(gestureSerial==serial)fastGesture=false
                            if(t==token && running){e.completed(d.action,SystemClock.elapsedRealtime(),false);stop("Dokunuş kesildi")}
                        }
                    },h)
                    if(!accepted){h.removeCallbacks(watchdog);fastGesture=false;e.completed(d.action,SystemClock.elapsedRealtime(),false);stop("Dokunuş reddedildi")}
                }
            }
        }catch(ex:Exception){fastGesture=false;stop("Hızlı combo hatası: "+ex.javaClass.simpleName)}
    }
    private fun readText(b:Bitmap,p:Profile,t:Int,done:(TextReading)->Unit){'''.replace(r'\$', '$'))
rep(k,'if(running && t==token)stop("OCR zaman aşımı");finish()','if(running && t==token && !fastMode(p))stop("OCR zaman aşımı");finish()')
# Use the actual bound frame dimensions; reject changed orientation before a cached gesture.
rep(k,'            val now=SystemClock.elapsedRealtime()\n            if(fastGesture)','''            val metrics=android.util.DisplayMetrics()
            @Suppress("DEPRECATION")
            wm.defaultDisplay.getRealMetrics(metrics)
            if(metrics.widthPixels!=p.width || metrics.heightPixels!=p.height){stopWith(DiagnosticCode.FRAME_SIZE_CHANGED);return}
            val now=SystemClock.elapsedRealtime()
            if(fastGesture)''')
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC23","1.0 RC24")
rep(root/"app/build.gradle.kts",'versionCode = 32; versionName = "1.0-rc23"','versionCode = 33; versionName = "1.0-rc24"')
rep(root/"scripts/build-apk.sh","versionCode='32' versionName='1\\.0-rc23'","versionCode='33' versionName='1\\.0-rc24'")
rep(root/"tests/build_guard_test.py","v=32; min=30; target=35","v=33; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc23'","versionName='1.0-rc24'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val fastR=manualAttack.copy(intervalMs=200)
    val fastSkill=skill.copy(intervalMs=250)
    val fastSecond=second.copy(intervalMs=250)
    val fastProfile=rp.copy(actions=listOf(fastR,fastSkill,fastSecond,mp))
    val fastEngine=Engine(fastProfile,0)
    val fastReading=Reading(null,null,setOf(fastR.id,fastSkill.id,fastSecond.id))
    test("fast R starts",fastEngine.decide(fastReading,100,100)==Decision.Tap(fastR))
    fastEngine.completed(fastR,100,true)
    test("fast gap enforced",fastEngine.decide(fastReading,199,100)==Decision.Wait)
    test("fast skill at 100 ms gap",fastEngine.decide(fastReading,200,100)==Decision.Tap(fastSkill))
    fastEngine.completed(fastSkill,200,true)
    test("fast R at 200 ms",fastEngine.decide(fastReading,300,100)==Decision.Tap(fastR))
    fastEngine.completed(fastR,300,true)
    test("fast different skill in same frame",fastEngine.decide(fastReading,400,100)==Decision.Tap(fastSecond))
    fastEngine.completed(fastSecond,400,true)
    test("fast no duplicate skill from old frame",fastEngine.decide(Reading(null,null,setOf(fastSkill.id,fastSecond.id)),1000,100)==Decision.Wait)
    test("fresh frame unlocks eligible skill",fastEngine.decide(Reading(null,null,setOf(fastSkill.id)),1100,1050)==Decision.Tap(fastSkill))
    test("snapshot expiry",FastFrame(100,fastReading).fresh(2100) && !FastFrame(100,fastReading).fresh(2101))
    val goodR=fastR.copy(reference=List(81){it},point=Point(.1,.1))
    val badS=fastSkill.copy(reference=emptyList())
    val prepared=FastCalibration.prepare(fastProfile.copy(actions=listOf(goodR,badS),hp=bar,mp=bar))
    test("skip missing skill without discarding good R",prepared.actions[0].enabled && !prepared.actions[1].enabled && prepared.hp==null && prepared.mp==null)
    test("duplicate location blocked",FastCalibration.prepare(fastProfile.copy(width=320,height=100,actions=listOf(goodR,goodR.copy(id="duplicate")))).actions.none{it.enabled})
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC24 independent fast dispatch clock, fresh-frame skill gating and persistent start diagnostics applied")
