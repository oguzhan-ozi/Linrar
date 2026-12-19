# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

适用于 Linux 的现代 WinRAR 替代品。**Linrar** 是一个使用 Python/GTK4 + libadwaita 编写的原生压缩文件管理器：在一个简洁的窗口中创建、打开、测试、修复和解压 RAR、ZIP、7Z、TAR 以及其他多种格式。

> 独立项目，与 RARLAB 或 win.rar GmbH 无关，也未获得其认可。RAR 和 WinRAR 是其各自所有者的商标。Linrar 不包含任何 WinRAR 代码：创建 RAR 压缩文件时使用 RARLAB 官方的 `rar` 命令行工具，Linrar 会在您需要时从 rarlab.com 下载它（未随软件附带）。

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Linrar 主窗口：一个 RAR 压缩文件的内容">
  <img src="docs/screenshot-add.png" width="300" alt="Linrar“添加到压缩文件”对话框：压缩文件名和参数">
</p>

## 功能

- 打开和解压 RAR、ZIP、7Z、TAR、GZ、BZ2、XZ、ZST、ISO、CAB、ARJ、LZH、JAR、Z、ZIPX、分卷压缩文件（`.001`、`.partN.rar`）等
- 创建 RAR、7Z、ZIP、TAR.GZ、TAR.XZ 和 TAR.ZST 压缩文件
- 像浏览文件夹一样浏览压缩文件，拖放添加文件，在压缩文件的所有文件夹中按名称搜索
- “压缩文件名和参数”对话框，包含常规、高级、文件、时间和注释选项卡：压缩方式、字典大小、更新方式、分卷、固实压缩、自解压文件（SFX）、恢复记录、锁定、压缩后测试、压缩后删除源文件、文件和时间过滤、压缩文件注释
- 密码保护，可选加密文件名；打开加密的压缩文件时会自动询问密码
- 测试、修复、锁定、添加恢复记录、编辑注释，以及在压缩文件内重命名和删除文件
- 一键启用 RAR 支持：无需终端，无需安装其他软件
- 文件关联、桌面和应用程序菜单快捷方式、Nautilus 和 Dolphin 右键菜单
- 9 种界面语言（跟随系统语言，也可在应用中选择）
- 软件包：`.deb`、`.rpm` 和 AppImage

## 系统要求

- Python 3.12 或更高版本、PyGObject、GTK 4 以及 libadwaita 1.5 或更高版本
- 7-Zip（`7z`）和 bsdtar（libarchive）
- 可选：RARLAB 的 `rar` 工具，仅用于创建 RAR 压缩文件（Linrar 会为您下载）

## 安装

请从 [Releases](https://github.com/oguzhan-ozi/Linrar/releases) 页面下载适合您发行版的软件包。

**Debian / Ubuntu / Mint**

```bash
sudo apt install ./linrar_1.0.0_all.deb
```

**Fedora / openSUSE / RHEL**

```bash
sudo dnf install ./linrar-1.0.0-1.noarch.rpm
```

**AppImage**

```bash
chmod +x Linrar-x86_64.AppImage
./Linrar-x86_64.AppImage   # 使用系统中的 python3、PyGObject、GTK 4、libadwaita、7z 和 bsdtar
```

**Arch Linux** (AppImage 或源代码所需的依赖)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**从源代码运行**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## 使用方法

1. 从应用程序菜单打开 **Linrar**（或运行 `linrar`）。浏览您的文件夹；双击压缩文件即可像文件夹一样打开它。
2. 选择文件并点击 **添加**（Alt+A）。在选项卡中选择格式、压缩方式和其他选项，然后点击 **创建**。
3. 选择一个压缩文件或其中的文件，然后点击 **解压**（Alt+E）。**测试**（Alt+T）可检查压缩文件是否有错误。
4. 在 ☰ → **首选项** → **语言** 中更改界面语言。

`linrar --help` 列出命令行选项：`--extract-here`、`--extract-to-folder`、`--add`（供右键菜单使用）以及 `--install`（从源代码或 AppImage 运行时，将 Linrar 添加到应用程序菜单）。

## RAR 支持

打开、测试和解压 RAR 压缩文件始终可用。创建 RAR 压缩文件则需要 RARLAB 官方的 `rar` 工具，其许可证不允许将它打包进其他软件。因此 Linrar 只需一键即可从 rarlab.com 将其下载到 `~/.local/share/linrar/bin`（**首选项 → 常规 → RAR 支持**，或“添加到压缩文件”对话框中的 **启用** 按钮）：无需 root 密码，无需终端。如果系统中已安装 `rar`，Linrar 会直接使用它。`rar` 是共享软件，可在 [rarlab.com](https://www.rarlab.com) 购买许可证。

## 文件管理器集成

**首选项 → 集成** 相当于 WinRAR 的设置（Setup）对话框：

- **关联到 Linrar**：RAR、ZIP、7Z、ARJ、BZ2、CAB、GZ、ISO、JAR、LZ、LZH、TAR、UUE、XZ、Z、ZIPX、ZST、001
- **界面**：桌面快捷方式和应用程序菜单项
- **外壳集成**：在 Nautilus 和 Dolphin 右键菜单中添加 *解压到此处*、*解压到文件夹* 和 *添加到压缩文件*，可选择归入“Linrar”子菜单

## 限制

- 只有 RAR、7Z 和 ZIP 压缩文件可以修改（添加、删除、重命名）；其他格式为只读。
- 恢复记录、锁定、修复和压缩文件注释是 RAR 功能；自解压文件可以以 RAR 和 7Z 格式创建。
- 未实现 WinRAR 的病毒扫描、基准测试、主题和收藏夹功能。
- AppImage 使用系统中的 Python、GTK 4、libadwaita、7-Zip 和 bsdtar（不自带这些组件）。

## 许可证

MIT，详见 `LICENSE` 文件。

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
