# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

Linux 向けのモダンな WinRAR 代替アプリです。**Linrar** は Python/GTK4 + libadwaita で作られたネイティブの書庫マネージャーで、RAR、ZIP、7Z、TAR をはじめとする多くの形式を、すっきりとしたひとつのウィンドウで作成・解凍・テスト・修復できます。

> 独立したプロジェクトであり、RARLAB および win.rar GmbH とは関係がなく、その承認も受けていません。RAR および WinRAR は各所有者の商標です。Linrar には WinRAR のコードは含まれていません。RAR 書庫の作成には RARLAB 公式のコマンドラインツール `rar` を使用し、Linrar はユーザーの求めに応じて rarlab.com からダウンロードします（同梱はしていません）。

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Linrar のメインウィンドウ：RAR 書庫の内容">
  <img src="docs/screenshot-add.png" width="300" alt="Linrar の「書庫に追加」ダイアログ：書庫名とパラメーター">
</p>

## 機能

- RAR、ZIP、7Z、TAR、GZ、BZ2、XZ、ZST、ISO、CAB、ARJ、LZH、JAR、Z、ZIPX、分割書庫（`.001`、`.partN.rar`）などを開いて解凍
- RAR、7Z、ZIP、TAR.GZ、TAR.XZ、TAR.ZST 書庫の作成
- 書庫をフォルダーのように閲覧、ドラッグ＆ドロップでファイルを追加、書庫内のすべてのフォルダーを名前で検索
- 「書庫名とパラメーター」ダイアログ（一般・詳細・ファイル・時刻・コメントのタブ）：圧縮方式、辞書サイズ、更新モード、分割、ソリッド書庫、自己解凍書庫（SFX）、リカバリーレコード、ロック、圧縮後のテスト、圧縮後のファイル削除、ファイルと時刻のフィルター、書庫コメント
- パスワード保護（ファイル名の暗号化も可能）。暗号化された書庫を開くと自動的にパスワードを尋ねます
- 書庫のテスト、修復、ロック、リカバリーレコードの追加、コメントの編集、書庫内ファイルの名前変更と削除
- ワンクリックで RAR をサポート：ターミナル不要、追加のインストール不要
- ファイルの関連付け、デスクトップとアプリケーションメニューのショートカット、Nautilus と Dolphin の右クリックメニュー
- 9 つの表示言語（システムの言語に従い、アプリ内で変更可能）
- パッケージ：`.deb`、`.rpm`、AppImage

## 動作要件

- Python 3.12 以降、PyGObject、GTK 4、libadwaita 1.5 以降
- 7-Zip（`7z`）と bsdtar（libarchive）
- 任意：RARLAB の `rar`（RAR 書庫の作成にのみ必要。Linrar が代わりにダウンロードします）

## インストール

お使いのディストリビューション用のパッケージを [Releases](https://github.com/oguzhan-ozi/Linrar/releases) ページからダウンロードしてください。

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
./Linrar-x86_64.AppImage   # システムの python3、PyGObject、GTK 4、libadwaita、7z、bsdtar を使用します
```

**Arch Linux** (AppImage またはソースから実行するための依存パッケージ)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**ソースから実行**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## 使い方

1. アプリケーションメニューから **Linrar** を開きます（または `linrar` を実行）。フォルダーを閲覧し、書庫をダブルクリックするとフォルダーのように開けます。
2. ファイルを選択して **追加**（Alt+A）をクリックします。タブで形式、圧縮、その他のオプションを選び、**作成** をクリックします。
3. 書庫またはその中のファイルを選択して **解凍**（Alt+E）をクリックします。**テスト**（Alt+T）で書庫にエラーがないか確認できます。
4. 表示言語は ☰ → **設定** → **言語** で変更できます。

`linrar --help` でコマンドラインオプションを表示します：`--extract-here`、`--extract-to-folder`、`--add`（右クリックメニューが使用）と `--install`（ソースまたは AppImage から実行しているときに Linrar をアプリケーションメニューに追加）。

## RAR サポート

RAR 書庫を開く、テストする、解凍する操作はいつでも使えます。RAR 書庫の作成には RARLAB 公式の `rar` ツールが必要ですが、そのライセンスでは他のパッケージへの同梱が認められていません。そのため Linrar はワンクリックで rarlab.com から `~/.local/share/linrar/bin` にダウンロードします（**設定 → 一般 → RAR サポート**、または「書庫に追加」ダイアログの **有効にする**）。root パスワードもターミナルも不要です。システムにすでに `rar` がインストールされていれば、Linrar はそれを使用します。`rar` はシェアウェアで、ライセンスは [rarlab.com](https://www.rarlab.com) で購入できます。

## ファイルマネージャーとの連携

**設定 → 統合** は WinRAR のセットアップダイアログに相当します：

- **Linrar に関連付け**：RAR、ZIP、7Z、ARJ、BZ2、CAB、GZ、ISO、JAR、LZ、LZH、TAR、UUE、XZ、Z、ZIPX、ZST、001
- **インターフェイス**：デスクトップのショートカットとアプリケーションメニューの項目
- **シェル統合**：Nautilus と Dolphin の右クリックメニューに *ここに解凍*、*フォルダーに解凍*、*書庫に追加* を追加（「Linrar」サブメニューにまとめることも可能）

## 制限事項

- 変更（追加・削除・名前変更）できるのは RAR、7Z、ZIP 書庫のみで、その他の形式は読み取り専用です。
- リカバリーレコード、ロック、修復、書庫コメントは RAR の機能です。自己解凍書庫は RAR と 7Z で作成できます。
- WinRAR のウイルススキャン、ベンチマーク、テーマ、お気に入りは実装されていません。
- AppImage はシステムの Python、GTK 4、libadwaita、7-Zip、bsdtar を使用します（同梱していません）。

## ライセンス

MIT。`LICENSE` ファイルを参照してください。

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
