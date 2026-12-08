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

# Importer la fonctionnalité de return une erreur si on entre un fuseau horaire invalide
from zoneinfo import ZoneInfoNotFoundError

# Importer la bibliothèque qui permet de manipuler les dates et les heures
from datetime import datetime # La bibliothèque s'appelle datetime, et l'objet dans cette bibliothèque s'appelle aussi datetime, attention.

# Importer la fonctionnalité pour représenter les durées
from datetime import timedelta

# Importer module Python qui permet de communiquer entre le programme et SQLite
import sqlite3

# CONFIG DISCORD

# Indiquer quels types d'évènements Discord le bot est autorisé à recevoir
intents = discord.Intents.default()

# Créer le client qui permet la connexion à Discord
client = discord.Client(intents=intents)

# Créer un CommandTree associé au client, pour permettre les commandes / Discord
tree = discord.app_commands.CommandTree(client)

# Créer la fonctionnalité du bouton de rappel
# On crée une classe nommée VueRappel, qui est un type de view Discord 
class VueRappel(discord.ui.View):

    # On fait en sorte que le bouton reste interactible pendant une heure (3600 secondes)
    def __init__(self):
        super().__init__(timeout=3600)
        # Puis, pour pouvoir récupérer le contenu du message après le timeout, on crée self.message_envoye, 
        # qui est initialement égal à None parce qu'au moment de l'init, aucun message n'a encore été envoyé
        self.message_envoye = None

    # Puis on fait en sorte qu'une fois le timeout atteint, le bouton Discord se grise.
    async def on_timeout(self):
        for composant in self.children:
            composant.disabled = True

        if self.message_envoye is not None:
            await self.message_envoye.edit(view=self)
    
    # Décorateur @ : la fonction qui vient juste en dessous correspond à ce bouton
    # label : ce qu'il y a marqué sur le bouton
    @discord.ui.button(label="I took my meds 💊")
    # Fonction asynchrone confirmer : ce qui est exécuté au clic.
    # self
    # interaction : information sur le clic
    # button : objet qui représente le bouton lui-même
    async def confirmer(
        self, 
        interaction: discord.Interaction, 
        button: discord.ui.Button
    ):
        print("Le bouton a été cliqué")

        # On assigne depuis interaction les informations Discord dont on a besoin pour réagir au clic du bouton
        utilisateur_id = interaction.user.id
        message_id_clique = interaction.message.id

        # On sélectionne utilisateur_id, date et heure depuis la table historique_rappels
        # pour un utilisateur donné et à condition que l'id de message récupéré par le clic du bouton
        # soit égal à l'ID du message de rappel original ou du message de double rappel.
        curseur.execute("""
            SELECT utilisateur_id, date, heure, message_id, message_id_double_rappel
            FROM historique_rappels
            WHERE utilisateur_id = ?
            AND (
            message_id = ?
            OR message_id_double_rappel = ?
            )
            """,
            (utilisateur_id, message_id_clique, message_id_clique)
        )
        resultat = curseur.fetchone()
        if resultat is None:
            await interaction.response.send_message(
            "No need to click, this reminder isn't for you ! (Is this message not true ? If so, please tell Maya)",
            ephemeral=True)
            return None
        # On déballe le tuple et on utilise ses valeurs pour appeler la fonction qui permet de vérifier que le bouton a été cliqué
        # et on enregistre le résultat de cette fonction (True ou False) dans une variable confirmation
        utilisateur_id, date, heure, message_id, message_id_double_rappel = resultat
        confirmation = confirmer_rappel(utilisateur_id, date, heure)
        if confirmation:
            if message_id_clique == message_id:
                # rappel normal
                await interaction.response.send_message(
                "Good job, you got a cookie 🍪",
                ephemeral=True
            )
            elif message_id_clique == message_id_double_rappel:
                await interaction.response.send_message(
                "Good job, you got a cookie 🍪 Try to not forget to click next time !",
                ephemeral=True)
        else:
            await interaction.response.send_message(
            "Oops, it seems you already clicked the button last time. Did you get pinged by error ? If so, please tell Maya",
            ephemeral=True)


# Créer la fonction qui permet de mettre à jour le statut du double rappel (activé = 1, désactivé = 0)
def update_double_rappel(utilisateur_id, valeur_double_rappel):
    curseur.execute("""
        UPDATE utilisateurs
        SET double_rappel = ?
        WHERE utilisateur_id = ?
        """,
        (valeur_double_rappel, utilisateur_id)
    )
    connexion.commit()

# Créer la fonctionnalité des boutons Enable et Disable du double rappel
# On crée une classe nommée VueDoubleRappel, qui est un type de view Discord 
class VueDoubleRappel(discord.ui.View):
    
    # Décorateur @ : la fonction qui vient juste en dessous correspond à ce bouton
    # label : ce qu'il y a marqué sur le bouton
    @discord.ui.button(label="Enable ✅")
    # Fonction asynchrone cliquer : ce qui est exécuté au clic.
    # self
    # interaction : information sur le clic
    # button : objet qui représente le bouton lui-même
    async def cliquer_enable(
        self, 
        interaction: discord.Interaction, 
        button: discord.ui.Button
    ):
        print("Enable cliqué")

        # Récupérer l'ID de l'utilisateur qui a cliqué
        utilisateur_id = interaction.user.id

        # Activer le double rappel
        update_double_rappel(utilisateur_id, 1)

        # Envoyer un message de confirmation sur Discord
        await interaction.response.send_message(
            "Double reminders enabled for you ! 🔔",
            ephemeral=True)

    # Décorateur @ : la fonction qui vient juste en dessous correspond à ce bouton
    # label : ce qu'il y a marqué sur le bouton
    @discord.ui.button(label="Disable ❌")
    # Fonction asynchrone cliquer : ce qui est exécuté au clic.
    # self
    # interaction : information sur le clic
    # button : objet qui représente le bouton lui-même
    async def cliquer_disable(
        self, 
        interaction: discord.Interaction, 
        button: discord.ui.Button
    ):
        print("Disable cliqué")
    
        # Récupérer l'ID de l'utilisateur qui a cliqué
        utilisateur_id = interaction.user.id
    
        # Désactiver le double rappel
        update_double_rappel(utilisateur_id, 0)
    
        # Envoyer un message de confirmation sur Discord
        await interaction.response.send_message(
            "Double reminders disabled for you ! 🔔❌",
            ephemeral=True)

# DONNEES GLOBALES

# On enregistre dans une variable connexion l'objet de connexion créé par connect()
# sqlite3.connect() demande à SQLite : "je veux travailler avec cette base de données"
# "medication_bot.db" est le fichier dans lequel SQLite stocke la base.
connexion = sqlite3.connect("medication_bot.db")
print("Base utilisée :", os.path.abspath("medication_bot.db"))
# Soit medication_bot.db n'existe pas, et SQLite le crée
# soit il existe et SQLite ouvre la base

# On crée un curseur, qui sert à exécuter des requêtes et récupérer les résultats. On l'enregistre dans curseur.
curseur = connexion.cursor()

# On s'assure que la fonctionnalité des FOREIGN KEYS est activée pour la connexion à medication_bot.db
curseur.execute("PRAGMA foreign_keys = ON")

# Créer une table dans medication_bot.db contenant les informations des utilisateurs : IDs, fuseaux
curseur.execute("""
    CREATE TABLE IF NOT EXISTS utilisateurs (
        utilisateur_id INTEGER PRIMARY KEY,
        fuseau TEXT NOT NULL,
        cookies INTEGER NOT NULL DEFAULT 0,
        double_rappel INTEGER NOT NULL DEFAULT 0
    )
""")

# On vérifie les informations de la table utilisateurs
curseur.execute("PRAGMA table_info(utilisateurs)")
# On récupère ces informations sous la forme d'une liste de tuples
utilisateurs = curseur.fetchall()
# On veut déterminer si la colonne nommée "cookies" existe
# Ici, on crée un "drapeau" avant la boucle 
cookies_existe = False
# La boucle for vérifie chaque colonne et si cookies existe, le drapeau est modifié
for colonne in utilisateurs:
    # Dans un tuple de colonnes SQL, on a cette logique (donnée par PRAGMA table_info) : 
    # (cid, name, type, notnull, dflt_value, pk), c'est à dire :
    # (id de la colonne (à partir de 0), nom de la colonne, type déclaré (INTEGER, TEXT...), valeur binaire de NOT NULL, valeur DEFAULT, valeur binaire de PRIMARY KEY)
    # Donc ici, comme on s'intéresse au nom de la colonne, on prend la 2ème valeur du tuple, soit [1]
    if colonne[1] == "cookies":
        cookies_existe = True
# Si le drapeau a été modifié durant la boucle, cookies existe. 
if cookies_existe:
    print("La colonne cookies existe déjà")
else:
    curseur.execute("""
        ALTER TABLE utilisateurs
        ADD COLUMN cookies INTEGER NOT NULL DEFAULT 0
        """)
    connexion.commit()
    print("La colonne cookies vient d'être créée")
# # C'est à distinguer de ceci : 
# for colonne in utilisateurs:
#     if colonne[1] == "cookies":
#         action
#     else:
#         action
# # Qui print-erait "La colonne cookies n'existe pas" dès la vérification du nom de la première colonne.
    

# Créer une table dans medication_bot.db contenant les rappels selon l'utilisateur.
# On réutilise la colonne utilisateur_id de la table utilisateurs avec une FOREIGN KEYù
# Et on ajoute ON DELETE CASCADE pour que, lorsqu'un utilisateur est supprimé, ses rappels soient supprimés également
# et un même utilisateur ne peut pas avoir deux rappels à la même heure, donc on ajoute une contrainte UNIQUE
curseur.execute("""
    CREATE TABLE IF NOT EXISTS rappels (
        id INTEGER PRIMARY KEY,
        utilisateur_id INTEGER NOT NULL,
        heure TEXT NOT NULL,
        FOREIGN KEY (utilisateur_id)
            REFERENCES utilisateurs(utilisateur_id)
            ON DELETE CASCADE,
        UNIQUE (utilisateur_id, heure)
    )
""")

# Dans medication_bot.db, on crée une table qui représente l'historique des rappels,
# à condition qu'elle n'existe pas déjà avec IF NOT EXISTS 
# (sinon on a un message d'erreur parce qu'on ne peut pas créer deux tables avec le même nom)
# La définition de la structure de la base de données fait partie de son "schéma".
# On ajoute ON DELETE CASCADE pour que, lorsqu'un utilisateur est supprimé, son historique soit supprimé également
curseur.execute("""
    CREATE TABLE IF NOT EXISTS historique_rappels (
        id INTEGER PRIMARY KEY,
        utilisateur_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        heure TEXT NOT NULL,
        bouton INTEGER NOT NULL DEFAULT 0,
        message_id_double_rappel INTEGER,
        FOREIGN KEY (utilisateur_id)
            REFERENCES utilisateurs(utilisateur_id)
            ON DELETE CASCADE,
        UNIQUE (utilisateur_id, date, heure)
        )
""")
    # On crée les id de la table, qui permettent d'identifier chaque ligne de façon unique. Pas besoin de NOT NULL ici.
    # On crée une colonne pour les ID Discord, ce sont des entiers (INTEGER) et les cases ne peuvent être vides (NOT NULL)
    # SQLite n'ayant pas de type DATE/TIME natif dédié, on stocke la date sous forme de texte standardisé YYYY-MM-DD qui pourra être interprété notamment par strptime 
    # De même pour l'heure, HH:MM
    # On veut éviter les doublons de combinaisons ID Discord/date/heure, d'où UNIQUE()

# On vérifie les informations de la table historique_rappels
curseur.execute("PRAGMA table_info(historique_rappels)")
# On récupère ces informations sous la forme d'une liste de tuples
historique = curseur.fetchall()
print(historique)
# On veut déterminer si la colonne nommée "bouton" existe
# Ici, on crée un "drapeau" avant la boucle 
bouton_existe = False
# La boucle for vérifie chaque colonne et si bouton existe, le drapeau est modifié
for colonne in historique:
    # Dans un tuple de colonnes SQL, on a cette logique (donnée par PRAGMA table_info) : 
    # (cid, name, type, notnull, dflt_value, pk), c'est à dire :
    # (id de la colonne (à partir de 0), nom de la colonne, type déclaré (INTEGER, TEXT...), valeur binaire de NOT NULL, valeur DEFAULT, valeur binaire de PRIMARY KEY)
    # Donc ici, comme on s'intéresse au nom de la colonne, on prend la 2ème valeur du tuple, soit [1]
    if colonne[1] == "bouton":
        bouton_existe = True
# Si le drapeau a été modifié durant la boucle, bouton existe. 
if bouton_existe:
    print("La colonne bouton existe déjà")
else:
    curseur.execute("""
        ALTER TABLE historique_rappels
        ADD COLUMN bouton INTEGER NOT NULL DEFAULT 0
        """)
    connexion.commit()
    print("La colonne bouton vient d'être créée")

# Créer une fonction qui permet de combiner nos tables utilisateurs et rappels, enregistre ces données dans une variable, et l'affiche
def recuperer_rappels():
    curseur.execute("""
        SELECT utilisateurs.utilisateur_id, fuseau, heure
            FROM utilisateurs
            JOIN rappels
            ON utilisateurs.utilisateur_id = rappels.utilisateur_id
        """)

    donnees_rappels = curseur.fetchall()
    return donnees_rappels

donnees_rappels = recuperer_rappels()
print(donnees_rappels)


# On vérifie les informations de la table historique_rappels
curseur.execute("PRAGMA table_info(historique_rappels)")
# On récupère ces informations sous la forme d'une liste de tuples
historique = curseur.fetchall()
# On veut déterminer si la colonne nommée "cookies" existe
# Ici, on crée un "drapeau" avant la boucle 
message_id_existe = False
# La boucle for vérifie chaque colonne et si cookies existe, le drapeau est modifié
for colonne in historique:
    # Dans un tuple de colonnes SQL, on a cette logique (donnée par PRAGMA table_info) : 
    # (cid, name, type, notnull, dflt_value, pk), c'est à dire :
    # (id de la colonne (à partir de 0), nom de la colonne, type déclaré (INTEGER, TEXT...), valeur binaire de NOT NULL, valeur DEFAULT, valeur binaire de PRIMARY KEY)
    # Donc ici, comme on s'intéresse au nom de la colonne, on prend la 2ème valeur du tuple, soit [1]
    if colonne[1] == "message_id":
        message_id_existe = True
# Si le drapeau a été modifié durant la boucle, cookies existe. 
if message_id_existe:
    print("La colonne message_id existe déjà")
else:
    curseur.execute("""
        ALTER TABLE historique_rappels
        ADD COLUMN message_id INTEGER
        """)
    connexion.commit()
    print("La colonne message_id vient d'être créée")


# Créer une variable pour le salon où seront envoyés les rappels (pas de guillemets car c'est un entier (int))
salon_id = 1543608380420137111


# FONCTIONS NORMALES

# Créer une fonction qui récupère les rappels enregistrés, détermine lesquels doivent recevoir un rappel, et retourne leur liste
def verifier_rappels():
    # Créer une liste vide pour y rajouter ensuite les dictionnaires des rappels à envoyer
    rappels_a_envoyer = []

    # Récupérer les données des rappels 
    donnees_rappels = recuperer_rappels()

    # On crée une boucle qui, pour chaque tuple retourné par SQLite : 
    # Déballe le tuple de données rappel (3 valeurs) et assigne chaque valeur à une variable pour chaque itération
    for utilisateur_id, fuseau, heure in donnees_rappels:
        # Calcule l'heure actuelle dans ce fuseau (fuseau est sous format texte mais ZoneInfo est capable d'interpréter cela)
        heure_locale = datetime.now(ZoneInfo(fuseau))
        # La transforme en format 24h (strftime transforme un objet temporel en texte, ici dans le format 24h)
        heure_locale_texte = heure_locale.strftime("%H:%M")
        # Calcule la date actuelle dans le fuseau de chaque utilisateur
        date_locale_texte = heure_locale.strftime("%Y-%m-%d")
        # Si heure_locale_texte (heure actuelle dans le fuseau utilisateur) est égale à l'heure dans l'itération (heure prévue pour ce rappel) :
        if heure_locale_texte == heure:
            # Créer un dictionnaire rappel avec identifiant, date et heure
            rappel = {
                "identifiant" : utilisateur_id, 
                "date" : date_locale_texte,
                "heure" : heure_locale_texte
            }
            # Ajouter à rappels_a_envoyer le dictionnaire représentant le rappel dû maintenant
            rappels_a_envoyer.append(rappel) 

    # print de vérification :
    print (rappels_a_envoyer)
# Stocker la liste de dictionnaires
    return(rappels_a_envoyer)


# Créer le pool de messages aléatoires à afficher après les mentions
messages = [
    "Take your meds or I'll take your heads !",
    "Did you take your meds yet ? DID YOU REALLY ?",
    "Meds time ! Take them with water rather than soda !",
    "It's medication time ! Don't forget to click the button when you're done !",
    "FREEZE ! It's meds time !",
    "I know APs suck but you should take them regardless !",
    "Hey ! Don't forget to take your meds !",
    "Meds are bitter but taking them is better !",
    "Quick ! Meds ! HURRY !",
    "Meds time, meds time !",
    "Remember : if you take your meds, you get a cookie !",
    "Medication time ! Don't forget !",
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
        message_final = f"{message_choisi}\n {message}"  

        return(message_final)

# Créer une fonction qui construit un message de double rappel 
def construire_message_double_rappel(doubles_rappels):

    # Créer une variable vide pour pouvoir la remplir ensuite par le message complet
    message_double_rappel = ""

    # On vérifie que la liste doubles_rappels n'est pas vide
    if doubles_rappels :

        # Pour chaque ID de chaque dictionnaire dans doubles_rappels, ajouter au message l'identifiant.
        for rappel in doubles_rappels:
            identifiant = rappel["utilisateur_id"]
            message_double_rappel += f"<@{identifiant}>, you asked for a double reminder. Did you take your meds an hour ago ?" 

        return(message_double_rappel)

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
def enregistrer_rappel(utilisateur_id, date, heure, message_id):
    curseur.execute("""
        INSERT INTO historique_rappels (utilisateur_id, date, heure, message_id)
        VALUES (?, ?, ?, ?)
        """,
        (utilisateur_id, date, heure, message_id)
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

# On crée une fonction qui sélectionne dans l'historique les dates antérieures à avant hier selon le fuseau de chaque utilisateur, puis les supprime
def nettoyer_historique():    
    # On sélectionne tous les ID utilisateurs et les fuseaux dans la table utilisateur
    curseur.execute("""
        SELECT utilisateur_id, fuseau FROM utilisateurs
        """
    )
    # On enregistre ces fuseaux dans une variable, qui contient donc une liste de tuples
    id_et_fuseaux = curseur.fetchall()
    # Puis, pour chaque utilisateur :
    for utilisateur_id, fuseau in id_et_fuseaux:
        # Calculer son avant-hier selon la date d'aujourd'hui et son fuseau
        # Déterminer aujourd'hui selon le fuseau de l'utilisateur
        # Pas la peine de transformer fuseau en objet temporel car ZoneInfo sait lire le texte et le comprendre
        aujourdhui = datetime.now(ZoneInfo(fuseau))
        # Puis calculer avant hier à partir d'aujourd'hui (toujours selon le fuseau)
        avant_hier = aujourdhui - timedelta(days = 2)
        # Puis transformer avant_hier en texte via strftime :
        avant_hier_texte = avant_hier.strftime("%Y-%m-%d")
        # Puis, toujours pour chaque utilisateur, afficher avant-hier :
        print(f"{utilisateur_id} {fuseau} -> avant-hier : {avant_hier_texte}")
        # Pour chaque utilisateur, supprimer l'historique des dates antérieures à avant-hier
        curseur.execute("""
            DELETE FROM historique_rappels
            WHERE utilisateur_id = ?
            AND date < ?
            """,
            (utilisateur_id, avant_hier_texte)
        )
        print(f"Historique de l'utilisateur {utilisateur_id} supprimé pour les dates avant {avant_hier_texte}.")
    connexion.commit()


# Créer une fonction qui permet de vérifier qu'un utilisateur donné remplit les conditions pour appuyer sur le bouton et recevoir un cookie
# C'est à dire : si le rappel existe pour cet utilisateur et que le bouton n'a pas encore été cliqué :
# alors lorsque le bouton est cliqué, il n'est plus cliquable et l'utilisateur gagne un cookie.
def confirmer_rappel(utilisateur_id, date, heure):
    # On vérifie l'état du bouton (0 ou 1) lié au rappel spécifique :
    # si la ligne avec la combinaison précise date x heure n'existe pas, la valeur renvoyée sera None 
    # (à ne pas confondre avec Null, qui est impossible de par l'initialisation)
    curseur.execute("""
        SELECT bouton
        FROM historique_rappels
        WHERE utilisateur_id = ?
        AND date = ?
        AND heure = ?
        """,
        (utilisateur_id, date, heure))
    etat_bouton = curseur.fetchone()
    # S'il n'existe aucune ligne correspondant à la combinaison identifiant_id x date x heure, fetchone renvoie None
    if etat_bouton is None:
        print("Erreur : le rappel indiqué n'existe pas")
        return False
    # Si etat_bouton n'est pas None, c'est un tuple à un seul élément, cet élément valant soit 0 (pas cliqué), soit 1 (cliqué).
    # On a deux possibilités de syntaxe :
    # Si la première valeur du tuple etat_bouton, c'est à dire [0], est égale à 0
    if etat_bouton[0] == 0:
    # Ou bien
    # Si etat_bouton est un tuple avec une seule valeur égale à 0
    # if etat_bouton == (0,)

    # On veut que les deux opérations "cliquer bouton" et "donner cookie" réussissent. 
    # Il faut donc vérifier (TRY) le commit s'exécute après que UPDATE boutou et UPDATE cookies aient réussi.
    # Si une erreur se produit à un moment, le bloc s'interrompt, on revient avant l'opération avec ROLLBACK pour éviter que, par exemple, bouton soit modifié mais pas cookies
    # et on passera dans EXCEPT.
        try:
            print("Pour ce rappel, le bouton n'a pas encore été cliqué")
            curseur.execute("""
                UPDATE historique_rappels
                SET bouton = ? 
                WHERE utilisateur_id = ?
                AND date = ?
                AND heure = ?
                AND bouton = 0
                """,
                (1, utilisateur_id, date, heure)
            )
            # On veut vérifier que le bouton a bien été cliqué 
            # = que bouton est passé de 0 à 1 
            # = qu'une ligne de la table a été modifiée
            # curseur.rowcount donne le nombre de lignes ayant été modifiées
            # Si ce nombre est égal à 0 = qu'aucune ligne n'a été modifiée par UPDATE, donc qu'au moment de l'UPDATE, bouton != 0 
            # on arrête la fonction (return False)
            nombre_lignes = curseur.rowcount
            if nombre_lignes == 0:
                return False
            curseur.execute("""
                UPDATE utilisateurs
                SET cookies = cookies + 1
                WHERE utilisateur_id = ?
                """,
                (utilisateur_id,)
            )
            connexion.commit()
            return True
        except sqlite3.Error as erreur:
            print("Erreur SQLite :", erreur)
            connexion.rollback()
            return False
    if etat_bouton[0] == 1:
        print("Pour ce rappel, le bouton a déjà été cliqué")
        return False


# Créer une fonction pour récupérer les cookies d'un utilisateur donné
def recuperer_cookies(utilisateur_id):
    curseur.execute("""
    SELECT cookies
    FROM utilisateurs
    WHERE utilisateur_id = ?
    """,
    (utilisateur_id,)
)
    cookies = curseur.fetchone()
    if cookies is None:
        print("Utilisateur inexistant")
        return None
    valeur_cookies = cookies[0]
    return valeur_cookies


# Créer une fonction qui permet de récupérer les colonnes date, heure et bouton d'un utilisateur dans historique_rappels
def recuperer_historique(utilisateur_id):
    # Récupérer le fuseau de l'utilisateur :
    curseur.execute("""
        SELECT fuseau
        FROM utilisateurs
        WHERE utilisateur_id = ?
        """,
        (utilisateur_id,))
    fuseau = curseur.fetchone()
    if fuseau is None:
        print("Erreur : cet utilisateur semble ne pas posséder de fuseau")
        return None
    fuseau_texte = fuseau[0]
    print(fuseau_texte)
    # ORDER BY permet d'ordonner les données selon une ou plusieurs colonnes, de façon ascendante (ASC) ou descendante (DESC)
    curseur.execute("""
        SELECT date, heure, bouton
        FROM historique_rappels
        WHERE utilisateur_id = ?
        ORDER BY date DESC, heure DESC
        """,
        (utilisateur_id,)
    )
    colonnes_historique = curseur.fetchall()
    print(colonnes_historique)
    # Avec le fuseau qu'on a extrait au début de la fonction, on calcule aujourd'hui, hier et avant hier dans le fuseau de l'utilisateur
    aujourdhui = datetime.now(ZoneInfo(fuseau_texte))
    hier = aujourdhui - timedelta(days = 1)
    avant_hier = aujourdhui - timedelta(days = 2)
    # Puis transformer en texte via strftime :
    aujourdhui_texte = aujourdhui.strftime("%Y-%m-%d")
    hier_texte = hier.strftime("%Y-%m-%d")
    avant_hier_texte = avant_hier.strftime("%Y-%m-%d")

    # Créer une liste vide pour y conserver la date relative, l'heure et le statut du bouton pour chaque rappel de l'utilisateur
    historique_formate = []

    # Pour chaque rappel dans l'historique de l'utilisateur, afficher les valeurs de chaque colonne :
    for date, heure, bouton in colonnes_historique:
        # Attention : juste au-dessus, le tuple a été déballé, donc bouton n'est plus un tuple !
        # donc on ne marque pas if bouton == (1,):
        if bouton == 1:
            statut = "Confirmed"
        else:
            statut = "Unconfirmed"
        # Transformer date en aujourd'hui, hier ou avant-hier 
        if date == aujourdhui_texte:
            jour = "Today"
        elif date == hier_texte:
            jour = "Yesterday"
        elif date == avant_hier_texte:
            jour = "Day Before Yesterday"
        else:
            jour = date
        rappel_formate = {
            "jour" : jour,
            "heure" : heure,
            "statut" : statut
        }
        historique_formate.append(rappel_formate)
        print(f"{jour} | Time : {heure} | Status : {statut}")
    return historique_formate


# On crée une fonction qui permet de déterminer si une heure s'est écoulée depuis le dernier message de rappel pour un utilisateur donné
def verifier_doubles_rappels():
    # On commence par JOIN nos tables utilisateurs et historique_rappels pour récupérer ce qu'il nous faut pour calculer l'heure dans le fuseau de l'utilisateur
    # Avec les conditions que l'utilisateur souhaite recevoir un double rappel, il n'a pas cliqué sur le bouton au dernier message, et on ne lui a pas encore envoyé de message de double rappel
    curseur.execute("""
        SELECT utilisateurs.utilisateur_id, fuseau, date, heure
        FROM utilisateurs
        JOIN historique_rappels
        ON utilisateurs.utilisateur_id = historique_rappels.utilisateur_id
        WHERE double_rappel = 1
        AND bouton = 0
        AND message_id_double_rappel IS NULL
        """)
    # On récupère les informations
    infos_heure = curseur.fetchall()
    # On crée une liste vide pour pouvoir la remplir des dictionnaires des doubles rappels
    doubles_rappels = []
    # On boucle sur chaque tuple et on déballe les informations qu'il nous faut
    for utilisateur_id, fuseau, date, heure in infos_heure:
        # date et heure ayant été déballés, ce sont maintenant des str. On utilise une f string pour les réunir en un seul str
        date_et_heure = f"{date} {heure}"
        # puis on transforme ce str en objet temporel
        moment_rappel = datetime.strptime(date_et_heure, "%Y-%m-%d %H:%M")
        # enfin, avec .replace, dans l'objet temporel, indique que le fuseau est le fuseau de l'utilisateur
        # (S'il y avait déjà eu un fuseau dans cet objet temporel, il aurait été remplacé par celui de l'utilisateur)
        moment_rappel = moment_rappel.replace(tzinfo=ZoneInfo(fuseau))
        # On récupère le moment actuel dans le fuseau de l'utilisateur
        maintenant = datetime.now(ZoneInfo(fuseau))
        # Et on calcule l'objet timedelta avec une soustraction
        temps_ecoule = maintenant - moment_rappel
        # Et on vérifie la condition que le temps écoulé soit supérieur ou égal à 1 heure
        if temps_ecoule >= timedelta(hours=1):
            # On crée un dictionnaire contenant l'utilisateur_id, la date et l'heure
            infos_double_rappel = {
                "utilisateur_id" : utilisateur_id,
                "date" : date,
                "heure" : heure
            }
            # Et on ajoute ce dictionnaire à notre liste vide
            doubles_rappels.append(infos_double_rappel)
        # Print de vérification
    print(doubles_rappels)
    return doubles_rappels

# Créer une fonction qui permet de récupérer tous les rappels d'un utilisateur dans une liste de tuples
def recuperer_rappels_utilisateur(utilisateur_id):
    curseur.execute("""
        SELECT heure
        FROM rappels
        WHERE utilisateur_id = ?
        """,
        (utilisateur_id,)
    )
    rappels = curseur.fetchall()
    return rappels

# FONCTIONS CRUD


def ajouter_utilisateur(utilisateur_id, fuseau):
    # Regarder si utilisateur_id est déjà dans la table
    curseur.execute("""
            SELECT 1
            FROM utilisateurs
            WHERE utilisateur_id = ?
            """,
            (utilisateur_id,)
    )

    # Récupérer la valeur de la vérification (None si l'utilisateur n'est pas déjà dans la table, "1," s'il y est)
    nouvel_utilisateur = curseur.fetchone()

    # Si le nouvel utilisateur existe déjà
    if nouvel_utilisateur is not None:
        # Arrêter la fonction et return False
        return False
    # Comme return arrête automatiquement la fonction, pas besoin de else : juste une identation plus à gauche et la fonction continue
    # Donc ici on ajoute à la table le nouvel utilisateur et son fuseau
    curseur.execute("""
        INSERT INTO utilisateurs (utilisateur_id, fuseau)
        VALUES (?, ?)
        """,
        (utilisateur_id, fuseau)
    )

    connexion.commit()
    print(f"Utilisateur @{utilisateur_id} ajouté")
    return True



# Créer une fonction qui permet d'ajouter un rappel dans la table rappels
def ajouter_rappel(utilisateur_id, heure):
    # Regarder si utilisateur_id est déjà dans la table utilisateurs
    curseur.execute("""
            SELECT 1
            FROM utilisateurs
            WHERE utilisateur_id = ?
            """,
            (utilisateur_id,)
    )

    # Récupérer la valeur de la vérification (None si l'utilisateur n'est pas déjà dans la table, "1," s'il y est)
    utilisateur_existant = curseur.fetchone()

# Regarder si heure est déjà dans la table rappels
    curseur.execute("""
            SELECT 1
            FROM rappels
            WHERE heure = ?
            AND utilisateur_id = ?
            """,
            (heure, utilisateur_id)
    )

# Récupérer la valeur de la vérification (None si l'heure n'est pas déjà dans la table, "1," si elle y est)
    nouvelle_heure = curseur.fetchone()

    # Si l'utilisateur n'existe pas
    if utilisateur_existant is None:
        # Arrêter la fonction et return False
        return False
    # Comme return arrête automatiquement la fonction, pas besoin de else : juste une identation plus à gauche et la fonction continue
    if nouvelle_heure is not None:
        # Arrêter la fonction et return False
        return False
    # Donc ici on ajoute à la table la nouvelle heure
    curseur.execute("""
        INSERT INTO rappels (utilisateur_id, heure)
        VALUES (?, ?)
        """,
        (utilisateur_id, heure)
    )

    connexion.commit()
    print(f"Rappel ajouté à {heure}")
    return True



# On crée une fonction qui permet de modifier un fuseau dans la table utilisateurs
def modifier_fuseau(utilisateur_id, nouveau_fuseau):
    # D'abord on vérifie que l'utilisateur existe :
    curseur.execute("""
            SELECT 1
            FROM utilisateurs
            WHERE utilisateur_id = ?
        """,
        (utilisateur_id,)
        )
    
    resultat = curseur.fetchone()

    # Si l'utilisateur n'existe pas, on arrête la fonction avec return
    if resultat is None:
        return False
    # Si l'utilisateur existe, la fonction continue et on vérifie le fuseau actuel
    curseur.execute("""
        SELECT fuseau
        FROM utilisateurs
        WHERE utilisateur_id = ?
        """,
        (utilisateur_id,)
    )

    fuseau_actuel = curseur.fetchone()
    print(fuseau_actuel)

    # Puis on modifie le fuseau dans utilisateurs 
    curseur.execute("""
        UPDATE utilisateurs
        SET fuseau = ?
        WHERE utilisateur_id = ?
    """,
    (nouveau_fuseau, utilisateur_id)
    )
    connexion.commit()

    # Et on vérifie le nouveau fuseau
    curseur.execute("""
        SELECT fuseau
        FROM utilisateurs
        WHERE utilisateur_id = ?
        """,
        (utilisateur_id,)
    )

    fuseau_apres_modification = curseur.fetchone()
    print(f"Fuseau modifié de {fuseau_actuel} à {fuseau_apres_modification}")
    
    return True



# Créer une fonction qui permet de supprimer un utilisateur (et ses rappels grâce à ON DELETE CASCADE plus haut)
def supprimer_utilisateur(utilisateur_id):
    # D'abord on vérifie que l'utilisateur existe :
    curseur.execute("""
            SELECT 1
            FROM utilisateurs
            WHERE utilisateur_id = ?
         """,
        (utilisateur_id,)
        )
        
    resultat = curseur.fetchone()

    # Si l'utilisateur n'existe pas, on arrête la fonction avec return
    if resultat is None:
        print("Utilisateur inexistant")
        return False
    # Si l'utilisateur existe, la fonction continue et on supprime l'utilisateur de la table utilisateurs
    curseur.execute("""
        DELETE FROM utilisateurs
        WHERE utilisateur_id = ?
        """,
        (utilisateur_id,)
    )
    print(f"{utilisateur_id} supprimé")
    connexion.commit()
    return True



# Créer une fonction qui permet de remplacer un rappel existant par un autre qui n'existe pas déjà pour un utilisateur donné
def modifier_rappel(utilisateur_id, ancienne_heure_rappel, nouvelle_heure_rappel):
    # Vérifier que l'heure que l'on souhaite remplacer existe
    curseur.execute("""
        SELECT 1
        FROM rappels
        WHERE utilisateur_id= ?
        AND heure = ?
        """,
        (utilisateur_id, ancienne_heure_rappel))

    resultat = curseur.fetchone()

    if resultat is None:
        print(f"Aucun rappel déjà existant à cette heure : {ancienne_heure_rappel}")
        return False
    # Vérifier que l'heure par laquelle on souhaite remplacer ancienne_heure_rappel n'existe pas déjà
    curseur.execute("""
        SELECT 1
        FROM rappels
        WHERE utilisateur_id= ?
        AND heure = ?
        """,
        (utilisateur_id, nouvelle_heure_rappel))

    resultat = curseur.fetchone()

    if resultat is not None:
        print(f"Il existe déjà un rappel à cette heure : {nouvelle_heure_rappel}")
        return False

    # Remplacer dans la table rappels l'heure ancienne par l'heure nouvelle
    curseur.execute("""
        UPDATE rappels
        SET heure = ?
        WHERE utilisateur_id = ?
        AND heure = ?
        """,
        (nouvelle_heure_rappel, utilisateur_id, ancienne_heure_rappel)
        )
    connexion.commit()

    print(f"Rappel modifié de {ancienne_heure_rappel} à {nouvelle_heure_rappel}")

    return True



# Créer une fonction qui permet de supprimer un rappel existant
def supprimer_rappel(utilisateur_id, heure):
    # Vérifier que l'heure que l'on souhaite supprimer existe
    curseur.execute("""
        SELECT 1
        FROM rappels
        WHERE utilisateur_id= ?
        AND heure = ?
        """,
        (utilisateur_id, heure))

    resultat = curseur.fetchone()

    if resultat is None:
        print(f"Aucun rappel déjà existant à cette heure : {heure}")
        return False
    
    # Supprimer dans la table rappels l'heure de rappel
    curseur.execute("""
        DELETE FROM rappels
        WHERE utilisateur_id = ?
        AND heure = ?
        """,
        (utilisateur_id, heure)
        )
    connexion.commit()
    print (f"Rappel à {heure} supprimé")

    return True


# TEST

# Vide pour l'instant

# COMMANDES DISCORD

# Commande Discord d'activation/désactivation des doubles rappels
@tree.command(name="double_reminder")
async def double_reminder(interaction: discord.Interaction):
    message_enable_disable = "Double reminder settings:"
    vue_double_rappel = VueDoubleRappel()
    await interaction.response.send_message(message_enable_disable, view=vue_double_rappel)

# Commande Discord d'inscription d'utilisateur
@tree.command(name="register")
async def register(interaction: discord.Interaction, 
                   timezone: str
                    ):
    utilisateur_id = interaction.user.id
    # Vérifier que le fuseau que l'utilisateur a entré est au bon format
    try:
        ZoneInfo(timezone)
    # Si ce que l'utilisateur a entré n'est pas un fuseau :
    except ZoneInfoNotFoundError:
        await interaction.response.send_message(
        f"Error : the timezone you entered : {timezone}, is not valid. Please enter your timezone in the xxx/yyy format (https://innovicat.com/fr/tools/time/timezone-converter/)",
            ephemeral=True)
        return None
    # On lance la fonction d'ajout de l'ID et du fuseau dans la table utilisateurs
    inscription = ajouter_utilisateur(utilisateur_id, timezone)
    # Si la fonction réussit (return True)
    if inscription:
        # Envoyer un message de confirmation sur Discord
        await interaction.response.send_message(
        f"You have been added as a Medication Bot user, with the {timezone} timezone !",
            ephemeral=True)
    else:
        await interaction.response.send_message(
        "Error in adding you as a user. Are you sure you're not already registered ? If not, please tell Maya",
            ephemeral=True)

# Commande Discord d'ajout de rappel
@tree.command(name="add_reminder")
async def add_reminder(
    interaction: discord.Interaction,
    hour: str
):
    utilisateur_id = interaction.user.id
    heure = convertir_heure(hour)
    if heure is None:
        await interaction.response.send_message(
            "Error in adding a reminder. Please make sure you type the hour in the (example) 06:30 AM OR 11:00 PM (AM/PM included in what you type, with a space after the hour) OR 20:30 format",
                ephemeral=True)
        return None
    resultat = ajouter_rappel(utilisateur_id, heure)
    if resultat:
        await interaction.response.send_message(
            f"A reminder has been added for you at {hour} ! You will receive a reminder at this time everyday.",
                ephemeral=True)
    else:
        await interaction.response.send_message(
            "Error : please make sure you have registered your timezone with /register before setting a reminder. It is also possible this reminder already exists for you.",
                ephemeral=True)


# Commande Discord de suppression de rappel
@tree.command(name="delete_reminder")
async def delete_reminder(
    interaction: discord.Interaction,
    hour: str
):
    utilisateur_id = interaction.user.id
    heure = convertir_heure(hour)
    if heure is None:
        await interaction.response.send_message(
            "Error in deleting a reminder. Please make sure you type the hour in the (example) 06:30 AM OR 11:00 PM (AM/PM included in what you type, with a space after the hour) OR 20:30 format",
                ephemeral=True)
        return None
    resultat = supprimer_rappel(utilisateur_id, heure)
    if resultat:
        await interaction.response.send_message(
            f"Your {hour} reminder has been deleted.",
                ephemeral=True)
    else:
        await interaction.response.send_message(
            "Error : please make sure you have registered your timezone with /register before deleting a reminder. It is also possible this reminder doesn't exist or has already been deleted.",
                ephemeral=True)


# Commande Discord de remplacement de rappel
@tree.command(name="edit_reminder")
async def edit_reminder(
    interaction: discord.Interaction,
    previous_hour: str,
    new_hour: str
):
    utilisateur_id = interaction.user.id
    ancienne_heure = convertir_heure(previous_hour)
    nouvelle_heure = convertir_heure(new_hour)
    if ancienne_heure is None or nouvelle_heure is None:
        await interaction.response.send_message(
            "Error in modifying a reminder. Please make sure you type the hours in the (example) 06:30 AM OR 11:00 PM (AM/PM included in what you type, with a space after the hour) OR 20:30 format",
                ephemeral=True)
        return None
    resultat = modifier_rappel(utilisateur_id, ancienne_heure, nouvelle_heure)
    if resultat:
        await interaction.response.send_message(
            f"Your {previous_hour} reminder has been replaced by a {new_hour} reminder. You will receive a reminder everyday at {new_hour}.",
                ephemeral=True)
    else:
        await interaction.response.send_message(
            "Error : please make sure you have registered your timezone with /register before modifying a reminder. It is also possible the reminder you're trying to modify doesn't exist or has already been modified.",
                ephemeral=True)


# Commande Discord de remplacement de fuseau
@tree.command(name="edit_timezone")
async def edit_timezone(
    interaction: discord.Interaction,
    new_timezone: str
):
    utilisateur_id = interaction.user.id
    # Vérifier que le nouveau fuseau que l'utilisateur a entré est au bon format
    try:
        ZoneInfo(new_timezone)
    # Si ce que l'utilisateur a entré n'est pas un fuseau :
    except ZoneInfoNotFoundError:
        await interaction.response.send_message(
        f"Error : the timezone you entered : {new_timezone}, is not valid. Please enter your timezone in the xxx/yyy format (https://innovicat.com/fr/tools/time/timezone-converter/)",
            ephemeral=True)
        return None
    resultat = modifier_fuseau(utilisateur_id, new_timezone)
    if resultat:
        await interaction.response.send_message(
            f"Your timezone has been changed to {new_timezone}.",
                ephemeral=True)
    else:
        await interaction.response.send_message(
            "Error in modifying your timezone : please make sure you're registered as a Medication Bot user with /register",
                ephemeral=True)


# Commande Discord de suppression d'utilisateur
@tree.command(name="unregister")
async def unregister(
    interaction: discord.Interaction,
):
    utilisateur_id = interaction.user.id
    resultat = supprimer_utilisateur(utilisateur_id)
    if resultat:
        await interaction.response.send_message(
            f"You have been unregistered as a Medication Bot user. All your reminders and reminder history have been deleted.",
                ephemeral=True)
    else:
        await interaction.response.send_message(
            "Error : please make sure you have registered your timezone with /register before unregistering.",
                ephemeral=True)


# Commande Discord d'affichage des rappels
@tree.command(name="list_reminders")
async def list_reminders(
    interaction: discord.Interaction,
):
    utilisateur_id = interaction.user.id
    resultat = recuperer_rappels_utilisateur(utilisateur_id)
    if resultat:
        message = "You currently have reminders scheduled for : \n"

        for (heure,) in resultat: 
            message += f"- {heure}\n"

        await interaction.response.send_message(
            message,
                ephemeral=True)
        
    else:

        await interaction.response.send_message(
                f"You currently have no reminders scheduled. Use /add_reminder to create a reminder. Don't forget to /register first !",
                    ephemeral=True)


# Commande Discord pour afficher les cookies
@tree.command(name="cookies")
async def cookies(
    interaction: discord.Interaction,
):
    utilisateur_id = interaction.user.id
    resultat = recuperer_cookies(utilisateur_id)
    if resultat is not None:
        await interaction.response.send_message(
            f"You currently have {resultat} cookies !",
                ephemeral=True)
    else:
        await interaction.response.send_message(
            "You seem to be unregistered as a Medication Bot user. Before viewing your cookies, please use /register and input your timezone.",
                ephemeral=True)


# Commande Discord pour afficher l'historique
@tree.command(name="history")
async def history(
    interaction: discord.Interaction,
):
    utilisateur_id = interaction.user.id
    resultat = recuperer_historique(utilisateur_id)
    if resultat:
        message = "Here is your reminders history : \n"

        for donnee in resultat: 
            jour = donnee["jour"]
            heure = donnee["heure"]
            statut = donnee["statut"]
            message += f"- {jour} | {heure} | {statut}\n"

        await interaction.response.send_message(
            message,
                ephemeral=True)
        
    else:

        await interaction.response.send_message(
                f"You currently have no reminders history.",
                    ephemeral=True)


# Commande Discord d'affichage des commandes
@tree.command(name="help")
async def help(
    interaction: discord.Interaction,
):
    message_help = """
    After registering yourself as a user by inputing your timezone in /register, use /add_reminder to create a daily reminder at the specified time. When the reminder pops up, click the "I took my meds !" button to signal the bot your took your meds, and get a cookie.
    
    ***List of commands*** :
    **/register** : input your timezone (IANA format) to get access to the bot functions 
    **/add_reminder** : indicate the hour at which you'd like to get a reminder. You can have several reminders active at the same time. 
    **/delete_reminder** : indicate the hour of the reminder you'd like to delete. Reminder must exist to be deleted. 
    **/edit_reminder** : indicate the hour of the reminder you'd like to modify, and the new hour you'd like to assign to it. Reminder must exist to be modified. 
    **/edit_timezone** : indicate your new timezone and it will be updated 
    **/list_reminders** : shows you which reminders are currently active 
    **/history** : shows you which reminders have been sent to you since the day before yesterday, and whether or not you clicked the button 
    **/cookies** : every time you click the button, you win a cookie. Use this command to see how many cookies you have ! 
    **/double_reminder** : choose whether or not the bot should send you another reminder an hour after the last one if you didn't click the button. Disabled by default. 
    **/unregister** : delete your Medication Bot user profile, all your reminders, cookies, and history"
    **/help** : summarizes the bot's basics and lists all the bot's commands
    """
    await interaction.response.send_message(
                    message_help,
                        ephemeral=False)

# TÂCHES DISCORD

# Créer une fonction asynchrone qui vérifie les rappels toutes les 60 secondes
# @ est un "décorateur" qui modifie le comportement de la fonction placée juste en dessous.
@tasks.loop(seconds=60)
async def boucle_rappels():
    print("Vérification des rappels")
    # Appeler la fonction verifier_rappels de utilisateurs, et la stocker dans notre fameuse liste au préalable vide
    rappels_a_envoyer = verifier_rappels()

    # Créer une liste vide pour la remplir ensuite avec les dictionnaires de rappels n'ayant pas été déjà envoyés aujourd'hui
    rappels_nouveaux = []

    # Pour chaque dictionnaire ID/Date/Heure dans rappels_a_envoyer
    for rappel in rappels_a_envoyer:
        # Extraire les informations dans le dictionnaire rappel dans des variables plus courtes à écrire
        identifiant = rappel["identifiant"]
        date = rappel["date"]
        heure = rappel["heure"]

        # Vérifier dans la table historique si le rappel existe
        deja_envoye = rappel_deja_envoye(
            identifiant,
            date,
            heure
        )

        # Si SQLite ne contient aucune ligne correspondant à cet utilisateur + date + heure,
        #, ça veut dire que le rappel n'est pas dans la table historique donc qu'il n'a pas encore été envoyé,
        # donc on ajoute ce rappel à la liste rappels_nouveaux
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

            # Créer une instance de VueRappel
            vue_rappel = VueRappel()
            
            # On exécute la fonction Discord d'envoi de message, et comme on a besoin de l'ID du message envoyé, on enregistre
            # le résultat de la fonction dans la variable message_envoye, résultat qui contient toutes les infos d'un message. 
            # Une fois que la fonction a été exécutée, on récupère l'ID du message depuis message_envoye.

            # On a deux paramètres : message, et un paramètre de type view qui appelle l'objet Discord personnalisé défini au début du programme

            # On utilise await dans une tâche asynchrone car communiquer avec le serveur ne prend pas un temps t = 0, 
            # et on veut que le reste des autres tâches puisse continuer de tourner malgré cette attente
            message_envoye = await salon.send(message, view=vue_rappel)
            # On enregistre le contenu du message dans le self de vue.rappel
            vue_rappel.message_envoye = message_envoye
            message_id = message_envoye.id
            # Pour chaque dictionnaire de rappel dans rappels_nouveaux
            for rappel in rappels_nouveaux:
                # Extraire les informations du dictionnaire rappel dans des variables plus courtes
                identifiant = rappel["identifiant"]
                date = rappel["date"]
                heure = rappel["heure"]

                # Appeler la fonction pour enregistrer le nouveau rappel dans la table historique
                enregistrer_rappel(
                    identifiant,
                    date,
                    heure,
                    message_id
                )  
                curseur.execute("""
                    SELECT utilisateur_id, date, heure, message_id
                    FROM historique_rappels
                    WHERE utilisateur_id = ?
                    AND date = ?
                    AND heure = ?
                    """,
                    (identifiant, date, heure)
                )
                info_message = curseur.fetchone()
                print(info_message)
        else:
            print("Erreur : salon introuvable dans le cache")
        
        
# Créer une fonction asynchrone qui vérifie les doubles rappels toutes les 60 secondes
@tasks.loop(seconds=60)
async def boucle_doubles_rappels():
    print("Vérification des doubles rappels")
    # Appeler la fonction verifier_doubles_rappels de utilisateurs, et la stocker dans une liste au préalable vide
    doubles_rappels = verifier_doubles_rappels()

    if doubles_rappels:
        # construire notre message de double rappel avec ping
        double_message = construire_message_double_rappel(doubles_rappels)
        # Déterminer le salon dans lequel il faut afficher le message construit et l'enregistrer dans une variable (objet)
        salon = client.get_channel(salon_id)
        # Si le salon a bien été trouvé dans le cache Discord :
        if salon is not None:

            # Créer une instance de VueRappel
            vue_rappel = VueRappel()
            
            # On exécute la fonction Discord d'envoi de message, et comme on a besoin de l'ID du message envoyé, on enregistre
            # le résultat de la fonction dans la variable message_envoye, résultat qui contient toutes les infos d'un message. 
            # Une fois que la fonction a été exécutée, on récupère l'ID du message depuis message_envoye.

            # On a deux paramètres : message, et un paramètre de type view qui appelle l'objet Discord personnalisé défini au début du programme

            # On utilise await dans une tâche asynchrone car communiquer avec le serveur ne prend pas un temps t = 0, 
            # et on veut que le reste des autres tâches puisse continuer de tourner malgré cette attente
            message_envoye = await salon.send(double_message, view=vue_rappel)
            # On enregistre le contenu du message dans le self de vue.rappel
            vue_rappel.message_envoye = message_envoye
            message_id_double_rappel = message_envoye.id
            # Pour chaque dictionnaire de rappel dans rappels_nouveaux
            for rappel in doubles_rappels:
                # Extraire les informations du dictionnaire rappel dans des variables plus courtes
                identifiant = rappel["utilisateur_id"]
                date = rappel["date"]
                heure = rappel["heure"]

                curseur.execute("""
                    UPDATE historique_rappels
                    SET message_id_double_rappel = ?
                    WHERE utilisateur_id = ?
                    AND date = ?
                    AND heure = ?
                    """,
                    (message_id_double_rappel, identifiant, date, heure)
                )

            connexion.commit()

            curseur.execute("""
            SELECT utilisateur_id, date, heure, message_id_double_rappel
            FROM historique_rappels
            WHERE utilisateur_id = ?
            AND date = ?
            AND heure = ?
            """,
            (identifiant, date, heure)
        )

            verification = curseur.fetchone()
            print("Double rappel enregistré :", verification)

        else:
            print("Erreur : salon introuvable dans le cache")
 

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

# Créer une fonction asynchrone qui, toutes les 24h, supprime de l'historique toutes les entrées
# avec des dates antérieures à avant-hier.
@tasks.loop(hours=1)
async def boucle_nettoyage():
    nettoyer_historique()
    print("Nettoyage de l'historique effectué")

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

    # En cas de déco/reco, vérifier que la boucle boucle_doubles_rappels n'est pas déjà lancée :
    if not boucle_doubles_rappels.is_running():
        # si c'est bien le cas, lancer la fonction asynchrone boucle_doubles_rappels
        boucle_doubles_rappels.start()
    
    # En cas de déco/reco, vérifier que la boucle boucle_nettoyage n'est pas déjà lancée :
    if not boucle_nettoyage.is_running():
        # si c'est bien le cas, lancer la fonction asynchrone boucle_rappels
        boucle_nettoyage.start()

    # Activer les fonctionnalités de commandes Discord
    commandes = await tree.sync()
    print(f"{len(commandes)} commande(s) synchronisée(s)")


# LANCEMENT DU BOT

# Lancer le bot Discord grâce au token. 
client.run(token) # NE RIEN METTRE APRES CETTE LIGNE -----------------------------------