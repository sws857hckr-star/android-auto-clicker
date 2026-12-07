from pathlib import Path

root = Path(__file__).resolve().parent
src = root / "app/src/main/java/com/knightsmart/assistant"

def replace(path, old, new):
    data = path.read_text()
    if data.count(old) != 1:
        raise RuntimeError(f"Unexpected RC15 source: {path}: {old[:80]}")
    path.write_text(data.replace(old, new))

service = src / "KnightService.kt"
replace(service, 'setItems(entries.toTypedArray()){_,i->\n            when(i)', 'setItems(entries.toTypedArray()){menuDialog,i->\n            menuDialog.dismiss()\n            h.postDelayed({\n            if(destroyed || dialog!=null || picker!=null || busy)return@postDelayed\n            when(i)')
replace(service, 'else pickText(p,TextArea.values()[j-Signal.values().size*2])}}}\n        }.setNegativeButton("İptal",null).create()', 'else pickText(p,TextArea.values()[j-Signal.values().size*2])}}}\n            },350)\n        }.setNegativeButton("İptal",null).create()')
replace(service, 'private fun activePackage():String = try { windows.firstOrNull{it.type==android.view.accessibility.AccessibilityWindowInfo.TYPE_APPLICATION && it.isActive}?.root?.packageName?.toString() ?: "" }catch(e:Exception){""}', '''private fun activePackage():String = try {
        val active = windows.firstOrNull{it.type==android.view.accessibility.AccessibilityWindowInfo.TYPE_APPLICATION && it.isActive}
        val fromWindow = active?.root?.packageName?.toString().orEmpty()
        if(fromWindow.isNotBlank()) fromWindow
        else {
            val root = rootInActiveWindow
            val rootWindow = root?.window
            if(rootWindow?.type==android.view.accessibility.AccessibilityWindowInfo.TYPE_APPLICATION && rootWindow.isActive)
                root?.packageName?.toString().orEmpty()
            else ""
        }
    }catch(e:Exception){""}''')
replace(service, 'if(!gameActive(p)){store.log(DiagnosticCode.PREFLIGHT_FAILED);toast("Önce oyunu bağla");return}', 'if(!gameActive(p)){store.log(DiagnosticCode.PREFLIGHT_FAILED);say("Test: oyun bağlı/aktif değil");toast("Önce oyunu bağla");return}')
replace(service, 'showPanel();toast(if(saved)message else "Kalibrasyon kaydedilmedi: profil veya ekran değişti. Yeniden tanıt.")', 'showPanel();val result=if(saved)message else "Kalibrasyon kaydedilmedi: profil veya ekran değişti. Yeniden tanıt.";say(result);toast(result)')
replace(service, 'if(!screenAvailable() || pkg.isBlank() || pkg==packageName || pkg.startsWith("com.android.") || pkg.startsWith("com.google.android.") || pkg.startsWith("android")){toast("Oyun açıkken bağla");return}', '''if(!screenAvailable() || pkg.isBlank() || pkg==packageName || pkg.startsWith("com.android.") || pkg.startsWith("com.google.android.") || pkg.startsWith("android")){
            val reason=if(pkg.isBlank())"Aktif oyun penceresi okunamadı" else "Oyun açıkken bağla: $pkg"
            say(reason);toast(reason);return
        }''')
replace(service, 'if(b==null || activePackage()!=pkg){b?.recycle();showPanel();toast("Bağlama başarısız");return@capture}', 'if(b==null || activePackage()!=pkg){val reason=if(b==null)"Bağlama: ekran görüntüsü alınamadı" else "Bağlama: aktif uygulama değişti";b?.recycle();showPanel();say(reason);toast(reason);return@capture}')
replace(service, 'b.recycle();saveCalibration(p,updated,screenAvailable() && activePackage()==pkg,"Bağlandı: $pkg")', 'b.recycle();val ready=screenAvailable() && activePackage()==pkg;if(ready)foreground=pkg;saveCalibration(p,updated,ready,"Bağlandı: $pkg")')
replace(src / "MainActivity.kt", "1.0 RC15", "1.0 RC16")
replace(root / "app/build.gradle.kts", 'versionCode = 24; versionName = "1.0-rc15"', 'versionCode = 25; versionName = "1.0-rc16"')
replace(root / "scripts/build-apk.sh", "versionCode='24' versionName='1\\.0-rc15'", "versionCode='25' versionName='1\\.0-rc16'")
replace(root / "tests/build_guard_test.py", "v=24; min=30; target=35", "v=25; min=30; target=35")
replace(root / "tests/build_guard_test.py", "versionName='1.0-rc15'", "versionName='1.0-rc16'")
print("RC16 changes applied; runtime guard remains enabled.")
