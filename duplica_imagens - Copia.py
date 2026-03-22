import json
import copy
import uuid
import requests
import base64
#btn com wpp

usuario = "email@wordpress.com"
senha = "password/user - wordpress"

token = base64.b64encode(f"{usuario}:{senha}".encode()).decode()
dados = []

with open("dados.txt", "r", encoding="utf-8") as f:
    next(f)  # pula cabeçalho
    for linha in f:
        nome, imagem, alt, legenda, descricao = linha.strip().split("|")

        dados.append({
            "nome": nome,
            "imagem": imagem,
            "alt": alt,
            "legenda": legenda,
            "descricao": descricao
        })


def buscar_imagem(nome_arquivo):
    url = f"https://SEUSITE.COM.BR/wp-json/wp/v2/media?search={nome_arquivo}"
    headers = {
        "Authorization": f"Basic {token}"
    }

    r = requests.get(url, headers=headers)

    if r.status_code == 200:
        resultados = r.json()
        for media in resultados:
            if nome_arquivo.lower() in media["source_url"].lower():
                return {
                    "id": media["id"],
                    "url": media["source_url"]
                }
    return None


def obter_ou_subir_imagem(caminho, alt, legenda, descricao):

    nome_arquivo = caminho.split("/")[-1]

    # 🔍 tenta encontrar
    existente = buscar_imagem(nome_arquivo)

    if existente:
        print(f"✅ Já existe: {nome_arquivo}")
        return existente
    print(f"⬆️ Enviando: {nome_arquivo}")

    return subir_imagem(caminho, alt, legenda, descricao)



def subir_imagem(caminho, alt, legenda, descricao):
    url = "https://SEUSITE.COM.BR/wp-json/wp/v2/media"

    headers = {
        "Authorization": f"Basic {token}"
    }

    with open(caminho, "rb") as img:
        files = {
            "file": img
        }

        data = {
            "caption": legenda,
            "description": descricao
        }

        r = requests.post(url, headers=headers, files=files, data=data)

    if r.status_code == 201:
        media = r.json()
        media_id = media["id"]

        # 🔥 atualizar ALT (campo separado no WP)
        requests.post(
            f"https://SEUSITE.COM.BR/wp-json/wp/v2/media/{media_id}",
            headers=headers,
            json={
                "alt_text": alt
            }
        )

        return {
            "id": media["id"],
            "url": media["source_url"]
        }

    else:
        print("Erro:", r.text)
        return None

def eh_card(container):
    if container.get("elType") != "container":
        return False

    elementos = container.get("elements", [])

    if len(elementos) < 2:
        return False

    tem_imagem = False
    tem_heading = False
    tem_botao = False

    for el in elementos:

        # imagem direta
        if el.get("widgetType") == "image":
            tem_imagem = True

        # container interno
        if el.get("elType") == "container":
            for sub in el.get("elements", []):

                if sub.get("widgetType") == "heading":
                    tem_heading = True

                if sub.get("widgetType") == "button":
                    tem_botao = True

    return tem_imagem and tem_heading and tem_botao

def encontrar_container_de_cards(obj):
    if isinstance(obj, dict):

        if "elements" in obj and isinstance(obj["elements"], list):

            if len(obj["elements"]) > 1:
                if all(eh_card(el) for el in obj["elements"]):
                    print("🎯 CONTAINER CERTO ENCONTRADO!")
                    return obj

        for v in obj.values():
            resultado = encontrar_container_de_cards(v)
            if resultado:
                return resultado

    elif isinstance(obj, list):
        for item in obj:
            resultado = encontrar_container_de_cards(item)
            if resultado:
                return resultado

    return None

# carregar JSON do Elementor
with open("elementor.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# 🔍 encontrar container onde estão os cards
# (ajustado com base no seu JSON)
cards_container = data["content"][1]["elements"]
modelo = cards_container[0]

print("Total de cards atuais:", len(cards_container))
print("Primeiro card tem:", cards_container[0]["elements"][1]["settings"]["title"])

# 📥 ler dados
novos = []
with open("dados.txt", "r", encoding="utf-8") as f:
    for linha in f:
        nome = linha.strip()
        novos.append(nome)

# 🔧 função para gerar ID único
def novo_id():
    return str(uuid.uuid4())[:8]
def atualizar_conteudo(elemento, item):
            # imagem
            if elemento.get("widgetType") == "image":
                elemento["settings"]["image"]["id"] = item["imagem_id"]
                elemento["settings"]["image"]["url"] = item["imagem_url"]
                elemento["settings"]["image"]["alt"] = item["alt"]

            # título
            if elemento.get("widgetType") == "heading":
                elemento["settings"]["title"] = item["nome"]

            # botão MENSAGEM PERSONALIDA
            if elemento.get("widgetType") == "button":
                mensagem = f"Olá! Tenho interesse no {item['nome']} 🌿"
                link = f"https://wa.me/SEUNUMERO?text={mensagem.replace(' ', '%20')}"
                elemento["settings"]["link"]["url"] = link

            # continuar descendo na árvore
            if "elements" in elemento:
                for el in elemento["elements"]:
                    atualizar_conteudo(el, item)

# 🔧 função para criar card
def criar_card(base, item):
    novo = copy.deepcopy(base)

    # trocar IDs
    def atualizar_ids(elemento):
        if "id" in elemento:
            elemento["id"] = novo_id()
        if "elements" in elemento:
            for el in elemento["elements"]:
                atualizar_ids(el)

    atualizar_ids(novo)
    atualizar_conteudo(novo, item)
        

    return novo



for item in dados:
    imagem = obter_ou_subir_imagem(
        item["imagem"],
        item["alt"],
        item["legenda"],
        item["descricao"]
    )

    item["imagem_id"] = imagem["id"]
    item["imagem_url"] = imagem["url"]

    novo_card = criar_card(modelo, item)
    cards_container.append(novo_card)


# 💾 salvar
with open("novo.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("✅ Cards gerados com sucesso!")

