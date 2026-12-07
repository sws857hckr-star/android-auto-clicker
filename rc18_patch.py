from pathlib import Path

root = Path(__file__).resolve().parent
src = root / "app/src/main/java/com/knightsmart/assistant"

def rep(path, old, new):
    data = path.read_text()
    if data.count(old) != 1:
        raise RuntimeError(f"Unexpected RC17 source: {path}: {old[:100]}")
    path.write_text(data.replace(old, new))

def allrep(path, old, new, count):
    data = path.read_text()
    if data.count(old) != count:
        raise RuntimeError(f"Unexpected occurrence count: {path}: {old}")
    path.write_text(data.replace(old,new))

service=src/"KnightService.kt"
rules=src/"TextRules.kt"
rep(rules,'val lootName:String?=null)','val lootName:String?=null,val cooldowns:Map<String,String> = emptyMap())')
with rules.open("a") as f:
    f.write('''
/** Blank text alone is not readiness; the original visual template must also match. */
object CooldownText {
    fun supports(kind:Kind)=kind in setOf(Kind.SKILL,Kind.HP,Kind.MP)
    fun millis(raw:String?):Long? {
        val s=raw?.trim()?.replace(',','.') ?: return null
        if(!s.matches(Regex("[0-9]{1,3}(?:[.][0-9]{1,3})?")))return null
        val ms=(s.toDoubleOrNull()?.times(1000))?.toLong() ?: return null
        return ms.takeIf{it in 0..180000}
    }
    fun clear(raw:String?)=raw!=null && raw.isBlank()
    fun label(raw:String?):String = when {
        raw==null -> "OCR belirsiz"
        raw.isBlank() -> "Sayaç görünmüyor"
        millis(raw)!=null -> "Sayaç: "+raw.trim()+" sn"
        else -> "Sayaç belirsiz"
    }
}
''')
rep(service,'"$label tam doluyken sol iç kenara dokun"','"$label bar sıfır noktası (%0) — bar tam doluyken dokun"')
rep(service,'"$label sağ iç kenara dokun"','"$label bar tam dolu noktası (%100) — aynı hizada dokun"')
rep(service,'p.actions.map{it.name}+Signal.values()', 'p.actions.map{when(it.kind){Kind.ATTACK->"Normal saldırı (R)";Kind.TARGET->"Mob seçme (Z)";else->it.name}}+Signal.values()')
rep(service,'val ready=p.actions.filter{it.enabled && it.point!=null && !it.timed && Vision.similarity(it.reference,Vision.patch(f,it.point))>=it.threshold}.map{it.id}.toSet()', '''val ready=p.actions.filter{a->a.enabled && a.point!=null && !a.timed &&
                    Vision.similarity(a.reference,Vision.patch(f,a.point))>=a.threshold &&
                    (!p.learn || !CooldownText.supports(a.kind) || CooldownText.clear(reading.cooldowns[a.id]))
                }.map{it.id}.toSet()''')
rep(service,'val areas=p.textConfig.areas.entries.toList()\n        if(areas.isEmpty()){done(TextReading());return}', '''val areas=p.textConfig.areas.entries.toList()
        val cooldownActions=p.actions.filter{p.learn && it.enabled && p.mode.allows(it.kind) && !it.timed && it.point?.valid()==true && CooldownText.supports(it.kind)}
        if(areas.isEmpty() && cooldownActions.isEmpty()){done(TextReading());return}''')
rep(service,'val results=mutableMapOf<TextArea,String>();busy=true','val results=mutableMapOf<TextArea,String>();var cooldowns:Map<String,String> = emptyMap();busy=true')
rep(service,'done(TextRules.parse(results))','done(TextRules.parse(results).copy(cooldowns=cooldowns))')
rep(service,'if(i>=areas.size || !running || t!=token){finish();return}', '''if((!running && !testing) || t!=token){finish();return}
            if(i>=areas.size){
                if(cooldownActions.isEmpty()){finish();return}
                readCooldownAtlas(b,cooldownActions){result->
                    if(!finished && t==token){cooldowns=result;finish()}
                }
                return
            }''')
rep(service,'    private fun menu(){','''    // One OCR request for all central icon crops; no screenshot leaves the device.
    private fun readCooldownAtlas(b:Bitmap,actions:List<Action>,done:(Map<String,String>)->Unit){
        val cols=4
        val tile=128
        val pad=20
        val width=cols*tile
        val height=((actions.size+cols-1)/cols)*tile
        if(actions.isEmpty() || actions.size>64){done(emptyMap());return}
        val atlas=try{
            Bitmap.createBitmap(width,height,Bitmap.Config.ARGB_8888).also{out->
                val canvas=android.graphics.Canvas(out)
                canvas.drawColor(Color.BLACK)
                val paint=android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG)
                val radius=kotlin.math.max(6,(minOf(b.width,b.height)*.012).toInt())
                actions.forEachIndexed{i,a->
                    val pt=a.point!!
                    val x=(pt.x*(b.width-1)).toInt()
                    val y=(pt.y*(b.height-1)).toInt()
                    val left=(x-radius).coerceIn(0,b.width-1)
                    val top=(y-radius).coerceIn(0,b.height-1)
                    val right=(x+radius+1).coerceIn(left+1,b.width)
                    val bottom=(y+radius+1).coerceIn(top+1,b.height)
                    val dx=(i%cols)*tile
                    val dy=(i/cols)*tile
                    canvas.drawBitmap(b,android.graphics.Rect(left,top,right,bottom),android.graphics.Rect(dx+pad,dy+pad,dx+tile-pad,dy+tile-pad),paint)
                }
            }
        }catch(_:Exception){done(emptyMap());return}
        try{
            recognizer.process(InputImage.fromBitmap(atlas,0)).addOnCompleteListener(mainExecutor){task->
                val result=try{
                    if(!task.isSuccessful)emptyMap()
                    else{
                        val pieces=mutableMapOf<Int,MutableList<Pair<Int,String>>>()
                        val invalid=mutableSetOf<Int>()
                        for(block in task.result.textBlocks)for(line in block.lines)for(element in line.elements){
                            val r=element.boundingBox ?: continue
                            val col=r.centerX()/tile;val row=r.centerY()/tile
                            val index=row*cols+col
                            if(col !in 0 until cols || index !in actions.indices)continue
                            if(r.left<col*tile || r.right>(col+1)*tile || r.top<row*tile || r.bottom>(row+1)*tile){invalid.add(index);continue}
                            pieces.getOrPut(index){mutableListOf()}.add(r.left to element.text)
                        }
                        actions.mapIndexed{i,a->a.id to if(i in invalid)"?" else pieces[i].orEmpty().sortedBy{it.first}.joinToString(""){it.second}}.toMap()
                    }
                }catch(_:Exception){emptyMap()}
                finally{atlas.recycle()}
                done(result)
            }
        }catch(_:Exception){atlas.recycle();done(emptyMap())}
    }

    private fun menu(){''')
rep(service,'val result=try{if(b==null || !gameActive(p))FrameCheck(false,listOf("Ekran okunamadı veya oyun değişti")) else ReadOnlyCalibration.inspect(p,BFrame(b))}catch(_:Exception){FrameCheck(false,listOf("Ekran analizi başarısız"))}finally{b?.recycle()}\n                frames.add(result)\n                if(!result.usable || frames.size>=MultiFrameCheck.COUNT)finish() else h.postDelayed({next()},650)', '''val result=try{if(b==null || !gameActive(p))FrameCheck(false,listOf("Ekran okunamadı veya oyun değişti")) else ReadOnlyCalibration.inspect(p,BFrame(b))}catch(_:Exception){FrameCheck(false,listOf("Ekran analizi başarısız"))}
                fun addResult(value:FrameCheck){
                    if(t!=token)return
                    frames.add(value)
                    if(!value.usable || frames.size>=MultiFrameCheck.COUNT)finish() else h.postDelayed({next()},650)
                }
                if(b==null || !result.usable){b?.recycle();addResult(result);return@capture}
                readText(b,p,t){reading->
                    val lines=p.actions.filter{p.learn && it.enabled && !it.timed && CooldownText.supports(it.kind)}.map{a->
                        val match=a.point?.let{Vision.similarity(a.reference,Vision.patch(BFrame(b),it))>=a.threshold}==true
                        a.name+": "+CooldownText.label(reading.cooldowns[a.id])+" / "+(if(match && CooldownText.clear(reading.cooldowns[a.id]))"Simge eşleşti" else "Hazır doğrulanmadı")
                    }
                    b.recycle()
                    addResult(result.copy(lines=result.lines+lines))
                }''')
rep(service,'Skill kullanımı, OCR ve gerçek cooldown doğrulanmadı.','OCR gözlemdir; oyun içi kullanım ve kesin süre henüz doğrulanmış değildir.')
rep(service,'say("','say("') if False else None
# Show observed countdowns in the running panel without interpreting blank text as a number.
rep(service,'Pot ${reading.hpCount?:"—"}/${reading.mpCount?:"—"}")'.replace(r'\$', '$'),'''Pot ${reading.hpCount?:"—"}/${reading.mpCount?:"—"} • Sayaç "+reading.cooldowns.filterValues{CooldownText.millis(it)!=null}.entries.take(3).joinToString(" "){(id,v)->"$id:$v"} )'''.replace(r'\$', '$'))
engine=src/"Engine.kt"
rep(engine,'profile.learn && it.enabled && it.kind==Kind.SKILL && !it.timed','profile.learn && it.enabled && CooldownText.supports(it.kind) && !it.timed')
perf=src/"Performance.kt"
rep(perf,'if(a.kind!=Kind.SKILL || a.timed || a.point?.valid()!=true || a.reference.size!=81)return null','if(!CooldownText.supports(a.kind) || a.timed || a.point?.valid()!=true || a.reference.size!=81)return null')
store=src/"Store.kt"
allrep(store,'it.kind==Kind.SKILL && !it.timed','CooldownText.supports(it.kind) && !it.timed',2)
rep(store,'Action("attack","Normal saldırı",Kind.ATTACK','Action("attack","Normal saldırı (R)",Kind.ATTACK')
rep(store,'Action("target","Hedef seç (periyodik)",Kind.TARGET','Action("target","Mob seçme (Z)",Kind.TARGET')
main=src/"MainActivity.kt"
rep(main,'1.0 RC17','1.0 RC18')
rep(main,'Skill simgesi toparlanma süresini gözle','Skill ve pot sayaçlarını oku / sürelerini öğren')
rep(main,'Uzun dönem skill ölçümleri','Uzun dönem skill ve pot ölçümleri')
rep(main,'Oturum sonunda güvenilir süreleri otomatik güncelle','Oturum sonunda güvenilir skill/pot sürelerini otomatik güncelle')
rep(main,'Gözlemler kesin cooldown değildir. Otomatik seçenek kapalıysa öneriler yalnız onayla uygulanır; minimum süre azalmaz.','Sayaç OCR ondalıklı değerleri okur; rakam yoksa simge ayrıca doğrulanır. Süre gözlemi örnekleme aralığına bağlıdır. Otomatik güncelleme yalnız güvenilir alt sınırı artırır.')
rep(src/"Diagnostics.kt",'1.0 RC17','1.0 RC18')
rep(root/"app/build.gradle.kts",'versionCode = 26; versionName = "1.0-rc17"','versionCode = 27; versionName = "1.0-rc18"')
rep(root/"scripts/build-apk.sh","versionCode='26' versionName='1\\.0-rc17'","versionCode='27' versionName='1\\.0-rc18'")
rep(root/"tests/build_guard_test.py","v=26; min=30; target=35","v=27; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc17'","versionName='1.0-rc18'")
test=root/"tests/EngineTest.kt"
rep(test,'    val pt=Point(.5,.5);','''    test("decimal cooldown",CooldownText.millis("0.3")==300L)
    test("comma cooldown",CooldownText.millis("1,25")==1250L)
    test("millisecond digits",CooldownText.millis("0.001")==1L)
    test("integer cooldown",CooldownText.millis("2")==2000L)
    test("visible zero not ready",!CooldownText.clear("0"))
    test("invalid OCR not ready",!CooldownText.clear("?") && CooldownText.millis("?")==null)
    test("missing OCR not ready",!CooldownText.clear(null))
    test("blank OCR still needs visual match",CooldownText.clear(""))
    test("pot learning supported",CooldownText.supports(Kind.HP) && CooldownText.supports(Kind.MP))
    val pt=Point(.5,.5);''')
print("RC18 OCR, pot learning and calibration labels applied")
