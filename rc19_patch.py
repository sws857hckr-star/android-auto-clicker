from pathlib import Path
root=Path(__file__).resolve().parent
src=root/"app/src/main/java/com/knightsmart/assistant"
def rep(path,old,new):
    data=path.read_text()
    if data.count(old)!=1:
        raise RuntimeError(f"Unexpected RC18 source: {path}: {old[:120]}")
    path.write_text(data.replace(old,new))
service=src/"KnightService.kt"
rep(service,'        if(pm.currentThermalStatus>=PowerManager.THERMAL_STATUS_SEVERE){stopWith(DiagnosticCode.THERMAL_LIMIT,"Isı sınırı: ${thermalLabel(thermal)} ($thermal)");return}\n','')
rep(service,'                if(power.currentThermalStatus>=PowerManager.THERMAL_STATUS_SEVERE){val heat=power.currentThermalStatus;stopWith(DiagnosticCode.THERMAL_LIMIT,"Isı sınırı: ${thermalLabel(heat)} ($heat)");return}\n','')
rep(service,' • durdurma sınırı 3',' • bilgi / adaptif tarama')
rep(src/"MainActivity.kt","1.0 RC18","1.0 RC19")
rep(src/"Diagnostics.kt","1.0 RC18","1.0 RC19")
rep(root/"app/build.gradle.kts",'versionCode = 27; versionName = "1.0-rc18"','versionCode = 28; versionName = "1.0-rc19"')
rep(root/"scripts/build-apk.sh","versionCode='27' versionName='1\\.0-rc18'","versionCode='28' versionName='1\\.0-rc19'")
rep(root/"tests/build_guard_test.py","v=27; min=30; target=35","v=28; min=30; target=35")
rep(root/"tests/build_guard_test.py","versionName='1.0-rc18'","versionName='1.0-rc19'")
s=service.read_text()
assert "stopWith(DiagnosticCode.THERMAL_LIMIT" not in s
assert "THERMAL_STATUS_SEVERE" not in s
assert "stopWith(DiagnosticCode.SCREEN_UNAVAILABLE" in s
assert "gameIssue(p)" in s
assert "DevicePacing.delayMs(thermal" in s
print("RC19 app-level thermal stop removed; adaptive pacing and other guards retained. Android thermal protections unchanged.")
