import sentry_sdk
import requests
import os

sentry_sdk.init(
    dsn=os.environ.get("SENTRY_DSN"),
    # To customize collected data (user info, request bodies, AI inputs/outputs),
    # see https://docs.sentry.io/platforms/python/data-management/data-collected/
    # data_collection={"user_info": False},
    # Set traces_sample_rate to 1.0 to capture 100%
    # of transactions for tracing.
    traces_sample_rate=1.0,
)

ETIQUETAS = {
    "enojo": "metal",
    "triste": "dark",
    "energia": "rock",
    "desconectar": "ambient",
}

CANCIONES = {
    "enojo": ("Chop Suey! - System Of A Down", "Figure It Out - Royal Blood"),
    "triste": ("My Immortal - Evanescence", "Viento - Caifanes"),
    "energia": ("Plug In Baby - Muse", "Ride - Twenty One Pilots"),
    "desconectar": ("Xay Balam - ancestral", "Opening de anime en rock"),
}

def recomendar(mood):
    with sentry_sdk.start_span(
        name="invoke_agent AgentitoMood",
        attributes={
            "sentry.op": "gen_ai.invoke_agent",
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.agent.name": "AgentitoMood",
            "mood": mood,
        },
    ):
        with sentry_sdk.start_span(
            name="execute_tool recomendar-cancion",
            attributes={
                "sentry.op": "gen_ai.execute_tool",
                "gen_ai.operation.name": "execute_tool",
                "gen_ai.tool.name": "recomendar-cancion",
            },
        ):
            acompana, levanta = CANCIONES[mood]
        print(f"Primero te acompaño: {acompana}")
        print(f"Luego te levanto: {levanta}")

        buscar_musica(mood)
    sentry_sdk.flush(timeout=5)

import unicodedata


def detectar_mood(texto):
    # Quita acentos: "energía" y "energia" cuentan igual.
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))

    if any(p in texto for p in ["enoj", "furia", "coraje", "hart",
                                "frustr", "irrit", "molest"]):
        return "enojo"
    if any(p in texto for p in ["triste", "bajon", "llorar", "sola", "solo",
                                "deprim", "vacia", "sin ganas", "melancol"]):
        return "triste"
    if any(p in texto for p in ["energia", "concentrar", "trabajar",
                                "enfocar", "motivad", "activa", "pilas",
                                "productiv"]):
        return "energia"
    if any(p in texto for p in ["desconectar", "descansar", "relajar",
                                "tranquil", "cansad", "agotad", "estres",
                                "ansios", "ansiedad", "saturad", "abrumad"]):
        return "desconectar"
    return None

def buscar_musicbrainz(mood):
    try:
        respuesta = requests.get(
            "https://musicbrainz.org/ws/2/recording/",
            headers={"User-Agent": "AgentitoMood/1.0 ( marlensd97@gmail.com )"},
            params={"query": f"tag:{ETIQUETAS[mood]}", "fmt": "json", "limit": 5},
            timeout=15,
        )
        respuesta.raise_for_status()
    except requests.RequestException:
        return False
    grabaciones = respuesta.json().get("recordings", [])
    if not grabaciones:
        return False
    for grabacion in grabaciones:
        artista = grabacion["artist-credit"][0]["name"]
        print(f"- {grabacion['title']} · {artista}")
    return True

def buscar_deezer(mood):
    try:
        respuesta = requests.get(
            "https://api.deezer.com/search",
            params={"q": ETIQUETAS[mood], "limit": 5},
            timeout=15,
        )
        respuesta.raise_for_status()
    except requests.RequestException:
        print("Ninguna fuente respondió, te dejo tus dos canciones.")
        return
    for cancion in respuesta.json().get("data", []):
        print(f"- {cancion['title']} · {cancion['artist']['name']}")

def buscar_musica(mood):
    if buscar_musicbrainz(mood):
        sentry_sdk.logger.info('La respuesta fue de Music Brainz')
        return

    buscar_deezer(mood)
    sentry_sdk.logger.info('La respuesta fue de Deezer')

texto = input("Cuéntame cómo te sientes: ")
recomendar(detectar_mood(texto))

sentry_sdk.metrics.count("checkout.failed", 1)
sentry_sdk.metrics.gauge("queue.depth", 42)
sentry_sdk.metrics.distribution("cart.amount_usd", 187.5)