# Sehat Saathi for Android

Capacitor wraps the existing static Next.js export under `in.sehatsaathi.app`. No separate UI. This guide uses PowerShell and the feature branch based on e8add91.

## Tools

- Tested with Node 24.19.0 and npm, Python 3.12, Git, Windows x64 and Temurin **JDK 21**. JDK 17 alone is insufficient. Capacitor 7 targets Java 21 and geolocation requests the exact 21 toolchain. JDK 22 alone failed that check. Point Android Studio's Gradle JDK and JAVA_HOME at 21.
- Installed Android Studio build AI-262.10968.63.2622.16975389. Build via the Gradle 8.11.1 wrapper, Android Gradle plugin 8.7.2, Android SDK Platform 35, Build Tools 34.0.0, platform-tools and Emulator 37.3.10. API 37 x86_64 test AVD. Minimum API 24 so per-host network policy applies. Use SDK Manager to install tools and accept licenses.
- Allow network access for npm, the existing Next Google font download and initial Gradle/Maven downloads. Use a short checkout path on Windows.

```powershell
git clone --single-branch -b feature/android-capacitor https://github.com/parthsmart/sehat-saathi.git
cd sehat-saathi
```

## Start FastAPI from repository root in terminal 1

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:USE_LLM = "false"
$env:CORS_ORIGINS = "http://localhost:3000,http://localhost,capacitor://localhost,https://localhost"
$env:OMP_NUM_THREADS = "2"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Wait for application startup to finish. First startup seeds synthetic data and trains the model. Emulator-only testing can use 127.0.0.1 instead. Use 0.0.0.0 only on trusted Wi-Fi for phone testing. Restrict inbound TCP 8000 to the test device on the private network. Use synthetic data only.

Existing backend/app/config.py lines 25–30 read CORS_ORIGINS, and backend/app/main.py line 26 consumes the list. Append **http://localhost**, **capacitor://localhost** and **https://localhost** to existing allowed origins, preserving other trusted web origins. Restart the server. Capacitor Android uses https://localhost by default. No backend edit or API key required.

## Build and install in terminal 2 from repository root

Set JAVA_HOME to your actual JDK 21 directory first. Keep the same environment for Next and Gradle. If the API address changes repeat both builds and reinstall. The URL is public, so never include credentials.

```powershell
$env:ANDROID_HOME = "$HOME\AppData\Local\Android\Sdk"
$env:Path = "$env:JAVA_HOME\bin;$env:ANDROID_HOME\platform-tools;$env:ANDROID_HOME\emulator;$env:Path"
java -version
cd frontend
npm ci
$env:ANDROID_EXPORT = "1"
```

### Emulator

Start an AVD from Device Manager. Use the serial printed by adb devices in place of emulator-5554.

```powershell
adb devices
$env:NEXT_PUBLIC_API_URL = "http://10.0.2.2:8000"
npm run build:android
if ($LASTEXITCODE) { throw "Web build or sync failed" }
cd android
.\gradlew.bat assembleDebug --max-workers=2
if ($LASTEXITCODE) { throw "Gradle failed" }
adb -s emulator-5554 install -r app\build\outputs\apk\debug\app-debug.apk
adb -s emulator-5554 shell am start -n in.sehatsaathi.app/.MainActivity
cd ..
```

### Physical phone

From frontend after the common setup, enable Developer Options and USB debugging, connect by USB, authorize your laptop and join the same Wi-Fi. Use ipconfig to identify the laptop's Wi-Fi IPv4. Replace the example address and serial.

```powershell
ipconfig
adb devices
$env:NEXT_PUBLIC_API_URL = "http://192.168.1.42:8000"
npm run build:android
if ($LASTEXITCODE) { throw "Web build or sync failed" }
cd android
.\gradlew.bat assembleDebug --max-workers=2
if ($LASTEXITCODE) { throw "Gradle failed" }
adb -s PHONE_SERIAL install -r app\build\outputs\apk\debug\app-debug.apk
adb -s PHONE_SERIAL shell am start -n in.sehatsaathi.app/.MainActivity
cd ..
```

For deployment use `$env:NEXT_PUBLIC_API_URL = "https://api.example.org"` with the actual HTTPS host, no trailing slash. Rebuild. Do not use localhost for the API on a device.

Android network security XML takes individual hosts, not CIDR ranges. Debug generates an allowlist for 10.0.2.2 and the selected literal private LAN IPv4 (10/8, 172.16/12, 192.168/16). Public HTTP fails the debug build. Only debuggable WebViews allow mixed content. Release XML denies all cleartext. Use HTTPS for real deployments.

## Frontend handoff

No frontend/src or backend files edited. Paths and lines below refer to the base commit.

- frontend/src/lib/api.ts:1 already reads NEXT_PUBLIC_API_URL. No change needed.
- frontend/src/app/profile/page.tsx:1 is missing. Frontend owner should supply the profile page and link it in frontend/src/components/Nav.tsx at line 15 before closing LINKS. The other ten requested routes export.
- frontend/src/app/icon.svg:1 is missing. Supply the original artwork. Until then resources/fallback.svg approximates the described pin and cross. From frontend run `node resources/generate.cjs` then `npx @capacitor/assets generate --android` and rebuild. Generated Android sizes are checked in.
- frontend/src/app/layout.tsx:21 shows plain emergency text. No tel:108 anchor exists on this revision. Wrap 108 in `<a href="tel:108">108</a>` to offer dialing. Capacitor routes external tel intents to Android. No CALL_PHONE permission. Never place a test emergency call.
- frontend/src/app/layout.tsx:8 can export `const viewport = { viewportFit: "cover" };` beside metadata if the web team needs edge-to-edge display. This revision lacks the described explicit viewport-fit setting. Native non-overlay status bar uses #0F766E. Some Android versions enforce edge-to-edge.
- The app plugin handles Android Back by default. No custom listener is required. For custom behavior only, inside a mounted client component such as frontend/src/components/Nav.tsx:19, import useEffect from React and App from @capacitor/app and use the following with cleanup. Register once. Handle open dialogs first if needed.

```tsx
useEffect(() => {
  const handle = App.addListener("backButton", ({ canGoBack }) => {
    if (canGoBack) window.history.back();
    else void App.minimizeApp();
  });
  return () => { void handle.then(h => h.remove()); };
}, []);
```

- Voice may be hidden in Android WebView. Future native support needs @capacitor-community/speech-recognition and runtime permission handling. No speech plugin added. Geolocation retains the web API with coarse/fine manifest permissions. Device permission and location services must be enabled. Maps need internet.

## Export diagnostics

Plain npm run build originally failed on 37 existing @typescript-eslint/no-explicit-any errors. ANDROID_EXPORT=1 skips the Next build lint stage only. Type checking remains on. Unset that flag and run npm run lint for normal checks. To restore strict export without the flag, replace explicit any with typed response, state and callback types or narrow unknown errors at these frontend/src locations:

- `app/admin/page.tsx` — 8:38
- `app/assistant/page.tsx` — 6:66, 48:17, 63:100, 115:42, 120:36, 128:65
- `app/compare/page.tsx` — 20:34, 34:17, 38:31, 39:29, 91:32, 109:61
- `app/discover/page.tsx` — 20:44, 48:30, 144:43, 155:42
- `app/estimate/page.tsx` — 16:34, 17:36, 33:17, 37:30, 38:62, 114:40, 126:52, 140:43
- `app/journey/page.tsx` — 57:40, 93:19
- `app/plans/page.tsx` — 6:38, 10:42, 13:26, 29:45, 41:17, 72:35
- `app/quote/page.tsx` — 40:17
- `app/reports/page.tsx` — 21:34, 44:37
- `lib/api.ts` — 3:31

## Future signed release

1. Configure the deployed HTTPS API, production CORS and a new versionCode/versionName. Verify actual branding, source changes and production authentication before distributing. Fix the lint findings and remove the ANDROID_EXPORT override.
2. Run `npm run build:android` in frontend. Run `npm run open:android`. Confirm the release merged network policy denies HTTP.
3. In Android Studio use Build → Generate Signed Bundle / APK → APK → app. Select an authorized release keystore or create one outside the checkout at release time. Store credentials in the team's secure vault. Choose release, build and verify with SDK apksigner verify --verbose. Never add signing files or passwords to Git.

## Verification

- Passed on a fresh feature-branch clone with the Gradle fix fast-forwarded before assembly. npm ci, npm run build:android and gradlew.bat assembleDebug succeeded (174 tasks). Exported /, /assistant, /discover, /estimate, /journey, /compare, /quote, /plans, /reports and /admin. No /profile page in this checkout.
- Installed the development checkout's debug APK with adb on a read-only Medium Phone API 37 emulator. Verified cold launch, the Home heading, navigation to Estimate a cost, and Android Back returning Home. FastAPI used a temporary synthetic SQLite database and model directory on the host. CORS preflight accepted https://localhost. Both POST /api/estimate and POST /api/estimate/compare-categories returned 200. The UI showed ₹1,75,700 / ₹2,33,800 / ₹2,89,700 for the default Lucknow private general-ward knee replacement scenario. These are test outputs only.
- Inspected generated debug XML for the emulator and verified no changes to frontend/src or backend. The Emergency navigation link opens discovery at frontend/src/components/Nav.tsx:35. No emergency call placed.
- Not tested on a physical phone, LAN or deployed HTTPS server. Dialer, native location prompts, map tiles, voice, every non-estimator page, exact status bar appearance across Android versions and release signing remain unverified. No release keys or release APK created. No PR opened.

