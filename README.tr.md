# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

Linux için modern bir WinRAR alternatifi. **Linrar**, Python/GTK4 + libadwaita ile yazılmış yerel bir arşiv yöneticisidir: RAR, ZIP, 7Z, TAR ve daha birçok biçimi tek ve sade bir pencereden oluşturun, açın, test edin, onarın ve çıkarın.

> Bağımsız bir projedir; RARLAB veya win.rar GmbH ile bağlantılı değildir ve onlar tarafından onaylanmamıştır. RAR ve WinRAR, sahiplerinin ticari markalarıdır. Linrar, WinRAR kodu içermez: RAR arşivi oluşturmak için RARLAB'ın resmi `rar` komut satırı aracını kullanır; Linrar bu aracı siz istediğinizde rarlab.com'dan indirir (pakete dahil değildir).

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Linrar ana penceresi: bir RAR arşivinin içeriği">
  <img src="docs/screenshot-add.png" width="300" alt="Linrar “Arşive ekle” penceresi: arşiv adı ve parametreleri">
</p>

## Özellikler

- RAR, ZIP, 7Z, TAR, GZ, BZ2, XZ, ZST, ISO, CAB, ARJ, LZH, JAR, Z, ZIPX, bölünmüş arşivler (`.001`, `.partN.rar`) ve daha fazlasını açma ve çıkarma
- RAR, 7Z, ZIP, TAR.GZ, TAR.XZ ve TAR.ZST arşivleri oluşturma
- Arşivlerde klasör gibi gezinme, sürükle-bırak ile dosya ekleme, arşivin tüm klasörlerinde ada göre arama
- Genel, Gelişmiş, Dosyalar, Zaman ve Yorum sekmeli “Arşiv adı ve parametreleri” penceresi: sıkıştırma yöntemi, sözlük boyutu, güncelleme modu, parçalara bölme, katı arşiv, kendiliğinden açılan arşiv (SFX), kurtarma kaydı, kilitleme, arşivledikten sonra test etme, arşivledikten sonra dosyaları silme, dosya ve zaman filtreleri, arşiv yorumu
- Parola ve isteğe bağlı dosya adı şifreleme; şifreli arşivler parolayı kendiliğinden sorar
- Arşivleri test etme, onarma, kilitleme, kurtarma kaydı ekleme, yorum düzenleme; arşiv içinde yeniden adlandırma ve silme
- Tek tıkla RAR desteği: terminal yok, başka bir şey kurmaya gerek yok
- Dosya ilişkilendirmeleri, masaüstü ve uygulama menüsü kısayolları, Nautilus ve Dolphin sağ tık menüleri
- 9 arayüz dili (sistem dilini izler, uygulamadan seçilebilir)
- Paketler: `.deb`, `.rpm` ve AppImage

## Gereksinimler

- Python 3.12 veya üzeri, PyGObject, GTK 4 ve libadwaita 1.5 veya üzeri
- 7-Zip (`7z`) ve bsdtar (libarchive)
- İsteğe bağlı: yalnızca RAR arşivi oluşturmak için RARLAB'ın `rar` aracı (Linrar sizin için indirir)

## Kurulum

Dağıtımınıza uygun paketi [Releases](https://github.com/oguzhan-ozi/Linrar/releases) sayfasından indirin.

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
./Linrar-x86_64.AppImage   # sistemdeki python3, PyGObject, GTK 4, libadwaita, 7z ve bsdtar'ı kullanır
```

**Arch Linux** (AppImage veya kaynak kod için bağımlılıklar)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**Kaynak koddan çalıştırma**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## Kullanım

1. **Linrar**'u uygulama menüsünden açın (veya `linrar` komutunu çalıştırın). Klasörlerinizde gezinin; bir arşive çift tıklayarak onu klasör gibi açın.
2. Dosyaları seçip **Ekle**'ye (Alt+A) tıklayın. Sekmelerden biçimi, sıkıştırmayı ve diğer seçenekleri belirleyip **Oluştur**'a tıklayın.
3. Bir arşivi ya da içindeki dosyaları seçip **Çıkar**'a (Alt+E) tıklayın. **Test** (Alt+T) arşivde hata olup olmadığını denetler.
4. Arayüz dilini ☰ → **Ayarlar** → **Dil** bölümünden değiştirin.

`linrar --help` komut satırı seçeneklerini listeler: `--extract-here`, `--extract-to-folder`, `--add` (sağ tık menüleri bunları kullanır) ve `--install` (kaynak koddan veya AppImage'dan çalışırken Linrar'u uygulama menüsüne ekler).

## RAR desteği

RAR arşivlerini açma, test etme ve çıkarma her zaman çalışır. RAR arşivi oluşturmak ise RARLAB'ın resmi `rar` aracını gerektirir; bu aracın lisansı başka paketlerin içine konmasına izin vermez. Bu yüzden Linrar onu tek tıkla rarlab.com'dan `~/.local/share/linrar/bin` klasörüne indirir (**Ayarlar → Genel → RAR desteği** ya da “Arşive ekle” penceresindeki **Etkinleştir** düğmesi): root parolası ve terminal gerekmez. Sistemde zaten `rar` kuruluysa Linrar onu kullanır. `rar` bir paylaşımlı yazılımdır (shareware); lisansı [rarlab.com](https://www.rarlab.com) adresinden satın alınabilir.

## Dosya yöneticisi entegrasyonu

**Ayarlar → Entegrasyon**, WinRAR'ın Kurulum (Setup) penceresinin karşılığıdır:

- **Linrar ile ilişkilendir**: RAR, ZIP, 7Z, ARJ, BZ2, CAB, GZ, ISO, JAR, LZ, LZH, TAR, UUE, XZ, Z, ZIPX, ZST, 001
- **Arayüz**: masaüstü kısayolu ve uygulama menüsü girdisi
- **Kabuk entegrasyonu**: Nautilus ve Dolphin sağ tık menüsüne *Buraya çıkar*, *Klasöre çıkar* ve *Arşive ekle*; isteğe bağlı olarak “Linrar” alt menüsünde toplanır

## Sınırlamalar

- Yalnızca RAR, 7Z ve ZIP arşivleri değiştirilebilir (ekleme, silme, yeniden adlandırma); diğer biçimler salt okunurdur.
- Kurtarma kaydı, kilitleme, onarma ve arşiv yorumu RAR özellikleridir; kendiliğinden açılan arşiv RAR ve 7Z ile oluşturulabilir.
- WinRAR'daki virüs taraması, performans testi, temalar ve sık kullanılanlar yoktur.
- AppImage, sistemdeki Python, GTK 4, libadwaita, 7-Zip ve bsdtar'ı kullanır (bunları içinde taşımaz).

## Lisans

MIT, ayrıntılar için `LICENSE` dosyasına bakın.

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
