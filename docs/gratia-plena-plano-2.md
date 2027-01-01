# GRATIA PLENA, entrega 2 (Atmosfera): plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development ou superpowers:executing-plans, tarefa por tarefa. Os passos usam caixas (`- [ ]`).

**Objetivo:** ícones roxos, wallpaper que muda com as cinco horas, tela de bloqueio e movimentos suaves do GRATIA PLENA, aplicados por cima da entrega 1 sem perder o que o usuário mudou.

**Arquitetura:** a gravura é gerada uma vez, em camadas (fundo, anel, figuras), e guardada no repositório. Um plugin de wallpaper em QML funde o fundo e as figuras de uma hora na seguinte e gira o anel por trás das figuras. A tela de bloqueio usa o mesmo plugin em outro modo. O instalador ganha um caminho de atualização que aplica só o que é novo.

**Tecnologias:** Python 3 (biblioteca padrão e fontTools), QML do Plasma 6.8.4, JavaScript testado em `gjs`, C para gerar a arte, WebP.

**Design:** [gratia-plena-design.md](gratia-plena-design.md), seções 4.1 e 5.3 a 5.5. **Antes:** [gratia-plena-plano-1.md](gratia-plena-plano-1.md) e [gratia-plena-decisoes-1.md](gratia-plena-decisoes-1.md).

## Regras globais

- Valem todas as da entrega 1: cores só em `paleta.json`, SVG sem filtros, testes em `unittest`, nada fora da pasta pessoal, temas existentes intocados.
- Horas: Matinas 00:00, Laudes 05:30, Sexta 11:00, Vésperas 17:30, Completas 21:00. Transição de 20 minutos, que começa no horário. Sem localização e sem rede.
- O wallpaper não redesenha nada fora de uma transição. Durante ela, no máximo uma vez a cada 10 segundos.
- A autenticação do bloqueio não é tocada: nenhum arquivo do shell do Plasma é copiado ou alterado.
- Atualizar por cima da entrega 1 não refaz a barra, não repõe fontes nem relógio, e nunca toca no primeiro backup.

## Fatos já verificados em sessão isolada

- O `kscreenlocker_greet` carrega plugin de wallpaper de `~/.local/share/plasma/wallpapers/`, com configuração em `[Greeter][Wallpaper][gratiaplena][General]`. `[Greeter][LnF][General] alwaysShowClock=false` oculta o relógio original.
- A tela de abertura é a que o usuário já usava antes do tema; o instalador não a troca nem a sobrescreve.
- Fundir duas imagens completas embaralha as letras do anel: ele precisa ser uma camada própria.
- O Qt instalado lê WebP. O script do Plasma lê e grava `desktop.wallpaperPlugin`.
- O Spotify do usuário é um Snap com `Icon=` em caminho absoluto; só muda com um lançador próprio em `~/.local/share/applications/`.

## Foco da revisão

1. **Computador suspenso ou desligado durante uma transição:** ao acordar, a cena é a da hora certa, sem animação atrasada. (Tarefa 3)
2. **O usuário trocou o wallpaper depois da entrega 1:** a atualização respeita a escolha e avisa como ativar o novo. (Tarefa 6)
3. **Imagem ausente ou corrompida no bloqueio:** o fundo fica em Void e o campo de senha continua utilizável. (Tarefas 3 e 4)
4. **Proporção ou escala diferente de 1920×1080:** a cena cobre a tela sem deformar, e o anel continua centrado no disco. (Tarefa 3)
5. **Aplicativo sem ícone próprio, ou lançador do Spotify atualizado pelo Snap:** aparece o ícone comum, e o Spotify continua abrindo. (Tarefa 1)

## Arquivos

| Caminho | Responsabilidade |
|---|---|
| `gratia/icones.py` | Tema de ícones e lançador do Spotify |
| `arte/gravura/gravar_camadas.c`, `arte/gravura/gerar_camadas.sh`, `arte/anel.html`, `arte/assinatura.py` | Gerar as camadas da gravura (rodado à mão, fora do `gerar.py`) |
| `tema/gravura/*.webp` | Camadas prontas, versionadas |
| `tema/wallpaper/contents/ui/`, `config/main.xml` | Plugin de wallpaper. `main.qml` fica mínimo e só importa QtQuick e o módulo do Plasma: se ele não abrir, a tela de bloqueio do Plasma 6.8 cai e a sessão fica presa. O resto entra por `Gravura.qml` |
| `gratia/wallpaper.py` | Montar o pacote do plugin |
| `tema/movimento/`, `gratia/movimento.py` | Efeito do KWin e configuração do movimento |
| `gratia/sistema.py`, `gratia/atualizar.py` | Atualização por cima da entrega 1 |
| `testes/test_{icones,arte,horas,wallpaper,movimento,atualizar}.py` | Testes |

---

### Task 1: Ícones

**Arquivos:** criar `gratia/icones.py`, `testes/test_icones.py`; alterar `paleta.json`, `gerar.py`

**Produz:** `icones.gerar(p: dict, destino: Path) -> Path`, que escreve `icons/GratiaPlena/{index.theme,apps/scalable,places/scalable}` e `applications/spotify_spotify.desktop`

- [ ] **Passo 1:** levar os desenhos aprovados de `previa/src/icones2.py` para `gratia/icones.py`; mover suas cores para `paleta.json` com o prefixo `icone_`.
- [ ] **Passo 2: escrever os testes**

```python
APELIDOS = {
 "firefox": ["firefox", "org.mozilla.firefox"],
 "vscode": ["vscode", "com.visualstudio.code", "code"],
 "spotify": ["com.spotify.Client", "spotify", "spotify-client", "rocks.spotifast.Spotifast"],
 "discord": ["discord", "com.discordapp.Discord"],
 "arquivos": ["org.kde.dolphin", "system-file-manager"],
 "terminal": ["utilities-terminal", "org.kde.konsole", "org.gnome.Ptyxis"],
 "steam": ["steam"], "obs": ["com.obsproject.Studio"],
 "dbeaver": ["io.dbeaver.DBeaverCommunity", "dbeaver"],
 "ajustes": ["preferences-system", "systemsettings"],
 "loja": ["plasmadiscover"], "editor": ["kwrite", "kate"],
 "claude": ["claude-desktop"], "mgba": ["io.mgba.mGBA"]}

def test_todo_apelido_existe(self)            # cada nome abre um SVG valido
def test_so_cores_da_paleta_e_sem_filtros(self)
def test_heranca(self):                       # Inherits=breeze-dark
def test_pastas_so_a_partir_de_32(self):      # places: MinSize=32, para a barra lateral manter os icones de linha
def test_apps_desde_16(self)
def test_lancador_do_spotify(self):           # Exec e StartupWMClass iguais ao do Snap; Icon=com.spotify.Client
def test_sem_snap_nao_cria_lancador(self)
```

- [ ] **Passo 3:** ver falhar. **Passo 4: implementar.** Desenhar dois ícones novos na mesma linguagem: `claude` (sol de raios arredondados) e `mgba` (console portátil). Pastas: `folder` e `user-home` com a pasta aprovada; `user-trash` e `user-trash-full` com a lixeira; `folder-documents`, `-download(s)`, `-music`, `-pictures`, `-videos` com a pasta e um símbolo em `sel_link`. As demais herdam do Breeze.
- [ ] **Passo 5:** ver passar; conferir em imagem a 22, 32, 48 e 64 px. **Commit:** `ícones`

### Task 2: Gravura em camadas

**Arquivos:** criar `arte/`, `tema/gravura/`, `testes/test_camadas_da_gravura.py`

**Produz:** em `tema/gravura/`, por hora: `fundo-<hora>.webp` (sem anel e sem figuras) e `figuras-<hora>.webp` (com transparência); e `anel-<hora>.webp` (transparente, quadrado, com a etiqueta da hora pintada). Horas: `matinas`, `laudes`, `sexta`, `vesperas`, `completas`. E `cena.json` com `{"largura", "altura", "disco": {"x", "y", "raio"}, "anel_lado"}` em pixels da imagem.

- [ ] **Passo 1:** partir de `previa/src/buril.c` e `previa/src/montar5.sh`; fazer o programa escrever as três camadas, em 3840×2160. A sombra em volta das figuras vai na camada das figuras.
- [ ] **Passo 2: escrever os testes** (usam `magick`)

```python
def test_quinze_camadas_e_cena(self)
def test_recomposicao_igual_a_aprovada(self):
    # fundo + anel girado + figuras, para cada hora, contra previa/arte/4k/<hora>.jpg reduzido a 1920x1080:
    # diferenca media por canal menor que 2 em 255
def test_anel_cabe_e_esta_centrado(self)
def test_tamanho_total(self):                  # tema/gravura menor que 40 MB
```

- [ ] **Passo 3:** gerar, ver passar, olhar as cinco recomposições lado a lado com as aprovadas. **Commit:** `gravura em camadas`

### Task 3: Wallpaper vivo

**Arquivos:** criar `tema/wallpaper/`, `gratia/wallpaper.py`, `testes/test_horas_canonicas.py`, `testes/test_wallpaper.py`; alterar `gerar.py`

**Produz:**
- `horas_canonicas.js`: `estado(minutos: number) -> {de, para, mistura, angulo, proxima}`; `minutos` desde a meia-noite, `mistura` de 0 a 1, `angulo` em graus, `proxima` em milissegundos até precisar redesenhar
- `wallpaper.gerar(p: dict, destino: Path) -> Path`, em `plasma/wallpapers/gratiaplena/`
- Chaves de configuração: `Relogio: Bool = false`, `HoraFixa: Int = -1` (minutos; só para testes e prévias)

**Decisão:** o anel fica parado durante a hora e gira apenas na transição, trazendo o nome da hora nova para o alto à esquerda (−27°). Girar sem parar levaria o nome para trás de Maria no fim da Sexta.

- [ ] **Passo 1: testar `horas_canonicas.js` em `gjs`**

```python
def test_centro_de_cada_hora(self):       # 180->matinas, 480->laudes, 840->sexta, 1140->vesperas, 1320->completas; mistura 1
def test_inicio_meio_e_fim_da_transicao(self): # 660 -> de laudes para sexta: 0; 670: 0.5; 680: 1
def test_meia_noite(self):                # 1439 completas; 0 -> de completas para matinas, 0
def test_angulo_do_nome(self):            # fora da transicao, o nome da hora fica a -27 graus
def test_anel_gira_pelo_caminho_curto(self)
def test_proxima_fora_da_transicao(self): # exatamente ate o inicio da hora seguinte
def test_proxima_na_transicao(self):      # 10000
```

- [ ] **Passo 2: `CamadasDaGravura.qml`:** fundo de/para, anel de/para girando no centro do disco, figuras de/para, nesta ordem; `PreserveAspectCrop`; `sourceSize` do tamanho da tela; cor de base `void`. O anel e as figuras seguem o recorte do fundo por contas a partir de `cena.json`, e não por ancoragem na tela.
- [ ] **Passo 3: `main.qml`:** um `Timer` único armado com `proxima`; recalcular ao voltar da suspensão e ao mudar de dia, comparando o relógio a cada disparo; imagens fora de uso são descarregadas. Com `Relogio`, hora em Gratia Serif (168 px em 1080) e data em Inter (20 px), no céu à esquerda, na posição de `previa/3-bloqueio-repouso.png`.
- [ ] **Passo 4: testar o pacote:** metadados, chaves do `main.xml`, todas as imagens citadas existem, nenhuma cor fora da paleta.
- [ ] **Passo 5:** em sessão isolada (receita abaixo), capturar com `HoraFixa` as cinco horas e o meio das cinco transições, em 1920×1080 e 2560×1080; medir a CPU do `plasmashell` por 60 s em repouso com e sem o plugin: diferença menor que 0,5 ponto percentual. **Commit:** `wallpaper vivo`

### Task 4: Tela de bloqueio

**Arquivos:** alterar `gratia/sistema.py`, `testes/test_wallpaper.py`

**Produz:** `sistema.CONFIG_BLOQUEIO`, lista de `(arquivo, grupos, chave, valor)`

- [ ] **Passo 1: testar** que são gravadas em `kscreenlockerrc` só: `[Greeter] WallpaperPlugin=gratiaplena`, `[Greeter][LnF][General] alwaysShowClock=false`, `[Greeter][Wallpaper][gratiaplena][General] Relogio=true`.
- [ ] **Passo 2:** implementar.
- [ ] **Passo 3: em sessão isolada, com `kscreenlocker_greet --testing`:** capturar o repouso e o estado da senha; repetir com as imagens apagadas, conferindo que o campo de senha aparece e recebe texto. **Commit:** `tela de bloqueio`

### Task 5: Tela de abertura (cancelada)

O usuário preferiu manter a tela de abertura que já usa. O trabalho ficou no ramo `e2-abertura`, sem ser juntado.

### Task 5b: Movimento

**Arquivos:** criar `tema/movimento/{metadata.json,contents/code/main.js}`, `gratia/movimento.py`, `testes/test_movimento.py`; alterar `gerar.py`

**Produz:** `movimento.gerar(p: dict, destino: Path) -> Path`, em `kwin/effects/gratiaplena_movimento/`; e `movimento.CONFIG`, lista de `(arquivo, grupos, chave, valor)` que a Task 6 aplica

**Base aprovada pelo usuário no sistema real:** `AnimationDurationFactor=1.25`.

| Movimento | Duração antes do fator | Curva | Percurso |
|---|---|---|---|
| Menu, dica e popup ao abrir | 180 ms | `OutQuint` | opacidade 0 a 1 e subida de 10 px |
| Menu, dica e popup ao fechar | 120 ms | `OutCubic` | opacidade 1 a 0, sem deslocar |
| Janela ao abrir | 240 ms | `OutQuint` | opacidade 0 a 1 e escala 0,96 a 1 |
| Janela ao fechar | 160 ms | `InOutCubic` | opacidade 1 a 0 e escala 1 a 0,98 |
| Minimizar e restaurar | 280 ms | `InOutCubic` | até o ícone na barra |
| Maximizar | 260 ms | `OutQuint` | geometria |

- [ ] **Passo 1:** em sessão isolada, descobrir qual efeito move a barra com ocultação automática e os popups do painel (`slidingpopups` ou outro), se um efeito em script consegue assumi-los e se o atraso é configurável; registrar no relatório. O que não puder ser assumido fica com o efeito do KWin e só com a duração.
- [ ] **Passo 2: escrever os testes**

```python
def test_pacote_valido(self)               # KPackageStructure KWin/Effect, X-Plasma-API javascript, Id igual à pasta
def test_config_troca_os_efeitos(self):    # liga o nosso e desliga fadingpopups, scale, squash e maximize; fator 1.25
def test_duracoes_e_curvas(self):          # os valores da tabela, lidos do main.js por gjs com um KWin falso
def test_usa_animationTime(self):          # toda duracao passa por animationTime()
def test_fator_zero_nao_quebra(self):      # animacoes desligadas: nada fica invisivel
def test_nao_anima_bloqueio_nem_area_de_trabalho(self)
def test_reabrir_no_meio_do_fechamento(self) # retarget, sem piscar
```

- [ ] **Passo 3:** ver falhar. **Passo 4:** implementar com `effect.animate`, `retarget` e `cancel`.
- [ ] **Passo 5:** em sessão isolada, capturar quadros a cada 30 ms de um menu, do calendário, de uma janela abrindo, fechando, minimizando e maximizando; conferir que não há salto no primeiro nem no último quadro e que nenhuma janela fica transparente depois. **Commit:** `movimento`

### Task 6: Atualização do instalador

**Arquivos:** alterar `gratia/sistema.py`, `gratia/tema_global.py`; criar `testes/test_atualizar.py`

**Produz:** o registro de instalação ganha `versao: 2`; `instalar` detecta a versão 1 e aplica só o que é novo

- [ ] **Passo 1: escrever os testes**

```python
def test_atualizar_da_v1_nao_refaz_a_barra_nem_fontes(self)
def test_primeiro_backup_intacto_e_desinstalar_volta_ao_dracula(self)
def test_wallpaper_nosso_e_trocado_pelo_plugin(self):  # Image termina em GratiaPlena/sexta.jpg
def test_wallpaper_do_usuario_e_respeitado(self)       # mantem e avisa como ativar
def test_instalacao_nova_aplica_as_duas_entregas(self)
def test_falha_na_atualizacao_volta_a_v1(self)         # volta ao estado de antes da atualizacao, nao ao Dracula
def test_lancador_do_spotify_do_usuario_nao_e_sobrescrito(self)
def test_backup_sem_manifesto_e_movido_e_nao_apagado(self)
def test_movimento_config_aplicada(self)               # movimento.CONFIG; fator que o usuario mudou depois e respeitado
def test_copia_o_lancador_do_spotify(self)
def test_barra_reinicia_no_fim(self)                    # os icones fixados so mudam assim
```

- [ ] **Passo 2:** ver falhar. **Passo 3: implementar.** Antes de atualizar, copiar o estado atual com o mesmo mecanismo de `antes-de-desfazer`, em `antes-de-atualizar-AAAAMMDD-HHMMSS`; em caso de falha, restaurar dele e dos arquivos do tema anteriores. Ícones: `plasma-changeicons GratiaPlena`. Wallpaper: `desktop.wallpaperPlugin` pelo script do Plasma.
- [ ] **Passo 4:** ver passar. **Commit:** `atualização para a entrega 2`

### Task 7: Ciclo completo em sessão isolada

- [ ] **Passo 1:** com uma cópia da configuração **atual** do usuário (entrega 1 aplicada): atualizar, mudar um favorito, capturar o desktop e o bloqueio, desinstalar com a pasta do projeto apagada.
- [ ] **Passo 2:** esperado: atualização sem erro, barra igual à de antes, ícones e wallpaper novos, `Configuração idêntica ao backup` e Dracula de volta. **Commit:** correções, se houver

### Task 8: Aplicar no sistema real

**Exige um "sim" do usuário neste ponto.**

- [ ] **Passo 1, antes de instalar:** o usuário salva o que está aberto e recebe a saída de emergência. O Plasma bloqueia sozinho após 5 minutos parado, então a tela nova pode aparecer logo depois da instalação. Anotar o número da sessão gráfica com `loginctl`.
  - Se a tela de bloqueio falhar: Ctrl+Alt+F3, entrar com usuário e senha, `loginctl unlock-session <número>` (pode pedir a senha de novo) e voltar com Ctrl+Alt+F2.
  - Se continuar falhando: apagar `~/.local/share/plasma/wallpapers/gratiaplena/contents/ui/main.qml`. Sem ele o bloqueio abre sem gravura.
- [ ] **Passo 2:** fora das trocas de hora (20 minutos a partir de 00:00, 05:30, 11:00, 17:30 e 21:00), rodar `./install.sh`. Esperado: código 0, nenhum "Aviso".
- [ ] **Passo 3, antes de qualquer bloqueio, por leitura:** registro com `versao 2`, `papel true` e `atualizando null`; as três chaves do `kscreenlockerrc`; `main.qml` igual ao do `build/`; `ksplashrc` em `a2n.kuro`; mesma barra e favoritos; o nosso efeito em `loadedEffects` e os quatro originais fora.
- [ ] **Passo 4, com o usuário:** menu, calendário, minimizar, maximizar, volume, ícones da barra, Dolphin e Spotify.
- [ ] **Passo 5:** `kscreenlocker_greet --testing` na sessão real, sem bloquear. Depois Meta+L, uma senha errada e a certa. Depois suspender e voltar.
- [ ] **Passo 6:** sair e entrar: a Kuro espera a gravura e o efeito continua carregado. **Commit:** `entrega 2 verificada`

## Receita da sessão isolada

`dbus-run-session -- kwin_wayland --virtual --width 1920 --height 1080 --no-lockscreen --exit-with-session <roteiro>`, com `env -i`, `HOME`, `XDG_*_HOME` e `XDG_RUNTIME_DIR` próprios, `XDG_CONFIG_DIRS` começando por `$HOME/.config/kdedefaults`, `KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1`, `kactivitymanagerd` iniciado antes do `plasmashell`, um `systemctl` falso à frente no `PATH` e capturas com `spectacle -b -n -f -o`. Só encerrar processos iniciados pelo próprio roteiro.

## Fora desta entrega

Terminal, VS Code, ajustes de GTK e tela de login (entrega 3).
