# Notice pour les analystes fraude : lire une alerte du modèle

Version 1.0 du 21/12/2026 (condition C4 du comité IA). Support d'une séance de formation d'une heure. Deux principes guident cette notice : dire qu'il s'agit d'une IA et expliquer le résultat, et « prévoir un humain qui valide ou peut annuler ».

## Ce que vous voyez

Pour chaque opération alertée, l'écran montre le score du modèle (entre 0 et 1) et les trois variables qui l'ont le plus fait monter, avec leur poids. Exemple réel du pilote :

> Appareil jamais vu sur cette carte (−0,92) ; réseau internet jamais vu sur cette carte (−0,88) ; montant rapporté à la médiane des opérations passées de la carte (−0,47)

Le chiffre entre parenthèses indique de combien le score baisserait si cette variable reprenait sa valeur habituelle. Plus il est grand, plus la raison pèse.

## Ce qu'une alerte n'est pas

Une alerte n'est pas une fraude. Au pilote, un peu moins d'une alerte sur deux en était une (46,8 % avec la v1.1), contre 2 % avec les règles. Votre décision reste nécessaire.

## Que faire selon les raisons

| Type de raison | Exemples | Réflexe |
|---|---|---|
| Nouveauté | appareil, réseau, pays ou type de commerce jamais vus | Appeler le client : changement de téléphone, voyage, premier achat dans un nouveau magasin ? |
| Vitesse et cumul | plusieurs opérations dans l'heure, cumul des 7 derniers jours élevé | Regarder les opérations des dernières 24 heures et des 7 derniers jours ; chercher une série de petits achats |
| Montant inhabituel | montant très au-dessus de la médiane de la carte | Vérifier le commerçant et le contexte (fin de mois, achat important annoncé) |
| Mode de saisie | lecture de la piste magnétique | Forte présomption de carte copiée : bloquer et rééditer la carte si le client confirme |

## Ce que vous pouvez toujours faire

- Débloquer la carte ou libérer l'opération. Votre décision est enregistrée et sert au réentraînement suivant.
- Signaler une alerte incompréhensible : elle est inscrite au journal d'incidents et analysée par l'équipe IA.

## Ce qui change en phase 2

Les virements instantanés ne laissent pas le temps d'une enquête avant le départ des fonds. Le modèle peut **retenir** un virement suspect quelques minutes et déclencher un rappel automatique du client. Votre rôle : traiter en priorité les virements retenus, qui ont un délai de traitement court.

Quand vous rappelez un client pour un virement retenu, posez des questions ouvertes : « à qui envoyez-vous cet argent ? », « qui vous a demandé de faire ce virement ? ». Ne demandez jamais « confirmez-vous ce virement ? ». Un client manipulé par un faux conseiller répondra oui (condition C8 du [comité IA](comite_ia.md)). Les raisons affichées vous aident : « temps depuis l'ajout d'un bénéficiaire » ou « bénéficiaire déjà reconnu comme compte mule » doivent vous faire penser à une manipulation ou à une prise de contrôle du compte.
