**Français** · [English](README.md)

# TinyInsta · Passage à l’échelle d’un fil d’actualité

Pourquoi un fil limité à 20 publications ralentit-il brusquement quand on passe de 25 à 30 abonnements ? Dans mes essais sur Google App Engine, le temps médian de traitement côté serveur est passé de **28,1 à 520,6 ms**. En regroupant les auteurs par lots, je l’ai ramené à **52,2 ms** à 30 abonnements.

![Temps serveur médian avant et après optimisation](figures/batching.png)

**67 essais Locust · 63 306 requêtes enregistrées · 65 échecs**  
Python · Flask · App Engine · Firestore en mode Datastore · pandas

## Diagnostic et optimisation

Le fil affiche également les publications du lecteur. Avec 30 abonnements, la requête porte donc sur 31 auteurs. Lorsque la requête groupée échoue, le code initial interroge chaque auteur séparément. La rupture observée correspond à ce mécanisme, même si les journaux ne permettent pas de confirmer directement la branche exécutée.

J’ai réparti les auteurs distincts en groupes de 30, récupéré les 20 publications les plus récentes de chaque groupe puis sélectionné les 20 plus récentes au total. À 100 abonnements, cela représente **4 requêtes logiques sur les publications** contre 101 pour le traitement de secours. La lecture du profil utilisateur s’ajoute à ces requêtes.

| Abonnements | Médiane initiale | Après regroupement | Variation du temps serveur |
|---:|---:|---:|---:|
| 25 | 28,1 ms | 31,5 ms | +12,1 % |
| 30 | 520,6 ms | 52,2 ms | −90,0 % |
| 100 | 1 901,1 ms | 95,6 ms | −95,0 % |

Les essais de 45 secondes utilisaient une instance fixe, un client, 120 utilisateurs et 20 publications chacun. À 100 abonnements, le client a terminé 23 requêtes avant optimisation et 378 après. À 25 abonnements, le regroupement a légèrement ralenti le traitement.

## Capacité du service

Avec 1 000 utilisateurs, 20 publications et 20 abonnements chacun, j’ai fait varier la concurrence de 1 à 64 clients. Le débit maximal observé passe de 27,87 à 99,79 requêtes réussies par seconde entre une et quatre instances, soit un facteur **3,58**.

![Débit en fonction du nombre de clients](figures/capacity.png)

Chaque configuration a été mesurée une fois. Le réseau, les caches et l’ordre des essais peuvent influencer les résultats. [Consulter le protocole détaillé en anglais](METHOD.md).

## Reproduire les résultats en local

Avec Python 3.12 dans un environnement virtuel, exécuter ces commandes à la racine du dépôt.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python analyze.py
```

Le script régénère les cinq graphiques et le [tableau des mesures](figures/summary.csv) à partir des journaux anonymisés, sans compte Google Cloud.

## Tester le fil d’actualité

Lancer `python app.py` puis ouvrir [le fil de démonstration](http://127.0.0.1:8080/api/timeline?user=demo&limit=20). Cette démo Flask en lecture seule utilise des données fictives. Elle expose le temps de traitement dans l’en-tête HTTP Server-Timing.

La version mesurée triait tous les résultats intermédiaires. La [nouvelle implémentation](timeline.py) fusionne progressivement les listes triées et s’arrête après les 20 premières publications. Les tests locaux vérifient son résultat par comparaison avec un tri complet. Les chiffres ci-dessus proviennent de la campagne initiale sur Google Cloud.

## Contributions

Abderrahman Amine · Expérimentations, analyse des performances et optimisation des requêtes. L’application initiale et les outils de charge proviennent du [dépôt TinyInsta de Pascal Molli à Nantes Université](https://gitlab.univ-nantes.fr/molli-p/tinyinsta-2026), dont l’accès peut nécessiter un compte universitaire. Cette édition propose une démo autonome, des tests et une analyse reproductible.
