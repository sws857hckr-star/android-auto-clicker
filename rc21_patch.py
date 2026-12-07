from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:100]}")
    path.write_text(s.replace(old,new))
e=src/"Engine.kt"
rep(e,'val autoIntervals:Boolean=false)','val autoIntervals:Boolean=false,val barless:Boolean=false)')
rep(e,'if(r.hp != null && r.hp <= profile.stopHp)','if(!profile.barless && r.hp != null && r.hp <= profile.stopHp)')
rep(e,'val missingHp=profile.hp!=null && r.hp==null','val missingHp=!profile.barless && profile.hp!=null && r.hp==null')
rep(e,'val missingMp=profile.mp!=null && r.mp==null','val missingMp=!profile.barless && profile.mp!=null && r.mp==null')
rep(e,'now-it >= a.intervalMs.coerceAtLeast(250)','now-it >= a.intervalMs.coerceAtLeast(if(profile.barless && a.kind==Kind.MP)2000L else 250L)')
rep(e,'Kind.HP -> r.hp != null && r.hp < profile.hpLimit','Kind.HP -> if(profile.barless)true else r.hp != null && r.hp < profile.hpLimit')
rep(e,'Kind.MP -> r.mp != null && r.mp < profile.mpLimit','Kind.MP -> if(profile.barless)true else r.mp != null && r.mp < profile.mpLimit')
rep(e,'Kind.SKILL -> a.minMana == 0 || (r.mp != null && r.mp >= a.minMana)','Kind.SKILL -> profile.barless || a.minMana == 0 || (r.mp != null && r.mp >= a.minMana)')
rep(e,'val lowHp=r.hp != null && r.hp < profile.hpLimit','val lowHp=!profile.barless && r.hp != null && r.hp < profile.hpLimit')
rep(e,'val lowMp=r.mp != null && r.mp < profile.mpLimit','val lowMp=!profile.barless && r.mp != null && r.mp < profile.mpLimit')
rep(e,'        if(lowHp || lowMp){comboAt=null;resetSequence(now)}','''        if(lowHp || lowMp){comboAt=null;resetSequence(now)}
        if(profile.barless){
            val pot=eligible.filter{it.kind==Kind.HP || it.kind==Kind.MP}.minByOrNull{if(it.kind==Kind.MP)0 else 1}
            if(pot!=null)return Decision.Tap(pot)
        }''')
s=src/"Store.kt"
rep(s,'return try { decode(JSONObject(raw)) }','return try { decode(JSONObject(raw)) }')
rep(s,'Action("mp","MP pot",Kind.MP,priority=1,intervalMs=1500)','Action("mp","MP pot",Kind.MP,priority=1,intervalMs=2000)')
rep(s,'intervalMs=5000)))\n    fun saveSession','intervalMs=5000)),barless=true)\n    fun saveSession')
rep(s,'.put("autoIntervals",p.autoIntervals)','.put("autoIntervals",p.autoIntervals).put("barless",p.barless)')
rep(s,'o.optBoolean("autoIntervals",false))','''o.optBoolean("autoIntervals",false),o.optBoolean("barless",true)).let{p->
            if(o.has("barless"))p else p.copy(barless=true,actions=p.actions.map{a->when(a.kind){
                Kind.MP->a.copy(intervalMs=2000,timed=false)
                Kind.HP->a.copy(enabled=false)
                else->a
            }})
        }''')
l=src/"Learning.kt"
rep(l,'if(a.kind==Kind.HP && p.hp==null)','if(!p.barless && a.kind==Kind.HP && p.hp==null)')
rep(l,'if((a.kind==Kind.MP || a.minMana>0) && p.mp==null)','if(!p.barless && (a.kind==Kind.MP || a.minMana>0) && p.mp==null)')
rep(l,'if(b!=null && (!b.start.valid()','if(!p.barless && b!=null && (!b.start.valid()')
k=src/"KnightService.kt"
rep(k,'if(p.actions.any{it.enabled && p.mode.allows(it.kind) && ((it.kind==Kind.HP','if(!p.barless && p.actions.any{it.enabled && p.mode.allows(it.kind) && ((it.kind==Kind.HP')
rep(k,'if(p.actions.any{it.enabled && p.mode.allows(it.kind) && it.minMana>0}','if(!p.barless && p.actions.any{it.enabled && p.mode.allows(it.kind) && it.minMana>0}')
rep(k,'val hp=p.hp?.let{Vision.level(f,it)};val mp=p.mp?.let{Vision.level(f,it)}','val hp=if(p.barless)null else p.hp?.let{Vision.level(f,it)};val mp=if(p.barless)null else p.mp?.let{Vision.level(f,it)}')
d=src/"Diagnostics.kt"
rep(d,'val level=bar?.let{Vision.level(f,it)};lines.add','if(p.barless){lines.add("$name: bar okuma kapalı");continue}\n            val level=bar?.let{Vision.level(f,it)};lines.add')
rep(d,'for((n,bar) in listOf("HP" to p.hp,"MP" to p.mp))','if(!p.barless)for((n,bar) in listOf("HP" to p.hp,"MP" to p.mp))')
rep(d,'val needed=p.actions.any{','if(p.barless){add(SetupItem("$name çubuğu",SetupState.OPTIONAL,"Bar okuma kapalı"));continue}\n            val needed=p.actions.any{')
m=src/"MainActivity.kt"
rep(m,'button("HP / MP / süre ayarları"){editLimits(p)}','button("HP / MP / süre ayarları"){editLimits(p)}')
rep(m,'root.addView(button("HP / MP / süre ayarları"){editLimits(p)})','''root.addView(text("RC21: Bar okuma kapalı; kritik HP durdurması ve minimum mana eşiği çalışmaz. MP pot: en az 2000 ms; HP pot yalnız elle etkinleştirilirse süreli çalışır.",14f,gold))
        root.addView(button("HP / MP / süre ayarları"){editLimits(p)})''')
for path in (m,d):rep(path,"1.0 RC20","1.0 RC21")
rep(root/"app/build.gradle.kts",'versionCode = 29; versionName = "1.0-rc20"','versionCode = 30; versionName = "1.0-rc21"')
rep(root/"scripts/build-apk.sh","versionCode='29' versionName='1\\.0-rc20'","versionCode='30' versionName='1\\.0-rc21'")
rep(root/"tests/build_guard_test.py","v=29; min=30; target=35","v=30; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc20'","versionName='1.0-rc21'")
rep(root/"tests/EngineTest.kt",'    val all=setOf("s","s2","hp","mp")','''    val all=setOf("s","s2","hp","mp")
    val periodic=p.copy(barless=true,actions=listOf(mp,skill))
    val pe=Engine(periodic,0)
    test("barless mana first",pe.decide(Reading(null,null,all),100)==Decision.Tap(mp))
    pe.completed(mp,100,true)
    test("barless skill while mana waiting",pe.decide(Reading(null,null,all),1000)==Decision.Tap(skill))
    test("barless mana respects 2000 ms",pe.decide(Reading(null,null,setOf("mp")),2099)==Decision.Wait)
    test("barless mana due",pe.decide(Reading(null,null,setOf("mp")),2100)==Decision.Tap(mp))
    test("barless mana icon not ready",pe.decide(Reading(null,null,emptySet()),2100)==Decision.Wait)''')
print("RC21 barless periodic mana with existing icon verification")
