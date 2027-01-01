# GRATIA PLENA: the prompt and a few bash comforts. ~/.bashrc.d/gratiaplena.sh reads this.
# Only for interactive terminals with colors. Anywhere else, nothing changes.
[[ $- == *i* && $TERM != dumb && $TERM != linux ]] || return 0

# Colors come from the terminal's palette (0 to 15), so they follow the current scheme.
_gp_azul='\[\e[1;34m\]' _gp_claro='\[\e[0;36m\]' _gp_apagado='\[\e[0;90m\]'
_gp_ouro='\[\e[0;33m\]' _gp_rubi='\[\e[0;31m\]' _gp_fim='\[\e[0m\]'

_gp_duracao() { # microseconds -> short text
    local s=$(($1 / 1000000))
    if ((s >= 3600)); then printf '%dh%02dm' $((s / 3600)) $((s % 3600 / 60))
    elif ((s >= 60)); then printf '%dm%02ds' $((s / 60)) $((s % 60))
    else printf '%d,%ds' "$s" $(($1 % 1000000 / 100000)); fi
}

_gp_git() {
    # Skips new files and has a time limit: in a gigantic repo, I'd rather lose this detail than
    # have the prompt freeze.
    # Security bit: a repo's config can make git run commands (a watcher, a hook, missing
    # objects, a submodule). None of those run here.
    local linha ramo='' frente=0 atras=0 mudados=0 saida filtros
    filtros=$(timeout 0.25 git config --show-scope --name-only --get-regexp '^filter\.' \
        2>/dev/null) || :
    # A filter that came with the repo is also a command. If there is one, just show the branch.
    [[ $'\n'$filtros != *$'\n'@(local|worktree)$'\t'* ]] &&
        saida=$(GIT_OPTIONAL_LOCKS=0 GIT_NO_LAZY_FETCH=1 timeout 0.25 git \
            -c core.fsmonitor=false -c core.hooksPath=/dev/null status --porcelain=v2 \
            --branch --untracked-files=no --ignore-submodules=dirty 2>/dev/null) || {
        _gp_ramo=$(git symbolic-ref --short -q HEAD 2>/dev/null) || :
        return 0
    }
    while IFS= read -r linha; do
        case $linha in
            '# branch.oid '*) [[ -n $ramo ]] || ramo=${linha:13:7} ;;
            '# branch.head (detached)') ;;
            '# branch.head '*) ramo=${linha#'# branch.head '} ;;
            '# branch.ab '*) read -r _ _ frente atras <<<"$linha"
                frente=${frente#+} atras=${atras#-} ;;
            [12u]' '*) mudados=$((mudados + 1)) ;;
        esac
    done <<<"$saida"
    _gp_ramo=$ramo
    ((mudados)) && _gp_marcas+=" ●$mudados"
    ((frente)) && _gp_marcas+=" ↑$frente"
    ((atras)) && _gp_marcas+=" ↓$atras"
    return 0 # com set -e, um "não" aqui fecharia o terminal
}

_gp_prompt() {
    local saida=$? agora=$EPOCHREALTIME tempo='' _gp_ramo='' _gp_marcas=''
    if [[ -n ${_gp_inicio-} ]]; then
        local micros=$((${agora/[.,]/} - _gp_inicio))
        ((micros >= 2000000)) && tempo=$(_gp_duracao $micros)
    fi
    _gp_git

    PS1="\n${_gp_claro}\u${_gp_apagado}@${_gp_claro}\h  ${_gp_azul}\w${_gp_fim}"
    # The branch name and the Python env folder come from outside: they go in through variables
    # and never get executed.
    _gp_mostra_ramo=$_gp_ramo _gp_mostra_marcas=$_gp_marcas
    _gp_mostra_venv=${VIRTUAL_ENV-}
    _gp_mostra_venv=${_gp_mostra_venv##*/}
    [[ -n $_gp_ramo ]] && PS1+="  ${_gp_apagado}"$'\ue0a0'" ${_gp_claro}\${_gp_mostra_ramo}"
    [[ -n $_gp_marcas ]] && PS1+="${_gp_ouro}\${_gp_mostra_marcas}"
    [[ -n $_gp_mostra_venv ]] && PS1+="  ${_gp_apagado}(\${_gp_mostra_venv})"
    [[ -n $tempo ]] && PS1+="  ${_gp_apagado}$tempo"
    if ((saida)); then
        PS1+="  ${_gp_rubi}✕ $saida\n${_gp_rubi}✦${_gp_fim} "
    else
        PS1+="\n${_gp_azul}✦${_gp_fim} "
    fi
    PS2="${_gp_apagado}·${_gp_fim} "
    _gp_inicio=''
    # bash already gives $? back by itself. With set -e, another value here would close the
    # terminal.
    return 0
}

VIRTUAL_ENV_DISABLE_PROMPT=1
# PS0 is read right before each command: a nice spot to save the time without printing.
_gp_nada='' # only so the math inside the brackets happens
if [[ ${PS0-} != *_gp_inicio* ]]; then
    PS0+='${_gp_nada[_gp_inicio=${EPOCHREALTIME/[.,]/},0]}'
fi
# First in line, to see the command's exit code and not some other hook's.
if [[ " ${PROMPT_COMMAND[*]} " != *' _gp_prompt '* ]]; then
    PROMPT_COMMAND=(_gp_prompt "${PROMPT_COMMAND[@]}")
fi

# Comforts: long history, no duplicates, shared with every new window.
HISTSIZE=50000 HISTFILESIZE=100000 HISTCONTROL=ignoreboth:erasedups
shopt -s histappend checkwinsize autocd

# The up arrow searches the history for whatever starts with what I typed. Tab ignores
# case, lists the options right away and uses colors.
bind '"\e[A": history-search-backward'
bind '"\e[B": history-search-forward'
bind 'set completion-ignore-case on'
bind 'set completion-map-case on'
bind 'set show-all-if-ambiguous on'
bind 'set colored-stats on'
bind 'set colored-completion-prefix on'
bind 'set mark-symlinked-directories on'
bind 'set enable-bracketed-paste on'

alias ls='ls --color=auto --group-directories-first'
alias ll='ls -lh'
alias la='ls -lhA'
alias grep='grep --color=auto'
# "ave" is how the angel greeted her. The answer is a verse of the Bible, a different one each time,
# in the language picked for the Gospel on the wallpaper, or else in the system's. "ave la" picks
# one on the spot: pt, en, es, fr, de or la.
if ! type -P ave >/dev/null; then
    ave() {
        local pasta=~/.local/share/gratiaplena-terminal/biblia lingua=${1-} verso linha='' palavra
        local largura=$((${COLUMNS:-80} - 8))
        ((largura > 72)) && largura=72
        [[ -n $lingua ]] || lingua=$(sed -n '/^LinguaDoEvangelho=/{s///p;q}' \
            "${XDG_CONFIG_HOME:-$HOME/.config}/plasma-org.kde.plasma.desktop-appletsrc" 2>/dev/null)
        [[ -n $lingua ]] || lingua=${LC_ALL:-${LC_MESSAGES:-${LANG-}}} lingua=${lingua:0:2}
        [[ $lingua == [a-z][a-z] && -r $pasta/$lingua.xz ]] || lingua=la
        verso=$(xzcat "$pasta/$lingua.xz" 2>/dev/null | shuf -n 1)
        printf '\n    \e[0;33m✦ Ave, gratia plena, Dominus tecum.\e[0m\n'
        [[ -n $verso ]] || { echo; return 0; }
        echo
        # Wrapped by hand, because a word can't be cut in half and accents take two bytes.
        set -f
        for palavra in ${verso#*$'\t'}; do
            if ((${#linha} + ${#palavra} + 1 > largura)) && [[ -n $linha ]]; then
                printf '    %s\n' "$linha"
                linha=''
            fi
            linha+=${linha:+ }$palavra
        done
        set +f
        printf '    %s\n    \e[0;90m%s\e[0m\n\n' "$linha" "${verso%%$'\t'*}"
    }
fi

# No X: the alternate screen is what makes the mouse wheel scroll inside man and git.
export LESS="${LESS:--FR}"
