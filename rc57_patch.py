from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"

def rep(path,old,new):
    text=path.read_text()
    if text.count(old)!=1:
        raise RuntimeError(f"{path}: expected exactly one match for {old[:100]!r}; got {text.count(old)}")
    path.write_text(text.replace(old,new))

d=src/"Diagnostics.kt"
rep(d,'''        const val INTERVAL_MS=5000L
        const val STEP_DELAY_MS=300L''','''        const val DEFAULT_INTERVAL_SECONDS=5
        const val MIN_INTERVAL_SECONDS=1
        const val MAX_INTERVAL_SECONDS=300
        const val STEP_DELAY_MS=300L
        fun validInterval(seconds:Int)=seconds in MIN_INTERVAL_SECONDS..MAX_INTERVAL_SECONDS
        fun intervalMillis(seconds:Int)=seconds.coerceIn(MIN_INTERVAL_SECONDS,MAX_INTERVAL_SECONDS)*1000L
        fun parseInterval(raw:String):Int?=raw.trim().toIntOrNull()?.takeIf{validInterval(it)}''')

store=src/"Store.kt"
rep(store,'''    fun saveCapsChatEnabled(enabled:Boolean){prefs.edit().putBoolean("capsChatEnabled",enabled).apply()}''','''    fun saveCapsChatEnabled(enabled:Boolean){prefs.edit().putBoolean("capsChatEnabled",enabled).apply()}
    fun capsChatIntervalSeconds()=prefs.getInt("capsChatIntervalSeconds",CapsChatLoop.DEFAULT_INTERVAL_SECONDS)
        .coerceIn(CapsChatLoop.MIN_INTERVAL_SECONDS,CapsChatLoop.MAX_INTERVAL_SECONDS)
    fun saveCapsChatIntervalSeconds(seconds:Int){
        require(CapsChatLoop.validInterval(seconds))
        prefs.edit().putInt("capsChatIntervalSeconds",seconds).apply()
    }''')

k=src/"KnightService.kt"
rep(k,'''else->{capsChatKey(connection,KeyEvent.KEYCODE_ENTER);schedule(0,CapsChatLoop.INTERVAL_MS)}''','''else->{capsChatKey(connection,KeyEvent.KEYCODE_ENTER);schedule(0,CapsChatLoop.intervalMillis(store.capsChatIntervalSeconds()))}''')
rep(k,'''say("Caps Lock • sohbet döngüsü 5 sn");toast("Caps Lock • sohbet döngüsü açık")''','''say("Caps Lock • sohbet döngüsü ${store.capsChatIntervalSeconds()} sn");toast("Caps Lock • sohbet döngüsü açık (${store.capsChatIntervalSeconds()} sn)")''')

m=src/"MainActivity.kt"
rep(m,'''text="Caps Lock ile 5 saniyede bir sohbet gönder"''','''text="Caps Lock ile sohbet döngüsünü etkinleştir"''')
rep(m,'''        root.addView(text("Enter → Ctrl+V → Enter; işlem bitince 5 saniye bekler. Önce metni kopyala, oyunu aç ve fiziksel klavyede Caps Lock'u aç. Kapatınca durur. Yalnız bağlı oyun ve Android 13+ yazı bağlantısı desteklenir. Oyun sohbeti desteklemiyorsa otomatik devam etmez.",13f))''','''        root.addView(button("Sohbet bekleme süresi: ${store.capsChatIntervalSeconds()} saniye"){
            val l=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(dp(16),0,dp(16),0)}
            val seconds=input(l,"Her döngüden sonraki bekleme (1–300 saniye)",store.capsChatIntervalSeconds().toString())
            seconds.selectAll()
            val dlg=AlertDialog.Builder(this).setTitle("Caps Lock sohbet süresi").setView(l)
                .setNegativeButton("İptal",null).setPositiveButton("Kaydet",null).create()
            dlg.setOnShowListener{
                dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener{
                    val interval=CapsChatLoop.parseInterval(seconds.text.toString())
                    if(interval==null){
                        seconds.error="1 ile 300 arasında tam sayı gir"
                    }else{
                        store.saveCapsChatIntervalSeconds(interval)
                        dlg.dismiss()
                        render()
                    }
                }
            }
            dlg.show()
        })
        root.addView(text("Enter → Ctrl+V → Enter; işlem bitince seçtiğin süre kadar bekler. Varsayılan: 5 saniye. Önce metni kopyala, oyunu aç ve fiziksel klavyede Caps Lock'u aç. Kapatınca durur. Yalnız bağlı oyun ve Android 13+ yazı bağlantısı desteklenir. Oyun sohbeti desteklemiyorsa otomatik devam etmez.",13f))''')
for path in (m,d):
    rep(path,"1.0 RC56","1.0 RC57")
rep(m,"Klavye RC56:","Klavye RC57:")
rep(m,"RC56: Bar okuma kapalı","RC57: Bar okuma kapalı")
rep(m,"RC56 Asas Turbo:","RC57 Asas Turbo:")
rep(root/"app/build.gradle.kts",'versionCode = 65; versionName = "1.0-rc56"','versionCode = 66; versionName = "1.0-rc57"')
rep(root/"scripts/build-apk.sh",r"versionCode='65' versionName='1\.0-rc56'",r"versionCode='66' versionName='1\.0-rc57'")
rep(root/"tests/build_guard_test.py","v=65; min=30; target=35","v=66; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc56'","versionName='1.0-rc57'")
t=root/"tests/EngineTest.kt"
rep(t,'''    test("RC56 five-second cycle delay",CapsChatLoop.INTERVAL_MS==5000L)''','''    test("RC57 five-second default cycle delay",CapsChatLoop.intervalMillis(CapsChatLoop.DEFAULT_INTERVAL_SECONDS)==5000L)
    test("RC57 configurable cycle delay",CapsChatLoop.intervalMillis(12)==12000L)
    test("RC57 minimum and maximum interval",CapsChatLoop.intervalMillis(1)==1000L && CapsChatLoop.intervalMillis(300)==300000L)
    test("RC57 stored delay always bounded",CapsChatLoop.intervalMillis(0)==1000L && CapsChatLoop.intervalMillis(301)==300000L)
    test("RC57 numeric interval validation",CapsChatLoop.parseInterval(" 8 ")==8 && CapsChatLoop.parseInterval("1.5")==null && CapsChatLoop.parseInterval("0")==null && CapsChatLoop.parseInterval("301")==null && CapsChatLoop.parseInterval("")==null)''')
print("RC57: persistent adjustable Caps Lock chat delay, 1-300 seconds, default 5; original sequence and cancellation retained")
