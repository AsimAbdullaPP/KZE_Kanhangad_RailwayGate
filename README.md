<h1 align="center">KZE — Kanhangad Railway Gate</h1>

<p align="center">
  An Android application providing <strong>Railway Gate Status Prediction</strong> and <strong>Live Train Tracking</strong> for commuters in Kanhangad (station code: <code>KZE</code>).
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Android-3DDC84?logo=android&logoColor=white" alt="Android" />
  <img src="https://img.shields.io/badge/Min%20SDK-24%20(Android%207.0)-blue" alt="Min SDK 24" />
  <img src="https://img.shields.io/badge/Target%20SDK-34%20(Android%2014)-blue" alt="Target SDK 34" />
  <img src="https://img.shields.io/badge/Java-Android%20UI-ED8B00?logo=openjdk&logoColor=white" alt="Java" />
  <img src="https://img.shields.io/badge/Python-3.8%20(Chaquopy)-3776AB?logo=python&logoColor=white" alt="Python 3.8 via Chaquopy" />
  <img src="https://img.shields.io/badge/Version-3.0-purple" alt="Version 3.0" />
</p>

---

## Overview

Commuters traveling across Kanhangad's railway level crossings often face unexpected waits due to approaching or delayed trains. **KZE** addresses this by combining daily train schedules with live running status data to predict whether **Iqbal Gate** and **Kushalnagar Gate** are currently **OPEN** or **CLOSED**, helping users plan their travel more efficiently.

Under the hood, the app pairs a native Android UI (Java) with an embedded Python prediction engine powered by **Chaquopy**, fetching and caching train schedules and evaluating live train positions, ETAs/ETDs, and update freshness directly on the device.

> **Note:** The app is an experimental community utility (labeled `Beta v0.0.1` inside the in-app Help/About screens; source release `v3.0`). Always verify crossing conditions in person and use the detailed train table and live tracking tools to make informed decisions.

---

## Key Features

- **Dual Railway Gate Status Prediction** — Independently predicts `OPEN` 🟢 or `CLOSED` 🔴 status for both **Iqbal Gate** and **Kushalnagar Gate**, complete with:
  - Human-readable **Reason** explaining the prediction.
  - **Status as of** timestamp showing how fresh the live data is and which train determined the state.
- **Detailed Train Breakdown Table** — Displays relevant approaching and passing trains with `Number`, `Name`, `Location`, `Upcoming`, `Time to US(m)`, and `Reason Info`.
- **In-App Live Train Tracking (`Spot` View)** — After checking gate status, the **Spot** button unlocks an embedded tracking screen with a quick-lookup button for each relevant train (plus an automatic fallback source if a page fails to load).
- **4 Manual Spotting Options** — Includes 4 built-in manual tracking tabs (`Manual1`–`Manual4`) inside the app so commuters can cross-check live train running status directly from multiple sources.
- **Smart Daily Caching** — Caches day-of-week train schedules locally in the app cache directory to reduce redundant network requests.
- **Navigation & Feedback** — Includes a side navigation drawer (**About**, **Help**, **Exit**) and a floating email button for reporting inaccuracies or suggesting features.
- **Analytics & Crash Monitoring** — Integrated with Firebase Analytics and Firebase Crashlytics, plus AdMob adaptive banner ads.

---

## Screenshot & Demo

### Live Demo Video

▶️ [Watch Live Demo (`video_live.mp4`)](./video_live.mp4)

### Latest Screenshot

<p align="center">
  <img src="./screenshot_latest.jpeg" alt="KZE Gate Status and Spot View" width="280" /><br />
  <sub><b>Gate Status Prediction &amp; Spot Button</b></sub>
</p>

---

## How It Works

When the user taps **Check Status**, the app runs its prediction engine in the background and returns an easy-to-read gate status summary along with relevant train details:

1. **Schedule Lookup & Daily Caching** — Retrieves the day's train schedules for routes passing through Kanhangad and caches them locally on the device to minimize repeated requests.
2. **Relevant Train Filtering** — Narrows the list to trains expected to pass near Kanhangad around the current time, including allowances for delayed trains.
3. **Live Status Evaluation** — Checks current running status, estimated arrival/departure times, and update freshness for each relevant train.
4. **Gate Closure Prediction** — Estimates whether **Iqbal Gate** and **Kushalnagar Gate** are **OPEN** or **CLOSED**, along with a clear reason and data age.
5. **Summary & Train Spotting** — Displays the predicted status table and enables the **Spot** button so users can inspect individual trains directly.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Android UI** | Java, ViewBinding, Material Components, ConstraintLayout, Navigation Component, `ViewSwitcher`, `WebView` |
| **Embedded Python** | [Chaquopy](https://chaquo.com/chaquopy/) `16.0.0` (Python `3.8`, ABIs: `arm64-v8a`, `x86_64`) |
| **Python Packages** | HTTP, HTML parsing, table formatting & date/time libraries |
| **Build System** | Gradle (Kotlin DSL), Android Gradle Plugin `8.1.0` |
| **Monitoring & Ads** | Firebase Analytics & Crashlytics (BoM `33.7.0`), Google Mobile Ads / AdMob (`23.6.0`) |

---

## Project Structure

```text
KanhangadGate/
├── app/
│   ├── build.gradle.kts                      # App dependencies, SDK versions & Chaquopy config
│   ├── google-services.json                  # Firebase configuration
│   └── src/main/
│       ├── AndroidManifest.xml               # Permissions, activities & AdMob metadata
│       ├── java/kanhangad_gate/asim/pp/
│       │   ├── MainActivity.java             # Gate status UI, Python bridge, Spot WebViews & ads
│       │   ├── AboutActivity.java            # About screen
│       │   ├── HelpActivity.java             # Help & interpretation guide
│       │   ├── SpotTrainFragment.java        # Train spotting fragment
│       │   └── ui/                           # Navigation template fragments & view models
│       ├── python/
│       │   └── main.py                       # Train data caching & gate prediction logic
│       └── res/
│           ├── layout/                       # Main, secondary (Spot), About, Help & nav layouts
│           ├── menu/                         # Drawer & toolbar menus
│           └── values/                       # Strings (About/Help content), colors & themes
├── build.gradle.kts                          # Root Gradle plugins & Chaquopy classpath
├── settings.gradle.kts                       # Gradle repositories & project name
├── gradle/                                   # Gradle wrapper & version catalog
└── README.md
```

---

## Getting Started

### Prerequisites

- **Android Studio** (Giraffe / Hedgehog / Iguana or newer)
- **JDK** compatible with AGP `8.1.0` (JDK 17 recommended)
- **Android SDK** with API Level `34` (`compileSdk = 34`, `minSdk = 24`)
- **Python 3.8** installed locally (required by Chaquopy to build the Python `3.8` environment)

### Build & Run

1. **Clone the repository:**
   ```bash
   git clone https://github.com/AsimAbdullaPP/KZE_Kanhangad_RailwayGate.git
   cd KZE_Kanhangad_RailwayGate
   ```

2. **Update the local Python path in `app/build.gradle.kts`:**
   Chaquopy's `buildPython` setting currently points to the original developer's Windows Python 3.8 path:
   ```kotlin
   chaquopy {
       defaultConfig {
           buildPython("path/to/your/python3.8")
           version = "3.8"
           // ...
       }
   }
   ```
   Replace it with the path to your local Python `3.8` executable (or remove the line if `python3.8` is already on your `PATH`).

3. **Open in Android Studio** and let Gradle sync, or build from the command line:
   ```bash
   # Linux / macOS
   ./gradlew assembleDebug

   # Windows (PowerShell / CMD)
   .\gradlew.bat assembleDebug
   ```

4. **Install on a device or emulator** (`arm64-v8a` or `x86_64`, Android 7.0+) with an active internet connection.

> **Forking Note:** If you publish your own fork, replace `app/google-services.json` with your own Firebase project configuration and swap the AdMob App ID (`app/src/main/AndroidManifest.xml`) and banner unit IDs (`app/src/main/res/layout/*.xml`) with your own or Google's test ad IDs.

---

## How to Interpret the Results

| Field | Meaning |
| --- | --- |
| **Gate Status** | Predicted state (`OPEN` 🟢 / `CLOSED` 🔴) for **Iqbal Gate** or **Kushalnagar Gate**. |
| **Reason** | Short explanation of why the app concluded that state (e.g., train approaching, reached Kanhangad station, or passed the gate). |
| **Status as of** | Age (in minutes, or *"As of few seconds ago"*) of the live update used for the prediction, with the determining train number in parentheses. |
| **US / Time to US(m)** | **US** stands for *Upcoming Station*, along with the estimated minutes until the train reaches it. |

---

## Known Limitations

- **Goods trains & maintenance:** Freight/goods trains and railway maintenance closures are **not** included in predictions.
- **Delay window:** The schedule filter accounts for up to approximately **1 hour** of train delay.
- **Missing live train data:** Occasionally, live data is unavailable for specific trains (noted under *"More Details for your plan"*). Use the **Spot** button and manual lookup tabs to verify those trains directly.
- **External data availability:** Predictions rely on live external train information sources, so temporary outages or data delays may affect results.

---

## Author & Feedback

Developed by **Asim PP** — [AsimAbdullaPP](https://github.com/AsimAbdullaPP)

Found an inaccurate prediction or have an idea for improving the app? Use the in-app **email feedback button** or open an issue on [GitHub](https://github.com/AsimAbdullaPP/KZE_Kanhangad_RailwayGate/issues).
