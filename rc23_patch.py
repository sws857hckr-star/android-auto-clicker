from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} (found {s.count(old)})")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'MANUAL_R -> k in setOf(Kind.HP,Kind.MP,Kind.ATTACK)','MANUAL_R -> k in setOf(Kind.HP,Kind.MP,Kind.ATTACK,Kind.SKILL)')
rep(e,'    private val last = mutableMapOf<String,Long>()','''    private val last = mutableMapOf<String,Long>()
    private val successful=mutableMapOf<String,Int>()
    private val lastSuccessful=mutableMapOf<String,Long>()
    private var lastCombatKind:Kind?=null
    fun actionCount(id:String)=successful[id]?:0
    fun lastAction(id:String)=lastSuccessful[id]
    fun minInterval(a:Action):Long {
        val configured=a.intervalMs.coerceAtLeast(if(profile.barless && a.kind==Kind.MP)1800L else 250L)
        if(profile.mode!=Mode.MANUAL_R || a.kind!=Kind.SKILL || !profile.learn)return configured
        val measured=learner.report().firstOrNull{it.id==a.id && it.stable}
        return maxOf(configured,measured?.let{it.medianMs+550L}?:0L)
    }
    fun intervalRemaining(a:Action,now:Long)=last[a.id]?.let{(minInterval(a)-(now-it)).coerceAtLeast(0L)}?:0L''')
rep(e,'now-it >= a.intervalMs.coerceAtLeast(if(profile.barless && a.kind==Kind.MP)2000L else 250L)','now-it >= minInterval(a)')
rep(e,'(a.timed || a.id in r.ready) && when(a.kind)','(if(profile.mode==Mode.MANUAL_R && a.kind in setOf(Kind.SKILL,Kind.ATTACK)) !a.timed && a.id in r.ready else a.timed || a.id in r.ready) && when(a.kind)')
rep(e,'''        if(profile.mode==Mode.MANUAL_R){
            val pot=candidates.firstOrNull{it.kind==Kind.HP || it.kind==Kind.MP}
            if(pot!=null)return Decision.Tap(pot)
            if(profile.targetMarker==null || r.target!=Presence.PRESENT)return Decision.Wait
            val attack=candidates.firstOrNull{it.kind==Kind.ATTACK && it.id in r.ready}
            return if(attack!=null)Decision.Tap(attack) else Decision.Wait
        }''','''        if(profile.mode==Mode.MANUAL_R){
            // Z belongs to the player. No target marker or target state is consulted.
            val pot=candidates.firstOrNull{it.kind==Kind.HP || it.kind==Kind.MP}
            if(pot!=null)return Decision.Tap(pot)
            val attack=candidates.firstOrNull{it.kind==Kind.ATTACK && it.id in r.ready}
            val skill=candidates.filter{it.kind==Kind.SKILL && it.id in r.ready}
                .minWithOrNull(compareBy<Action>{last[it.id]?:Long.MIN_VALUE}.thenBy{it.priority}.thenBy{it.id})
            val next=if(lastCombatKind==Kind.ATTACK)skill?:attack else attack?:skill
            return if(next!=null)Decision.Tap(next) else Decision.Wait
        }''')
rep(e,'        taps++\n        if(usesSequence()', '''        taps++
        successful[a.id]=(successful[a.id]?:0)+1
        lastSuccessful[a.id]=now
        if(a.kind==Kind.SKILL || a.kind==Kind.ATTACK)lastCombatKind=a.kind
        if(usesSequence()''')
l=src/"Learning.kt"
rep(l,'            if(!good(p.targetMarker))add("Manuel Z / R: hedef VAR ve YOK örneklerini tanıt")','            if(enabled.any{it.kind==Kind.SKILL && it.timed})add("Manuel Z / R: skill simgelerini tanıt, yalnız zamanlayıcıyı kapat")')
m=src/"MainActivity.kt"
rep(m,'button("Manuel Z / R modu")','button("Manuel Z / R + Skill")')
rep(m,'mode=Mode.MANUAL_R,autoTarget=false,actions=q.actions.map{a->when(a.kind){Kind.TARGET->a.copy(enabled=false);Kind.ATTACK->a.copy(timed=false);else->a}}','mode=Mode.MANUAL_R,autoTarget=false,targetMarker=null,actions=q.actions.map{a->when(a.kind){Kind.TARGET->a.copy(enabled=false);Kind.ATTACK,Kind.SKILL->a.copy(timed=false);else->a}}')
rep(m,'Manuel Z / R: hedefi sen seç. Hedef VAR iken yalnız R tekrarlanır; hedef kaybolursa saldırı bekler. Etkin potlar kendi sürelerinde çalışır. Skill dizisi diğer modlarda korunur.','Manuel Z / R + Skill: Z sende. Hedef okuması kapalı; R ve etkin skiller durdurana kadar çalışır. Canlı OCR düğmesi oyundaki panelde. MP pot alt aralığı 1800 ms.')
rep(m,'RC21: Bar okuma kapalı; kritik HP durdurması ve minimum mana eşiği çalışmaz. MP pot: en az 2000 ms; HP pot yalnız elle etkinleştirilirse süreli çalışır.','RC23: Bar okuma kapalı; kritik HP durdurması ve minimum mana eşiği çalışmaz. MP pot: en az 1800 ms; HP pot yalnız elle etkinleştirilirse süreli çalışır.')
s=src/"Store.kt"
rep(s,'Action("mp","MP pot",Kind.MP,priority=1,intervalMs=2000)','Action("mp","MP pot",Kind.MP,priority=1,intervalMs=1800)')
rep(s,'.put("barless",p.barless)','.put("barless",p.barless).put("rc23Mana",true)')
rep(s,'Kind.MP->a.copy(intervalMs=2000,timed=false)','Kind.MP->a.copy(intervalMs=1800,timed=false)')
rep(s,'''                else->a
            }})
        }''','''                else->a
            }})
        }.let{p->
            val migrated=if(o.optBoolean("rc23Mana",false))p else p.copy(actions=p.actions.map{a->if(a.kind==Kind.MP)a.copy(intervalMs=1800,timed=false) else a})
            if(migrated.mode==Mode.MANUAL_R)migrated.copy(autoTarget=false,targetMarker=null,actions=migrated.actions.map{a->when(a.kind){
                Kind.TARGET->a.copy(enabled=false)
                Kind.SKILL,Kind.ATTACK->a.copy(timed=false)
                else->a
            }}) else migrated
        }''')
# Keep the user-set mana interval; observations remain visible but do not raise it.
perf=src/"Performance.kt"
rep(perf,'        if(!a.enabled || !p.mode.allows(a.kind)','        if(p.barless && a.kind==Kind.MP)return null\n        if(!a.enabled || !p.mode.allows(a.kind)')
d=src/"Diagnostics.kt"
rep(d,'        p.targetMarker?.let{check("Hedef",area(it.point,it.point,radius))}','        if(p.mode!=Mode.MANUAL_R)p.targetMarker?.let{check("Hedef",area(it.point,it.point,radius))}')
rep(d,'if(a.timed)1.0 else radius','if(a.timed)1.0 else if(CooldownText.supports(a.kind))maxOf(radius,kotlin.math.min(p.width,p.height)*.022+1.0) else radius')
rules=src/"TextRules.kt"
rep(rules,'    fun clear(raw:String?)=raw!=null && raw.isBlank()','''    fun clear(raw:String?)=raw!=null && raw.isBlank()
    // Only a matching visual icon may provide fallback; visible numeric countdowns block.
    fun ready(raw:String?,matched:Boolean,visualFallback:Boolean):Boolean =
        matched && (clear(raw) || (visualFallback && millis(raw)==null))
    fun detail(raw:String?,matched:Boolean,visualFallback:Boolean):String = when{
        millis(raw)!=null -> "Sayaç: "+raw!!.trim()+" sn"
        !matched -> "Simge eşleşmedi"
        clear(raw) -> "Sayaç yok / simge eşleşti"
        visualFallback -> "OCR okunamadı / simge yedeği"
        else -> "OCR okunamadı / bekle"
    }''')
k=src/"KnightService.kt"
rep(k,'    private var status:TextView?=null','''    private var status:TextView?=null
    private var ocrStatus:TextView?=null
    private var ocrExpanded=false
    private var ocrLatest="OCR: Başlatınca ölçüm gösterilir."''')
rep(k,'            tools.addView(btn("Konum"){rebuildPanel(panelLayout.move())})','''            tools.addView(btn("Konum"){rebuildPanel(panelLayout.move())})
            tools.addView(btn("OCR"){
                ocrExpanded=!ocrExpanded
                ocrStatus?.visibility=if(ocrExpanded)View.VISIBLE else View.GONE
            })''')
rep(k,'        val gravity=when(panelLayout.dock){','''        if(!panelLayout.compact){
            ocrStatus=TextView(this).apply{
                text=ocrLatest;textSize=10f;setTextColor(0xFFBFE3FF.toInt())
                maxWidth=dp(340);maxLines=19
                visibility=if(ocrExpanded)View.VISIBLE else View.GONE
            }
            l.addView(ocrStatus)
        }
        val gravity=when(panelLayout.dock){''')
rep(k,'panel=null;status=null}','panel=null;status=null;ocrStatus=null}')
rep(k,'val target=p.targetMarker?.let{Vision.presence(f,it)} ?: Presence.UNKNOWN','val target=if(p.mode==Mode.MANUAL_R)Presence.UNKNOWN else p.targetMarker?.let{Vision.presence(f,it)} ?: Presence.UNKNOWN')
rep(k,'''                val ready=p.actions.filter{a->a.enabled && a.point!=null && !a.timed &&
                    Vision.similarity(a.reference,Vision.patch(f,a.point))>=a.threshold &&
                    (!p.learn || !CooldownText.supports(a.kind) || CooldownText.clear(reading.cooldowns[a.id]))
                }.map{it.id}.toSet()''','''                val active=p.actions.filter{a->a.enabled && p.mode.allows(a.kind) && a.point!=null && !a.timed}
                val scores=active.associate{a->a.id to Vision.similarity(a.reference,Vision.patch(f,a.point!!))}
                val ready=active.filter{a->
                    val matched=(scores[a.id]?:0.0)>=a.threshold
                    when{
                        p.barless && a.kind==Kind.MP -> matched
                        !p.learn || !CooldownText.supports(a.kind) -> matched
                        else -> CooldownText.ready(reading.cooldowns[a.id],matched,p.mode==Mode.MANUAL_R && a.kind==Kind.SKILL)
                    }
                }.map{it.id}.toSet()''')
rep(k,'''                if(p.mode==Mode.MANUAL_R && !e.paused(SystemClock.elapsedRealtime())){
                    val status=when(target){Presence.PRESENT->"Hedef VAR • R";Presence.ABSENT->"Z ile hedef seç";Presence.UNKNOWN->"Hedef belirsiz • R bekliyor"}
                    say("$status • ${e.taps} dokunuş")
                }
                when(val d=e.decide(Reading(hp,mp,ready,target,buff,signals,reading),SystemClock.elapsedRealtime())){'''.replace(r'\$', '$'),'''                val now=SystemClock.elapsedRealtime()
                val d=e.decide(Reading(hp,mp,ready,target,buff,signals,reading),now)
                if(p.mode==Mode.MANUAL_R && !e.paused(now))say("Z manuel • R / Skill • ${e.taps} dokunuş • OCR ${lastAnalysisMs} ms")
                val learned=e.observations().associateBy{it.id}
                ocrLatest=buildString{
                    append("OCR ham değer | simge | basış | süre\\n")
                    append("Son karar: "+when(d){is Decision.Tap->d.action.name;is Decision.Stop->d.reason;Decision.Wait->"Bekle"}+"\\n")
                    for(a in active.filter{CooldownText.supports(it.kind)}){
                        val score=scores[a.id]?:0.0
                        val raw=reading.cooldowns[a.id]
                        val matched=score>=a.threshold
                        val elapsed=e.lastAction(a.id)?.let{(now-it).coerceAtLeast(0L)}
                        val remain=e.intervalRemaining(a,now)
                        val why=when{
                            e.paused(now)->"Mola"
                            !matched->"Simge yok"
                            p.barless && a.kind==Kind.MP && remain>0->"Aralık"
                            p.barless && a.kind==Kind.MP->"Simge / süre"
                            !p.learn->"OCR kapalı"
                            CooldownText.millis(raw)!=null->"Sayaç var"
                            a.id !in ready->"OCR belirsiz"
                            remain>0->"Aralık"
                            raw==null || (!CooldownText.clear(raw) && CooldownText.millis(raw)==null)->"Simge yedeği"
                            else->"Simge doğrulandı"
                        }
                        append(a.name+" ["+(raw?.take(12)?.ifBlank{"boş"}?:"?")+"] %"+(score*100).toInt()+" • "+why)
                        append(" • #"+e.actionCount(a.id)+" • son "+(elapsed?.let{"${it}ms"}?:"—"))
                        append(" • bekle ${remain}ms • ölçüm "+(learned[a.id]?.let{"${it.medianMs}ms/${it.samples}"}?:"—")+"\\n")
                    }
                }.trimEnd()
                ocrStatus?.text=ocrLatest
                when(d){'''.replace(r'\$', '$'))
rep(k,'        val tile=128\n        val pad=20','        val tile=192\n        val pad=24')
rep(k,'val radius=kotlin.math.max(6,(minOf(b.width,b.height)*.012).toInt())\n                actions.forEachIndexed{i,a->','actions.forEachIndexed{i,a->\n                    val radius=kotlin.math.max(6,(minOf(b.width,b.height)*(if(a.kind==Kind.SKILL).022 else .012)).toInt())')
rep(k,'a.name+": "+CooldownText.label(reading.cooldowns[a.id])+" / "+(if(match && CooldownText.clear(reading.cooldowns[a.id]))"Simge eşleşti" else "Hazır doğrulanmadı")','a.name+": "+CooldownText.detail(reading.cooldowns[a.id],match,p.mode==Mode.MANUAL_R && a.kind==Kind.SKILL)+" / ham OCR: "+(reading.cooldowns[a.id]?.ifBlank{"boş"}?:"?")')
# Preflight scans precisely the same enabled actions as the runtime.
rep(k,'p.actions.filter{p.learn && it.enabled && !it.timed && CooldownText.supports(it.kind)}','p.actions.filter{p.learn && it.enabled && p.mode.allows(it.kind) && !it.timed && CooldownText.supports(it.kind)}')
for path in (m,d):rep(path,"1.0 RC22","1.0 RC23")
rep(root/"app/build.gradle.kts",'versionCode = 31; versionName = "1.0-rc22"','versionCode = 32; versionName = "1.0-rc23"')
rep(root/"scripts/build-apk.sh","versionCode='31' versionName='1\\.0-rc22'","versionCode='32' versionName='1\\.0-rc23'")
rep(root/"tests/build_guard_test.py","v=31; min=30; target=35","v=32; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc22'","versionName='1.0-rc23'")
t=root/"tests/EngineTest.kt"
rep(t,'test("barless mana respects 2000 ms",pe.decide(Reading(null,null,setOf("mp")),2099)==Decision.Wait)','test("barless mana respects 1800 ms",pe.decide(Reading(null,null,setOf("mp")),1899)==Decision.Wait)')
rep(t,'test("barless mana due",pe.decide(Reading(null,null,setOf("mp")),2100)==Decision.Tap(mp))','test("barless mana due",pe.decide(Reading(null,null,setOf("mp")),1900)==Decision.Tap(mp))')
# RC22 tests described target gating; replace with tests for target-independent mode and fair R/skill selection.
start=t.read_text()
a=start.index('    val manualAttack=Action("manual-r"')
b=start.index('    val manual=Engine(tp.copy(autoTarget=false),0)',a)
start=start[:a]+'''    val manualAttack=Action("manual-r","R",Kind.ATTACK,true,30,1000,pt)
    val rp=tp.copy(mode=Mode.MANUAL_R,barless=true,targetMarker=null,actions=listOf(manualAttack,target,skill,mp))
    val re=Engine(rp,0)
    val rready=setOf("manual-r","t","s")
    test("manual R never selects Z",re.decide(Reading(null,null,setOf("t"),Presence.ABSENT),100)==Decision.Wait)
    test("manual R no target required",re.decide(Reading(null,null,rready,Presence.UNKNOWN),100)==Decision.Tap(manualAttack))
    re.completed(manualAttack,100,true)
    test("manual skill follows R",re.decide(Reading(null,null,rready,Presence.ABSENT),600)==Decision.Tap(skill))
    re.completed(skill,600,true)
    test("manual R repeats without target",re.decide(Reading(null,null,rready,Presence.ABSENT),1100)==Decision.Tap(manualAttack))
    re.completed(manualAttack,1100,true)
    test("manual R checks its interval",re.decide(Reading(null,null,setOf("manual-r"),Presence.UNKNOWN),1500)==Decision.Wait)
    test("manual R never taps unverified skill",re.decide(Reading(null,null,setOf("t"),Presence.PRESENT),2200)==Decision.Wait)
    test("manual R mana without target",re.decide(Reading(null,null,setOf("mp"),Presence.ABSENT),2300)==Decision.Tap(mp))
    re.completed(mp,2300,true)
    test("manual mana waits",re.decide(Reading(null,null,setOf("mp")),4099)==Decision.Wait)
    test("manual mana 1800",re.decide(Reading(null,null,setOf("mp")),4100)==Decision.Tap(mp))
    test("manual counts",re.actionCount("manual-r")==2 && re.lastAction("manual-r")==1100L)
    test("manual mode includes skill excludes Z",Mode.MANUAL_R.allows(Kind.SKILL) && !Mode.MANUAL_R.allows(Kind.TARGET))
    test("OCR fallback still requires visual match",!CooldownText.ready(null,false,true))
    test("OCR fallback may use verified icon",CooldownText.ready(null,true,true))
    test("visible decimal blocks fallback",!CooldownText.ready("0,6",true,true))
    test("visible zero blocks fallback",!CooldownText.ready("0",true,true))
    test("invalid OCR without fallback waits",!CooldownText.ready("?",true,false))
'''+start[b:]
t.write_text(start)
print("RC23: manual Z / R + skill, target-independent manual mode, 1800ms mana, expanded OCR and live diagnostic panel")
