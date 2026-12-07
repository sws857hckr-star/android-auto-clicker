from pathlib import Path

root = Path(__file__).resolve().parent
src = root / "app/src/main/java/com/knightsmart/assistant"
def replace(path, old, new):
    data = path.read_text()
    if data.count(old) != 1:
        raise RuntimeError(f"Unexpected RC16 source: {path}: {old[:100]}")
    path.write_text(data.replace(old, new))

service = src / "KnightService.kt"
diag = src / "Diagnostics.kt"
replace(diag, 'RESTORED("Ayarlar geri yüklendi")', '''RESTORED("Ayarlar geri yüklendi"),
    SCREEN_UNAVAILABLE("Ekran kapalı, kilitli veya ekran durumu okunamadı"),
    THERMAL_LIMIT("Android ısı sınırı: SEVERE veya üstü"),
    GAME_UNBOUND("Oyun bağlantısı kaydedilmemiş"),
    ACTIVE_UNKNOWN("Aktif uygulama penceresi okunamadı"),
    ACTIVE_MISMATCH("Aktif pencere kayıtlı oyun değil"),
    FOREGROUND_MISMATCH("Pencere olayından gelen ön plan bilgisi oyunla uyuşmuyor"),
    FRAME_SIZE_CHANGED("Ekran çözünürlüğü kayıtlı boyuttan farklı"),
    BATTERY_LIMIT("Pil güvenlik sınırı"),
    OVERLAY_CONFLICT("Kontrol paneli kalibrasyon alanını örtüyor"),
    PROFILE_CHANGED("Profil oturum sırasında değişti")''')
replace(diag, 'else -> "benzerlik %${(Vision.similarity(a.reference,Vision.patch(f,point))*100).toInt()}"'.replace(r'\$', '$'), '''else -> {
                val score=Vision.similarity(a.reference,Vision.patch(f,point))
                "benzerlik %${(score*100).toInt()} / eşik %${(a.threshold*100).toInt()} • "+if(score>=a.threshold)"Eşleşti" else "Eşleşmedi"
            }'''.replace(r'\$', '$'))
replace(diag, "1.0 RC13", "1.0 RC17")

replace(service, '    private fun gameActive(p:Profile):Boolean', '''    private fun thermalLabel(value:Int):String = when(value){
        0->"Normal";1->"Hafif";2->"Orta";3->"Ciddi";4->"Kritik";5->"Acil";6->"Kapanma";else->"Bilinmiyor"
    }
    private fun gameIssue(p:Profile):DiagnosticCode? {
        if(!screenAvailable())return DiagnosticCode.SCREEN_UNAVAILABLE
        if(p.pkg.isBlank())return DiagnosticCode.GAME_UNBOUND
        val active=activePackage()
        if(active.isBlank())return DiagnosticCode.ACTIVE_UNKNOWN
        if(active!=p.pkg)return DiagnosticCode.ACTIVE_MISMATCH
        if(foreground!=p.pkg)return DiagnosticCode.FOREGROUND_MISMATCH
        return null
    }
    private fun stopWith(code:DiagnosticCode,detail:String=code.label){
        runCatching{store.log(code)}
        stop(detail)
    }
    private fun deviceSummary(p:Profile):String {
        val power=getSystemService(Context.POWER_SERVICE) as PowerManager
        val heat=power.currentThermalStatus
        val battery=(getSystemService(Context.BATTERY_SERVICE) as? BatteryManager)?.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) ?: -1
        val state=gameIssue(p)
        return "Ekran: "+(if(screenAvailable())"Açık / kilitsiz" else "Kullanılamıyor")+"\\n"+
            "Isı: ${thermalLabel(heat)} ($heat/6) • durdurma sınırı 3\\n"+
            "Uygulama: "+(state?.label ?: "Bağlı ve ön planda")+"\\n"+
            "Pil: "+(if(battery in 0..100)"%$battery" else "Bilinmiyor")
    }
    private fun gameActive(p:Profile):Boolean'''.replace(r'\$', '$'))
replace(service, 'if(!screenAvailable() || pm.currentThermalStatus>=PowerManager.THERMAL_STATUS_SEVERE || !gameActive(p)){stop("Güvenlik: ekran/ısı/uygulama");return}', '''if(!screenAvailable()){stopWith(DiagnosticCode.SCREEN_UNAVAILABLE);return}
        if(pm.currentThermalStatus>=PowerManager.THERMAL_STATUS_SEVERE){stopWith(DiagnosticCode.THERMAL_LIMIT,"Isı sınırı: ${thermalLabel(thermal)} ($thermal)");return}
        if(!gameActive(p)){stopWith(gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN);return}'''.replace(r'\$', '$'))
replace(service, 'if(!screenAvailable() || power.currentThermalStatus>=PowerManager.THERMAL_STATUS_SEVERE){stop("Güvenlik: ekran/ısı");return}', '''if(!screenAvailable()){stopWith(DiagnosticCode.SCREEN_UNAVAILABLE);return}
                if(power.currentThermalStatus>=PowerManager.THERMAL_STATUS_SEVERE){val heat=power.currentThermalStatus;stopWith(DiagnosticCode.THERMAL_LIMIT,"Isı sınırı: ${thermalLabel(heat)} ($heat)");return}'''.replace(r'\$', '$'))
replace(service, 'if(b.width!=p.width || b.height!=p.height || !gameActive(p)){b.recycle();stop("Ekran değişti; yeniden tanıt");return@capture}', '''if(b.width!=p.width || b.height!=p.height){b.recycle();stopWith(DiagnosticCode.FRAME_SIZE_CHANGED);return@capture}
            if(!gameActive(p)){b.recycle();stopWith(gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN);return@capture}''')
replace(service, 'if(b.width!=p.width || b.height!=p.height || !gameActive(p)){stop("Ekran değişti; yeniden tanıt");return}', '''if(b.width!=p.width || b.height!=p.height){stopWith(DiagnosticCode.FRAME_SIZE_CHANGED);return}
                if(!gameActive(p)){stopWith(gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN);return}''')
replace(service, 'if(!gameActive(p)){stop("Oyun açık değil");return}', 'if(!gameActive(p)){stopWith(gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN);return}')
replace(service, 'if(p.minBattery>0 && battery in 0..100 && battery<=p.minBattery){stop("Pil sınırı");return}', 'if(p.minBattery>0 && battery in 0..100 && battery<=p.minBattery){stopWith(DiagnosticCode.BATTERY_LIMIT,"Pil sınırı: %$battery");return}')
replace(service, 'if(!gameActive(p)){store.log(DiagnosticCode.BLOCKED);toast("Önce oyun açıkken Tanıt > Oyunu bağla");return}', 'if(!gameActive(p)){val reason=gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN;store.log(DiagnosticCode.BLOCKED);store.log(reason);say(reason.label);toast(reason.label);return}')
replace(service, 'if(!gameActive(p)){store.log(DiagnosticCode.PREFLIGHT_FAILED);say("Test: oyun bağlı/aktif değil");toast("Önce oyunu bağla");return}', 'if(!gameActive(p)){val reason=gameIssue(p) ?: DiagnosticCode.ACTIVE_UNKNOWN;store.log(DiagnosticCode.PREFLIGHT_FAILED);store.log(reason);say(reason.label);toast(reason.label);return}')
replace(service, '            val result=MultiFrameCheck.combine(frames)', '            val result=MultiFrameCheck.combine(frames)\n            val device=deviceSummary(p)')
replace(service, 'setMessage(result.lines.joinToString("\\n")+"\\n\\nSkill kullanımı, OCR ve gerçek cooldown doğrulanmadı.")', 'setMessage(device+"\\n\\n"+result.lines.joinToString("\\n")+"\\n\\nSkill kullanımı, OCR ve gerçek cooldown doğrulanmadı.")')
# Existing stop messages are preserved, now also persisted as bounded fixed codes.
data=service.read_text()
data=data.replace('overlayProblem(p)?.let{stop(it);return}', 'overlayProblem(p)?.let{stopWith(DiagnosticCode.OVERLAY_CONFLICT,it);return}')
data=data.replace('if(!profileUnchanged()){stop("Profil değişti; yeniden başlat");return}', 'if(!profileUnchanged()){stopWith(DiagnosticCode.PROFILE_CHANGED,"Profil değişti; yeniden başlat");return}')
service.write_text(data)
replace(src / "MainActivity.kt", "1.0 RC16", "1.0 RC17")
replace(src / "MainActivity.kt", 'button("Yerel teşhis kayıtları")', 'button("Ayrıntılı yerel teşhis kayıtları (son 100 olay)")')
replace(root / "app/build.gradle.kts", 'versionCode = 25; versionName = "1.0-rc16"', 'versionCode = 26; versionName = "1.0-rc17"')
replace(root / "scripts/build-apk.sh", "versionCode='25' versionName='1\\.0-rc16'", "versionCode='26' versionName='1\\.0-rc17'")
replace(root / "tests/build_guard_test.py", "v=25; min=30; target=35", "v=26; min=30; target=35")
replace(root / "tests/build_guard_test.py", "versionName='1.0-rc16'", "versionName='1.0-rc17'")
print("RC17 diagnostic changes applied; guard conditions retained.")
