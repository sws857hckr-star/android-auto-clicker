from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))
k=src/"KnightService.kt"
rep(k,'    private fun dp(value:Int)=(value*resources.displayMetrics.density+0.5f).toInt()','''    // RC30: only the primary control buttons have a larger, explicit touch area.
    private fun primaryControl(label:String,description:String,color:Int,fn:()->Unit)=btn(label,fn).apply{
        layoutParams=LinearLayout.LayoutParams(dp(88),dp(56)).apply{
            marginStart=dp(2);marginEnd=dp(2)
        }
        textSize=14f
        setTypeface(typeface,android.graphics.Typeface.BOLD)
        setTextColor(Color.WHITE)
        contentDescription=description
        setPadding(dp(4),0,dp(4),0)
        gravity=Gravity.CENTER
        isSingleLine=true
        val shape=android.graphics.drawable.GradientDrawable().apply{
            cornerRadius=dp(8).toFloat()
            setColor(color)
        }
        backgroundTintList=null
        background=android.graphics.drawable.RippleDrawable(
            android.content.res.ColorStateList.valueOf(0x33FFFFFF),shape,null)
    }
    private fun dp(value:Int)=(value*resources.displayMetrics.density+0.5f).toInt()''')
rep(k,'row.addView(btn("▶"){start()})','row.addView(primaryControl("▶ Başlat","Başlat",0xFF15803D.toInt()){start()})')
rep(k,'row.addView(btn("■"){stop("Durduruldu")})','row.addView(primaryControl("■ Durdur","Durdur",0xFFB91C1C.toInt()){stop("Durduruldu")})')
# Existing compact and full panels share the same control row.
# Existing overlay conflict check measures the actual view bounds and remains unchanged.
m=src/"MainActivity.kt"
d=src/"Diagnostics.kt"
for path in (m,d):rep(path,"1.0 RC29","1.0 RC30")
rep(m,"RC29: Bar okuma kapalı","RC30: Bar okuma kapalı")
rep(root/"app/build.gradle.kts",'versionCode = 38; versionName = "1.0-rc29"','versionCode = 39; versionName = "1.0-rc30"')
rep(root/"scripts/build-apk.sh","versionCode='38' versionName='1\\.0-rc29'","versionCode='39' versionName='1\\.0-rc30'")
rep(root/"tests/build_guard_test.py","v=38; min=30; target=35","v=39; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc29'","versionName='1.0-rc30'")
print("RC30 enlarged green Start and red Stop only; original callbacks, compact panel, dock, overlay guard and profile persistence retained")
