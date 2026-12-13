"""Regiões pré-configuradas. Edite à vontade: nomes de cidade e bairro sem acento, em maiúsculas.

Cada região tem uma UF e, opcionalmente, uma lista de cidades e de bairros
(o bairro casa por trecho: 'BARRA DA TIJUCA' casa com 'BARRA DA TIJUCA - JARDIM OCEANICO').
"""

REGIOES = {
    "sc": {
        "nome": "Santa Catarina (todo o estado)",
        "uf": "SC",
    },
    "grande_floripa": {
        "nome": "Grande Florianópolis",
        "uf": "SC",
        "cidades": [
            "FLORIANOPOLIS", "SAO JOSE", "PALHOCA", "BIGUACU", "SANTO AMARO DA IMPERATRIZ",
            "GOVERNADOR CELSO RAMOS", "ANTONIO CARLOS", "AGUAS MORNAS", "RANCHO QUEIMADO",
            "ANGELINA", "SAO PEDRO DE ALCANTARA", "ALFREDO WAGNER",
        ],
    },
    "litoral_norte_sc": {
        "nome": "Porto Belo e litoral norte de SC",
        "uf": "SC",
        "cidades": [
            "PORTO BELO", "BOMBINHAS", "ITAPEMA", "TIJUCAS", "BALNEARIO CAMBORIU", "CAMBORIU",
            "ITAJAI", "NAVEGANTES", "BALNEARIO PICARRAS", "PENHA",
        ],
    },
    "rio_zona_sul": {
        "nome": "Rio — Zona Sul e Barra",
        "uf": "RJ",
        "cidades": ["RIO DE JANEIRO"],
        "bairros": [
            "COPACABANA", "LEME", "IPANEMA", "LEBLON", "LAGOA", "GAVEA", "JARDIM BOTANICO",
            "HUMAITA", "BOTAFOGO", "URCA", "FLAMENGO", "LARANJEIRAS", "COSME VELHO", "CATETE",
            "GLORIA", "SAO CONRADO", "BARRA DA TIJUCA", "JOATINGA", "ITANHANGA", "RECREIO",
        ],
    },
    "rio_capital": {
        "nome": "Rio de Janeiro (cidade toda)",
        "uf": "RJ",
        "cidades": ["RIO DE JANEIRO"],
    },
    "niteroi": {
        "nome": "Niterói",
        "uf": "RJ",
        "cidades": ["NITEROI"],
    },
    "regiao_lagos": {
        "nome": "Região dos Lagos (Cabo Frio, Búzios...)",
        "uf": "RJ",
        "cidades": [
            "CABO FRIO", "ARMACAO DOS BUZIOS", "ARRAIAL DO CABO", "SAO PEDRO DA ALDEIA",
            "IGUABA GRANDE", "ARARUAMA", "SAQUAREMA", "RIO DAS OSTRAS",
        ],
    },
    "serra_rj": {
        "nome": "Serra fluminense (Petrópolis, Teresópolis...)",
        "uf": "RJ",
        "cidades": ["PETROPOLIS", "TERESOPOLIS", "NOVA FRIBURGO", "AREAL", "SAO JOSE DO VALE DO RIO PRETO"],
    },
}

# Regiões marcadas no filtro padrão.
REGIOES_PADRAO = ["sc", "rio_zona_sul", "regiao_lagos", "serra_rj"]

UFS = [
    "AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA",
    "PB", "PE", "PI", "PR", "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO",
]

TIPOS = ["Apartamento", "Casa", "Terreno", "Comercial", "Outros"]
