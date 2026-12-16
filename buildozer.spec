[app]
title = Rubigram
package.name = rubigram
package.domain = org.rubigram.client
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 0.1.0
requirements = python3,kivy,certifi,arabic-reshaper,python-bidi
p4a.branch = v2024.01.21
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 35
android.ndk = 25b
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
