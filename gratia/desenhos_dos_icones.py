"""The colorful icons: apps, folders, trash, desktop and the menu.

The style came from a reference image: deep navy bodies, cobalt faces, silver details, a
thread of light on the edge and a little four-pointed star as the signature. Every drawing
fits a 96x96 box.
"""

import math

from gratia.pecas_svg import gradiente

# name -> (x1, y1, x2, y2, [(position, color, opacity)])
GRADIENTES = {
    "corpo": (22, 8, 74, 90, [(0, "icone_cobalto_claro", 1), (.5, "icone_cobalto", 1),
                              (1, "icone_cobalto_escuro", 1)]),
    "fundo": (30, 8, 66, 90, [(0, "icone_marinho_claro", 1), (1, "icone_marinho_escuro", 1)]),
    "tela": (48, 14, 48, 84, [(0, "icone_noite_claro", 1), (1, "icone_noite_escuro", 1)]),
    "lilas": (24, 8, 72, 88, [(0, "icone_lilas_claro", 1), (1, "icone_lilas_escuro", 1)]),
    "prata": (26, 12, 70, 86, [(0, "icone_prata_claro", 1), (1, "icone_prata_escuro", 1)]),
    # the thread of light: bright at the top, almost gone at the bottom
    "aro": (30, 4, 66, 92, [(0, "icone_lilas_claro", .95), (.45, "icone_cobalto", .9),
                            (1, "icone_cobalto_escuro", .7)]),
    # in the original fox's units, which is 512x512
    "raposa": (400, 30, 150, 500, [(0, "icone_lilas_claro", 1), (.35, "icone_lilas_escuro", 1),
                                   (.72, "icone_cobalto", 1),
                                   (1, "icone_cobalto_escuro", 1)]),
}

# taken from Firefox's symbolic icon
RAPOSA = (
    "M190.368 150.591c0.157 0.009 0.079 0.003 0 0zm-57.874-28.933c0.158 0.008 0.079 0.003"
    " 0 0zm346.228 44.674c-10.445-25.123-31.6-52.248-48.211-60.82 13.52 26.5 21.345"
    " 53.093 24.335 72.935 0 0.04 0.015 0.136 0.047 0.4-27.175-67.732-73.254-95.047"
    "-110.886-154.512-1.9-3.008-3.805-6.022-5.661-9.2a73.237 73.237 0 0 1-2.646-4.972"
    " 43.757 43.757 0 0 1-3.585-9.5 0.625 0.625 0 0 0-0.546-0.644 0.8 0.8 0 0 0-0.451 0c"
    "-0.033 0.011-0.084 0.051-0.119 0.065-0.053 0.02-0.12 0.069-0.176 0.095 0.026-0.036"
    " 0.083-0.117 0.1-0.135-53.437 31.3-75.587 86.093-81.282 120.97a128.057 128.057 0 0 0"
    "-47.624 12.153 6.144 6.144 0 0 0-3.041 7.63 6.034 6.034 0 0 0 8.192 3.525 116.175"
    " 116.175 0 0 1 41.481-10.826c0.468-0.033 0.937-0.062 1.405-0.1a117.624 117.624 0 0 1"
    " 5.932-0.211 120.831 120.831 0 0 1 34.491 4.777c0.654 0.192 1.295 0.414 1.946 0.616a"
    "120.15 120.15 0 0 1 5.539 1.842 121.852 121.852 0 0 1 3.992 1.564c1.074 0.434 2.148"
    " 0.868 3.206 1.331a118.453 118.453 0 0 1 4.9 2.307c0.743 0.368 1.485 0.735 2.217"
    " 1.117a120.535 120.535 0 0 1 4.675 2.587 107.785 107.785 0 0 1 2.952 1.776 123.018"
    " 123.018 0 0 1 42.028 43.477c-12.833-9.015-35.81-17.918-57.947-14.068 86.441 43.214"
    " 63.234 192.027-56.545 186.408a106.7 106.7 0 0 1-31.271-6.031 132.461 132.461 0 0 1"
    "-7.059-2.886c-1.356-0.618-2.711-1.243-4.051-1.935-29.349-15.168-53.583-43.833-56.611"
    "-78.643 0 0 11.093-41.335 79.433-41.335 7.388 0 28.508-20.614 28.9-26.593-0.09-1.953"
    "-41.917-18.59-58.223-34.656-8.714-8.585-12.851-12.723-16.514-15.829a71.7 71.7 0 0 0"
    "-6.225-4.7 111.335 111.335 0 0 1-0.675-58.733c-24.687 11.242-43.89 29.011-57.849"
    " 44.7h-0.111c-9.528-12.067-8.855-51.873-8.312-60.184-0.114-0.516-7.107 3.63-8.024"
    " 4.254a175.21 175.21 0 0 0-23.486 20.12 210.5 210.5 0 0 0-22.443 26.913c0 0.012"
    "-0.007 0.025-0.011 0.037 0-0.012 0.007-0.025 0.011-0.038a202.837 202.837 0 0 0"
    "-32.244 72.81c-0.058 0.265-2.29 10.054-3.92 22.147a265.794 265.794 0 0 0-0.769 5.651"
    "c-0.558 3.636-0.992 7.6-1.42 13.767-0.019 0.239-0.031 0.474-0.048 0.712a591.152"
    " 591.152 0 0 0-0.481 7.995c0 0.411-0.025 0.816-0.025 1.227 0 132.709 107.6 240.29"
    " 240.324 240.29 118.865 0 217.559-86.288 236.882-199.63 0.407-3.075 0.732-6.168"
    " 1.092-9.27 4.777-41.21-0.53-84.525-15.588-120.747zm-164.068 72.1z")
DISCORD = (
    "M35 15c-8 1.300-15 3.600-20.500 6.200C4.500 37 2 53 3.300 69.500 11 75.500 19 79 27 81.200"
    "l5.300-8.600c-3-1.100-5.700-2.500-8.300-4.200l2-1.600c14.500 6.700 29.500 6.700 44 0l2 1.600"
    "c-2.600 1.700-5.300 3.100-8.300 4.200l5.300 8.600c8-2.200 16-5.700 23.700-11.700"
    "C94.200 50.500 90 35.500 81.500 21.200 76 18.600 69 16.300 61 15l-2.700 5.500"
    "c-6.800-1-13.800-1-20.600 0z")

# each folder's symbol, centered on its front panel
SIMBOLOS = {
    "documentos":
        '<path fill-rule="evenodd" d="M39.500 48H51l8 8v16.500a3 3 0 0 1-3 3H39.500a3 3 0 0 1'
        '-3-3V51a3 3 0 0 1 3-3zM41.500 58.500v3h12.500v-3zM41.500 65.500v3h12.500v-3z" {fill}/>',
    "downloads":
        '<path d="M48 49v16M40 57.500l8 8 8-8M35.500 67.500v3.500a3 3 0 0 0 3 3h19a3 3 0 0 0'
        ' 3-3v-3.500" fill="none" {stroke} stroke-width="5" stroke-linecap="round"'
        ' stroke-linejoin="round"/>',
    "musica":
        '<path d="M43 71V52.500L60 49V67.500" fill="none" {stroke} stroke-width="4.500"'
        ' stroke-linejoin="round"/>'
        '<ellipse cx="39.500" cy="71" rx="5.700" ry="4.700" {fill}/>'
        '<ellipse cx="56.500" cy="67.500" rx="5.700" ry="4.700" {fill}/>',
    "imagens":
        '<rect x="35.500" y="50.500" width="25" height="23" rx="4" fill="none" {stroke}'
        ' stroke-width="4"/><circle cx="43" cy="57.500" r="2.800" {fill}/>'
        '<path d="M37 72l7.500-8 4 3.500 5.500-6.500 6 7v4z" {fill}/>',
    "videos":
        '<path fill-rule="evenodd" d="M38 49.500h20a4 4 0 0 1 4 4v17a4 4 0 0 1-4 4H38a4 4 0 0'
        ' 1-4-4v-17a4 4 0 0 1 4-4zM44 55.500v13l11-6.500z" {fill}/>',
    # set square and ruler
    "modelos":
        '<path fill-rule="evenodd" d="M34.500 50.500v22.500a2 2 0 0 0 2 2h19.500a2 2 0 0 0'
        ' 1.500-3.300L38 49.200a2 2 0 0 0-3.500 1.300zM39.500 60.500l8 9.500h-8z" {fill}/>'
        '<path d="M46.500 50.500 61 67.500" fill="none" {stroke} stroke-width="5"'
        ' stroke-linecap="round"/>',
    # two people, the back one cut out by the front one
    "publico":
        '<circle cx="42.500" cy="54.500" r="5" {fill}/>'
        '<path d="M33 74.500v-3.500a9 9 0 0 1 9-9h1a9 9 0 0 1 9 9v3.500z" {fill}/>'
        '<path d="M51 50.600a4.500 4.500 0 1 1 0 7.800 8 8 0 0 0 0-7.800z" {fill}/>'
        '<path d="M52.500 62h2a8.500 8.500 0 0 1 8.500 8.500v4h-8v-3.500a12 12 0 0 0-2.500-9z"'
        ' {fill}/>',
}



def svg(corpo: str, cor: dict) -> str:
    """Builds the SVG with only the gradients the drawing uses."""
    usados = [nome for nome in GRADIENTES if f"url(#{nome})" in corpo]
    definicoes = "".join(_gradiente(nome, cor) for nome in usados)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" '
            f'width="96" height="96">\n<defs>{definicoes}</defs>\n{corpo}\n</svg>\n')


def _gradiente(nome: str, cor: dict) -> str:
    x1, y1, x2, y2, paradas = GRADIENTES[nome]
    return gradiente("linearGradient", nome, {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
                     [(pos, cor[tom], opacidade) for pos, tom, opacidade in paradas])


ARO = 'fill="none" stroke="url(#aro)" stroke-width="2.4"'
PASTA = (
    '<path d="M7 24a8 8 0 0 1 8-8h20.500a8 8 0 0 1 5.700 2.400l5.600 5.700a4 4 0 0 0 2.900 1.200H81'
    'a8 8 0 0 1 8 8V44H7z" fill="url(#corpo)"/>'
    '<path d="M7 41a7 7 0 0 1 7-7h68a7 7 0 0 1 7 7v33a9 9 0 0 1-9 9H16a9 9 0 0 1-9-9z" '
    'fill="url(#fundo)"/>'
    f'<path d="M8.200 74V41a5.800 5.800 0 0 1 5.800-5.800h68a5.800 5.800 0 0 1 5.800 5.800v33'
    f'a7.800 7.800 0 0 1-7.800 7.800H16a7.800 7.800 0 0 1-7.800-7.800z" {ARO}/>')


def desenhos(cor: dict) -> dict[str, str]:
    """name -> the inside of the SVG."""
    escuro = f'fill="{cor["icone_noite_escuro"]}"'
    disco = f'<circle cx="48" cy="48" r="42" fill="url(#fundo)"/><circle cx="48" cy="48" r="40.800" {ARO}/>'
    todos = {
        "firefox": '<g transform="translate(3 3.500) scale(.1758)">'
                   f'<path d="{RAPOSA}" fill="url(#raposa)"/></g>',
        "vscode":
            '<g stroke-linejoin="round" stroke-width="5">'
            '<path d="M67 86V63L21 27h-7l-4.500 5v4z" fill="url(#fundo)" stroke="url(#fundo)"/>'
            '<path d="M67 10v23L21 69h-7l-4.500-5v-4z" fill="url(#corpo)" stroke="url(#corpo)"/>'
            '<path d="M67 10l20 9.500v57L67 86z" fill="url(#lilas)" stroke="url(#lilas)"/></g>',
        "spotify":
            '<circle cx="48" cy="48" r="42" fill="url(#corpo)"/>'
            f'<circle cx="48" cy="48" r="40.800" {ARO}/>'
            f'<g fill="none" stroke-linecap="round" stroke="{cor["icone_noite_escuro"]}">'
            '<path d="M23 35.500c17-5 36-3.800 51 4.500" stroke-width="8.200"/>'
            '<path d="M26 50.500c14.500-4 30-2.800 42.500 4" stroke-width="6.800"/>'
            '<path d="M29 64.500c12-3 24.500-2 35 3.500" stroke-width="5.600"/></g>',
        "discord": f'<path d="{DISCORD}" fill="url(#lilas)"/>'
                   f'<ellipse cx="32.500" cy="50" rx="8.400" ry="9.400" {escuro}/>'
                   f'<ellipse cx="63.500" cy="50" rx="8.400" ry="9.400" {escuro}/>',
        "dolphin": PASTA,  # plain folder, no star. It was one star too many
        "arquivos": PASTA + _brilho(48, 59, 14, 18),
        "terminal":
            '<rect x="5" y="12" width="86" height="72" rx="9" fill="url(#tela)"/>'
            '<path d="M5 28v-7a9 9 0 0 1 9-9h68a9 9 0 0 1 9 9v7z" fill="url(#corpo)"/>'
            f'<rect x="6.200" y="13.200" width="83.600" height="69.600" rx="7.800" {ARO}/>'
            + "".join(f'<circle cx="{x}" cy="20.500" r="2.700" fill="url(#prata)"/>'
                      for x in (16, 25, 34))
            + '<path d="M22 43l13 12.500L22 68M44 68h19" fill="none" stroke="url(#prata)" '
              'stroke-width="6.500" stroke-linecap="round" stroke-linejoin="round"/>',
        "steam":
            f'{disco}<path d="M7 41 36 53.500 31 70 11.500 61.500A40.500 40.500 0 0 1 7 41z" fill="url(#prata)"/>'
            '<path d="M39 58 56 42" stroke="url(#prata)" stroke-width="13"/>'
            '<circle cx="34" cy="65" r="12" fill="url(#prata)"/>'
            '<circle cx="34" cy="65" r="7" fill="url(#fundo)"/>'
            '<circle cx="34" cy="65" r="3.800" fill="url(#prata)"/>'
            '<circle cx="63" cy="35" r="16" fill="url(#prata)"/>'
            '<circle cx="63" cy="35" r="10.500" fill="url(#fundo)"/>'
            '<circle cx="63" cy="35" r="6.600" fill="url(#prata)"/>',
        "obs":
            disco + "".join(
                f'<path transform="rotate({giro} 48 48)" d="M49 46.500C38 44 31 34 36 21.500 '
                '47 14.500 63 20 63.500 32.500 63.800 40 58 45.500 49 46.500z" '
                f'fill="url(#{tom})"/>'
                for giro, tom in ((0, "prata"), (120, "lilas"), (240, "corpo"))),
        "dbeaver":
            f'{disco}<path d="M27.500 81.500C24 68 33 60 39 51.500c2.800-4 2.600-8 .2-10.800'
            'c-5.700.3-8.700-6.200-4.800-9.600 2.900-2.500 7-1.900 9 .4 6-4.600 13.500-5.300 19.600-2.300l11.800 3.900'
            'c3.300 1.200 3.900 4.700 1.700 6.900-4.200 4.700-9.700 6.600-16.200 6.700-3.600 7.500.9 16 13.500 24.300 3 2 3.100 '
            '3.200 1 5C66 82.500 57 86.800 48 86.800c-7.500 0-14.400-2-20.500-5.300z" fill="url(#prata)"/>'
            f'<circle cx="59.500" cy="35" r="2.300" {escuro}/><circle cx="74.300" cy="34.500" r="2" {escuro}/>'
            f'<circle cx="38" cy="35.800" r="2.300" {escuro}/>'
            f'<path d="M64 42.500c3.700.7 6.700-.2 9-2.600" fill="none" stroke="{cor["icone_noite_escuro"]}" '
            'stroke-width="1.600" stroke-linecap="round"/>',
        "ajustes":
            f'<path fill-rule="evenodd" d="{_engrenagem(8, 37.5, 6)}{_furo(48, 48, 22)}" '
            'fill="url(#corpo)"/>'
            f'<path d="{_engrenagem(8, 36.5, 6)}" {ARO}/>' + _brilho(48, 48, 13, 15),
        "loja":
            '<path d="M31 36V25a17 17 0 0 1 34 0v11" fill="none" stroke="url(#lilas)" '
            'stroke-width="5" stroke-linecap="round"/>'
            '<path d="M19 32h58a7 7 0 0 1 7 6.300l4 40.500a8.500 8.500 0 0 1-8.500 9.200h-63'
            'A8.500 8.500 0 0 1 8 78.800l4-40.500A7 7 0 0 1 19 32z" fill="url(#fundo)"/>'
            '<path d="M19 33.200h58a5.800 5.800 0 0 1 5.800 5.200l4 40.500a7.300 7.300 0 0 1-7.300 7.900h-63'
            f'a7.300 7.300 0 0 1-7.300-7.900l4-40.500a5.800 5.800 0 0 1 5.800-5.200z" {ARO}/>'
            + "".join(f'<rect x="{x}" y="{y}" width="15" height="15" rx="2.500" fill="url(#lilas)"/>'
                      for x in (31.5, 49.5) for y in (43.5, 61.5)),
        "editor":
            '<path d="M18 8h38l18 18v54a8 8 0 0 1-8 8H18a8 8 0 0 1-8-8V16a8 8 0 0 1 8-8z" '
            'fill="url(#fundo)"/>'
            f'<path d="M18 9.200h37.500L72.800 26.500V80a6.800 6.800 0 0 1-6.800 6.800H18A6.800 6.800 0 0 1 11.200 80'
            f'V16A6.800 6.800 0 0 1 18 9.200z" {ARO}/>'
            '<path d="M56 8v12a6 6 0 0 0 6 6h12z" fill="url(#corpo)"/>'
            '<path d="M23 30h20M23 42h26M23 54h20M23 66h13" stroke="url(#lilas)" stroke-width="4" '
            'stroke-linecap="round"/>'
            '<path d="M93 15C76 20 60 35 54 55c-2 6.500-2 11-3 16.500 11-4 21-11.500 27-21.500l-6.500 0'
            'c5-2.500 9-6 11.500-10.500l-5-.5C87 33 91 25 93 15z" fill="url(#prata)"/>'
            '<path d="M85 25C70 41 56 63 46 90" fill="none" stroke="url(#corpo)" '
            'stroke-width="3" stroke-linecap="round"/>',
        "claude": _raios(range(0, 360, 36), 38, 8.5, "prata"),
        "mgba":
            '<path d="M12 31a13 13 0 0 1 13-14h8a5 5 0 0 1 5 5h20a5 5 0 0 1 5-5h8a13 13 0 0 1 13 14z" '
            'fill="url(#corpo)"/>'
            '<path d="M25 22h46c13 0 20 8 21 20l1 16c.500 10-6 17-16 17H19C9 75 2.500 68 3 58l1-16'
            'c1-12 8-20 21-20z" fill="url(#fundo)"/>'
            '<path d="M25 23.200h46c12.300 0 18.900 7.400 19.800 18.900l1 16c.500 9.300-5.500 15.700-14.800 15.700H19'
            f'c-9.300 0-15.300-6.400-14.800-15.700l1-16C6.100 30.600 12.700 23.200 25 23.200z" {ARO}/>'
            '<rect x="27" y="30" width="42" height="36" rx="5" fill="url(#tela)"/>'
            + _brilho(48, 48, 9, 12)
            + '<path d="M15.500 41v14M8.500 48h14" stroke="url(#prata)" stroke-width="5.500" '
              'stroke-linecap="round"/>'
              '<circle cx="84" cy="43" r="4.500" fill="url(#lilas)"/>'
              '<circle cx="76.500" cy="53" r="4.500" fill="url(#lilas)"/>',
        "globo":
            f'{disco}<g fill="none" stroke="url(#lilas)" stroke-width="3.200">'
            '<path d="M7 48h82M48 7v82M13 28c21 7.500 49 7.500 70 0M13 68c21-7.500 49-7.500 70 0"/>'
            '<ellipse cx="48" cy="48" rx="20.500" ry="41"/></g>',
        "medidor":
            '<rect x="5" y="12" width="86" height="72" rx="10" fill="url(#tela)"/>'
            f'<rect x="6.200" y="13.200" width="83.600" height="69.600" rx="8.800" {ARO}/>'
            '<path d="M15 51h13l8-22 10 40 9-27 5 9h21" fill="none" stroke="url(#lilas)" '
            'stroke-width="4.500" stroke-linecap="round" stroke-linejoin="round"/>',
        "lixeira":
            '<path d="M19 30h58l-5.500 51a8.500 8.500 0 0 1-8.500 7.500H33a8.500 8.500 0 0 1-8.500-7.500z" '
            'fill="url(#fundo)"/>'
            f'<path d="M20.400 31.200h55.200L70.300 81a7.300 7.300 0 0 1-7.300 6.300H33A7.300 7.300 0 0 1 25.700 81z" {ARO}/>'
            '<path d="M35 18v-2.500A6.500 6.500 0 0 1 41.500 9h13a6.500 6.500 0 0 1 6.500 6.500V18z" '
            'fill="url(#corpo)"/>'
            '<rect x="10" y="17.500" width="76" height="11.500" rx="4.500" fill="url(#corpo)"/>'
            '<path d="M14.500 18.700h67" stroke="url(#aro)" stroke-width="1.800" '
            'stroke-linecap="round"/>' + _brilho(48, 59, 11, 20),
        "area":
            '<path d="M40 70h16l2.500 14h-21z" fill="url(#corpo)"/>'
            '<path d="M30 85.500h36" stroke="url(#corpo)" stroke-width="6" stroke-linecap="round"/>'
            '<rect x="4" y="9" width="88" height="63" rx="9" fill="url(#corpo)"/>'
            '<rect x="10" y="15" width="76" height="51" rx="4.500" fill="url(#tela)"/>'
            f'<rect x="5.200" y="10.200" width="85.600" height="60.600" rx="7.800" {ARO}/>'
            + _brilho(48, 40.5, 14, 18),
        # The Fedora logo under an arc of light, with the star on top.
        "menu":
            '<path d="M8.500 48A41 41 0 0 1 41.500 17M54.500 17A41 41 0 0 1 87.500 48" fill="none" '
            'stroke="url(#lilas)" stroke-width="3" stroke-linecap="round"/>'
            + _brilho(48, 13.5, 8.5, 13) +
            '<path d="M16.500 59.500a31.500 31.500 0 1 1 31.500 31.500H22a5.500 5.500 0 0 1-5.500-5.500z" '
            'fill="url(#corpo)"/>'
            '<path d="M17.700 59.500A30.300 30.300 0 1 1 48 89.800H22a4.300 4.300 0 0 1-4.300-4.300z" '
            f'{ARO}/>'
            '<g transform="translate(51.500 59) scale(.94)" fill="none" stroke-width="7.500" '
            'stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M-6 -2H-7A10.500 10.500 0 0 0 -17 8M14 -11A10.500 10.500 0 0 1 4 -2" '
            f'stroke="{cor["icone_lilas_escuro"]}"/>'
            f'<path d="M-6 -2H7M-6 -2V9A10.500 10.500 0 0 1 -16.500 18.500M-6 -2V-9A10.500 10.500 0 0 1 '
            f'14 -13" stroke="{cor["icone_prata_claro"]}"/></g>',
    }
    tinta = "url(#prata)"
    for nome, simbolo in SIMBOLOS.items():
        todos[nome] = PASTA + simbolo.format(fill=f'fill="{tinta}"', stroke=f'stroke="{tinta}"')
    return todos


def _brilho(x: float, y: float, rx: float, ry: float) -> str:
    """The four-pointed star, taller than it is wide."""
    a, b = rx * .09, ry * .09
    return (f'<path d="M{x} {y - ry:g}Q{x + a:g} {y - b:g} {x + rx:g} {y:g}'
            f'Q{x + a:g} {y + b:g} {x} {y + ry:g}Q{x - a:g} {y + b:g} {x - rx:g} {y:g}'
            f'Q{x - a:g} {y - b:g} {x} {y - ry:g}z" fill="url(#prata)"/>')


def _furo(x: float, y: float, r: float) -> str:
    return f"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0z"


def _raios(giros, alcance: float, largura: float, tom: str) -> str:
    """Round-tipped strokes coming out of the center. Angles in degrees, from the top."""
    pontas = " ".join(f"M48 48L{_ponto(48, 48, alcance, math.radians(giro))}"
                      for giro in giros)
    return (f'<path d="{pontas}" fill="none" stroke="url(#{tom})" '
            f'stroke-width="{largura}" stroke-linecap="round"/>')


def _engrenagem(dentes: int, raio: float, altura: float) -> str:
    """A circle with a wavy radius; the power flattens the wave into teeth."""
    pontos = []
    for i in range(240):
        giro = i * 2 * math.pi / 240
        onda = math.cos(dentes * giro)
        onda = math.copysign(abs(onda) ** .4, onda)
        pontos.append(_ponto(48, 48, raio + altura * onda, giro))
    return "M" + "L".join(pontos) + "z"


def _ponto(x: float, y: float, raio: float, giro: float) -> str:
    """The point at raio from (x, y), with the angle in radians from the top."""
    return f"{x + raio * math.sin(giro):.2f} {y - raio * math.cos(giro):.2f}"
