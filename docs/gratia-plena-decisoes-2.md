# GRATIA PLENA: decisões da entrega 2 e do que veio depois

O que foi decidido sem perguntar, e quanto custa se estiver errado; depois, os defeitos pequenos deixados para outra hora. Os pedidos do usuário estão em `gratia-plena-design.md`, marcados como **[ajuste seu]**.

## Decisões

- T4 só define e testa CONFIG_BLOQUEIO; quem aplica é a T6 — evita instalador pela metade entre tarefas — custo: nenhum.
- T6 aplica splash e ícones por chave própria, sem rodar plasma-apply-lookandfeel numa atualização — ele reescreveria kdedefaults e o que o usuário mudou — custo: duas chaves a mais.
- tintas da gravura podem ficar em arte/gravura/gravar_camadas.c — é ferramenta de arte rodada à mão, com saída versionada, e as tintas não são cores de interface — custo: a gravura não acompanha mudanças na paleta.
- pendência da entrega 1 "itens novos em ARQUIVOS" não se aplica: kscreenlockerrc, ksplashrc, kdeglobals e appletsrc já estão na lista; o lançador do Spotify é arquivo do tema, no registro.
- vira Task 5b "Movimento" — fator global + efeito KWin próprio com curva de saída longa. Editar plano e design DEPOIS da T1 terminar, para não misturar com o diff dela.
- pastas folder-templates, folder-public(share) e user-desktop entram no tema — ficam lado a lado com as nossas na pasta pessoal e destoam — custo: três desenhos. Vai na rodada de correção da T1.
- **T1:** cópias do Breeze ficam (o revisor confirmou que o KDE corta nomes no hífen) — custo: 4,6 MB e regenerar após atualização do Breeze.
- a suíte chegou a 99 s; a T6 troca o Breeze completo pelo em miniatura nos testes do instalador (sobe a minor da T1) — custo: nenhum.
- **muda o processo:** o usuário pediu mais agentes ("bota mais agente pra trabalhar"); implementadores em paralelo, cada um em git worktree próprio (.superpowers/wt/{abertura,movimento,horas}, ramos e2-*), revisão por tarefa mantida, eu junto os ramos em entrega-2-atmosfera — custo: conflitos pequenos em gerar.py.
- Task 2: implementada (13588f5..4c64f9a). Ruling: fundos ficam em WebP com perda q97 (dif. média até 1,70/255, invisível) — custo: 4 MB a mais e regenerar, se quiser sem perda.
- **T3:** figuras ausentes = tela em void ou hora anterior completa, nunca o fundo sozinho — por causa do fantasma — custo: tela escura se faltar arquivo. Avisado ao agente da cena.
- **T5:** coroa e linha completas na etapa 5 (2,5,7,10,12), sem saída na 6, porque o ksplash fecha ao chegar na 6 — custo: se um login real mantiver a janela, a última etapa não muda nada. Revisar 13588f5..fim de e2-abertura.
- **T6:** o instalador não grava ksplashrc nem escolhe KSplash; instalação nova mantém a tela que a pessoa tinha (gratia/tema_global.py e testes hoje fixam breeze). Isto SUBSTITUI o ruling antigo de gravar a chave da abertura na T6 — custo: nenhum.
- **5b:** painel e calendário ficam com slidingpopups, com SlideInTime 260 e SlideOutTime 200 — um script não recorta na borda — custo: a curva deles é a do Plasma, só a duração muda.
- **5b:** sai SlideOutTime; subir 325 ms, descer 250 ms (igual a hoje) — custo: a descida da barra não muda. CORRIGIR com o usuário: eu disse que a barra desliza por mais tempo, vale só para subir.
- **T4/T6:** CONFIG_BLOQUEIO (passos 1 e 2 da T4) entra na T6, que mexe no mesmo sistema.py; a T4 fica só com as capturas e correções na cena — custo: a revisão da T6 cobre também essa lista.
- **T3:** a data do relógio sai sem o ano, como na prévia aprovada (vai na rodada de correção ou na T4) — custo: nenhum.
- **T3:** no meio da transição a faixa violeta da hora antiga fica sem nome legível; aceito — 20 min, 5 vezes ao dia — custo: visual; dá para mudar a curva.
- **T3:** limite de 5 s para soltar a tela de abertura — custo: em disco muito lento a cena aparece depois do login.
- **T4:** com a senha na tela, o nosso relógio fica como borrão fraco à esquerda (2,2:1); aceito, para não depender do interior do bloqueio — custo: difere da prévia 4; contar ao usuário.
- **final 4:** horários das cinco horas ficam fixos nesta entrega; o design prometia "editáveis" — custo: mudar um horário exige editar horas_canonicas.js; pode virar opção na entrega 3.
- **final 13:** o anel desliza por 1 s a cada passo de 10 s da transição (cerca de 60 quadros) — custo: 1,28% de um núcleo só durante as trocas.
- **final 11:** o mGBA do Snap mantém o ícone original (caminho absoluto); o do Flatpak fica roxo — custo: dois ícones diferentes; contar ao usuário.
- uma instalação já na v2 não recebe a barra nova só com install.sh; aqui rodei barra.js à mão — custo: nenhum para este usuário.

## Defeitos pequenos conhecidos

- **T1:** Breeze ausente gera traceback em gerar.py.
- **T1:** cópias envelhecem com atualizações do Breeze; avisar o usuário.
- **T1:** nomes -symbolic de hicolor/Flatpak recebem o ícone colorido.
- **T1:** suíte de 37 s para 64 s; usar Breeze em miniatura nos testes do instalador.
- **T2:** fundo guarda fantasma das figuras (forte em laudes); comentário de traco_fundo e nome do teste imprecisos.
- **T2:** gerar_camadas.sh lê a ilustração de previa/arte; mover para arte/.
- **T2:** gerar_camadas.sh que falha no meio deixa camadas misturadas; comprimir em $T e copiar no fim.
- **T2:** `43` solto em crista (gravura.c:253).
- **T3:** imagem que nunca termina congela a cena na hora anterior.
- **T3:** hora com figuras quebradas mantém 5 camadas em vez de 3.
- **T3:** test_imagens compara uma linha literal do QML.
- **T3:** nome da hora antiga ilegível no meio da transição.
- **T3:** teste do FIFO tem só 1,5 s de folga; pode oscilar em máquina carregada.
- **T6:** gratia.novo sobra se Ctrl+C na limpeza final.
- **T6:** _guardar_estado só guarda alvo de links conhecidos no primeiro backup.
- **T6:** sistema.py com 1078 linhas e dependência mútua com atualizar.py; dividir numa entrega futura.
- **T6:** cópias temporárias de configuração podem sobrar depois de uma queda de energia (.gratiaplena-novo/-velho).
- **T6:** instalação nova marca versao 2 antes do reinício da barra; não afeta este usuário.
- **T6:** sobras ocultas em ~/.config depois de volta cortada + desinstalar.

## Conferido no computador de verdade

- 31/12/2026: instalação, bloqueio com Meta+L e senha, suspender e voltar (suspensão curta).
- Falta ver: uma suspensão que atravesse a troca de hora canônica, e a desinstalação completa.
- As peças feitas depois da entrega 2 (barra, janelinhas, calendário, player, menu, terminal, ícones, azul) têm testes automáticos, mas não passaram por um revisor separado.

## Revisão depois da entrega 2 (31/12/2026)

Um revisor separado examinou o que foi feito depois da entrega 2 e achou 19 pontos (6 importantes, nenhum crítico). O vigésimo, a imagem de orações recortada para o menu, entrou junto. Os 20 foram corrigidos, conferidos por uma segunda revisão e aplicados no desktop real com os 427 testes passando.

- A atualização removeu 301 arquivos que não fazem mais parte do tema: 293 cópias iguais às do Breeze e 8 ícones devolvidos a ele. Todos estão em `antes-de-atualizar-20261231-164021`.
- Em projetos com submódulos, o prompt não conta mais os arquivos alterados dentro deles. Em repositórios que definem filtros próprios, mostra só o ramo.
- O vidro fica em `translucent/` e os arquivos de base são opacos, para quando o desfoque estiver desligado.

Ficou para depois: se a leitura da configuração do git passar de 0,25 s, o prompt segue como se não houvesse filtro (`prompt.sh:22`). A regra de datas da limpeza se engana se a pasta inteira for restaurada de um backup, mas daqui em diante vale o hash de cada arquivo (`atualizar.py:532`). O `terminal.json` não é gravado de forma atômica.

## A Dolorosa na área de trabalho (31/12/2026)

- Foto trazida pelo usuário (`arte/dolorosa/original.webp`), tratada por `arte/dolorosa/tratar_foto.c`: cena 100 px à direita, parede azulada fora da figura, um risco apagado e a marca do Fedora no centro a 16%. Coroa, brilho atrás e foco no rosto foram recusados como artificiais: na foto não se inventa luz.
- `tema/dolorosa/luz.frag` move só a luz que já existe (penumbra, poeira, uma sombra larga e fraca) e o tom segue as cinco horas. São 12 quadros por segundo: no desktop real, 3,7% de um núcleo e a placa de vídeo de 9% a 12%. A foto fica embaixo e aparece parada se o efeito não abrir ou se as animações do sistema estiverem desligadas.
- O pacote é o mesmo do bloqueio. A chave `Desenho` escolhe `gravura` ou `dolorosa`; vazia, a gravura fica onde há relógio (bloqueio) e a Dolorosa na área de trabalho. O bloqueio espera outra imagem do usuário.
- O ícone do Dolphin perdeu a estrela; as pastas comuns continuam com ela.

## A igreja na tela de bloqueio (31/12/2026)

- Foto trazida pelo usuário (`arte/igreja/original.webp`), tratada por `arte/igreja/tratar_foto.c`: eixo da igreja no centro, azuis e mármores no marinho da paleta e bem fundos, dourado preservado. Ele pediu primeiro o tom marinho e depois "mais escuro ainda".
- `Igreja.qml` põe a hora dentro do arco do altar, em Inter Display Light, com o AM/PM pequeno e a data embaixo. À noite, um véu escurece no máximo 8%.
- `Desenho` aceita `igreja`, `dolorosa` ou `gravura`; vazia, a igreja fica no bloqueio e a Dolorosa na área de trabalho. A gravura do Calvário segue no pacote.
- Com o campo de senha à vista, o Plasma desfoca o wallpaper, e a hora não se lê.

## Limpeza e nomes (31/12/2026)

- `previa/` saiu do repositório (136 MB de rascunhos) e continua só no computador. O que o projeto usava dela foi para `arte/gravura/` e `tema/wallpaper_parado.jpg`.
- Módulos, arquivos e a variável da paleta ganharam nomes mais específicos. `gratia/sistema.py` ficou como estava: o desinstalador já instalado chama esse nome.
- Os tratamentos das duas fotos foram reescritos para dar para ler; o resultado é idêntico, byte a byte.
- Comentários e README em inglês; os nomes do código continuam em português.
- A referência da gravura nos testes agora tem 1920x1080, e o limite em volta do disco passou de 2,5 para 3. Um pixel fora do lugar dá 27.
- A gravura do Calvário saiu do projeto a pedido: ficam só a Dolorosa (área de trabalho) e a igreja (bloqueio). A chave `Desenho` saiu com ela. Tudo continua no histórico do git.

## Login, barras, Bíblia e player (01/01/2027)

- Login em SDDM: no Plasma Login Manager a interface vem compilada e só o fundo muda. O tema usa só o que vem com o Qt, para uma atualização do Plasma não quebrar a porta do sistema. `login.sh` é separado porque mexe no sistema inteiro, guarda a tela anterior e deixa `gratiaplena-undo-login`; se o SDDM não abrir, o systemd abre a antiga.
- Sem login anterior, o SDDM aponta para a primeira sessão da lista (aqui, GNOME Classic). O tema escolhe Plasma na primeira vez.
- A letra gótica (Manufacturing Consent, OFL) ficou só nas páginas da Bíblia. No nome do login e no título do player ela foi testada e recusada: o nome é Cormorant fina, em maiúsculas espaçadas, e o título voltou à Inter.
- Barras: vidro de 50% para 80%, porque sobre janela branca os ícones sumiam. A sombra entra por baixo dos cantos arredondados, senão sobra um triângulo claro, e a máscara do desfoque é 1 px menor que a moldura, porque o KWin recorta em pixels inteiros.
- Terminal e menu: as orações em círculos viraram páginas de Bíblia em latim, abertas no Magnificat.
- Player: o andamento é um terço em volta da capa. Uma versão com ramagem, moldura e botão dourados foi recusada como poluída. Continua aparecendo com a música pausada.
- `preferred://filemanager` abre como Firefox no Plasma 6.8; os favoritos de fábrica usam o Dolphin.

## A foto em 4K e o evangelho do dia (01/01/2027)

- A foto original tem 1344x756. `arte/dolorosa/ampliar.c` a amplia com o modelo Real-ESRGAN (pesos baixados, biblioteca `ncnn` do Fedora) e 20% do original volta por cima, para o grão e os tons serem os da foto. Reduzida de volta, a diferença é de 1,6%. Ladrilhos de 160 px com 16 de sobra deixavam uma emenda na testa; com 256 e 48, sumiu.
- O evangelho do dia é calculado no computador (`tema/liturgia/calendario.js`), sem rede. Comparado com as leituras publicadas para os EUA de 2025 a 2027: 839 de 858 dias idênticos, e as diferenças são feriados locais, opções de leitura ou dias trocados na fonte usada para comparar.
- O país vem do fuso horário, porque algumas festas mudam de dia. No Brasil: Epifania, Ascensão, São Pedro e São Paulo, Assunção e Todos os Santos no domingo, Corpus Christi na quinta, e Aparecida, Guadalupe e Carmo.
- Os textos são bíblias em domínio público (e a Bíblia Livre, CC BY), e não a tradução da missa, que tem direitos autorais.

## Configurações do sistema, igreja em 4K e fontes (01/01/2027)

- O estilo das Configurações é um tema CSS do Union (`tema/union`), que herda do Breeze. As variáveis entram antes das do Breeze (no Union, a primeira definição é a que vale) e as regras, depois. Vale só nas Configurações, por `systemsettingsrc`: cada programa do KDE lê o próprio arquivo antes do geral.
- Ao desinstalar, backups antigos não têm esse arquivo, então as duas linhas são apagadas uma a uma.
- 41 desenhos novos para a barra lateral, na mesma grade e no mesmo traço dos outros ícones de linha.
- A igreja passou pela mesma ampliação da Dolorosa.
- Título do player em Cormorant Garamond e nome no login menor e mais junto. No evangelho, a referência é Inter; o versículo continua gótico.
