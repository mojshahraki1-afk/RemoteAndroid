[app]

# Application name
title = Remote Desktop

# Package information
package.name = remotedesktop
package.domain = org.mojpc

# Source
source.dir = .
source.main = main.py

# Version
version = 1.0

# Files included in APK
source.include_exts = py,kv,png,jpg,jpeg,atlas

# Python/Kivy dependencies
requirements = python3,kivy,pillow

# ==========================================
# Display
# ==========================================

# Force landscape mode
orientation = landscape

# Do not start fullscreen
fullscreen = 0

# ==========================================
# Android
# ==========================================

# Network permissions
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE

# Automatically accept Android SDK licenses
android.accept_sdk_license = True

# Android SDK
android.api = 35
android.minapi = 21

# CPU architecture
android.arch = arm64-v8a


[buildozer]

# Build log level
log_level = 2

# Allow Buildozer to run as root
warn_on_root = 1
