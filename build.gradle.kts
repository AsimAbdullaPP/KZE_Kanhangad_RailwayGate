buildscript {
    dependencies {
        classpath("com.android.tools.build:gradle:8.1.0")
        // Use the appropriate version for your project
        classpath("com.chaquo.python:gradle:16.0.0")
    }
}

plugins {
    alias(libs.plugins.android.application) apply false
    id("com.google.gms.google-services") version "4.4.2" apply false
    id("com.google.firebase.crashlytics") version "3.0.2" apply false
    //id("com.chaquo.python") version "16.0.0" apply false
}

allprojects {
    repositories {
        // add if any
    }
}
