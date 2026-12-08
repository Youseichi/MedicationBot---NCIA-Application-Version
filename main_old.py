# IMPORTS

# Importer la capacité de fonctionner sur Discord
import discord

# Importer la capacité de lire les fichiers .env pour que le bot puisse fonctionner sur Discord
import os
from dotenv import load_dotenv

load_dotenv()

# Importer le token Discord à partir d'un fichier séparé pour éviter qu'il soit affiché directement dans le code
token = os.getenv("DISCORD_TOKEN")

# Importer la capacité de réaliser des tâches Discord asynchrones
import asyncio
from discord.ext import tasks

# Importer la bibliothèque qui permet d'utiliser l'aléatoire
import random

# Importer ZoneInfo qui permet de manipuler les fuseaux horaires
from zoneinfo import ZoneInfo

# Importer la bibliothèque qui permet de manipuler les dates et les heures
from datetime import datetime # La bibliothèque s'appelle datetime, et l'objet dans cette bibliothèque s'appelle aussi datetime, attention.

# Importer module Python qui permet de communiquer entre le programme et SQLite
import sqlite3

""" ANCIENNE FONCTIONNALITE JSON
# Importer la capacité à sauvegarder des données dans des fichiers JSON
import json
"""

# CONFIG DISCORD

# Indiquer quels types d'évènements Discord le bot est autorisé à recevoir
intents = discord.Intents.default()

# Crée le client qui permet la connexion à Discord
client = discord.Client(intents=intents)

# DONNEES GLOBALES

# Créer un dictionnaire des utilisateurs avec fuseaux et heures de rappel souhaitées
utilisateurs = { 
    1202676845460324422: { # Yousei
        "fuseau":"Europe/Paris",
        "rappels":["15:46", "20:00"]},
    987654321: {
        "fuseau":"Asia/Tokyo",
        "rappels":["09:00", "20:00"]}

}

# On enregistre dans une variable connexion l'objet de connexion créé par connect()
# sqlite3.connect() demande à SQLite : "je veux travailler avec cette base de données"
# "medication_bot.db" est le fichier dans lequel SQLite stocke la base.
connexion = sqlite3.connect("medication_bot.db")
# Soit medication_bot.db n'existe pas, et SQLite le crée
# soit il existe et SQLite ouvre la base

# On crée un curseur, qui sert à exécuter des requêtes et récupérer les résultats. On l'enregistre dans curseur.
curseur = connexion.cursor()

# Dans medication_bot.db, on crée une table qui représente l'historique des rappels,
# à condition qu'elle n'existe pas déjà avec IF NOT EXISTS 
# (sinon on a un message d'erreur parce qu'on ne peut pas créer deux tables avec le même nom)
# La définition de la structure de la base de données fait partie de son "schéma".
curseur.execute("""
    CREATE TABLE IF NOT EXISTS historique_rappels (
        id INTEGER PRIMARY KEY,
        utilisateur_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        heure TEXT NOT NULL,
        UNIQUE (utilisateur_id, date, heure)
        )
""")
    # On crée les id de la table, qui permettent d'identifier chaque ligne de façon unique. Pas besoin de NOT NULL ici.
    # On crée une colonne pour les ID Discord, ce sont des entiers (INTEGER) et les cases ne peuvent être vides (NOT NULL)
    # SQLite n'ayant pas de type DATE/TIME natif dédié, on stocke la date sous forme de texte standardisé YYYY-MM-DD qui pourra être interprété notamment par strptime 
    # De même pour l'heure, HH:MM
    # On veut éviter les doublons de combinaisons ID Discord/date/heure, d'où UNIQUE()

"""ANCIENNE FONCTION JSON
# Créer une fonction qui permet d'enregistrer l'historique dans un fichier JSON, 
# que l'on pourra rouvrir au cas où le bot plante
def sauvegarder_historique(historique):
    # with sert à ouvrir le fichier, puis à le fermer lorsque le bloc est terminé.
    # open("historique.json", "w", ...) signifie : ouvrir un fichier nommé historique.json en mode écriture ("w" = write)
    # as fichier signifie qu'on donne le nom fichier à l'objet représentant le fichier ouvert
    with open("historique.json", "w", encoding="utf-8") as fichier:
        # json.dump(historique, fichier,...) signifie : prendre le dictionnaire historique et l'écrire dans le fichier au format JSON
        json.dump(historique, fichier, ensure_ascii=False, indent=4)
"""

""" ANCIENNE FONCTION JSON
# Créer une fonction qui permet d'ouvrir l'historique à partir d'un fichier JSON
def charger_historique():
    # On vérifie si le fichier existe avec try/except
    try:

    # Ici, on veut ouvrir le fichier JSON de l'historique et enregistrer ce qu'il contient dans une variable historique_charge
        # "r" signifie read. Donc on ouvre le fichier et on extrait ce qu'il contient dans historique_charge
        with open("historique.json", "r", encoding="utf-8") as fichier:
            historique_charge = json.load(fichier)

    
        # Dans JSON, les ID sont chargés comme étant du texte (str), or on veut des nombres (int).
        # DOnc on crée un dictionnaire vide qui sera rempli par un historique_corrige dont les ID auront été transformés en int. 
        historique_corrige = {}

        # Ici on sélectionne chaque date, auxquelles sont assignés les ID sous forme de texte
        for date in historique_charge:
            historique_corrige[date] = {}
            # et pour chaque ID on le transforme en int
            for identifiant in historique_charge[date]:
                identifiant_int = int(identifiant)
                # Et pour chaque identifiant, on copie sa liste d'heures dans le nouvel historique
                historique_corrige[date][identifiant_int] = historique_charge[date][identifiant]

        # Et on l'enregistre
        return(historique_corrige)

    # Si le fichier n'existe pas (premier lancement du bot), le dictionnaire sera vide et pourra être rempli ensuite
    except FileNotFoundError:
            return {}
"""

""" ANCIENNE FONCTIONNALITE JSON
# Remplacer l'historique par celui extrait dans le fichier JSON : si le fichier JSON n'existe pas, l'historique sera un dictionnaire vide
historique = charger_historique()
"""

# Créer une variable pour le salon où seront envoyés les rappels (pas de guillemets car c'est un entier (int))
salon_id = 1537012651220013136

# FONCTIONS NORMALES

# ANCIENNE FONCTION UTILISANT LES DICTIONNAIRES
# Créer une fonction qui reçoit les utilisateurs, détermine lesquels doivent recevoir un rappel, et retourne leur liste
def verifier_rappels(utilisateurs):
    # Créer une liste vide pour y rajouter ensuite les identifiants
    rappels_a_envoyer = []

    # On crée une boucle qui : 
    # Récupère le fuseau de chaque utiisateur et le stocke dans la variable fuseau
    # puis, à condition qu'une heure de rappel de l'utilisateur soit égale à l'heure actuelle dans son fuseau
    # on ajoute son identifiant à la liste pour les mentions
    for identifiant in utilisateurs:
        fuseau = utilisateurs[identifiant]["fuseau"]
        # Calcule l'heure actuelle dans ce fuseau (fuseau est sous format texte mais ZoneInfo est capable d'interpréter cela)
        heure_locale = datetime.now(ZoneInfo(fuseau))
        # La transforme en format 24h (stfrtime transforme un objet temporel en texte, ici dans le format 24h)
        heure_locale_texte = heure_locale.strftime("%H:%M")
        # Calcule la date actuelle dans le fuseau de chaque utilisateur
        date_locale_texte = heure_locale.strftime("%Y-%m-%d")
        # Pour chaque ID dans utilisateurs, si dans les rappels il y a l'heure définie auparavant
        if heure_locale_texte in utilisateurs[identifiant]["rappels"]:
            # Créer un dictionnaire rappel avec identifiant, date et heure
            rappel = {
                "identifiant" : identifiant, 
                "date" : date_locale_texte,
                "heure" : heure_locale_texte
            }
            # Remplir la liste vide avec le dictionnaire de chaque utilisateur qui souhaite un rappel à l'heure définie
            rappels_a_envoyer.append(rappel) 

    # print de vérification :
    print (rappels_a_envoyer)
# Stocker la liste de dictionnaires
    return(rappels_a_envoyer)


# Créer le pool de messages aléatoires à afficher après les mentions
messages = [
    "Message de rappel 1",
    "Message de rappel 2",
    "Message de rappel 3",
]

# Définir une fonction qui prend un message aléatoire parmi la liste messages, puis stocker le message choisi
def choisir_message(messages):
    message_choisi = random.choice(messages)
    return message_choisi

# Créer une fonction qui construit un message à partir de la liste d'utilisateurs qui ont demandé un rappel
def construire_message(rappels_a_envoyer, messages):

    # Créer une variable vide pour pouvoir la remplir ensuite par le message complet
    message = ""

    # On vérifie que la liste rappels_a_envoyer n'est pas vide
    if rappels_a_envoyer :
        # Assigner la fonction pour choisir un message aléatoire à une variable
        message_choisi = choisir_message(messages)

        # Pour chaque ID de chaque dictionnaire dans rappels_a_envoyer, ajouter au message vide l'identifiant et les caractères spéciaux.
        #Ici, f permet d'indiquer qu'on insère une variable dans le texte.
        for rappel in rappels_a_envoyer:
            identifiant = rappel["identifiant"]
            message += f"<@{identifiant}> " 
        # Une autre façon de créer le ping Discord sous forme de texte : 
            # Pour chaque ID dans utilisateurs, transformer les identifiants en texte via str et y ajouter un espace grâce à " "      
            # for rappel in rappels_a_envoyer:
            # identifiant = [rappel][identifiant]
            # message += "<@" + str(identifiant) + "> "

        # En dehors de la boucle, on ajoute le message choisi à la suite des identifiants
        message += f"{message_choisi}"  

        return(message)



# Définir une fonction qui permet de convertir une heure donnée en format 24h
def convertir_heure(heure):
    # Tester si le format donné par l'utilisateur est au format am/pm
    try:
        heure_convertie = datetime.strptime(heure, "%I:%M %p") # strptime transforme un texte ("heure") en objet temporel
    # Si l'heure n'est pas au format am/pm, on teste pour le format 24h
    except ValueError:
        try:
            heure_convertie = datetime.strptime(heure, "%H:%M")
        # Et si l'input n'est pas en format 24h non plus, on assigne None, c'est à dire une absence de valeur, à heure_24h
        # ce qui permettra d'effectuer d'autres opérations ensuite, None étant une valeur comprise par le bot, à la différence d'un simple print d'erreur.
        except ValueError:
            return None
    # Et on traduit l'input en format 24h si l'un des deux formats est correct
    heure_24h = heure_convertie.strftime("%H:%M") # strftime transforme un objet temporel en texte ("heure_24h")
    return heure_24h

"""
Auparavant, on avait créé une fonction pour traduire un input d'heure uniquement en format am/pm en format 24h.
Définir une fonction qui permet de convertir une heure donnée en format 24h
convertir_heure est la fonction, heure_12h est son paramètre
def convertir_heure(heure_12h):
    Enregistrer dans heure_convertie, heure_12h qui, grâce à datetime.strptime, est convertie d'un texte à une donnée en format am/pm
    heure_convertie = datetime.strptime(heure_12h, "%I:%M %p")
    Maintenant que nous avons heure_convertie en format am/pm, on la reconvertit en format 24h
    heure_24h = heure_convertie.strftime("%H:%M")
    return heure_24h

Assigner à la variable heure_choisie le résultat de la fonction convertir_heure appliquée à la valeur "20h30"
heure_choisie = convertir_heure("20:30")
Si "20h30" n'est ni format am/pm ni format 24h :
if heure_choisie is None:
    Message d'erreur
    print("Erreur : veuillez entrer une heure valide (XX:XX AM/PM ou XX:XX (format 24h))")
Sinon :
else :
    Afficher l'heure enregistrée, traduite par convertir_heure en format 24h
    print(f"Heure enregistrée : {heure_choisie}")

On stocke la liste d'utilisateurs à partir de la fonction exécutée
rappels_a_envoyer = verifier_rappels(utilisateurs)

On assigne à la variable message l'exécution de la fonction construire_message à partir des utilisateurs (rappels_a_envoyer) et des messages aléatoires (messages)
message = construire_message(rappels_a_envoyer, messages)
print(message)
"""

# On crée une fonction qui enregistre les données d'un rappel dans l'historique
def enregistrer_rappel(utilisateur_id, date, heure):
    curseur.execute("""
        INSERT INTO historique_rappels (utilisateur_id, date, heure)
        VALUES (?, ?, ?)
        """,
        (utilisateur_id, date, heure)
    )
    connexion.commit()


# On crée une fonction qui vérifie qu'une combinaison d'utilisateur_id + date + heure existe dans la base SQLite
def rappel_deja_envoye(utilisateur_id, date, heure):
    curseur.execute("""
        SELECT 1
        FROM historique_rappels
        WHERE utilisateur_id = ?
        AND date = ?
        AND heure = ?
        """,
        (utilisateur_id, date, heure)
    )

    resultat = curseur.fetchone()
    # On enregistre la valeur de resultat pour un usage ultérieur
    return resultat is not None
    # C'est l'équivalent de ceci :
    # if resultat is not None:
    #     return True
    # else:
    #     return False

# TÂCHES DISCORD

# Créer une fonction asynchrone qui vérifie les rappels toutes les 60 secondes
# @ est un "décorateur" qui modifie le comportement de la fonction placée juste en dessous.
@tasks.loop(seconds=60)
async def boucle_rappels():
    print("Vérification des rappels")
    # Appeler la fonction verifier_rappels de utilisateurs, et la stocker dans notre fameuse liste au préalable vide
    rappels_a_envoyer = verifier_rappels(utilisateurs)

    # Créer une liste vide pour la remplir ensuite avec les dictionnaires de rappels n'ayant pas été déjà envoyés aujourd'hui
    rappels_nouveaux = []

    # Pour chaque dictionnaire ID/Date/Heure dans rappels_a_envoyer
    for rappel in rappels_a_envoyer:
        # Extraire les informations dans le dictionnaire rappel dans des variables plus courtes à écrire
        identifiant = rappel["identifiant"]
        date = rappel["date"]
        heure = rappel["heure"]

        # ANCIENNE VERSION JSON
        # On vérifie que date, identifiant et heure existent dans l'historique
        # deja_envoye = (
        #     date in historique
        #     and identifiant in historique[date]
        #     and heure in historique[date][identifiant]
        # )

        deja_envoye = rappel_deja_envoye(
            identifiant,
            date,
            heure
        )

        # Si deja_envoye est FALSE, donc si entre le rappel et l'historique une information ne matche pas
        #, c'est à dire que le rappel n'est pas dans l'historique donc qu'il n'a pas encore été envoyé,
        # on ajoute ce rappel à la liste rappels_nouveaux
        if not deja_envoye:
            rappels_nouveaux.append(rappel)

    # Si la liste rappels_nouveaux contient quelque chose :
    if rappels_nouveaux:
        # construire notre message de rappel avec ping à partir des rappels qui n'ont pas encore été envoyés et de nos messages aléatoires
        message = construire_message(rappels_nouveaux, messages)
        # Déterminer le salon dans lequel il faut afficher le message construit et l'enregistrer dans une variable (objet)
        salon = client.get_channel(salon_id)
        # Si le salon a bien été trouvé dans le cache Discord :
        if salon is not None:
            # On utilise await dans une tâche asynchrone car communiquer avec le serveur ne prend pas un temps t = 0, 
            # et on veut que le reste des autres tâches puisse continuer de tourner malgré cette attente
            await salon.send(message)
            # Pour chaque dictionnaire de rappel dans rappels_nouveaux
            for rappel in rappels_nouveaux:
                # Raccourcir les noms des variables
                identifiant = rappel["identifiant"]
                date = rappel["date"]
                heure = rappel["heure"]

                """ ANCIENNE FONCTIONNALITE JSON
                # Si une date n'est pas dans l'historique, créer un dictionnaire + liste vide + ajouter les données dans l'historique
                if date not in historique:
                    historique[date] = {}
                if identifiant not in historique[date]:
                    historique[date][identifiant] = []
                historique[date][identifiant].append(heure)
            # On sauvegarde le nouvel historique dans le fichier JSON : 
            sauvegarder_historique(historique)  
            """

                enregistrer_rappel(
                    identifiant,
                    date,
                    heure
                )   
        else:
            print("Erreur : salon introuvable dans le cache")

""" ANCIENNES VERIFICATIONS JSON
    print(historique)
    print(f"Rappels dus : {rappels_a_envoyer}")
    print(f"Rappels nouveaux : {rappels_nouveaux}")
    print(f"Historique : {historique}")
""" 

# Créer une fonction asynchrone qui, avant que boucle_rappels ne commence :
@boucle_rappels.before_loop
async def attendre_prochaine_minute():
    # attend que Discord soit connecté et prêt
    await client.wait_until_ready()
    # récupère l'heure exacte qu'il est actuellement, à la milliseconde près
    maintenant = datetime.now()
    # puis calcule le temps restant avant le début exact de la prochaine minute (ms près)
    secondes_a_attendre = 60 - maintenant.second - maintenant.microsecond / 1_000_000
    # (petit print de vérification)
    # (dans .2f : .2 signifie "garder 2 chiffres après la virgule)
    # (et f : afficher comme un nombre décimal")
    print(f"Attente de {secondes_a_attendre:.2f} secondes avant la prochaine minute")
    # et attend donc le début exact de la prochaine minute
    await asyncio.sleep(secondes_a_attendre)

# EVENEMENTS DISCORD

# Quand Discord signale que le bot est connecté et prêt, exécuter cette fonction (asynchrone afin que le reste du bot puisse continuer à fonctionner)
@client.event
async def on_ready():
    # Afficher un message de connexion
    print(f"Connecté en tant que {client.user}")
    # Déterminer le salon dans lequel il faut afficher "Bonjour !" et l'enregistrer dans une variable (objet)
    # salon = client.get_channel(salon_id)
    # print(f"Salon trouvé : {salon}")
    # Si l'ID du salon est exact :
    # if salon is not None:
        # On utilise await dans une tâche asynchrone car communiquer avec le serveur de prend pas un temps t = 0, 
        # et on veut que le reste de la boucle asynchrone puisse continuer de tourner malgré cette attente
        # await salon.send("Bonjour !")
    # else:
        # print("Erreur : salon introuvable dans le cache")

    # En cas de déco/reco, vérifier que la boucle boucle_rappels n'est pas déjà lancée :
    if not boucle_rappels.is_running():
        # si c'est bien le cas, lancer la fonction asynchrone boucle_rappels
        boucle_rappels.start()
    
    

# LANCEMENT DU BOT

# Lancer le bot Discord grâce au token. 
client.run(token) # NE RIEN METTRE APRES CETTE LIGNE -----------------------------------