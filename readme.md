# Medication Reminder Bot

Permet de créer et gérer des rappels (ici dans le contexte d'une prise médicamenteuse quotidienne) pour des utilisateurs sur un serveur Discord.

Utilise une base de données SQLite pour conserver les utilisateurs, les rappels et leur historique. Cette base de données est stockée en dehors du container Docker dans lequel le bot est exécuté.

## Requirements

Git
Docker Desktop avec Docker Compose
Token du bot, transmis séparément et de manière sécurisée

## Installation

1. Cloner le repo GitHub puis se placer dans le dossier du projet :

git clone <URL_DU_REPOSITORY> 
cd MedicationBot

2. Dans le dossier racine, créer un fichier .env et y ajouter le token Discord :

DISCORD_TOKEN=<TOKEN>

Ne jamais ajouter le fichier .env au repo Git.

## Database

Le bot utilise une base SQLite nommée medication_bot.db, elle est montée dans le container à l'emplacement /app/medication_bot.db

Possibilité de placer une base medication_bot.db préexsistante à la racine du projet avant de lancer le bot.

La base de données est stockée sur la machine hôte et persiste si le container est arrêté, redémarré ou supprimé.

## Starting the bot

1er lancement ou reconstruction de l'image : 

docker compose up -d --build

-d lance le bot en arrière-plan
--build construit l'image à partir du Dockerfile

Par la suite : 

docker compose start

Le container utilise : 

restart: unless-stopped

Il redémarrera donc automatiquement avec Docker si la machine est redémarrée, sauf s'il a été volontairement arrêté.

## Stopping and restarting the bot

Arrêt : 

docker compose stop

Relancer :

docker compose start

Redémarrer :

docker compose restart

Vérification du statut : 

docker compose ps

Arrêt avec suppression du container Docker (ne supprime pas medication_bot.db) :

docker compose down

## Updating the bot

Récupérer la dernière version du code : 

git pull

Puis reconstruire l'image et relancer le bot : 

docker compose up -d --build

medication_bot.db n'est pas reconstruite avec l'image et ses données sont conservées.

## Troubleshooting

Statut du bot : 

docker compose ps

Afficher les logs : 

docker compose logs

Suivi des logs en temps réel (quitter avec Ctrl + C) : 

docker compose logs -f

Redémarrer le bot : 

docker compose restart

Reconstruire l'image : 

docker compose up -d --build