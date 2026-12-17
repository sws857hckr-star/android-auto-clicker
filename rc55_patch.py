from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    s=path.read_text()
    if s.count(old)!=1: raise RuntimeError(f"{path}: expected one match: {old[:110]} ({s.count(old)})")
    path.write_text(s.replace(old,new))

store=src/"Store.kt"
rep(store,'    fun panelPreferences():PanelLayout', '''    fun panelHidden()=prefs.getBoolean("panelHidden",false)
    fun savePanelHidden(hidden:Boolean){prefs.edit().putBoolean("panelHidden",hidden).apply()}
    fun panelPreferences():PanelLayout''')

d=src/"Diagnostics.kt"
rep(d,'object CalibrationWriteGuard {','''// Only a user-selected keyboard mode may intentionally have no overlay.
object PanelVisibility {
    fun intentionalAbsence(hidden:Boolean,keyboardEnabled:Boolean,calibrating:Boolean)=
        hidden && keyboardEnabled && !calibrating
}
object CalibrationWriteGuard {''')

k=src/"KnightService.kt"
rep(k,'class KnightService : AccessibilityService() {','''class KnightService : AccessibilityService() {
    companion object {
        // The activity and service run in the same process, on the main thread.
        var connectedService:KnightService?=null
            private set
    }
    private var panelHidden=false''')
rep(k,'wm=getSystemService(WINDOW_SERVICE) as WindowManager;showPanel();tts=','''wm=getSystemService(WINDOW_SERVICE) as WindowManager
        connectedService=this
        panelHidden=store.panelHidden()
        if(panelHidden && !applyKeyboardEnabled(true)){
            panelHidden=false
            store.savePanelHidden(false)
        }
        showPanel();tts=''')
rep(k,'''        keyboardHold.clear()
        keyboardTaps.clear()
        val info=serviceInfo
        val flag=android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_FILTER_KEY_EVENTS
        keyboardWanted=!keyboardWanted
        info.flags=if(keyboardWanted)info.flags or flag else info.flags and flag.inv()
        serviceInfo=info
        keyboardButton?.text=if(keyboardWanted)"Klavye: AÇIK" else "Klavye: KAPALI"
        say(if(keyboardWanted)"Klavye hazır • F combo • WASD hareket" else "Klavye kapalı")
    }.also{keyboardButton=it}''','''        applyKeyboardEnabled(!keyboardWanted)
    }.also{keyboardButton=it}

    private fun applyKeyboardEnabled(enabled:Boolean):Boolean = runCatching {
        keyboardHold.clear()
        keyboardTaps.clear()
        val info=serviceInfo
        val flag=android.accessibilityservice.AccessibilityServiceInfo.FLAG_REQUEST_FILTER_KEY_EVENTS
        info.flags=if(enabled)info.flags or flag else info.flags and flag.inv()
        serviceInfo=info
        keyboardWanted=enabled
        keyboardButton?.text=if(keyboardWanted)"Klavye: AÇIK" else "Klavye: KAPALI"
        say(if(keyboardWanted)"Klavye hazır • F combo • WASD hareket" else "Klavye kapalı")
    }.onFailure{toast("Klavye ayarı uygulanamadı")}.isSuccess

    fun requestPanelHidden(hidden:Boolean):Boolean {
        if(destroyed || testing || busy || fastGesture || keyboardBusy || picker!=null || dialog!=null){
            toast("Önce devam eden işlemi durdur");return false
        }
        if(hidden && !keyboardWanted && !applyKeyboardEnabled(true))return false
        if(running)stop("Panel düzeni değişti")
        panelHidden=hidden
        store.savePanelHidden(hidden)
        if(hidden){
            hidePanel()
            toast("Panel gizlendi • Klavye açık. Uygulama ayarından geri açabilirsin.")
        }else{
            showPanel()
        }
        return true
    }''')
rep(k,'if(panel!=null || destroyed)return','if(panel!=null || destroyed || panelHidden)return')
rep(k,'            l.addView(keyboardControl())','''            l.addView(keyboardControl())
            l.addView(btn("Paneli gizle • Klavye açık"){requestPanelHidden(true)})''')
rep(k,'val view=panel ?: return "Kontrol paneli görünmüyor"','''val view=panel ?: return if(PanelVisibility.intentionalAbsence(panelHidden,keyboardWanted,testing || picker!=null || dialog!=null))null else "Kontrol paneli görünmüyor"''')
rep(k,'override fun onDestroy(){destroyed=true;','override fun onDestroy(){if(connectedService===this)connectedService=null;destroyed=true;')

m=src/"MainActivity.kt"
rep(m,'        root.addView(button("Android erişilebilirlik ayarlarını aç"){startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))})','''        root.addView(button("Android erişilebilirlik ayarlarını aç"){startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))})
        val hidden=store.panelHidden()
        root.addView(button(if(hidden)"Yüzen paneli göster" else "Yüzen paneli gizle • Klavyeyi açık tut"){
            val service=KnightService.connectedService
            val changed=if(service!=null)service.requestPanelHidden(!hidden) else {
                store.savePanelHidden(!hidden)
                Toast.makeText(this,"Tercih kaydedildi; erişilebilirlik hizmeti açıldığında uygulanır.",Toast.LENGTH_SHORT).show()
                true
            }
            if(changed)render()
        })
        root.addView(text(if(hidden)"Panel gizli. Klavye çalışır; paneli geri açmak için bu uygulamaya dön." else "Gizleme, yüzen paneli kaldırır ve klavyeyi açık tutar.",13f))''')
rep(m,'Klavye RC54: oyuna bağlı profilde geniş panelden Klavye AÇIK seç.','Klavye RC55: oyuna bağlı profilde geniş panelden Klavye AÇIK seç veya üstteki paneli gizle düğmesini kullan.')
rep(m,'Sohbette klavyeyi kapat.','Sohbette klavyeyi kapat. Panel gizliyse önce uygulama ayarından paneli göster.')
rep(m,'RC54: Bar okuma kapalı','RC55: Bar okuma kapalı')
rep(m,'RC54 Asas Turbo:','RC55 Asas Turbo:')
for path in (m,d):rep(path,"1.0 RC54","1.0 RC55")
rep(root/"app/build.gradle.kts",'versionCode = 63; versionName = "1.0-rc54"','versionCode = 64; versionName = "1.0-rc55"')
rep(root/"scripts/build-apk.sh",r"versionCode='63' versionName='1\.0-rc54'",r"versionCode='64' versionName='1\.0-rc55'")
rep(root/"tests/build_guard_test.py","v=63; min=30; target=35","v=64; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc54'","versionName='1.0-rc55'")
t=root/"tests/EngineTest.kt"
rep(t,'    val panelLayout=PanelLayout()','''    test("RC55 intentional hidden keyboard panel",PanelVisibility.intentionalAbsence(true,true,false))
    test("RC55 unexpected missing panel remains blocked",!PanelVisibility.intentionalAbsence(false,true,false))
    test("RC55 hidden panel without keyboard remains blocked",!PanelVisibility.intentionalAbsence(true,false,false))
    test("RC55 calibration still blocks hidden panel",!PanelVisibility.intentionalAbsence(true,true,true))
    val panelLayout=PanelLayout()''')
print("RC55: persistent panel visibility, keyboard enabled while hidden, reversible from main app; gesture/mapping/profile logic unchanged")
