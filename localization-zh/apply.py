#!/usr/bin/env python3
"""Apply the Simplified Chinese (zh-Hans) localization to an OpenPocketCine + OpenCine checkout.

Usage:
    python3 localization-zh/apply.py app      <OpenPocketCine root>
    python3 localization-zh/apply.py opencine <OpenCine root>
    python3 localization-zh/apply.py copy     <OpenPocketCine root> <OpenCine root>

`copy` rewrites the operator copy that still lives as Kotlin literals (localization-zh/src/opencine-copy*.tsv);
run it after OpenCine is checked out, because it edits both trees.

`app` writes the translated string tables into the app module (values-zh-rCN overrides the shared
OpenCine copy of the same name at build time), declares the shipped locales, and wires the
in-app language picker (AppLanguageStore -> MonitorSettingsLanguageSource).

`opencine` only adds the Language card's host parameter to camera-controls, because the pinned
commit builds `MonitorOperatorSettingsConfiguration.language` but has no way for an app to fill it.

Every edit is anchored on exact text. A missing anchor for a required edit is a hard error (the
build stops instead of shipping a half-translated app); a missing anchor for optional operator
copy only warns.
"""
import os
import re
import sys
import xml.sax.saxutils as sx

ROOT = os.path.dirname(os.path.abspath(__file__))
TSVS = ["src/strings-zh.tsv"]
COPY_TSVS = ("src/opencine-copy.tsv", "src/opencine-copy2.tsv", "src/opencine-copy3.tsv")
# The instrumented-test harness asserts on English labels; it never ships in the APK.
COPY_SKIP_MODULES = ("app-ui-testing",)
# A literal beside a comparison is data, not copy: the camera or the saved state supplies the
# other side, so translating it would break the match. Those occurrences stay English.
COMPARE_BEFORE = re.compile(r"(==|!=|\.indexOf\(|\.contains\(|\bin)\s*$")
COMPARE_AFTER = re.compile(r"^\s*(==|!=|\bin\b)")

# Operator copy that still lives as Kotlin literals in the app module. (old, new).
APP_COPY = [
    # Pairing wizard, four pages.
    ("\"Turn the camera on and keep the phone nearby. Pocket and Nano both appear. Choose the one you want.\"",
     "\"打开相机，让手机保持在近处。Pocket 和 Nano 都会出现在列表里，选择你要用的那台。\""),
    ("\"If the camera shows Approve, tap it on that camera's screen. First-time pairing can wait up to 90 seconds.\"",
     "\"相机屏幕出现「Approve（批准）」时，在相机上点一下。首次配对最多可能需要 90 秒。\""),
    ("\"We read the camera's network over Bluetooth, then join its Wi-Fi for you.\"",
     "\"我们通过蓝牙读取相机的网络信息，再自动帮你加入它的 Wi-Fi。\""),
    ("\"Exposure, LUTs and scopes go live as soon as the video link is up.\"",
     "\"视频链路一通，曝光、LUT 和示波器立即生效。\""),
    ("\"Look for an Approve / pairing prompt\"", "\"留意相机上的「批准 / 配对」提示\""),
    ("\"Tap it on the camera screen\"", "\"在相机屏幕上点按\""),
    ("\"Leave the camera on. It brings up its own Wi-Fi\"", "\"保持相机开机，它会自己开启 Wi-Fi\""),
    ("\"On 5.8 GHz that can take about a minute; we keep trying\"", "\"5.8 GHz 下大约需要一分钟，我们会持续重试\""),
    ("\"Open Settings\"", "\"打开设置\""),
    ("\"Turn Bluetooth on\"", "\"打开蓝牙\""),
    ("\"Allow ${DiscoveryPermissions.settingsName(DiscoveryPermissions.discovery()).lowercase()}\"",
     "\"允许${DiscoveryPermissions.settingsName(DiscoveryPermissions.discovery()).lowercase()}\""),
    # Multiview tiles.
    ("\"Connection needs attention\"", "\"连接需要处理\""),
    ("\"Restoring picture…\"", "\"正在恢复画面…\""),
    ("\"Waiting for picture…\"", "\"等待画面…\""),
    ("\"SHUTTER\" to", "\"快门\" to"),
    ("\"FOCUS\" to", "\"对焦\" to"),
    ("\"WB\" to", "\"白平衡\" to"),
    ("\"Could not connect\"", "\"无法连接\""),
    ("This network connection did not identify the selected camera.",
     "此网络连接没有识别出所选相机。"),
    ("${tile.camera?.name ?: \"Camera\"} preview", "${tile.camera?.name ?: \"相机\"} 预览"),
    # Capture sheet and LUT picker.
    ("Text(\"Setting not available\"", "Text(\"该设置当前不可用\""),
    ("customHint = \"Imported looks land here. Auto stays on Built-in or DJI.\"",
     "customHint = \"导入的风格会出现在这里。「自动」仍使用内置或 DJI 风格。\""),
    ("noLookCaption = \"No matching look for this color / camera\"",
     "noLookCaption = \"此色彩 / 相机没有匹配的风格\""),
    ("officialCubeCaption = \"Official DJI Rec.709 cube\"",
     "officialCubeCaption = \"DJI 官方 Rec.709 立方 LUT\""),
    ("cameraLooksCaption = \"Official DJI looks for this color / camera\"",
     "cameraLooksCaption = \"此色彩 / 相机对应的 DJI 官方风格\""),
    # Startup connection copy.
    ("const val PAIRING_PRECHECK = \"Before pairing, turn off DJI Frame Tap and force quit DJI Mimo.\"",
     "const val PAIRING_PRECHECK = \"配对前请关闭 DJI「敲屏即拍」（Frame Tap），并彻底退出 DJI Mimo。\""),
    ("const val STILL_LOOKING = \"${DjiFailures.DJI_APPS_TIP} Make sure the camera is on and activated, then move closer.\"",
     "const val STILL_LOOKING = \"${DjiFailures.DJI_APPS_TIP} 确认相机已开机并已激活，然后靠近一点。\""),
]

# Required wiring edits: file -> [(old, new, required)]
APP_CODE = {
    "kotlin/com/opencapture/openpocketcine/MainActivity.kt": [
        ("open class MainActivity : ComponentActivity() {\n",
         "open class MainActivity : ComponentActivity() {\n"
         "    /** Before Android 13 the saved interface language is applied here (S13-001). */\n"
         "    override fun attachBaseContext(newBase: android.content.Context) {\n"
         "        super.attachBaseContext(com.opencapture.opencine.appkit.AppLanguageStore.wrap(newBase))\n"
         "    }\n",
         True),
    ],
    "kotlin/com/opencapture/openpocketcine/AppModel.kt": [
        ("    internal val monitorReferenceStore = com.opencapture.opencine.appkitnative.MonitorReferenceStore(appContext)\n",
         "    internal val monitorReferenceStore = com.opencapture.opencine.appkitnative.MonitorReferenceStore(appContext)\n"
         "    /** The interface language override (S13-001): the languages this app ships, and the saved choice. */\n"
         "    internal val languageStore = com.opencapture.opencine.appkit.AppLanguageStore(appContext,\n"
         "        com.opencapture.opencine.appkit.AppLanguageStore.localeConfigTags(appContext, R.xml.locales_config))\n",
         True),
    ],
    "kotlin/com/opencapture/openpocketcine/OperatorSetup.kt": [
        ("import androidx.compose.runtime.CompositionLocalProvider\n",
         "import androidx.activity.compose.LocalActivity\nimport androidx.compose.runtime.CompositionLocalProvider\n",
         True),
        ("internal fun operatorSetupApp(model: AppModel, onOpenTeleprompter: (() -> Unit)? = null) = OperatorSetupApp(\n"
         "    wordmark = \"OPENPOCKETCINE\",\n",
         "internal fun operatorSetupApp(\n"
         "    model: AppModel,\n"
         "    language: com.opencapture.opencine.cameracontrols.MonitorSettingsLanguageSource? = null,\n"
         "    onOpenTeleprompter: (() -> Unit)? = null,\n"
         ") = OperatorSetupApp(\n"
         "    wordmark = \"OPENPOCKETCINE\",\n"
         "    language = language,\n",
         True),
        ("        com.opencapture.opencine.cameracontrols.OperatorSetupScreen(\n"
         "            model, model.operatorSetupState(), remember(model) {\n"
         "                operatorSetupApp(model) { teleprompterPresented = true }\n"
         "            }, onClose)\n",
         "        val activity = LocalActivity.current\n"
         "        com.opencapture.opencine.cameracontrols.OperatorSetupScreen(\n"
         "            model, model.operatorSetupState(), remember(model, activity) {\n"
         "                operatorSetupApp(model,\n"
         "                    com.opencapture.opencine.cameracontrols.MonitorSettingsLanguageSource.of(\n"
         "                        model.languageStore, activity)) { teleprompterPresented = true }\n"
         "            }, onClose)\n",
         True),
    ],
}

OPENCINE_CODE = {
    "Android/camera-controls/src/main/kotlin/com/opencapture/opencine/cameracontrols/OperatorSetup.kt": [
        ("    val teleprompter: (() -> Unit)? = null,\n)\n",
         "    val teleprompter: (() -> Unit)? = null,\n"
         "    /**\n"
         "     * The System tab's Language card (S13-001): the languages this app ships and the saved\n"
         "     * choice; null leaves the card out.\n"
         "     */\n"
         "    val language: MonitorSettingsLanguageSource? = null,\n"
         ")\n",
         True),
        ("        sharing = null,\n",
         "        language = app.language,\n        sharing = null,\n",
         True),
    ],
}

LOCALES = """<?xml version="1.0" encoding="utf-8"?>
<!-- The languages this app ships. Android 13+ reads it for the per-app language picker in
     Settings, and AppLanguageStore reads the same list for the in-app Language card. -->
<locale-config xmlns:android="http://schemas.android.com/apk/res/android">
    <locale android:name="en" />
    <locale android:name="zh-Hans" />
</locale-config>
"""

MANIFEST_ANCHOR = "    <application\n"
MANIFEST_ATTR = '    <application\n        android:localeConfig="@xml/locales_config"\n'


def load_strings():
    table = {}
    for name in TSVS:
        path = os.path.join(ROOT, name)
        with open(path, encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                line = line.rstrip("\n")
                if not line.strip():
                    continue
                parts = line.split("\t")
                if len(parts) != 2:
                    raise SystemExit(f"{name}:{number}: expected key<TAB>text")
                key, value = parts
                if key in table:
                    raise SystemExit(f"{name}:{number}: duplicate {key}")
                table[key] = value
    return table


def escape(value):
    # Android string resources: escape markup, and quote a value that would otherwise be trimmed.
    text = sx.escape(value)
    if text != text.strip():
        text = '"' + text + '"'
    return text


def write_strings(app):
    table = load_strings()
    body = [
        '<?xml version="1.0" encoding="utf-8"?>',
        "<!-- Simplified Chinese (zh-Hans) for the shared OpenCine operator copy and this app.",
        "     Generated from localization-zh/src/strings-zh.tsv by localization-zh/apply.py.",
        "     Names match the libraries' own resources, so this table overrides them at build time;",
        "     the same rows move to OpenCine's values-zh-rCN once its localization PRs land. -->",
        "<resources>",
    ]
    for key in sorted(table):
        body.append(f'    <string name="{key}">{escape(table[key])}</string>')
    body.append("</resources>")
    out = os.path.join(app, "src/main/res/values-zh-rCN/strings.xml")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        handle.write("\n".join(body) + "\n")
    print(f"wrote {out} ({len(table)} strings)")


def patch(path, edits, label):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    for old, new, required in edits:
        if old in text:
            text = text.replace(old, new, 1)
            print(f"  {label}: patched {old.splitlines()[0][:70]!r}")
        elif required:
            raise SystemExit(f"{label}: anchor not found in {path}: {old[:120]!r}")
        else:
            print(f"  {label}: warned, copy not found in {path}: {old[:90]!r}")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def apply_app(root):
    write_strings(os.path.join(root, "Apps/Android/app"))

    locales = os.path.join(root, "Apps/Android/app/src/main/res/xml/locales_config.xml")
    os.makedirs(os.path.dirname(locales), exist_ok=True)
    with open(locales, "w", encoding="utf-8") as handle:
        handle.write(LOCALES)
    print(f"wrote {locales}")

    manifest = os.path.join(root, "Apps/Android/app/src/main/AndroidManifest.xml")
    with open(manifest, encoding="utf-8") as handle:
        text = handle.read()
    if "android:localeConfig=" in text:
        print("  manifest: localeConfig already declared")
    elif MANIFEST_ANCHOR in text:
        with open(manifest, "w", encoding="utf-8") as handle:
            handle.write(text.replace(MANIFEST_ANCHOR, MANIFEST_ATTR, 1))
        print("  manifest: declared android:localeConfig")
    else:
        raise SystemExit("manifest: <application> anchor not found")

    for relative, edits in APP_CODE.items():
        patch(os.path.join(root, "Apps/Android/app/src/main", relative), edits, relative.split("/")[-1])

    for old, new in APP_COPY:
        hits = 0
        base = os.path.join(root, "Apps/Android/app/src/main/kotlin/com/opencapture/openpocketcine")
        for folder, _, files in os.walk(base):
            for name in files:
                if not name.endswith(".kt"):
                    continue
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as handle:
                    text = handle.read()
                if old in text:
                    with open(path, "w", encoding="utf-8") as handle:
                        handle.write(text.replace(old, new))
                    hits += 1
                    print(f"  copy: {name}: {old[:60]}")
        if hits == 0:
            print(f"  copy: warned, not found: {old[:70]}")


def apply_opencine(root):
    for relative, edits in OPENCINE_CODE.items():
        patch(os.path.join(root, relative), edits, relative.split("/")[-1])


def load_copy():
    rows = []
    for name in COPY_TSVS:
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                line = line.rstrip("\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) != 3:
                    raise SystemExit(f"{name}:{number}: expected scope<TAB>english<TAB>chinese")
                rows.append(tuple(parts))
    return rows


def kotlin_sources(*roots):
    for root in roots:
        for folder, _, files in os.walk(root):
            parts = folder.replace(os.sep, "/").split("/")
            if "/src/main/" not in folder.replace(os.sep, "/") + "/":
                continue
            if any(skip in parts for skip in COPY_SKIP_MODULES):
                continue
            for name in files:
                if name.endswith(".kt"):
                    yield os.path.join(folder, name)


def rewrite_copy(text, old, replacement):
    """Replace "old" with its translation, except where it sits beside a comparison."""
    needle = '"' + old + '"'
    out = []
    index = 0
    count = 0
    while True:
        found = text.find(needle, index)
        if found < 0:
            out.append(text[index:])
            return "".join(out), count
        before = text[max(0, found - 40):found]
        after = text[found + len(needle):found + len(needle) + 40]
        out.append(text[index:found])
        if COMPARE_BEFORE.search(before) or COMPARE_AFTER.search(after):
            out.append(needle)
        else:
            out.append(replacement)
            count += 1
        index = found + len(needle)


def apply_copy(pocket, opencine):
    """Rewrite operator copy that the libraries still hardcode as Kotlin literals.

    The table's scope is "*" for sentence-like copy (safe anywhere) or a file name for short
    labels, which must not spill into logic values such as "Auto" or "Continue" keys.
    """
    rows = load_copy()
    texts = {}
    for path in kotlin_sources(os.path.join(pocket, "Apps/Android/app"),
                               os.path.join(opencine, "Android")):
        with open(path, encoding="utf-8") as handle:
            texts[path] = handle.read()

    hits = 0
    missed = []
    for scope, old, new in rows:
        needle = '"' + old + '"'
        replacement = '"' + new + '"'
        count = 0
        for path in list(texts):
            if scope != "*" and os.path.basename(path) != scope:
                continue
            if needle not in texts[path]:
                continue
            texts[path], changed = rewrite_copy(texts[path], old, replacement)
            count += changed
        if count:
            hits += count
        else:
            missed.append(f"{scope}: {old}")

    changed = 0
    for path, text in texts.items():
        with open(path, encoding="utf-8") as handle:
            before = handle.read()
        if before == text:
            continue
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        changed += 1

    print(f"copy: {hits} literals rewritten in {changed} files ({len(rows)} rows, {len(missed)} not found)")
    for line in missed:
        print(f"  copy: warned, not found: {line}")
    if hits == 0:
        raise SystemExit("copy: nothing matched; the library copy moved")


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "copy":
        apply_copy(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]))
        return
    if len(sys.argv) != 3 or sys.argv[1] not in ("app", "opencine"):
        raise SystemExit(__doc__)
    if sys.argv[1] == "app":
        apply_app(os.path.abspath(sys.argv[2]))
    else:
        apply_opencine(os.path.abspath(sys.argv[2]))


if __name__ == "__main__":
    main()
