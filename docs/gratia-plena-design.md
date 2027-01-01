# GRATIA PLENA: documento de design

> **Mudança de 31/12/2026 [pedido seu]:** o tema passou do roxo para o **azul de Maria**. Onde este documento ainda diz roxo ou violeta, leia azul; os valores certos são os de `paleta.json`.

*Ad majorem Dei gloriam*

Versão 1.0 · 30/12/2026 · Status: aprovado em 30/12/2026

Legenda: **[brief]** veio do seu pedido. **[proposta]** é a direção que você escolheu seguir. **[ajuste seu]** veio da sua avaliação da primeira prévia. **[decisão minha]** foi definida ao escrever este documento e pode ser corrigida.

## 1. Intenção

Um ambiente KDE Plasma com identidade própria, sacra, gótica e tecnológica, que pareça um produto de estúdio e não um tema baixado com cores trocadas. Quem vê deve perguntar o nome do tema. Quem usa deve passar oito horas nele sem cansaço. **[brief]**

**Objetivos**

- Identidade reconhecível em uma captura de tela, mesmo sem o nome visível.
- Legibilidade medida, não estimada.
- Mesma paleta nos aplicativos cobertos.
- Instalação e remoção com um comando cada.

**Fora do escopo da versão 1.0** **[decisão minha]**

- Cores internas do Discord e do Spotify, que exigem modificações não oficiais. Os ícones deles estão incluídos.
- Widgets próprios na área de trabalho, sons e tema claro.
- Publicação na KDE Store.

**O que faria o projeto fracassar**

- Parecer cyberpunk, gamer, neon ou glassmorphism. **[brief]**
- Perder a presença de Maria, ou espalhá-la até virar enfeite. Ela aparece aos pés da cruz no wallpaper e assina o sistema em poucos lugares fixos. **[ajuste seu]**
- Quebrar em uma atualização do Plasma.

## 2. Ponto de partida

| Item | Situação encontrada |
|---|---|
| Sistema | Fedora 44, Plasma 6.8.4, Wayland |
| Tela | 1920×1080, escala 100% |
| Tema atual | Dracula (cores, estilo, janelas) |
| Painel | Inferior, flutuante, 50 px, centralizado e com ocultação automática |
| Login | GDM ativo; Plasma Login Manager instalado, mas desativado |
| Terminais | Konsole e Ptyxis |
| VS Code | Flatpak |

## 3. Abordagens consideradas

| Abordagem | A favor | Contra |
|---|---|---|
| **A. Recursos nativos do Plasma** (escolhida) | Usa só pontos de extensão oficiais; resiste melhor a atualizações; mesma aparência em apps Qt Widgets e QML | Botões e campos mantêm a forma do Breeze |
| B. Kvantum | Controle total da forma dos botões | Não alcança apps QML, como as Configurações do Sistema, e quebra a consistência pedida |
| C. Union, novo motor de estilos em CSS | Unifica Qt Widgets e QML com forma própria | Já vem no Plasma 6.8, mas o padrão ainda é o Breeze; é o caminho com mais risco hoje |

A abordagem A é a que sustenta a proposta que você escolheu. A C fica registrada como caminho natural para uma versão 2.0.

## 4. Sistema visual

### 4.1 Assinatura: Maria **[ajuste seu]**

- **Coroa de doze estrelas:** sobre Maria no wallpaper e na tela de bloqueio, e em volta da marca do Fedora no botão do menu.
- **O astrolábio:** o disco atrás da cruz, com a Ave Maria em latim e as horas canônicas gravadas no anel.

### 4.2 Papéis das cores

As nove cores são as do brief. O que muda é onde cada uma pode ser usada, conforme o contraste medido.

| Cor | Papel | Regra |
|---|---|---|
| Void Black `#08070B` | Wallpaper, fundo do terminal e do editor | |
| Obsidian `#100D14` | Janelas, painel | |
| Deep Aubergine `#19121F` | Menus, popups, cartões | |
| Dark Violet `#291B35` | Botões, passagem do mouse | |
| Imperial Purple `#4C2D6B` | Fundo da seleção, bordas | Nunca como texto |
| Royal Violet `#8050A6` | Contorno da seleção, janela ativa | Nunca como fundo de texto comum |
| Muted Magenta `#A34E91` | Notificação e pedido de atenção | Só em barras, pontos e bordas; nunca como texto nem fundo de texto |
| Soft Orchid `#C28CBF` | Links e foco do teclado | |
| Pale Silver `#C9C3D0` | Texto e ícones | Pelo menos 9,37:1 nas quatro superfícies escuras |

**Roxo mais vivo [ajuste seu].** Imperial Purple era `#49305F` e Royal Violet era `#76518E` no brief. Os novos valores são levemente mais saturados. As outras sete cores não mudaram.

**Profundidade.** Void, Obsidian e Aubergine diferem entre si em apenas 1,04:1 a 1,05:1. Toda superfície elevada recebe uma borda de 1 px em Imperial Purple. Sombras são complemento.

**Cores de apoio [decisão minha].** O KDE exige cores para erro, aviso, sucesso e texto inativo, que a paleta não tem. Proponho tons dessaturados, usados só com esse significado:

| Cor | Papel | Contraste mínimo nas quatro superfícies escuras |
|---|---|---|
| Rubi `#D9738F` | Erro | 5,2:1 |
| Ouro velho `#C9A66B` | Aviso | 7,0:1 |
| Sálvia `#8FB08C` | Sucesso | 6,7:1 |
| Prata apagada `#8E8698` | Texto secundário | 4,6:1 |

### 4.3 Tipografia

| Uso | Fonte |
|---|---|
| Relógio e títulos de destaque | Cormorant Garamond, peso semibold, 16 px ou mais |
| Interface | Inter, 10 pt |
| Terminal e código | JetBrains Mono |

As três estão nos repositórios do Fedora. Os algarismos padrão da Cormorant fazem o "1" parecer um "I", então o relógio usará uma versão derivada da fonte com algarismos alinhados (a licença OFL permite, com outro nome). A serifa nunca é usada em menus, botões ou texto corrido, pois seus traços finos somem em tamanhos pequenos. **[decisão minha]**

### 4.4 Forma e movimento **[decisão minha]**

- Cantos de 6 px em janelas e popups; 4 px em botões do painel.
- Superfícies opacas, sem desfoque.
- Movimento suave: tudo chega rápido e pousa devagar. Velocidade geral em 1,25 (aprovada por você no uso real; antes era 0,75) e um efeito próprio do KWin para menus, popups e janelas. Menus são mais ágeis que janelas. **[ajuste seu]**
- Iluminação violeta apenas no elemento ativo, com brilho de até 6 px.

## 5. Componentes

### 5.1 Painel **[ajuste seu]**

```
┌──────────────────────────────────────────────────────────────────────┐
│                     ✶F  ▢  ▣  ▢  ▢  ▢  ▢               ◦ ◦ ◦   21:47 │
│                         ‾  ══  •     ‾                      qua., 30 │
└──────────────────────────────────────────────────────────────────────┘
                      menu e apps no centro           bandeja e relógio
```

- Inferior, centralizado e levemente flutuante, 48 px, em Obsidian a 50% com o fundo desfocado, com cantos de 14 px, filete de prata e sombra. A largura acompanha os aplicativos abertos. (A primeira versão ocupava a largura toda, com 40 px.)
- No fim, um botão discreto que mostra a área de trabalho.
- Relógio e data em Inter Display Light de 9 pontos, finos e compactos. **[ajuste seu]**
- A ocultação automática que você usa hoje é mantida. **[decisão minha]**
- Menu e aplicativos centralizados, bandeja e relógio à direita, no estilo do Windows 11. O Plasma faz isso com dois espaçadores flexíveis, sem widget extra.
- Botão do menu com a marca do Fedora sob a coroa de doze estrelas. **[ajuste seu]**
- Aplicativo ativo: gradiente roxo sutil, de 8% a 36%, com um traço violeta curto. Abertos: traço menor prateado. Pedido de atenção: ponto magenta.

**Mini player [ajuste seu].** Um segundo painel, de 112 px, no topo e centralizado, que desce quando o mouse encosta na borda e some quando ele sai. A capa fica num disco dentro de um anel de sessenta traços, como o da gravura, que se acendem com o andamento; raios finos saem dele, e a luz da capa, tingida de azul, ilumina o fundo. Controles: aleatório, voltar, tocar, pular, repetir (lista ou faixa), volume (régua, roda do mouse e emudecer) e ponto da música. O ícone do programa troca de fonte quando há mais de uma. Clicar na capa abre o programa. Funciona com qualquer programa que siga o MPRIS. Sem música, só uma plaquinha com *Silentium*.

**Janelinhas [ajuste seu].** Calendário, rede, volume e avisos usam o mesmo vidro da barra: cantos de 18 px, fundo desfocado a 55% e sombra longa. Sem o desfoque do KWin, a barra e elas ficam opacas. Por dentro, abas em pílula, seleção em realce suave e controles redondos (`gratia/controles.py`). O relógio é um widget próprio, com um calendário que mostra a hora canônica num pequeno anel.

**Menu de aplicativos [ajuste seu].** Widget próprio (`tema/menu_apps/`), com os mesmos modelos e favoritos do menu do Plasma: busca em cima, categorias à esquerda, grade à direita e a sessão no pé. O fundo é o vidro das janelinhas, desfocado, porém mais fechado: 80%.

**Ícones do sistema [ajuste seu].** Conjunto próprio de linha, branco, com traço redondo e um sombreado translúcido (`arte/icones/desenhar_icones_de_linha.py`, `gratia/icones_de_linha.py`). Seguem a cor do esquema em uso.

**Terminal [ajuste seu].** Perfil e cores do Konsole, a 82% com desfoque, e um prompt do bash com pasta, ramo do Git, duração e erro (`gratia/terminal.py`, `tema/terminal/prompt.sh`).

### 5.2 Janelas

- Barra de título em Obsidian, título centralizado em Inter.
- Botões minimizar, maximizar e fechar à direita, em prata; o de fechar muda para Rubi ao passar o mouse.
- Janela ativa com borda de 1 px em Royal Violet; inativa em Dark Violet.
- Feito em Aurorae, o formato de decoração em SVG do KWin.

### 5.3 Wallpaper vivo

O Calvário como **gravura em prata sobre preto**, no estilo das estampas antigas. **[ajuste seu]** Cristo na cruz, Maria aos pés dela com a coroa de doze estrelas, e atrás um disco que é lua, eclipse e relógio.

**Regras da gravura.** Só existe tinta ou ausência de tinta: linha, hachura cruzada e ponto. Nada de brilho, névoa ou degradê. O céu segue o princípio de Claude Mellan (1649), em que linhas concêntricas engrossam para criar a luz. São três tintas chapadas: prata para as figuras e os raios, violeta vivo para o manto de Maria e a hora atual, e um roxo escuro para o resto do céu, que rareia até o preto à esquerda. Pequenas falhas de impressão são intencionais.

**O astrolábio.** Em torno do disco há um anel gravado com a Ave Maria em latim e os nomes das cinco horas canônicas sobre uma escala de 24 horas. O anel gira a cada troca de hora, durante a transição, e traz o nome da hora atual para o alto à esquerda, aceso em violeta. **[decisão minha]** Girar sem parar esconderia o nome atrás de Maria no fim da Sexta.

**O resplendor.** Raios em cunha, largos e finos alternados, partem do anel como nos resplendores de altar barrocos. São prata perto do anel e viram violeta escuro ao se afastar. O céu à esquerda fica vazio, só com estrelas esparsas. **[ajuste seu]** Uma versão com constelações foi testada e descartada.

**A assinatura.** No canto inferior esquerdo, como nas estampas antigas: GRATIA PLENA e AD MAJOREM DEI GLORIAM.

| Hora | Início | Disco | Tinta |
|---|---|---|---|
| Matinas | 00:00 | Lua cheia | Prata fria, céu quase preto |
| Laudes | 05:30 | A sombra avança | Prata azulada, céu índigo |
| Sexta | 11:00 | Eclipse total: segundo os Evangelhos, houve trevas a partir da hora sexta | Prata quase branca, céu violeta |
| Vésperas | 17:30 | A sombra se retira | Prata rosada, céu magenta escuro |
| Completas | 21:00 | Quase descoberto | Prata lilás, céu roxo imperial |

- Transição gradual de 20 minutos entre horas. Horários fixos, sem usar localização. Nesta entrega não há onde mudá-los; uma opção para isso fica para depois.
- Construído como plugin de wallpaper em QML, que funde uma imagem de cada hora na seguinte. O anel é uma camada separada, para poder girar atrás das figuras.
- As figuras partem de uma ilustração gerada por IA no SpriteCook (`arte/gravura/calvario-original.png`). A gravura, o anel e as fases do eclipse são feitos por código próprio (`arte/gravura/gravar_camadas.c`), em 3840×2160.

### 5.4 Tela de bloqueio

**Mudança em relação à proposta.** No Plasma 6.8, o layout da tela de bloqueio pertence ao shell e não pode ser trocado por um tema global. Substituí-lo exigiria copiar o shell inteiro e arriscaria quebrar o desktop a cada atualização.

Solução: a tela de bloqueio usa o mesmo plugin de wallpaper, com a cena da hora atual. Ela tem dois estados, definidos pelo próprio Plasma:

- **Em repouso:** a ilustração nítida, com o relógio em serifa desenhado pelo plugin no céu vazio à esquerda. O relógio original é ocultado por uma opção oficial.
- **Ao digitar a senha:** o Plasma desfoca e escurece o fundo atrás do campo de senha original, que fica no centro. O relógio do tema fica atrás do desfoque, como uma sombra fraca à esquerda: escondê-lo dependeria do interior da tela de bloqueio do Plasma.

A autenticação não é tocada. Os dois estados estão na prévia.

**Tela de abertura [escolha do usuário].** Fica a que o usuário já usava antes do tema. O instalador não a troca.

### 5.5 Ícones e cursor

**Base escolhida pelo usuário [31/12/2026].** Os ícones coloridos seguem uma imagem de referência dele: corpos em azul-marinho profundo, faces em cobalto, detalhes em prata, um fio de luz na borda e a estrela de quatro pontas como assinatura. Os desenhos ficam em `gratia/desenhos_dos_icones.py`. O botão do menu passou das doze estrelas para a marca do Fedora sob um arco de luz, como na referência.

- Ícones roxos exclusivos para os aplicativos mais usados. **[ajuste seu]** São catorze: os doze da prévia (Firefox, VS Code, Spotify, Discord, Dolphin, Konsole, Steam, OBS Studio, DBeaver, Configurações, Discover e KWrite/Kate) mais Claude e mGBA, que você também usa.
- Sem moldura quadrada. **[ajuste seu]** Cada aplicativo é a própria forma, em camadas de violeta, orquídea e prata que se sobrepõem. O símbolo de cada marca continua reconhecível.
- Pastas e lixeira na mesma linguagem. O que não for desenhado herda do Breeze Dark.
- Desenhados só com gradientes, sem filtros, para o Plasma mostrar igual à prévia.
- São para uso pessoal. Publicar o tema exigiria rever o uso das marcas, inclusive a do Fedora.
- Cursor: Breeze na versão 1.0. **[decisão minha]**

### 5.6 Aplicativos

| Alvo | Como |
|---|---|
| Apps KDE | Esquema de cores com o estilo Breeze |
| Apps GTK 3 e 4 | Sincronização de cores que o Plasma já faz com o Breeze GTK |
| Konsole e Ptyxis | Paleta de 16 cores própria |
| VS Code | Extensão de tema local |

Apps GTK em Flatpak podem não receber todas as cores. Isso será verificado aplicativo por aplicativo e relatado.

### 5.7 Tela de login

O GDM não tem ponto oficial para temas: seria preciso alterar arquivos do GNOME, e uma atualização poderia desfazer ou quebrar o login.

Recomendo trocar para o Plasma Login Manager, já instalado, que aceita plugins de wallpaper oficialmente. O login ficaria igual ao bloqueio. A troca exige senha de administrador, uma cópia do plugin em pasta do sistema e um caminho de volta por terminal. **Só acontece com sua confirmação, na última etapa.**

## 6. Entregas

Cada entrega termina com o desktop utilizável, e você avalia antes da próxima.

1. **Fundação:** backup e restauração, esquema de cores, estilo do Plasma, janelas, fontes, painel e, como imagem fixa, o wallpaper da Sexta.
2. **Atmosfera:** prévia da arte, wallpaper vivo, tela de bloqueio, ícones e movimento.
3. **Extensão:** GTK, terminais, VS Code e, se confirmado, login.

## 7. Instalação e segurança

- Tudo na sua pasta pessoal, exceto fontes, ferramentas e login, que pedem administrador.
- Pacotes previstos: Cormorant Garamond, Inter, JetBrains Mono e `librsvg2-tools`. Nenhum foi instalado.
- `install.sh` salva os arquivos de configuração antes de alterar qualquer um e se recusa a sobrescrever um backup existente.
- `uninstall.sh` restaura esse backup e remove só os arquivos do GRATIA PLENA. Os temas atuais não são apagados. A instalação deixa uma cópia dele em `~/.local/share/gratiaplena/desinstalar.sh`, que funciona mesmo sem a pasta do projeto.
- Antes de restaurar, a configuração do momento é guardada em `~/.local/share/gratiaplena/antes-de-desfazer-<data>/`, que o programa nunca apaga.
- Antes de atualizar de uma entrega para outra, o mesmo é feito em `antes-de-atualizar-<data>/`, que continua lá depois de uma atualização bem-sucedida.
- O projeto terá um repositório Git próprio e local. Nada vai para o GitHub sem seu pedido.
- As nove cores e as de apoio ficam em um único arquivo, do qual os demais são gerados.

## 8. Critérios de aceitação

- Texto comum com contraste de 4,5:1 ou mais; foco do teclado e indicador ativo com 3:1 ou mais sobre o fundo do painel e das janelas.
- Captura do desktop com 75% ou mais da área em tons escuros.
- Magenta ausente quando não há notificação ou alerta, exceto na luz das Vésperas.
- Plugin de wallpaper sem uso perceptível de CPU em repouso, medido antes e depois.
- Tela de bloqueio testada no modo de teste antes de ser ativada, incluindo senha errada e senha correta.
- `uninstall.sh` testado de verdade: a configuração volta idêntica à do backup.
- Conferência visual em Dolphin, Configurações do Sistema, Konsole, VS Code e um app GTK.

## 9. Riscos

| Risco | Resposta |
|---|---|
| Ilustração gerada por IA ter detalhes estranhos vistos de perto | Conferência ampliada das figuras antes da instalação |
| Preto profundo esconder limites entre superfícies na sua tela | Bordas obrigatórias e ajuste após teste na tela real |
| Aplicativo atualizar ou trocar o nome do ícone e perder o roxo | Conjunto cobre os nomes usados por RPM, Flatpak e Snap; o que faltar cai no ícone original |
| Plugin falhar na tela de bloqueio | Teste isolado antes; voltar para imagem fixa se falhar |

## 10. Deixado para a construção

Ajuste fino das figuras; paleta de 16 cores do terminal; lista final de ícones; nomes internos dos pacotes; formato dos scripts de geração.
