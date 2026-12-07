from pathlib import Path

root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    data=path.read_text()
    if data.count(old)!=1:
        raise RuntimeError(f"Unexpected RC19 source: {path}: {old[:100]}")
    path.write_text(data.replace(old,new))

engine=src/"Engine.kt"
rep(engine, '    // Conservative contiguous filled prefix; calibrate with a full, stationary bar.', '''    // Accept modest brightness changes only when the calibrated saturated hue is retained.
    // This does not loosen the icon-matching threshold or accept dark/neutral background.
    private fun barColorMatches(a:Int,b:Int):Boolean {
        if(distance(a,b)<.17)return true
        val aa=listOf(a shr 16 and 255,a shr 8 and 255,a and 255)
        val bb=listOf(b shr 16 and 255,b shr 8 and 255,b and 255)
        val pa=aa.maxOrNull()!!.toDouble();val pb=bb.maxOrNull()!!.toDouble()
        if(pa<80 || pb<65 || pa-aa.minOrNull()!!<65 || pb-bb.minOrNull()!!<45)return false
        if(pb/pa !in .65..1.45)return false
        return aa.indices.all{abs(aa[it]/pa-bb[it]/pb)<=.07}
    }
    // Conservative contiguous filled prefix; calibrate with a full, stationary bar.''')
rep(engine,'val same=current.indices.map { distance(current[it],bar.reference[it]) < .17 }','val same=current.indices.map { barColorMatches(bar.reference[it],current[it]) }')
rep(engine,'    private var uncertainFrames = 0','''    private var uncertainFrames = 0
    var gaugeMisses=0; private set
    var gaugeNotice:String?=null; private set
    private var lastHp:Int?=null
    private var lastMp:Int?=null
    private fun resetOnGaugeMiss(now:Long){
        learner.resetPending();comboAt=null;absentFrames=0;targetWasPresent=false;resetSequence(now)
    }''')
rep(engine,'''        if(profile.hp != null && r.hp == null || profile.mp != null && r.mp == null) return Decision.Stop("Gösterge okunamadı")
        if(r.hp != null && r.hp <= profile.stopHp) return Decision.Stop("Kritik HP")
        for (signal in profile.signals.keys) {
            if(signal.stopReason != null && r.signals[signal] == Presence.PRESENT) return Decision.Stop(signal.stopReason)
        }''','''        if(r.hp != null)lastHp=r.hp
        if(r.mp != null)lastMp=r.mp
        if(r.hp != null && r.hp <= profile.stopHp) return Decision.Stop("Kritik HP")
        for (signal in profile.signals.keys) {
            if(signal.stopReason != null && r.signals[signal] == Presence.PRESENT) return Decision.Stop(signal.stopReason)
        }
        val missingHp=profile.hp!=null && r.hp==null
        val missingMp=profile.mp!=null && r.mp==null
        if(missingHp || missingMp){
            gaugeMisses++
            val name=when{missingHp && missingMp->"HP ve MP";missingHp->"HP";else->"MP"}
            val last="Son HP "+(lastHp?.let{"%$it"}?:"—")+" / MP "+(lastMp?.let{"%$it"}?:"—")
            resetOnGaugeMiss(now)
            // Initial failed frame + five new measurements. No gestures or stale values.
            gaugeNotice="$name okunamadı • "+(gaugeMisses-1).coerceAtMost(5)+"/5 tekrar • $last"
            if(gaugeMisses>=6)return Decision.Stop("$name okunamadı: 5 tekrar başarısız • $last")
            return Decision.Wait
        }
        gaugeMisses=0;gaugeNotice=null''')
service=src/"KnightService.kt"
rep(service, '                    Decision.Wait -> schedule(DevicePacing.delayMs(thermal,lastAnalysisMs,true))','''                    Decision.Wait -> {
                        val notice=e.gaugeNotice
                        if(notice!=null){
                            say(notice)
                            if(e.gaugeMisses==1)runCatching{
                                store.log(when{
                                    p.hp!=null && hp==null && p.mp!=null && mp==null->DiagnosticCode.HP_MP_UNREADABLE
                                    p.hp!=null && hp==null->DiagnosticCode.HP_UNREADABLE
                                    else->DiagnosticCode.MP_UNREADABLE
                                })
                            }
                        }
                        schedule(DevicePacing.delayMs(thermal,lastAnalysisMs,true))
                    }''')
diag=src/"Diagnostics.kt"
rep(diag,'    PROFILE_CHANGED("Profil oturum sırasında değişti")','''    PROFILE_CHANGED("Profil oturum sırasında değişti"),
    HP_UNREADABLE("HP göstergesi okunamadı; yeniden ölçüm"),
    MP_UNREADABLE("MP göstergesi okunamadı; yeniden ölçüm"),
    HP_MP_UNREADABLE("HP ve MP göstergeleri okunamadı; yeniden ölçüm")''')
rep(src/"MainActivity.kt","1.0 RC19","1.0 RC20")
rep(diag,"1.0 RC19","1.0 RC20")
rep(root/"app/build.gradle.kts",'versionCode = 28; versionName = "1.0-rc19"','versionCode = 29; versionName = "1.0-rc20"')
rep(root/"scripts/build-apk.sh","versionCode='28' versionName='1\\.0-rc19'","versionCode='29' versionName='1\\.0-rc20'")
rep(root/"tests/build_guard_test.py","v=28; min=30; target=35","v=29; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc19'","versionName='1.0-rc20'")
test=root/"tests/EngineTest.kt"
rep(test,'    test("unknown HP stop",e.decide(Reading(null,90,all),100) is Decision.Stop)','''    val gauge=Engine(p,0)
    test("first unreadable HP waits",gauge.decide(Reading(null,90,all),100)==Decision.Wait)
    test("HP notice is specific",gauge.gaugeNotice?.startsWith("HP okunamadı")==true)
    for(i in 1..4)test("unreadable HP retry $i waits",gauge.decide(Reading(null,90,all),100+i*600L)==Decision.Wait)
    test("fifth unsuccessful retry stops",(gauge.decide(Reading(null,90,all),3100) as? Decision.Stop)?.reason?.startsWith("HP okunamadı")==true)
    val recover=Engine(p,0)
    test("known values available",recover.decide(Reading(95,80,all),100)==Decision.Tap(skill))
    test("unreadable MP waits",recover.decide(Reading(95,null,all),700)==Decision.Wait)
    test("last known MP labeled",recover.gaugeNotice?.contains("MP %80")==true)
    test("fresh reading resumes",recover.decide(Reading(95,80,all),1300)==Decision.Tap(skill) && recover.gaugeMisses==0 && recover.gaugeNotice==null)
    test("both indicators labeled",recover.decide(Reading(null,null,all),1900)==Decision.Wait && recover.gaugeNotice?.startsWith("HP ve MP")==true)
    test("known critical HP overrides retry",recover.decide(Reading(5,null,all),2500)==Decision.Stop("Kritik HP"))
    val timeGuard=Engine(p,0)
    test("session limit overrides missing bars",timeGuard.decide(Reading(null,null,all),60000)==Decision.Stop("Süre doldu"))
    val signalGuard=Engine(p.copy(signals=mapOf(Signal.DEAD to Marker(pt,emptyList(),emptyList()))),0)
    test("known stop signal overrides missing bars",signalGuard.decide(Reading(null,null,all,signals=mapOf(Signal.DEAD to Presence.PRESENT)),100)==Decision.Stop("Karakter ölümü"))''')
rep(test,'    test("invalid bar",Vision.level(full,bar.copy(reference=emptyList()))==null)','''    test("invalid bar",Vision.level(full,bar.copy(reference=emptyList()))==null)
    val brightBar=Bar(start,end,Vision.barSamples(SyntheticFrame(320,0xffffbb00.toInt()),start,end))
    test("same hue at lower brightness",Vision.level(SyntheticFrame(320,0xffaa7d00.toInt()),brightBar)==100)
    test("dark background not promoted",Vision.level(SyntheticFrame(0),brightBar)==0)
    test("unrelated hue not promoted",Vision.level(SyntheticFrame(320,0xff00ccff.toInt()),brightBar)==0)
    val broken=object:Frame{
        override val width=320;override val height=100
        override fun pixel(x:Int,y:Int):Int=if(x<80 || x>=160)0xffdd0000.toInt() else 0xff202020.toInt()
    }
    test("disjoint bar still unknown",Vision.level(broken,bar)==null)''')
print("RC20 indicator diagnostics, five retries, conservative hue matching and regression checks applied")
