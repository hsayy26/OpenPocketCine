# 简体中文（zh-Hans）安卓汉化

给 [OpenPocketCine](https://github.com/erik-sutton95/OpenPocketCine) 的安卓 App 加简体中文界面，
不改上游代码的英文原文，用 Android 自己的字符串资源覆盖实现。

构建流程在 `.github/workflows/build-zh-apk.yml`：取上游固定 commit → 套本目录补丁 →
ubuntu-24.04 上编 debug APK → 发 Release（APK + 完整编译日志）。

## 内容

| 文件 | 作用 |
| --- | --- |
| `src/strings-zh.tsv` | 530 条中英对照（`键\t中文`）：`monitor_*` 211 条、`appkit_*` 122 条、`controls_*` 197 条 |
| `apply.py` | 按表生成 `res/values-zh-rCN/strings.xml`，声明语言列表，接上应用内语言切换 |

表中的资源名与上游三个模块 `res/values/strings.xml` 完全同名，脚本会校验条数与重复。
同一资源名在 App 模块里以 `values-zh-rCN` 出现时，构建时会覆盖库里的英文值，
所以不必改 OpenCine 仓库。

## 语言列表与切换

- `res/xml/locales_config.xml` 声明 `en`、`zh-Hans`，并在 `AndroidManifest.xml` 里用
  `android:localeConfig` 指向它：Android 13+ 的「设置 → 应用 → OpenPocketCine → 语言」会列出简体中文。
- 应用内开关走 OpenCine 已有的 `AppLanguageStore`：13+ 用系统 per-app locale，13 以下存偏好并在
  `attachBaseContext` 里套用。设置页「系统」标签的语言卡片因此可用。

上游把这份文案的翻译放在共享的 OpenCine 仓库（discussion #643 的决定）；等 OpenCine 的
`values-zh-rCN` 合并后，本目录的表可以整表搬过去，App 侧只留 `locales_config.xml` 与开关接线。

## 仍为英文的部分

- 少数直接写在 Kotlin 里的运行状态文案（日志、诊断文本、部分颜色代号）。`apply.py` 里的
  `APP_COPY` 已替换其中会出现在界面上的那一小批（配对引导、多机位瓦片状态、LUT 选择说明、启动提示）。
- 相机型号、DUML 命令名、LUT 文件名等专有名词按原样保留。

## 本地用法

```sh
# 在 OpenPocketCine 仓库根目录：
python3 localization-zh/apply.py app .
# 在 OpenCine 同级目录：
python3 localization-zh/apply.py opencine ../OpenCine
```

`apply.py` 以精确文本锚点定位插入点：必需锚点找不到会直接报错，可选文案找不到只警告，
不会悄悄产出一个半汉化的包。
