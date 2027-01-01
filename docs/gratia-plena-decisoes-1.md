# GRATIA PLENA, entrega 1: decisões tomadas durante a construção

Tudo aqui foi decidido sem interromper você. Qualquer item pode ser desfeito.

## Diferenças visíveis em relação à prévia

| Decisão | Por quê | Se quiser mudar |
|---|---|---|
| Cantos arredondados só no topo das janelas | O Plasma não recorta o conteúdo embaixo, e o canto vazaria | Só trocando o tipo de decoração |
| Ícones da barra com 22 px, e não 26 | O Plasma arredonda para tamanhos padrão: 22 ou 32 | Uma constante; 32 px ocupa quase toda a barra |
| Data do relógio também em serifa | O relógio oficial usa uma fonte só para hora e data | Exigiria um relógio próprio |
| Ícones coloridos dos aplicativos | Os roxos são da entrega 2 | Previsto |
| Barra continua se escondendo sozinha | É a sua configuração atual | Botão direito na barra, modo de edição |

## Decisões técnicas

| Decisão | Custo se estiver errada |
|---|---|
| Sombras em Void com opacidade, não em preto puro | Sombra levemente mais clara |
| Cabeçalho de janela inativa em Void | Trocar dois valores |
| Versões "sólidas" da barra e das dicas incluídas | Dois arquivos a mais |
| Desenho das tarefas para botões de 40×40 px | Ajuste visual |
| Valores de efeito do Breeze (dois cinzas) fora da paleta | Nenhum visível |
| Backup guarda o conteúdo por trás de atalhos; atalho para pasta é recusado | Uma recusa com mensagem, em caso raro |
| Ao desfazer, o backup é arquivado com data, nunca apagado | Alguns KB por ciclo |
| Ao desfazer, as mudanças feitas depois da instalação vão para uma pasta com data | Alguns KB por ciclo |
| Desinstalador copiado para `~/.local/share/gratiaplena/` | Cerca de 40 KB |
| Licença da fonte com nome próprio, `GratiaSerif-OFL.txt` | Nenhum |

## Limites conhecidos

- As cores que o Plasma repassa a programas GNOME (dconf) não entram no backup.
- Programas abertos e títulos de janelas só mudam por completo depois de sair da sessão e entrar de novo.
- Se a barra tiver sido iniciada fora do serviço do sistema, o instalador pode avisar que ela não voltou mesmo com ela aberta.
- Uma queda de energia entre o fim da restauração e a limpeza deixa o desinstalador para trás; a configuração já estará restaurada.

## Adiado para as próximas entregas

- **Antes da entrega 2:** como incluir arquivos novos em um backup que já existe; proteger um backup que perdeu só o manifesto; o que reinstalar deve preservar (hoje repõe wallpaper, relógio e fontes).
- Testes a mais: medidas da borda e da sombra, contraste do indicador, cores por chave do esquema, alinhamento das bordas da janela.
- Casos raros: barra com um único widget, gerenciador de tarefas clássico, atalho criado depois do primeiro backup, alvo de atalho em pasta sem permissão de escrita ou que virou pasta, fonte Cormorant variável, frações e sobrescritos na Gratia Serif.
- Segurança extra: gravar em disco antes do manifesto (`os.sync`), pasta de backup com modo 700, mensagem mais clara se um arquivo mudar durante o backup.
- Organização: dividir `gratia/sistema.py`; repetição entre `_sombra` e `_grade`; avisar todos os pacotes que faltam de uma vez.

## Aplicação no sistema real (30/12/2026, 17:37)

- Instalado com o "sim" do usuário, sem erros. Cores, estilo, janelas, fontes, ordem e altura da barra conferidos por leitura; ocultação automática e aplicativos fixados mantidos.
- Backup conferido contra os hashes tirados antes da instalação: idêntico.
- O relógio segue o idioma e o formato do sistema: em inglês e 12 horas, mostra `5:37 PM` e `Wed, 30 Dec`.
- Falta: conferir depois de sair e entrar na sessão (títulos das janelas e fontes), Konsole, Configurações do Sistema e um programa GTK; testar a volta ao Dracula no sistema real, se o usuário quiser. No Plasma isolado, a volta foi idêntica.
