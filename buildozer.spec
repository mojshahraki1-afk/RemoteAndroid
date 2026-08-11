[app]

title = Remote Desktop

package.name = remotedesktop
package.domain = org.mojpc

source.dir = .
source.main = main.py

version = 1.0

source.include_exts = py,kv,png,jpg,jpeg,atlas

requirements = python3,kivy,pillow

# ==========================================
# Force Landscape
# ==========================================

orientation = landscape

fullscreen = 0

# ==========================================
# Android permissions
# ==========================================

android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE

# ==========================================
# Android SDK
# ==========================================

android.accept_sdk_license = True

android.api = 35

android.minapi = 21

android.arch = arm64-v8a


[buildozer]

log_level = 2

warn_on_root = 1
