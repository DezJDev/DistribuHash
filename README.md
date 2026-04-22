# 🏗️ DistribuHash : MD5 Bruteforce sur Docker Swarm

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Docker](https://img.shields.io/badge/docker-swarm-blue.svg?logo=docker)
![Python](https://img.shields.io/badge/python-3.12-yellow.svg?logo=python)
![Angular](https://img.shields.io/badge/angular-18-red.svg?logo=angular)

## 📖 À propos du projet
**DistribuHash** est une démonstration de puissance de **calcul distribué auto-scalable**. L'objectif est de casser des hashs MD5 par force brute en utilisant la puissance combinée de plusieurs conteneurs répartis sur un cluster **Docker Swarm**.

L'intelligence du système réside dans son **Orchestrateur** : il surveille la file d'attente des hashs et demande dynamiquement au cluster de créer ou de supprimer des "Workers" (agents de calcul) afin d'optimiser le temps de traitement tout en gérant les ressources.

### 🌟 Points clés :
- **Scaling Automatique** : Augmentation du nombre de workers en fonction de la charge de travail détectée.
- **Architecture Répartie** : Séparation stricte entre l'interface utilisateur, le cerveau (orchestrateur) et les muscles (workers).
- **Temps Réel** : Communication bidirectionnelle via WebSockets pour un monitoring instantané du cluster.

---

## 🛰️ Architecture du Système

Le projet repose sur quatre piliers principaux :

1.  **Le Caller (Frontend)** : Interface web (Angular) permettant de soumettre des hashs, de choisir des modes de simulation et de visualiser l'état du cluster en direct.
2.  **L'Infrastructure (Master/Orchestrator)** : Serveur Python (FastAPI) qui gère la logique métier, communique avec l'API Docker pour le scaling et distribue les tâches.
3.  **Les Workers (Slaves)** : Conteneurs légers spécialisés dans le calcul intensif (utilisant `servuc/hash_extractor`).
4.  **La Persistance (Redis)** : Stockage temporaire des résultats et de la file d'attente.

![Schéma de l'architecture](assets/schema.png)

---

## ⚡ Fonctionnalités

- **Bruteforce Manuel** : Saisie directe d'un hash MD5 pour le casser.
- **Générateur de Charge** : 
    - `Light` : 1 hash toutes les 10 secondes.
    - `Medium` : 1 hash toutes les 5 secondes.
    - `Heavy` : 1 hash par seconde (provoque un scaling massif des conteneurs).
- **Monitoring Live** : Visualisation du nombre de workers actifs, du débit de calcul et des hashs résolus.
- **Arrêt d'urgence** : Fonction `Stop All` pour vider les files d'attente et réduire instantanément le cluster à sa taille minimale.

---

## 🛠️ Stack Technique

- **Orchestration** : Docker Swarm
- **Backend** : Python 3.12, FastAPI, Docker SDK
- **Frontend** : Angular 18, TailwindCSS (ou CSS personnalisé)
- **Base de données / Cache** : Redis
- **Communication** : WebSockets (Socket.io)

---

## 🚀 Installation & Déploiement

### Prérequis
- Docker installé et configuré.
- Swarm activé : `docker swarm init`

### Déploiement du Cluster

1.  **Cloner le dépôt** :
    ```bash
    git clone [https://github.com/votre-username/docker-swarm-md5.git](https://github.com/votre-username/docker-swarm-md5.git)
    cd docker-swarm-md5
    ```

2.  **Créer le réseau overlay** (nécessaire pour Swarm) :
    ```bash
    docker network create --driver overlay swarm_net
    ```

3.  **Lancer les services** :
    ```bash
    docker compose build
    docker stack deploy -c docker-compose.yml MD5_CLUSTER
    ```

### Accès aux interfaces
- **Dashboard de contrôle (Caller)** : `http://localhost:8080`
- **API Orchestrateur** : `http://localhost:8000`
- **Visualiseur Swarm** : `http://localhost:8081` (pour voir les nœuds se multiplier graphiquement)

---

## ⚙️ Configuration de l'Auto-scaling
Le comportement du scaling peut être ajusté dans le fichier `infra/config.py` ou via les variables d'environnement dans le `docker-compose.yml` :
- `MAX_WORKERS` : Nombre maximum de conteneurs de calcul autorisés.
- `SCALING_THRESHOLD` : Nombre de hashs en attente déclenchant la création d'un nouveau worker.

---

## 📄 Licence
Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.