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
enum class SkillState(val label:String){
    READY("Hazır / sarı sayaç yok"),YELLOW("Beklemede / sarı sayaç"),
    SHADE("Beklemede / koyu gölge"),MISMATCH("Simge doğrulanmadı")
}
object SkillVisual {
    const val COLS=41
    const val ROWS=29
    fun yellow(c:Int):Boolean{
        val r=c shr 16 and 255;val g=c shr 8 and 255;val b=c and 255
        return r>=150 && g>=145 && minOf(r,g)-b>=30 && g>=r*.78 && r>=g*.78
    }
    fun crop(f:Frame,p:Point,skill:Boolean=true):IntArray{
        val side=minOf(f.width,f.height)
        val rx=maxOf(6.0,side*(if(skill).038 else .012))
        val ry=maxOf(5.0,side*(if(skill).026 else .012))
        return IntArray(COLS*ROWS){i->
            val x=(p.x*(f.width-1)+(i%COLS-20)*rx/20).toInt().coerceIn(0,f.width-1)
            val y=(p.y*(f.height-1)+(i/COLS-14)*ry/14).toInt().coerceIn(0,f.height-1)
            f.pixel(x,y)
        }
    }
    fun yellowFraction(pixels:IntArray)=if(pixels.isEmpty())0.0 else pixels.count{yellow(it)}.toDouble()/pixels.size
    private fun light(c:Int)=((c shr 16 and 255)+(c shr 8 and 255)+(c and 255))/3.0
    fun shadeFraction(reference:List<Int>,current:List<Int>):Double{
        if(reference.size!=81 || current.size!=81)return 0.0
        val lit=reference.indices.filter{light(reference[it])>=55}
        if(lit.size<12)return 0.0
        return lit.count{val old=light(reference[it]); val now=light(current[it]);now<=old*.70 && old-now>=22}.toDouble()/lit.size
    }
    fun inspect(f:Frame,a:Action):SkillState{
        val pt=a.point ?:return SkillState.MISMATCH
        if(!pt.valid() || a.reference.size!=81 || f.width<2 || f.height<2)return SkillState.MISMATCH
        val current=Vision.patch(f,pt)
        if(yellowFraction(crop(f,pt))>=.035)return SkillState.YELLOW
        if(shadeFraction(a.reference,current)>=.30)return SkillState.SHADE
        return if(Vision.similarity(a.reference,current)>=a.threshold)SkillState.READY else SkillState.MISMATCH
    }
}
''')
k=src/"KnightService.kt"
rep(k,'''                    (!CooldownText.supports(a.kind) || a.kind==Kind.MP || !p.learn ||
                        CooldownText.ready(fastText.cooldowns[a.id],true,a.kind==Kind.SKILL))''','''                    (if(a.kind==Kind.SKILL)SkillVisual.inspect(f,a)==SkillState.READY
                    else !CooldownText.supports(a.kind) || a.kind==Kind.MP || !p.learn ||
                        CooldownText.ready(fastText.cooldowns[a.id],true,false))''')
rep(k,'                val ready=active.filter{a->','''                val visualSkills=if(fastMode(p))active.filter{it.kind==Kind.SKILL}.associate{it.id to SkillVisual.inspect(f,it)} else emptyMap()
                val ready=active.filter{a->''')
rep(k,'                        p.barless && a.kind==Kind.MP -> matched','''                        fastMode(p) && a.kind==Kind.SKILL -> visualSkills[a.id]==SkillState.READY && CooldownText.millis(reading.cooldowns[a.id])==null
                        p.barless && a.kind==Kind.MP -> matched''')
rep(k,'                            !matched->"Simge yok"','''                            visualSkills[a.id]!=null && visualSkills[a.id]!=SkillState.READY->visualSkills.getValue(a.id).label
                            !matched->"Simge yok"''')
rep(k,'                            raw==null || (!CooldownText.clear(raw) && CooldownText.millis(raw)==null)->"Simge yedeği"','''                            visualSkills[a.id]==SkillState.READY->"Hazır / sarı yok"
                            raw==null || (!CooldownText.clear(raw) && CooldownText.millis(raw)==null)->"Simge yedeği"''')
rep(k,'                    canvas.drawBitmap(b,android.graphics.Rect(left,top,right,bottom),android.graphics.Rect(dx+pad,dy+pad,dx+tile-pad,dy+tile-pad),paint)','''                    // Pale-yellow countdown glyphs only. White inventory counts and colored icon artwork are excluded.
                    val pixels=SkillVisual.crop(BFrame(b),pt,a.kind==Kind.SKILL)
                    val mask=IntArray(pixels.size){j->if(SkillVisual.yellow(pixels[j]))Color.WHITE else Color.BLACK}
                    val glyphs=Bitmap.createBitmap(mask,SkillVisual.COLS,SkillVisual.ROWS,Bitmap.Config.ARGB_8888)
                    try{
                        canvas.drawBitmap(glyphs,null,android.graphics.Rect(dx+pad,dy+pad,dx+tile-pad,dy+tile-pad),paint)
                    }finally{glyphs.recycle()}''')
# No longer needed after changing the atlas crop to the shared mask.
rep(k,'''                    val radius=kotlin.math.max(6,(minOf(b.width,b.height)*(if(a.kind==Kind.SKILL).022 else .012)).toInt())
                    val pt=a.point!!
                    val x=(pt.x*(b.width-1)).toInt()
                    val y=(pt.y*(b.height-1)).toInt()
                    val left=(x-radius).coerceIn(0,b.width-1)
                    val top=(y-radius).coerceIn(0,b.height-1)
                    val right=(x+radius+1).coerceIn(left+1,b.width)
                    val bottom=(y+radius+1).coerceIn(top+1,b.height)''','''                    val pt=a.point!!''')
rep(k,'a.name+": "+CooldownText.detail(reading.cooldowns[a.id],match,p.mode==Mode.MANUAL_R && a.kind==Kind.SKILL)+" / ham OCR: "+(reading.cooldowns[a.id]?.ifBlank{"boş"}?:"?")','''a.name+": "+(if(fastMode(p) && a.kind==Kind.SKILL)SkillVisual.inspect(BFrame(b),a).label+" / "+CooldownText.label(reading.cooldowns[a.id]) else CooldownText.detail(reading.cooldowns[a.id],match,false))+" / ham OCR: "+(reading.cooldowns[a.id]?.ifBlank{"boş"}?:"?")''')
d=src/"Diagnostics.kt"
rep(d,'if(a.timed)1.0 else if(CooldownText.supports(a.kind))maxOf(radius,kotlin.math.min(p.width,p.height)*.022+1.0) else radius','if(a.timed)1.0 else if(a.kind==Kind.SKILL)maxOf(radius,kotlin.math.min(p.width,p.height)*.038+1.0) else radius')
m=src/"MainActivity.kt"
rep(m,'RC24: Bar okuma kapalı','RC25: Bar okuma kapalı')
rep(m,'OCR beklerken güncel simge gözlemi kullanılır. Hedef yokken de çalışır.','Skill hazır kontrolü: sarı sayaç + koyu gölge + hazır simge. OCR yalnız sarı rakamları okur. Hedef yokken de çalışır.')
for path in (m,d):rep(path,"1.0 RC24","1.0 RC25")
rep(root/"app/build.gradle.kts",'versionCode = 33; versionName = "1.0-rc24"','versionCode = 34; versionName = "1.0-rc25"')
rep(root/"scripts/build-apk.sh","versionCode='33' versionName='1\\.0-rc24'","versionCode='34' versionName='1\\.0-rc25'")
rep(root/"tests/build_guard_test.py","v=33; min=30; target=35","v=34; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc24'","versionName='1.0-rc25'")
t=root/"tests/EngineTest.kt"
rep(t,'    val manual=Engine(tp.copy(autoTarget=false),0)','''    val purple=0xffa040e0.toInt()
    val paleYellow=0xffe9ed8b.toInt()
    val white=0xffeeeeee.toInt()
    val glyphReady=SyntheticFrame(320,purple)
    val glyphAction=skill.copy(reference=Vision.patch(glyphReady,pt))
    val glyphBusy=object:Frame{
        override val width=320;override val height=100
        override fun pixel(x:Int,y:Int)=if(x in 158..160 && y in 48..51)paleYellow else purple
    }
    test("yellow countdown detected",SkillVisual.yellow(paleYellow))
    test("white stock ignored",!SkillVisual.yellow(white))
    test("red and orange artwork ignored",!SkillVisual.yellow(0xffff6000.toInt()))
    test("ready skill without countdown",SkillVisual.inspect(glyphReady,glyphAction)==SkillState.READY)
    test("yellow countdown blocks ready",SkillVisual.inspect(glyphBusy,glyphAction)==SkillState.YELLOW)
    val shadedSkill=SyntheticFrame(320,0xff502070.toInt())
    test("dark overlay blocks skill",SkillVisual.inspect(shadedSkill,glyphAction)==SkillState.SHADE)
    test("different icon cannot become ready",SkillVisual.inspect(SyntheticFrame(320,0xff00cccc.toInt()),glyphAction)!=SkillState.READY)
    test("missing template cannot become ready",SkillVisual.inspect(glyphReady,glyphAction.copy(reference=emptyList()))==SkillState.MISMATCH)
    val manual=Engine(tp.copy(autoTarget=false),0)''')
print("RC25 yellow glyph filter, shadow comparison, live visual skill status and regression checks")
