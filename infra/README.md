# Docker Swarm

## Description du projet

__Ce projet sera constitué de deux sous-parties importantes :__
- Premièrement, un caller qui appellera cette infrastructure.
- Deuxièmement, Une infrastructure Swarm avec des workers.

Votre infrastructure devra pouvoir répondre à des résolutions de hash **MD5**.  
Si la charge de travail (monitorer) devient trop importante, des containers devront être créer. Et inversement.    
Il y aura donc des serveurs en écoute (scalabilité), un container capable de changer la scalabilité, et éventuellement une base de données capable de stocker les hash réussi (Redis ?).  

__Schéma de l'architecture docker swarm attendue :__

!["Schéma de l'architecture docker swarm"](/assets/schema.png)

Une petite appli (web ou desktop - en plus) capable d'envoyer des requètes (HTTP ou WebSocket) vers cette infra.   
Une petite interface utilisateur permettant de choisir des modes gentils, normals, agressifs (change l'envoie d'un hash aléatoire auto toutes les X secondes) est requise.  
Le plus, serait d'avoir le monitoring plus ou moins (5 - 10 secondes) de l'infrastructure (idem par HTTP ou WebSocket par exemple).  
Comment accède-t-on à Docker dans un container ? Avec cette image [(docker:dind)](https://hub.docker.com/_/docker) ou se connecter à la socket.  
L'esclave pour gagner du temps : [Docker hub](https://hub.docker.com/r/servuc/hash_extractor).  
L'ensemble des caractères est : [a -> z | A -> Z | 0-> 9]

__L'application doit permettre :__
- Envoyer des MD5 à la main pour le bruteforcer
- Envoyer des MD5 automatiquement (délais entre chaque envoi personnalisable - stepper)
- Visualiser le résultat d'un bruteforce
- Optionnel: Table des connaissances des hash déjà brisés

## Setup du projet

Etape 1 : on récupère son IP   
```bash
ip addr | grep inet
```
  
Etape 2 : On initialise le docker swarm (racine du projet)    
```bash
docker swarm init --advertise-addr 192.X.X.X
```

Etape 3 : On crée le réseau overlay manuellement  
```bash
docker network create --driver overlay swarm_net
```

Etape 4 : Construction des images  
```bash
docker compose build
```
  
Etape 5 : On déploie la stack (le nom définit le préfixe des services, il est modifiable)  
```bash
docker stack deploy -c docker-compose.yml DEZETREE_FLAMBARD_MD5_BRUTFORCE
```
  
Etape 6 : On s'assure que tout va bien  
```bash
docker service ls
```
  
Etape 7 : On regarde les logs du maître  
```bash
docker service logs -f DEZETREE_FLAMBARD_MD5_BRUTFORCE_infra
```
  
Etape 8 : Pour tout arrêter proprement  
```bash
docker stack rm DEZETREE_FLAMBARD_MD5_BRUTFORCE
```

## Commandes Websockets

crack MD5

Demande au système de décrypter un hash MD5 spécifique. Si le système est libre, le travail commence immédiatement. Si le système est occupé, le hash est ajouté à la file d'attente.  
Exemple :
```
crack 098f6bcd4621d373cade4e832627b4f6  
```
    Comportement Websocket en retour :
        - Si démarrage immédiat : Reçoit un JSON type "info" (Job démarré) puis un type "status" (Working).
        - Si mise en file : Reçoit un JSON type "info" (Job mis en file) puis un type "queue_update".
        - Si déjà en cache : Reçoit immédiatement un JSON type "result" avec la solution.

mode_light

    Description : Active la génération automatique de hashs aléatoires à une fréquence faible (toutes les 10 secondes).

    Exemple : mode_light

    Comportement Websocket en retour : Reçoit un JSON type "info" avec le message "mode_light active". Ensuite, des messages type "info" (Auto: généré) et "queue_update" arriveront périodiquement.

mode_medium

    Description : Active la génération automatique de hashs aléatoires à une fréquence moyenne (toutes les 5 secondes).

    Exemple : mode_medium

    Comportement Websocket en retour : Reçoit un JSON type "info" avec le message "mode_medium active".

mode_heavy

    Description : Active la génération automatique de hashs aléatoires à une fréquence élevée (toutes les 1 seconde). Ce mode remplit rapidement la file d'attente.

    Exemple : mode_heavy

    Comportement Websocket en retour : Reçoit un JSON type "info" avec le message "mode_heavy active".

stop_auto

    Description : Arrête la génération automatique de nouveaux hashs. Les travaux déjà dans la file d'attente continuent d'être traités jusqu'à épuisement.

    Exemple : stop_auto

    Comportement Websocket en retour : Reçoit un JSON type "info" avec le message "Mode Auto arrete".

stop_all

    Description : Arrêt d'urgence. Vide instantanément la file d'attente, arrête le travail en cours, stoppe les conteneurs workers et désactive le mode automatique.

    Exemple : stop_all

    Comportement Websocket en retour : Reçoit un JSON type "status" passant à "Inactive" et un JSON type "queue_update" avec une liste vide.