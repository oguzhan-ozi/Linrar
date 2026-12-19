# Linrar

🌐 **Language / Dil / Langue / Idioma / Sprache / 语言 / 言語 / भाषा**: [English](README.md) | [Türkçe](README.tr.md) | [Français](README.fr.md) | [Español](README.es.md) | [Português](README.pt.md) | [Deutsch](README.de.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md)

Uma alternativa moderna ao WinRAR para Linux. **Linrar** é um gerenciador de arquivos compactados nativo feito em Python/GTK4 + libadwaita: crie, abra, teste, repare e extraia RAR, ZIP, 7Z, TAR e muitos outros formatos em uma única janela limpa.

> Projeto independente, sem vínculo com a RARLAB ou a win.rar GmbH e sem o endosso delas. RAR e WinRAR são marcas registradas de seus respectivos proprietários. O Linrar não contém código do WinRAR: para criar arquivos RAR, ele usa a ferramenta oficial de linha de comando `rar` da RARLAB, que o Linrar baixa de rarlab.com quando você pede (ela não vem incluída).

<p align="center">
  <img src="docs/screenshot-main.png" width="300" alt="Janela principal do Linrar: o conteúdo de um arquivo RAR">
  <img src="docs/screenshot-add.png" width="300" alt="Diálogo “Adicionar ao arquivo” do Linrar: nome e parâmetros do arquivo">
</p>

## Recursos

- Abre e extrai RAR, ZIP, 7Z, TAR, GZ, BZ2, XZ, ZST, ISO, CAB, ARJ, LZH, JAR, Z, ZIPX, volumes divididos (`.001`, `.partN.rar`) e muito mais
- Cria arquivos RAR, 7Z, ZIP, TAR.GZ, TAR.XZ e TAR.ZST
- Navega pelos arquivos compactados como se fossem pastas, adiciona arquivos arrastando e soltando, pesquisa por nome em todas as pastas de um arquivo
- Diálogo “Nome e parâmetros do arquivo” com as abas Geral, Avançado, Arquivos, Data e Comentário: método de compressão, tamanho do dicionário, modo de atualização, divisão em volumes, arquivo sólido, arquivo autoextraível (SFX), registro de recuperação, bloqueio, teste após compactar, exclusão dos arquivos após compactar, filtros por arquivo e por data, comentário do arquivo
- Senhas, com criptografia opcional dos nomes de arquivo; arquivos criptografados pedem a senha automaticamente
- Teste, reparo, bloqueio, registro de recuperação, edição do comentário, renomeação e exclusão de arquivos dentro dos arquivos compactados
- Suporte a RAR com um clique: sem terminal, sem instalar mais nada
- Associações de arquivos, atalhos na área de trabalho e no menu de aplicativos, menus de contexto do Nautilus e do Dolphin
- 9 idiomas de interface (segue o idioma do sistema, pode ser escolhido no aplicativo)
- Pacotes: `.deb`, `.rpm` e AppImage

## Requisitos

- Python 3.12 ou mais recente, PyGObject, GTK 4 e libadwaita 1.5 ou mais recente
- 7-Zip (`7z`) e bsdtar (libarchive)
- Opcional: a ferramenta `rar` da RARLAB, apenas para criar arquivos RAR (o Linrar baixa para você)

## Instalação

Baixe o pacote da sua distribuição na página de [Releases](https://github.com/oguzhan-ozi/Linrar/releases).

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
./Linrar-x86_64.AppImage   # usa python3, PyGObject, GTK 4, libadwaita, 7z e bsdtar do sistema
```

**Arch Linux** (dependências para o AppImage ou o código-fonte)

```bash
sudo pacman -S python-gobject gtk4 libadwaita 7zip libarchive
```

**Executar a partir do código-fonte**

```bash
git clone https://github.com/oguzhan-ozi/Linrar.git && cd Linrar
bin/linrar
```

## Uso

1. Abra o **Linrar** pelo menu de aplicativos (ou execute `linrar`). Navegue pelas suas pastas; dê um clique duplo em um arquivo compactado para abri-lo como uma pasta.
2. Selecione arquivos e clique em **Adicionar** (Alt+A). Escolha o formato, a compressão e as outras opções nas abas e clique em **Criar**.
3. Selecione um arquivo compactado, ou arquivos dentro dele, e clique em **Extrair** (Alt+E). **Testar** (Alt+T) verifica se um arquivo tem erros.
4. Mude o idioma da interface em ☰ → **Configurações** → **Idioma**.

`linrar --help` lista as opções de linha de comando: `--extract-here`, `--extract-to-folder`, `--add` (usadas pelos menus de contexto) e `--install` (adiciona o Linrar ao menu de aplicativos quando ele é executado a partir do código-fonte ou do AppImage).

## Suporte a RAR

Abrir, testar e extrair arquivos RAR sempre funciona. Criar arquivos RAR exige a ferramenta oficial `rar` da RARLAB, cuja licença não permite incluí-la em outros pacotes. Por isso o Linrar a baixa de rarlab.com com um clique (**Configurações → Geral → Suporte a RAR**, ou **Ativar** no diálogo “Adicionar ao arquivo”) para `~/.local/share/linrar/bin`: sem senha de root e sem terminal. Se o `rar` já estiver instalado no sistema, o Linrar o usa. O `rar` é shareware: uma licença pode ser comprada em [rarlab.com](https://www.rarlab.com).

## Integração com o gerenciador de arquivos

**Configurações → Integração** é o equivalente da janela de configuração (Setup) do WinRAR:

- **Associar ao Linrar**: RAR, ZIP, 7Z, ARJ, BZ2, CAB, GZ, ISO, JAR, LZ, LZH, TAR, UUE, XZ, Z, ZIPX, ZST, 001
- **Interface**: atalho na área de trabalho e entrada no menu de aplicativos
- **Integração com o shell**: *Extrair aqui*, *Extrair para uma pasta* e *Adicionar ao arquivo* no menu de contexto do Nautilus e do Dolphin, opcionalmente agrupados em um submenu “Linrar”

## Limitações

- Só arquivos RAR, 7Z e ZIP podem ser modificados (adicionar, excluir, renomear); os outros formatos são somente leitura.
- Registros de recuperação, bloqueio, reparo e comentários de arquivo são recursos do RAR; arquivos autoextraíveis podem ser criados em RAR e 7Z.
- A verificação de vírus, o teste de desempenho, os temas e os favoritos do WinRAR não foram implementados.
- O AppImage usa o Python, o GTK 4, a libadwaita, o 7-Zip e o bsdtar do sistema (não os inclui).

## Licença

MIT, veja o arquivo `LICENSE`.

© 2026 [Oğuzhan Arslan](https://github.com/oguzhan-ozi)
