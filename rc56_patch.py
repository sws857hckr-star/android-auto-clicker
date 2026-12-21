from pathlib import Path

root = Path(__file__).resolve().parent
src = root / "app/src/main/java/com/knightsmart/assistant"
def rep(path, old, new):
    s = path.read_text()
    if s.count(old) != 1:
        raise RuntimeError(f"{path}: expected exactly one occurrence of {old[:110]!r}, found {s.count(old)}")
    path.write_text(s.replace(old, new))

store = src / "Store.kt"
rep(store, '    fun panelHidden()=', '''    // Explicit opt-in; never paste automatically just because an update was installed.
    fun capsChatEnabled()=prefs.getBoolean("capsChatEnabled",false)
    fun saveCapsChatEnabled(enabled:Boolean){prefs.edit().putBoolean("capsChatEnabled",enabled).apply()}
    fun panelHidden()=''')

d = src / "Diagnostics.kt"
rep(d, 'object PanelVisibility {', '''// A generation invalidates all scheduled work as soon as Caps Lock turns off.
class CapsChatLoop {
    companion object {
        const val INTERVAL_MS=5000L
        const val STEP_DELAY_MS=300L
    }
    private var serial=0L
    var active=false
        private set
    fun start():Long {active=true;return ++serial}
    fun stop(){active=false;serial++}
    fun current(id:Long)=active && serial==id
}
object PanelVisibility {''')

k = src / "KnightService.kt"
rep(k, '    private var keyboardWanted=false', '''    private var keyboardWanted=false
    private val capsChatLoop=CapsChatLoop()
    private val capsChatCallbackToken=Any()''')
rep(k, '        showPanel();tts=TextToSpeech', '''        refreshCapsChatSetting()
        showPanel();tts=TextToSpeech''')
rep(k, '    override fun onAccessibilityEvent(e:AccessibilityEvent?) {', '''    override fun onAccessibilityEvent(e:AccessibilityEvent?) {
        if(capsChatLoop.active && (e?.eventType==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED ||
                    e?.eventType==AccessibilityEvent.TYPE_WINDOWS_CHANGED)){
            if(!screenAvailable() || activePackage()!=store.load().pkg)stopCapsChat("Caps Lock • uygulama değişti")
        }''')
rep(k, '''        val info=serviceInfo
        val flag=android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_FILTER_KEY_EVENTS
        info.flags=if(enabled)info.flags or flag else info.flags and flag.inv()
        serviceInfo=info
        keyboardWanted=enabled''', '''        stopCapsChat()
        syncKeyboardFlags(enabled)
        keyboardWanted=enabled''')
rep(k, '    fun requestPanelHidden(hidden:Boolean):Boolean {', '''    private fun syncKeyboardFlags(enabled:Boolean) {
        val info=serviceInfo
        val chat=android.os.Build.VERSION.SDK_INT>=33 && store.capsChatEnabled()
        val filter=android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_FILTER_KEY_EVENTS
        info.flags=if(enabled || chat)info.flags or filter else info.flags and filter.inv()
        if(android.os.Build.VERSION.SDK_INT>=33){
            val input=android.accessibilityservice.AccessibilityServiceInfo.FLAG_INPUT_METHOD_EDITOR
            info.flags=if(chat)info.flags or input else info.flags and input.inv()
        }
        serviceInfo=info
    }

    fun refreshCapsChatSetting():Boolean=runCatching{
        stopCapsChat()
        syncKeyboardFlags(keyboardWanted)
    }.onFailure{toast("Caps Lock ayarı uygulanamadı")}.isSuccess

    private fun stopCapsChat(message:String?=null){
        val wasActive=capsChatLoop.active
        capsChatLoop.stop()
        h.removeCallbacksAndMessages(capsChatCallbackToken)
        if(wasActive && message!=null){say(message);toast(message)}
    }

    // Accessibility input-method events are scoped to the bound game's current
    // editor, not injected globally. Never read or save clipboard contents.
    @android.annotation.TargetApi(33)
    private fun capsChatConnection(pkg:String):android.accessibilityservice.InputMethod.AccessibilityInputConnection?{
        if(android.os.Build.VERSION.SDK_INT<33)return null
        val method=inputMethod ?:return null
        val info=method.currentInputEditorInfo ?:return null
        if(info.packageName!=pkg)return null
        val cls=info.inputType and android.text.InputType.TYPE_MASK_CLASS
        val variation=info.inputType and android.text.InputType.TYPE_MASK_VARIATION
        if((cls==android.text.InputType.TYPE_CLASS_TEXT && variation in listOf(
                android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD,
                android.text.InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD,
                android.text.InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD)) ||
            (cls==android.text.InputType.TYPE_CLASS_NUMBER && variation==android.text.InputType.TYPE_NUMBER_VARIATION_PASSWORD) ||
            rootInActiveWindow?.findFocus(android.view.accessibility.AccessibilityNodeInfo.FOCUS_INPUT)?.isPassword==true)return null
        return method.currentInputConnection
    }
    @android.annotation.TargetApi(33)
    private fun capsChatKey(connection:android.accessibilityservice.InputMethod.AccessibilityInputConnection,
                            key:Int,ctrl:Boolean=false){
        val down=SystemClock.uptimeMillis()
        val meta=if(ctrl)KeyEvent.META_CTRL_ON or KeyEvent.META_CTRL_LEFT_ON else 0
        fun send(action:Int,code:Int,state:Int){
            connection.sendKeyEvent(KeyEvent(down,SystemClock.uptimeMillis(),action,code,0,state,
                KeyCharacterMap.VIRTUAL_KEYBOARD,0,KeyEvent.FLAG_SOFT_KEYBOARD or KeyEvent.FLAG_KEEP_TOUCH_MODE,
                InputDevice.SOURCE_KEYBOARD))
        }
        if(ctrl)send(KeyEvent.ACTION_DOWN,KeyEvent.KEYCODE_CTRL_LEFT,meta)
        try{
            send(KeyEvent.ACTION_DOWN,key,meta)
            send(KeyEvent.ACTION_UP,key,meta)
        } finally{
            if(ctrl)send(KeyEvent.ACTION_UP,KeyEvent.KEYCODE_CTRL_LEFT,0)
        }
    }

    @android.annotation.TargetApi(33)
    private fun startCapsChat(deviceId:Int){
        stopCapsChat()
        if(android.os.Build.VERSION.SDK_INT<33){toast("Caps Lock sohbet Android 13+ gerektirir");return}
        if(!store.capsChatEnabled())return
        if(destroyed || running || testing || busy || fastGesture || keyboardBusy || picker!=null || dialog!=null){
            toast("Önce diğer işlemleri durdur");return
        }
        val revision=store.revision()
        val saved=store.load(revision.selected)
        if(saved.pkg.isBlank() || !screenAvailable() || activePackage()!=saved.pkg){
            toast("Caps Lock • bağlı oyun açık olmalı");return
        }
        if(InputDevice.getDevice(deviceId)==null)return
        val id=capsChatLoop.start()
        fun valid()=capsChatLoop.current(id) && !destroyed && store.capsChatEnabled() &&
            !running && !testing && !busy && !fastGesture && !keyboardBusy && picker==null && dialog==null &&
            screenAvailable() && activePackage()==saved.pkg && revision.matches(store.revision()) &&
            InputDevice.getDevice(deviceId)!=null
        fun schedule(stage:Int,delay:Long){
            h.postAtTime(Runnable{
                if(!capsChatLoop.current(id))return@Runnable
                if(!valid()){stopCapsChat("Caps Lock • işlem durdu");return@Runnable}
                try{
                    val connection=capsChatConnection(saved.pkg)
                    if(connection==null){
                        stopCapsChat("Caps Lock • oyun yazı bağlantısı yok. Sohbeti açıp Caps Lock'u kapat/aç.")
                        return@Runnable
                    }
                    when(stage){
                        0->{capsChatKey(connection,KeyEvent.KEYCODE_ENTER);schedule(1,CapsChatLoop.STEP_DELAY_MS)}
                        1->{capsChatKey(connection,KeyEvent.KEYCODE_V,true);schedule(2,CapsChatLoop.STEP_DELAY_MS)}
                        else->{capsChatKey(connection,KeyEvent.KEYCODE_ENTER);schedule(0,CapsChatLoop.INTERVAL_MS)}
                    }
                }catch(_:Exception){stopCapsChat("Caps Lock • yazı gönderilemedi")}
            },capsChatCallbackToken,SystemClock.uptimeMillis()+delay)
        }
        say("Caps Lock • sohbet döngüsü 5 sn");toast("Caps Lock • sohbet döngüsü açık")
        schedule(0,0L)
    }

    fun requestPanelHidden(hidden:Boolean):Boolean {''')
rep(k, '        val code=event.keyCode\n        if(event.action==android.view.KeyEvent.ACTION_UP){', '''        val code=event.keyCode
        if(code==KeyEvent.KEYCODE_CAPS_LOCK){
            // Let Android toggle the real keyboard LED/meta state. Act on UP,
            // after the lock state is updated; pressing again cancels pending work.
            if(event.action==KeyEvent.ACTION_DOWN && event.repeatCount==0 && capsChatLoop.active)
                stopCapsChat("Caps Lock • sohbet durdu")
            if(event.action==KeyEvent.ACTION_UP && event.isCapsLockOn && store.capsChatEnabled())
                startCapsChat(event.deviceId)
            return false
        }
        if(event.action==android.view.KeyEvent.ACTION_UP){''')
rep(k, '        if(event.action!=android.view.KeyEvent.ACTION_DOWN || !keyboardWanted)return false', '''        if(event.action!=android.view.KeyEvent.ACTION_DOWN || !keyboardWanted || capsChatLoop.active)return false''')
rep(k, '    private fun stop(s:String){', '''    private fun stop(s:String){
        stopCapsChat()''')
rep(k, '        if(destroyed || running)return\n        if(testing || busy || fastGesture || keyboardBusy || picker!=null || dialog!=null)', '''        if(destroyed || running)return
        if(capsChatLoop.active){blockStart("Önce Caps Lock sohbetini durdur");return}
        if(testing || busy || fastGesture || keyboardBusy || picker!=null || dialog!=null)''')

m = src / "MainActivity.kt"
rep(m, '        root.addView(text("Karakter: ${p.name}",20f,gold));', '''        root.addView(text("Caps Lock • Sohbet döngüsü",20f,gold))
        root.addView(CheckBox(this).apply{
            text="Caps Lock ile 5 saniyede bir sohbet gönder"
            isEnabled=android.os.Build.VERSION.SDK_INT>=33
            isChecked=store.capsChatEnabled() && isEnabled
            setOnCheckedChangeListener{_,on->
                store.saveCapsChatEnabled(on)
                if(KnightService.connectedService?.refreshCapsChatSetting()==false){
                    store.saveCapsChatEnabled(!on);render()
                }
            }
        })
        root.addView(text("Enter → Ctrl+V → Enter; işlem bitince 5 saniye bekler. Önce metni kopyala, oyunu aç ve fiziksel klavyede Caps Lock'u aç. Kapatınca durur. Yalnız bağlı oyun ve Android 13+ yazı bağlantısı desteklenir. Oyun sohbeti desteklemiyorsa otomatik devam etmez.",13f))
        root.addView(text("Karakter: ${p.name}",20f,gold));''')
for path in (m,d):
    rep(path,"1.0 RC55","1.0 RC56")
rep(m, "Klavye RC55:", "Klavye RC56:")
rep(m, "RC55: Bar okuma kapalı", "RC56: Bar okuma kapalı")
rep(m, "RC55 Asas Turbo:", "RC56 Asas Turbo:")
rep(root/"app/build.gradle.kts",'versionCode = 64; versionName = "1.0-rc55"','versionCode = 65; versionName = "1.0-rc56"')
rep(root/"scripts/build-apk.sh",r"versionCode='64' versionName='1\.0-rc55'",r"versionCode='65' versionName='1\.0-rc56'")
rep(root/"tests/build_guard_test.py","v=64; min=30; target=35","v=65; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc55'","versionName='1.0-rc56'")
t=root/"tests/EngineTest.kt"
rep(t,'    val panelLayout=PanelLayout()','''    val chat=CapsChatLoop()
    test("RC56 chat initially off",!chat.active)
    val chatId=chat.start()
    test("RC56 chat starts only with valid generation",chat.current(chatId))
    test("RC56 five-second cycle delay",CapsChatLoop.INTERVAL_MS==5000L)
    chat.stop()
    test("RC56 pending callback invalid after Caps Lock off",!chat.current(chatId) && !chat.active)
    val nextChatId=chat.start()
    test("RC56 fresh activation never revives stale callbacks",chat.current(nextChatId) && !chat.current(chatId))
    chat.stop()
    val panelLayout=PanelLayout()''')
print("RC56: explicit Caps Lock opt-in; Enter, Ctrl+V, Enter then 5-second pause; scoped IME; cancellable loop; RC55 mappings retained")
