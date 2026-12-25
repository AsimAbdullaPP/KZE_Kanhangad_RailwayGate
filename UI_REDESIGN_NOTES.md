# KZE — UI/UX Redesign & Change Record

## Approved Change to Execution / Network Behaviour (Only One)

- **Removed redundant duplicate `main.run_application()` invocation in `MainActivity.getGateStatus()`.**
  - **Before:** `MainActivity.java` (and the released `KZE.apk` `MainActivity$10.run`) called `pyObj.callAttr("run_application", pyCapture, cacheDirPath)` twice sequentially per **Check Status** tap — once discarding the return value (then hiding the loading indicator and enabling **Spot**), and a second time solely to read the returned `trainNumbers` list. This sent every live `livestatus.railyatri.in` request twice per tap and re-rendered output after the spinner hid.
  - **After:** `MainActivity.getGateStatus()` calls `pyObj.callAttr("run_application", pyCapture, cacheDirPath)` **exactly once**, captures its return value into `trainNumbers`, updates the UI safely on the main thread, and only then hides the loading indicator and enables **Spot Trains**.
  - **Effect:** Halves live RailYatri API traffic per tap, eliminates the duplicate output render, and removes the brief race window where **Spot** became clickable before `trainNumbers` finished populating.
  - **No other execution, prediction, caching, or network behaviour was changed.**

## Preserved Unchanged

- `app/src/main/python/main.py` (and all other Python files): **Untouched.**
- Gradle files (`build.gradle.kts`, `app/build.gradle.kts`, `settings.gradle.kts`, `gradle/libs.versions.toml`): **Untouched.** No new dependencies added.
- `AndroidManifest.xml` and `app/google-services.json`: **Untouched.**
- Firebase Analytics & Crashlytics initialization and exception logging: **Preserved** (inside `MobileAds.initialize(...)` callback in `MainActivity.onCreate()`).
- AdMob App ID (`ca-app-pub-9726272763385225~8427513339`) and both stacked banner ads (`adView`, `adView2`, unit `ca-app-pub-9726272763385225/3739422739`) on `MainActivity`, `AboutActivity`, and `HelpActivity`, plus `loadBannerAd()` on initialization and `onResume()`: **Preserved** inside clean non-overlapping footer containers (`ad_footer` / `linearLayoutAds`).
- All Spot WebView URLs and fallback: **Preserved verbatim** (`NTES`, `redBus`, `MakeMyTrip`, `RailMitra`, Goibibo train status, `runningstatus.in` error fallback).
- `btn_switch_to_secondary` remains hidden (`View.GONE`) until the first check completes.
- Unused legacy/template files (`SpotTrainFragment.java`, `spot_train.xml`, `ui/home`, `ui/gallery`, `ui/slideshow`, `mobile_navigation.xml`, `fragment_*.xml`): **Untouched.**

## Summary of UI/UX & Animation Changes

- **Day/Night Railway Transit Theme:** New `res/values/colors.xml`, `res/values-night/colors.xml`, `res/values/themes.xml`, and `res/values-night/themes.xml` using deep railway navy/slate, signal emerald (`OPEN`), signal crimson (`CLOSED`), amber caution, and crisp neutral surfaces for both light and dark modes.
- **Railway Gate Barrier Animation (`RailwayGateBarrierView.java`):** Custom `Canvas` + `ValueAnimator` view (zero new dependencies) with mast, crossbuck emblem, counterweight, red/white diagonally striped barrier arm, and steady signal lights.
  - Driven **exclusively** by the existing `OPEN` / `CLOSED` predictions from `main.py` — no extra gate states or misleading flashing warning states.
  - Smooth, interruptible transitions (~780 ms) only when state flips between `OPEN` and `CLOSED`.
  - Clearly labeled `PREDICTED OPEN` / `PREDICTED CLOSED`.
- **Output Parsing (`GateStatusParser.java`) & Train List (`TrainStatusAdapter.java`):**
  - Parses `main.py`'s existing HTML summary (both trains-present and no-trains branches) and `table_data_json` by explicit key names (`Number`, `Name`, `Location`, `Upcoming`, `Time to US(m)`, `Reason Info`).
  - Graceful fallback notice card if `main.py` emits unexpected text (e.g., HTTP errors).
  - Expandable Material train cards in `RecyclerView` (`item_train_status.xml`) replacing the clipped monospace ASCII table, with a quick **Spot** button for spottable trains.
- **Navigation, Spot & Secondary Screens:**
  - Smooth slide/fade `ViewSwitcher` animations (`res/anim/*.xml`) and proper Back-press handling (drawer → Spot → exit).
  - Fixed FAB positioning strictly above the AdMob banner footer (zero overlap).
  - Friendly manual source chips (`NTES`, `redBus`, `MakeMyTrip`, `RailMitra`), active chip selection state, top `LinearProgressIndicator`, placeholder prompt, and `WebView.destroy()` cleanup.
  - Redesigned `AboutActivity` and `HelpActivity` with readable Material cards, ActionBar Back navigation, and consistent `v3.0` labeling.
  - Duplicate overwritten `btnSwitchToSecondary.setOnClickListener` removed; `btnCheckGateStatus` disabled while fetching to prevent accidental double taps.

## Manual Verification Checklist (Build Requires Python 3.8 + Android SDK)

1. Point `chaquopy.defaultConfig.buildPython` in `app/build.gradle.kts` to your local Python 3.8 executable when building on a machine that does not match the original path (`C:\Users\ppman\...`).
2. Build and install debug/release APK on a test device or emulator.
3. Verify **Light mode** and **Dark mode** readability across Main, Spot, About, and Help screens.
4. Tap **Check Status** and confirm in Logcat (`Entered` / `Currently checking for`) that `run_application` executes **exactly once** per tap.
5. Verify **Gate Open → Closed** and **Gate Closed → Open** animations run smoothly and match `main.py` predictions (and show `PREDICTED OPEN` / `PREDICTED CLOSED`).
6. Confirm **Spot Trains** stays hidden until first check, opens with working chips (`NTES`, `redBus`, `MakeMyTrip`, `RailMitra`, and train numbers), and system Back returns to the gate screen.
7. Confirm both AdMob banners appear cleanly with zero overlap from the FAB or scrolled content on both `MainActivity`, `AboutActivity`, and `HelpActivity`.
8. Confirm Firebase Crashlytics initialization and feedback email intent still work.
