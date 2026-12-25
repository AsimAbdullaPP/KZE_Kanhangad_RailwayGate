plugins {
    id("com.android.application") // Don't specify version here, it's handled in the project-level build.gradle
    id("com.chaquo.python") // Chaquopy version
    kotlin("android") version "1.8.0"
    id("com.google.gms.google-services")
    id("com.google.firebase.crashlytics")
}

android {
    namespace = "kanhangad_gate.asim.pp" // Add the namespace property here
    compileSdk = 34
    buildFeatures { viewBinding = true }

    defaultConfig {
        applicationId = "kanhangad_gate.asim.pp"
        minSdk = 24
        targetSdk = 34
        versionCode = 3
        versionName = "3.0"
        ndk {
            // On Apple silicon, you can omit x86_64.
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }
}

// Chaquopy Python configuration
chaquopy {
    defaultConfig {
        buildPython("C:\\Users\\ppman\\AppData\\Local\\Microsoft\\WindowsApps\\PythonSoftwareFoundation.Python.3.8_qbz5n2kfra8p0\\python.exe")

        version = "3.8"

        sourceSets {
            getByName("main") {
                srcDir("src\\main\\python")
            }
        }

        pip {
            // A requirement specifier, with or without a version number
            install("requests")
            install("bs4")
            install("datetime")
            install("prettytable")
        }
    }
}

dependencies {
    implementation("androidx.appcompat:appcompat:1.6.1")
    implementation("com.google.android.material:material:1.9.0")
    implementation("androidx.constraintlayout:constraintlayout:2.1.4")
    implementation("androidx.lifecycle:lifecycle-livedata-ktx:2.6.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.6.0")
    implementation("androidx.navigation:navigation-fragment-ktx:2.7.0")
    implementation("androidx.navigation:navigation-ui-ktx:2.7.0")
    implementation(libs.activity)
    testImplementation("junit:junit:4.13.2")
    androidTestImplementation("androidx.test.ext:junit:1.1.5")
    androidTestImplementation("androidx.test.espresso:espresso-core:3.5.1")
    implementation("com.google.android.gms:play-services-ads:23.6.0")
    implementation(platform("com.google.firebase:firebase-bom:33.7.0"))
    implementation("com.google.firebase:firebase-analytics")
    implementation("com.google.firebase:firebase-crashlytics")


    //implementation("com.chaquo.python:chaquopy:16.0.0")
}



