pluginManagement {
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
        //maven { url = uri("https://chaquo.com/maven") } // Correct syntax for Kotlin DSL
        //maven { url = uri("https://jitpack.io") }
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        //maven { url = uri("https://chaquo.com/maven") } // Correct syntax for Kotlin DSL
        //maven { url = uri("https://jitpack.io") }
    }
}

rootProject.name = "Kanhangad Gate"
include(":app")
