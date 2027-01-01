# GRATIA PLENA, entrega 1 (Fundação): plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:executing-plans ou superpowers:subagent-driven-development, tarefa por tarefa. Os passos usam caixas (`- [ ]`).

**Objetivo:** aplicar no Plasma as cores, o estilo, as janelas, as fontes e a barra do GRATIA PLENA, com backup e um comando para desfazer tudo.

**Arquitetura:** `paleta.json` é a única fonte das cores. Um gerador em Python escreve os arquivos do tema em `build/`, sem tocar no sistema. O instalador faz o backup, copia `build/` para a pasta pessoal e aplica com as ferramentas oficiais do Plasma. O desinstalador restaura o backup.

**Tecnologias:** Python 3 (só biblioteca padrão, testes em `unittest`), fontTools, SVG, bash, Plasma 6.8.4, KWin Aurorae v2, script do Plasma via `qdbus-qt6`.

**Design:** [gratia-plena-design.md](gratia-plena-design.md)

## Regras globais

- Fedora 44, Plasma 6.8.4, Wayland, tela 1920×1080 a 100%.
- Nenhum valor hexadecimal fora de `paleta.json`. Cores, com os valores finais do design:
  `void 08070B`, `obsidian 100D14`, `aubergine 19121F`, `dark_violet 291B35`, `imperial 4C2D6B`, `royal 8050A6`, `magenta A34E91`, `orchid C28CBF`, `silver C9C3D0`, `rubi D9738F`, `ouro C9A66B`, `salvia 8FB08C`, `prata_apagada 8E8698`.
- Cores derivadas para o KDE, definidas aqui: `visitado A88BC9`, `indicador A673CC`, e sobre a seleção `sel_link E3C9EE`, `sel_rubi F2A9BA`, `sel_ouro E6CB97`, `sel_salvia B5D1B2`.
- Contraste: texto comum 4,5:1 ou mais; foco e indicador ativo 3:1 ou mais.
- SVG só com formas e gradientes. Sem filtros, desfoque ou transparência de fundo.
- Tudo na pasta pessoal, exceto pacotes, que **o usuário** instala com a própria senha.
- Não apagar nem alterar os temas já instalados.
- Identificador do tema: `gratiaplena`. Nome visível: `Gratia Plena`.
- Raiz do projeto: a pasta que contém `docs/` e `previa/`, com repositório Git próprio e local. Nenhum envio ao GitHub.

## Foco da revisão

1. **Instalar duas vezes:** o primeiro backup, o do Dracula, nunca é sobrescrito. (Tarefa 2)
2. **Arquivo que não existia antes:** se o tema criou um arquivo de configuração, desfazer o remove. (Tarefa 2)
3. **Fontes ausentes:** o instalador para antes de alterar qualquer coisa e mostra o comando que falta. (Tarefa 6)
4. **Barra diferente da esperada:** o script localiza os widgets pelo tipo, não pelo número, e não altera nada se não achar uma barra inferior. (Tarefa 6)
5. **Falha no meio da instalação:** o instalador restaura o backup sozinho e informa o erro. (Tarefa 6)

## Arquivos

| Caminho | Responsabilidade |
|---|---|
| `paleta.json` | Todas as cores |
| `gratia/paleta.py` | Ler a paleta, converter e medir contraste |
| `gratia/esquema_de_cores.py` | Esquema de cores do KDE |
| `gratia/estilo_do_plasma.py` | Estilo do Plasma: barra, popups, tarefas |
| `gratia/janelas.py` | Decoração Aurorae |
| `gratia/fonte_do_relogio.py` | Fonte do relógio com algarismos alinhados |
| `gratia/tema_global.py` | Pacote de tema global e script da barra |
| `gratia/sistema.py` | Backup, restauração, instalação |
| `gerar.py`, `install.sh`, `uninstall.sh` | Entradas de linha de comando |
| `testes/test_*.py` | Um arquivo por módulo |

Comando único dos testes: `python3 -m unittest discover -s testes -v`

---

### Task 1: Paleta e esquema de cores

**Arquivos:** criar `paleta.json`, `gratia/__init__.py`, `gratia/paleta.py`, `gratia/esquema_de_cores.py`, `gerar.py`, `.gitignore` (`build/`, `__pycache__/`); testar em `testes/test_esquema_de_cores.py`

**Produz:**
- `paleta.carregar(caminho: Path = RAIZ/"paleta.json") -> dict[str, str]` (nome → `RRGGBB`)
- `paleta.rgb(hex: str) -> tuple[int, int, int]`
- `paleta.contraste(a: str, b: str) -> float` (WCAG 2)
- `cores.gerar(p: dict, destino: Path) -> Path`, que escreve `GratiaPlena.colors`
- `gerar.py [destino]`, que chama todos os geradores; destino padrão `build/`

- [ ] **Passo 1:** `git init` na raiz do projeto e primeiro commit com `docs/` e `previa/`.
- [ ] **Passo 2: escrever os testes**

```python
PARES = {"Window": "obsidian", "View": "void", "Button": "dark_violet",
         "Tooltip": "aubergine", "Header": "obsidian", "Complementary": "void"}

def test_fundos_por_grupo(self):            # BackgroundNormal de cada grupo
    for grupo, nome in PARES.items():
        self.assertEqual(self.cor(grupo, "BackgroundNormal"), self.p[nome])
    self.assertEqual(self.cor("Selection", "BackgroundNormal"), self.p["imperial"])

def test_todo_texto_tem_contraste(self):    # todo Foreground* sobre Normal e Alternate
    for grupo in [*PARES, "Selection"]:
        for chave in self.chaves(grupo, "Foreground"):
            for fundo in ("BackgroundNormal", "BackgroundAlternate"):
                self.assertGreaterEqual(contraste(self.cor(grupo, chave), self.cor(grupo, fundo)), 4.5)

def test_foco_do_teclado_visivel(self):     # DecorationFocus = orchid, >= 3
def test_magenta_nao_aparece(self):         # A34E91 ausente do arquivo
def test_mesmos_grupos_do_breeze_dark(self):  # compara cabecalhos com /usr/share/color-schemes/BreezeDark.colors
```

- [ ] **Passo 3:** rodar e ver falhar por módulo inexistente.
- [ ] **Passo 4: implementar.** Valores que os testes não fixam:

| Chave | Grupos comuns | Selection |
|---|---|---|
| BackgroundAlternate | Window e Header: `aubergine`; View e Complementary: `obsidian`; Tooltip: `dark_violet`; Button: `aubergine` | `imperial` |
| ForegroundNormal | `silver` | `silver` |
| ForegroundInactive | `prata_apagada` | `silver` |
| ForegroundActive, ForegroundLink | `orchid` | `sel_link` |
| ForegroundVisited | `visitado` | `sel_link` |
| Negative, Neutral, Positive | `rubi`, `ouro`, `salvia` | `sel_rubi`, `sel_ouro`, `sel_salvia` |
| DecorationHover | `royal` | `royal` |

`[WM]`: fundo ativo `obsidian`, inativo `void`, texto `silver` e `prata_apagada`. `[ColorEffects:*]`: copiar os valores numéricos do BreezeDark.
- [ ] **Passo 5:** rodar; todos passam. **Commit:** `paleta e esquema de cores`

### Task 2: Backup e restauração

**Arquivos:** criar `gratia/sistema.py`; testar em `testes/test_backup.py` com uma pasta pessoal temporária cujo caminho contém espaço

**Produz:**
- `ARQUIVOS: list[str]`, relativos à pasta pessoal: em `.config/`, `kdeglobals`, `kdedefaults`, `plasmarc`, `plasmashellrc`, `plasma-org.kde.plasma.desktop-appletsrc`, `kwinrc`, `kcminputrc`, `ksplashrc`, `kscreenlockerrc`, `gtk-3.0`, `gtk-4.0`, `gtkrc`, `gtkrc-2.0`; e `.gtkrc-2.0`
- `fazer_backup(casa: Path) -> Path`, em `.local/share/gratiaplena/backup/`, com `manifesto.json` contendo `{caminho: sha256 | null}`; `null` significa "não existia"
- `restaurar(casa: Path) -> None`; levanta `SemBackup` se não houver

- [ ] **Passo 1: escrever os testes**

```python
def test_restaura_conteudo_identico(self):      # sha256 de cada arquivo volta igual
def test_arquivo_criado_depois_e_removido(self): # kscreenlockerrc: null no manifesto -> some
def test_pasta_restaurada_sem_sobras(self):      # arquivo novo em gtk-3.0/ some
def test_segundo_backup_nao_sobrescreve(self):   # muda kdeglobals, repete; backup mantem o original
def test_restaurar_sem_backup_levanta(self):     # SemBackup, e nada muda
def test_link_simbolico_continua_link(self):
```

- [ ] **Passo 2:** ver falhar. **Passo 3:** implementar com `shutil` e `hashlib`; gravar o manifesto por último, para que um backup interrompido não seja aceito. **Passo 4:** ver passar. **Commit:** `backup e restauração`

### Task 3: Estilo do Plasma

**Arquivos:** criar `gratia/estilo_do_plasma.py`; testar em `testes/test_estilo_do_plasma.py`

**Consome:** `paleta.carregar`, `cores.gerar`
**Produz:** `plasma.gerar(p: dict, destino: Path) -> Path`, que escreve `desktoptheme/gratiaplena/` com `metadata.json`, `plasmarc`, `colors`, `widgets/panel-background.svg`, `dialogs/background.svg`, `widgets/tooltip.svg`, `widgets/tasks.svg`

O que não for desenhado vem do tema padrão do Plasma.

- [ ] **Passo 1: escrever os testes**

```python
POS = ["topleft","top","topright","left","center","right","bottomleft","bottom","bottomright"]

def test_quadros_completos(self):   # POS em panel-background, dialogs/background e tooltip, mais hint-*-margin
def test_estados_das_tarefas(self): # normal, hover, focus, minimized, attention, progress x POS
def test_so_cores_da_paleta(self):  # todo #RRGGBB dos SVG esta em paleta.json
def test_sem_filtros(self):         # nenhum <filter>, <mask> ou <image>
def test_gradiente_do_app_ativo(self): # focus-center: royal, opacidade .08 no topo e .36 na base
def test_fundos_opacos(self):       # center de panel-background e dialogs sem opacidade
def test_id_igual_a_pasta(self):    # metadata.json KPlugin.Id == "gratiaplena"
```

- [ ] **Passo 2:** ver falhar. **Passo 3: implementar** com estas medidas:
  - Barra: `obsidian`; filete superior de 1 px em `silver` a 25%, sem cantos arredondados.
  - Popups e dicas: `aubergine`, borda de 1 px `imperial`, cantos de 6 px, sombra em gradiente preto de 12 px.
  - Tarefas, cantos de 4 px: `focus` com o gradiente e um traço de 14×2 px em `indicador`; `normal` com traço de 6×2 px em `prata_apagada`; `hover` em `dark_violet`; `minimized` com traço de 4×2 px; `attention` com ponto de 5 px em `magenta`.
  - `plasmarc`: `[AdaptiveTransparency] enabled=false`, `[BlurBehindEffect] enabled=false`.
- [ ] **Passo 4:** ver passar. **Commit:** `estilo do Plasma`

### Task 4: Janelas

**Arquivos:** criar `gratia/janelas.py`; testar em `testes/test_janelas.py`

**Produz:** `janelas.gerar(p: dict, destino: Path) -> Path`, que escreve `aurorae/themes/GratiaPlena/` com `decoration.svg`, `minimize.svg`, `maximize.svg`, `restore.svg`, `close.svg`, `GratiaPlenarc`, `metadata.desktop`

- [ ] **Passo 1: escrever os testes**

```python
def test_quadros_ativo_e_inativo(self):  # decoration-{POS} e decoration-inactive-{POS}
def test_botoes_tem_estados(self):       # active-, inactive-, hover-, pressed-, deactivated-center
def test_borda_ativa_royal_inativa_dark_violet(self):
def test_fechar_fica_rubi_ao_passar(self): # rubi em hover-center de close.svg, ausente de active-center
def test_rc(self): # TitleAlignment=Center, TitleHeight=22, TitleEdgeTop=6, TitleEdgeBottom=6, BorderLeft=1, Shadow=true
def test_so_cores_da_paleta(self)
```

- [ ] **Passo 2:** ver falhar. **Passo 3: implementar.** Barra de título em `obsidian`, cantos de 6 px, borda de 1 px, botões de 16 px em traço `silver` de 1,2 px, `ButtonSpacing=14`, sombra de 24 px em gradiente. **Passo 4:** ver passar. **Commit:** `decoração de janelas`

### Task 5: Fontes

**Arquivos:** criar `gratia/fonte_do_relogio.py`; testar em `testes/test_fonte_do_relogio.py`

**Depende de pacotes que o usuário instala:**

```bash
sudo dnf install rsms-inter-fonts jetbrains-mono-fonts catharsis-cormorant-garamond-fonts python3-fonttools
```

**Produz:** `fonte.gerar(origem: Path, destino: Path) -> Path`, que escreve `fonts/GratiaSerif-SemiBold.otf` (ou `.ttf`, conforme a origem) e `fonts/GratiaSerif-OFL.txt`

- [ ] **Passo 1:** pedir ao usuário que rode o comando e localizar a origem com `fc-match -f '%{file}' 'Cormorant Garamond:semibold'`.
- [ ] **Passo 2: escrever os testes** (pulados com aviso se `fontTools` faltar)

```python
def test_familia_renomeada(self):      # name IDs 1, 4, 6 e 16 sem "Cormorant"; familia "Gratia Serif"
def test_algarismos_alinhados(self):   # cmap de 0-9 aponta para os glifos do recurso lnum
def test_mesma_altura(self):           # yMax de "1" e "8" difere menos de 5% do em
def test_licenca_acompanha(self):
```

- [ ] **Passo 3:** ver falhar. **Passo 4: implementar:** ler a substituição `lnum` da tabela GSUB e trocar no `cmap` os dez algarismos. **Passo 5:** ver passar. **Commit:** `fonte do relógio`

### Task 6: Tema global, barra e instalador

**Arquivos:** criar `gratia/tema_global.py`, `install.sh`, `uninstall.sh`; ampliar `gratia/sistema.py`; testar em `testes/test_instalar.py`

**Consome:** todos os `gerar` anteriores, `fazer_backup`, `restaurar`
**Produz:**
- `global_.gerar(p: dict, destino: Path) -> Path`, com `look-and-feel/gratiaplena/{metadata.json,contents/defaults,contents/previews/preview.png}` e `barra.js`
- `sistema.instalar(casa: Path, build: Path, executar: Callable[[list[str]], str]) -> None`
- `sistema.desinstalar(casa: Path, executar) -> None`

`executar` é injetado para que os testes registrem os comandos sem tocar no Plasma.

- [ ] **Passo 1: escrever os testes**

```python
def test_sem_fontes_para_antes_de_tudo(self):  # FaltaFonte com o comando dnf; nenhum arquivo mudou, sem backup
def test_backup_vem_antes_de_qualquer_copia(self)
def test_ordem_de_aplicacao(self):   # lookandfeel, colorscheme, desktoptheme, kwinrc, fontes, barra, wallpaper
def test_falha_no_meio_restaura(self): # executar falha no 4o comando -> arquivos identicos ao inicio, erro propagado
def test_desinstalar_remove_so_o_tema(self): # aurorae/themes/Dracula continua; GratiaPlena some
def test_barra_usa_tipos_e_nao_ids(self):    # barra.js nao contem 351..372
def test_barra_sai_sem_mudar_se_nao_achar(self): # "SEM_BARRA" impresso antes de qualquer escrita
```

- [ ] **Passo 2:** ver falhar.
- [ ] **Passo 3: `contents/defaults`:** `ColorScheme=GratiaPlena`, `widgetStyle=Breeze`, ícones `breeze-dark`, `plasmarc` nome `gratiaplena`, cursor `breeze_cursors`, KSplash `org.kde.breeze.desktop`, decoração `library=org.kde.kwin.aurorae.v2` e `theme=__aurorae__svg__GratiaPlena`.
- [ ] **Passo 4: `barra.js`**, executado por `org.kde.PlasmaShell.evaluateScript`:
  - barra inferior existente: `height=40`, `lengthMode="fill"`, `floating=false`; `hiding` **não é alterado**;
  - ordem: `panelspacer`, `kickoff`, `icontasks`, `panelspacer`, `systemtray`, `digitalclock`; remover `pager`, `marginsseparator` e `showdesktop`; não duplicar espaçadores se rodar de novo;
  - `kickoff`: ícone `gratia-plena-menu`, copiado de `previa/icones/menu-c.svg` para `~/.local/share/icons/hicolor/scalable/apps/`;
  - `digitalclock`, grupo `Appearance`: `autoFontAndSize=false`, `fontFamily=Gratia Serif`, `fontWeight=600`, `fontSize=15`, `showDate=true`;
  - aplicativos fixados e bandeja: intocados.
- [ ] **Passo 5: `instalar`:** depois das ferramentas `plasma-apply-*`, gravar com `kwriteconfig6` as fontes (`Inter,10` nas de interface, `JetBrains Mono,10` em `fixed`), `ButtonsOnRight=IAX` e `ButtonsOnLeft` vazio; recarregar o KWin; aplicar `tema/wallpaper_parado.jpg` como wallpaper fixo.
- [ ] **Passo 6: `desinstalar`:** parar `plasma-plasmashell.service`, restaurar, **conferir os hashes do manifesto antes de religar**, religar, recarregar o KWin e remover só os arquivos listados em `build/`.
- [ ] **Passo 7:** ver tudo passar. **Commit:** `tema global e instalador`

### Task 7: Aplicar no sistema real

**Exige um "sim" do usuário neste ponto.** Até aqui nada foi alterado no Plasma.

- [ ] **Passo 1:** pedir que o usuário salve o trabalho aberto; explicar que a barra pisca e que alguns programas só mudam ao reabrir.
- [ ] **Passo 2:** `./install.sh`. Esperado: `Backup criado` seguido de `Gratia Plena aplicado`.
- [ ] **Passo 3: conferir o que ficou ativo**

| Comando | Esperado |
|---|---|
| `plasma-apply-colorscheme --list-schemes` | `GratiaPlena (current color scheme)` |
| `plasma-apply-desktoptheme --list-themes` | `gratiaplena` como atual |
| `kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme` | `__aurorae__svg__GratiaPlena` |
| leitura da barra por `evaluateScript` | `h 40`, `fill`, `floating false`, `hiding autohide` |
| `journalctl --user -u plasma-plasmashell -S -5min -p warning` | nenhum erro com `gratiaplena` |

- [ ] **Passo 4:** com o usuário, comparar Dolphin, Configurações do Sistema, Konsole e um app GTK com `previa/1-desktop.png`. Corrigir pelo gerador, nunca no arquivo instalado, aumentando a versão em `metadata.json`.
- [ ] **Passo 5: testar a volta de verdade:** `./uninstall.sh`, esperar `Configuração idêntica ao backup`, confirmar o Dracula com o usuário e rodar `./install.sh` outra vez.
- [ ] **Passo 6:** registrar no design o que divergiu. **Commit:** `entrega 1 verificada`

## Fora desta entrega

Wallpaper que muda com as horas, tela de bloqueio, tela de abertura e os doze ícones (entrega 2). Cores do terminal e do VS Code, ajustes de GTK e login (entrega 3).
