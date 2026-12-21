# Dictionnaire de données

Export du catalogue OpenMetadata (service `banque_fraude_pg`) du 21/12/2026, produit par `src/catalogue/exporter_dictionnaire.py`. Pour le modifier, changer `config/catalogue/*.yaml`, pousser avec `src/catalogue/pousser_catalogue.py`, puis relancer l'export.

44 tables et vues, 462 colonnes. Couverture du glossaire : 462 colonnes sur 462 rattachées à au moins un terme, soit 100,0 %.

## depot.alertes_brutes

Alertes du moteur de règles telles que reçues (fichier alertes.csv). Source : moteur de règles.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_alerte | TEXT | Identifiant de l'alerte. Format AL + 6 chiffres. |  | Alerte |
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. |  | Transaction |
| regle_declenchee | TEXT | Règle du moteur qui a levé l'alerte (montant élevé, pays à risque, horaire de nuit…). |  | Alerte |
| score | TEXT | Score de risque au moment de l'alerte, de 70 à 100. |  | Score de risque |
| horodatage_alerte | TEXT | Date et heure de création de l'alerte. |  | Alerte |
| statut_investigation | TEXT | État du traitement par l'analyste. OUVERTE ou CLOTUREE. |  | Faux positif |
| conclusion | TEXT | Résultat de l'enquête. FRAUDE_AVEREE, FAUX_POSITIF ou EN_COURS. |  | Faux positif |

## depot.comptes_clients_bruts

Phase 2. Copie brute du fichier des comptes courants : IBAN de chaque client et abonnement à la banque mobile.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| banque_mobile | TEXT | Vrai si le client est abonné à la banque mobile. |  | Canal de paiement |

## depot.evenements_mobile_bruts

Phase 2. Copie brute du journal de sécurité de la banque mobile (enrôlement d'appareil, ajout de bénéficiaire, changement de plafond ou de numéro, échec de connexion).

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_evenement | TEXT | Identifiant unique de l'événement de sécurité. Format EV + 8 chiffres. |  | Événement de sécurité mobile |
| horodatage_evenement | TEXT | Date et heure de l'événement de sécurité, heure de Casablanca. |  | Événement de sécurité mobile |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| type_evenement | TEXT | Nature de l'événement. NOUVEL_APPAREIL, AJOUT_BENEFICIAIRE, CHANGEMENT_PLAFOND, CHANGEMENT_TELEPHONE, ECHEC_CONNEXION. |  | Événement de sécurité mobile |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| resultat | TEXT | Issue de l'événement de sécurité. OK ou ECHEC. |  | Événement de sécurité mobile |

## depot.fraudes_averees_brutes

Fraudes confirmées par l'équipe fraude, telles que reçues (fichier fraudes_averees.csv). Source : outil de l'équipe fraude.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. |  | Transaction |
| date_confirmation | TEXT | Date à laquelle l'équipe fraude a confirmé la fraude. |  | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |
| montant_perdu | TEXT | Perte subie par la banque en dirhams. 0 si l'opération a été refusée à temps. |  | Fraude avérée |
| source_detection | TEXT | Qui a détecté la fraude. MOTEUR_REGLES, CLIENT ou BANQUE_CORRESPONDANTE. |  | Fraude avérée |

## depot.fraudes_canaux_brutes

Phase 2. Copie brute des fraudes confirmées par l'équipe fraude sur les virements et la banque mobile.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| date_confirmation | TEXT | Date à laquelle l'équipe fraude a confirmé la fraude. |  | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |
| montant_perdu | TEXT | Perte subie par la banque en dirhams. 0 si l'opération a été refusée à temps. |  | Fraude avérée |
| source_detection | TEXT | Qui a détecté la fraude. MOTEUR_REGLES, CLIENT ou BANQUE_CORRESPONDANTE. |  | Fraude avérée |

## depot.fraudes_cartes_brutes

Phase 1. Fraudes carte confirmées par l'équipe fraude, telles que reçues (fichier phase1/fraudes_cartes.csv).

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| date_confirmation | TEXT | Date à laquelle l'équipe fraude a confirmé la fraude. |  | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |
| montant_perdu | TEXT | Perte subie par la banque en dirhams. 0 si l'opération a été refusée à temps. |  | Fraude avérée |
| source_detection | TEXT | Qui a détecté la fraude. MOTEUR_REGLES, CLIENT ou BANQUE_CORRESPONDANTE. |  | Fraude avérée |

## depot.operations_canaux_brutes

Phase 2. Copie brute des virements instantanés et des paiements mobiles reçue du système de paiement, telle que livrée, tout en texte. Contient l'IBAN émetteur et l'IBAN bénéficiaire.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TEXT | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban_emetteur | TEXT | IBAN du compte du client qui envoie le virement. Donnée bancaire, 28 caractères (MA + 26 chiffres). | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| iban_beneficiaire | TEXT | IBAN du compte qui reçoit le virement. Donnée bancaire ; vide pour un paiement mobile chez un commerçant. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| canal_initiation | TEXT | Support depuis lequel le client a lancé l'opération. MOBILE ou WEB. |  | Canal de paiement |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| regle_principale | TEXT | Règle du moteur actuel qui a le plus contribué à l'alerte (vide sans alerte). |  | Alerte |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| moment_alerte | TEXT | Moment où le moteur de règles a levé son alerte. AVANT_EXECUTION ou APRES_EXECUTION (virement instantané, fonds déjà partis). |  | Détection tardive |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | TEXT | Date d'extraction du fichier source. |  | Transaction |

## depot.operations_cartes_brutes

Phase 1. Extraction du système monétique pour les cartes des particuliers, telle que reçue (fichier phase1/operations_cartes.csv) : 6 mois de chauffe, 24 mois d'historique et 6 mois de pilote. Contient des doublons et des valeurs mal formées. Source : système monétique.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TEXT | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| numero_carte | TEXT | Numéro de la carte (16 chiffres, clé de Luhn). Donnée bancaire, jamais lue par le modèle en clair. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | Carte bancaire |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| mode_saisie | TEXT | Façon dont la carte a été lue (PUCE, SANS_CONTACT, PISTE magnétique, ECOMMERCE). |  | Mode de saisie |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. |  | Code MCC |
| ville_operation | TEXT | Ville du commerce ou du distributeur au Maroc. Vide pour un paiement à l'étranger. |  | Localisation de l'opération |
| pays_operation | TEXT | Pays du commerce, code ISO à deux lettres. |  | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| regle_principale | TEXT | Règle du moteur actuel qui a le plus contribué à l'alerte (vide sans alerte). |  | Alerte |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | TEXT | Date d'extraction du fichier source. |  | Transaction |

## depot.porteurs_cartes_bruts

Phase 1. Référentiel des porteurs de carte tel que reçu (fichier phase1/clients_cartes.csv). Source : système monétique.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive | Carte d'identité nationale |
| date_naissance | TEXT | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| ville_residence | TEXT | Ville de résidence du porteur, telle que déclarée à la banque. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Localisation de l'opération |
| region | TEXT | Région administrative de résidence du porteur. Sert uniquement à mesurer l'équité. | Confidentialite.Interne | Localisation de l'opération |
| numero_carte | TEXT | Numéro de la carte (16 chiffres, clé de Luhn). Donnée bancaire, jamais lue par le modèle en clair. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | Carte bancaire |
| date_emission_carte | TEXT | Date d'émission de la carte au porteur. |  | Carte bancaire |

## depot.transactions_brutes

Extraction quotidienne du système monétique telle que reçue (fichier transactions.csv). Contient des doublons et des valeurs mal formées ; ne pas l'utiliser pour une analyse. Source : système monétique.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. | Qualite.ChampCritique | Transaction |
| horodatage_transaction | TEXT | Date et heure de l'opération, heure de Casablanca. Format attendu AAAA-MM-JJ HH:MM:SS. | Qualite.ChampCritique | Transaction |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. | Qualite.ChampCritique | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. | Qualite.ChampCritique | Montant de l'opération |
| canal | TEXT | Canal de paiement. Valeurs CARTE, VIREMENT_INSTANTANE, MOBILE. | Qualite.ChampCritique | Canal de paiement |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. | Qualite.ChampCritique | Transaction |
| statut_transaction | TEXT | Issue de l'opération. Valeurs ACCEPTEE, REFUSEE, ANNULEE. | Qualite.ChampCritique | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive, Qualite.ChampCritique | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive, Qualite.ChampCritique | Carte d'identité nationale |
| date_naissance | TEXT | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| telephone | TEXT | Téléphone mobile du client. Donnée personnelle. Format +212 suivi de 9 chiffres. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| email | TEXT | Adresse e-mail du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive, Qualite.ChampCritique | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. | Qualite.ChampCritique | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. | Qualite.ChampCritique | Code MCC |
| ville_transaction | TEXT | Ville où l'opération a eu lieu. | Qualite.ChampCritique | Localisation de l'opération |
| pays_transaction | TEXT | Pays de l'opération. Code ISO 3166 sur 2 lettres. | Qualite.ChampCritique | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. | Qualite.ChampCritique | Score de risque |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). | Qualite.ChampCritique | Alerte |
| date_chargement | TEXT | Date d'extraction du fichier source. | Qualite.ChampCritique | Transaction |

## depot.v_etiquettes_cartes_brutes

Phase 1. Contrôle des étiquettes reçues, chaque fraude doit viser une opération connue et être confirmée après elle.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| operation_connue | BOOLEAN | Vrai si l'étiquette de fraude vise une opération présente dans l'extraction (contrôle E1). |  | Porte qualité |
| confirmation_apres | BOOLEAN | Vrai si la fraude a été confirmée le jour de l'opération ou après (contrôle E2). |  | Porte qualité |

## depot.v_operations_canaux_typees

Phase 2. Vue de contrôle des données brutes des nouveaux canaux, lue par la porte qualité avant correction.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TEXT | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban_emetteur | TEXT | IBAN du compte du client qui envoie le virement. Donnée bancaire, 28 caractères (MA + 26 chiffres). | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| iban_beneficiaire | TEXT | IBAN du compte qui reçoit le virement. Donnée bancaire ; vide pour un paiement mobile chez un commerçant. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| canal_initiation | TEXT | Support depuis lequel le client a lancé l'opération. MOBILE ou WEB. |  | Canal de paiement |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| regle_principale | TEXT | Règle du moteur actuel qui a le plus contribué à l'alerte (vide sans alerte). |  | Alerte |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| moment_alerte | TEXT | Moment où le moteur de règles a levé son alerte. AVANT_EXECUTION ou APRES_EXECUTION (virement instantané, fonds déjà partis). |  | Détection tardive |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | TEXT | Date d'extraction du fichier source. |  | Transaction |
| montant_num | NUMERIC | Montant converti en nombre, NULL si le texte d'origine n'est pas lisible. |  | Montant de l'opération |
| iban_beneficiaire_valide | BOOLEAN | Vrai si l'IBAN bénéficiaire passe le contrôle de la clé (vrai d'office pour un paiement mobile). Colonne de contrôle. |  | IBAN |

## depot.v_operations_cartes_typees

Phase 1. Vue technique sur les opérations cartes reçues, avec le montant converti et le contrôle de la clé de Luhn. Sert à la porte qualité.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TEXT | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| numero_carte | TEXT | Numéro de la carte (16 chiffres, clé de Luhn). Donnée bancaire, jamais lue par le modèle en clair. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | Carte bancaire |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| mode_saisie | TEXT | Façon dont la carte a été lue (PUCE, SANS_CONTACT, PISTE magnétique, ECOMMERCE). |  | Mode de saisie |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. |  | Code MCC |
| ville_operation | TEXT | Ville du commerce ou du distributeur au Maroc. Vide pour un paiement à l'étranger. |  | Localisation de l'opération |
| pays_operation | TEXT | Pays du commerce, code ISO à deux lettres. |  | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| regle_principale | TEXT | Règle du moteur actuel qui a le plus contribué à l'alerte (vide sans alerte). |  | Alerte |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | TEXT | Date d'extraction du fichier source. |  | Transaction |
| montant_num | NUMERIC | Montant converti en nombre, NULL si le texte d'origine n'est pas lisible. |  | Montant de l'opération |
| carte_valide | BOOLEAN | Vrai si la clé de Luhn du numéro de carte est juste (contrôle Q6 de la porte qualité). |  | Carte bancaire |

## depot.v_transactions_typees

Vue technique sur depot.transactions_brutes avec le montant et la date convertis quand c'est possible (NULL sinon). Sert aux règles qualité numériques.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. | Qualite.ChampCritique | Transaction |
| horodatage_transaction | TEXT | Date et heure de l'opération, heure de Casablanca. Format attendu AAAA-MM-JJ HH:MM:SS. | Qualite.ChampCritique | Transaction |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. | Qualite.ChampCritique | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. | Qualite.ChampCritique | Montant de l'opération |
| canal | TEXT | Canal de paiement. Valeurs CARTE, VIREMENT_INSTANTANE, MOBILE. | Qualite.ChampCritique | Canal de paiement |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. | Qualite.ChampCritique | Transaction |
| statut_transaction | TEXT | Issue de l'opération. Valeurs ACCEPTEE, REFUSEE, ANNULEE. | Qualite.ChampCritique | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive, Qualite.ChampCritique | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive, Qualite.ChampCritique | Carte d'identité nationale |
| date_naissance | TEXT | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| telephone | TEXT | Téléphone mobile du client. Donnée personnelle. Format +212 suivi de 9 chiffres. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| email | TEXT | Adresse e-mail du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive, Qualite.ChampCritique | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. | Qualite.ChampCritique | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. | Qualite.ChampCritique | Code MCC |
| ville_transaction | TEXT | Ville où l'opération a eu lieu. | Qualite.ChampCritique | Localisation de l'opération |
| pays_transaction | TEXT | Pays de l'opération. Code ISO 3166 sur 2 lettres. | Qualite.ChampCritique | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. | Qualite.ChampCritique | Score de risque |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). | Qualite.ChampCritique | Alerte |
| date_chargement | TEXT | Date d'extraction du fichier source. | Qualite.ChampCritique | Transaction |
| montant_num | NUMERIC | Montant converti en nombre, NULL si le texte d'origine n'est pas lisible. |  | Montant de l'opération |
| horodatage_parse | TIMESTAMP | Date convertie, NULL si le texte d'origine n'est pas au format attendu. |  | Transaction |

## referentiel.clients

Fiche de référence de chaque client. Chaque identifiant y prend la valeur valide la plus fréquente parmi toutes les opérations du client.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive | Carte d'identité nationale |
| date_naissance | DATE | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| telephone | TEXT | Téléphone mobile du client. Donnée personnelle. Format +212 suivi de 9 chiffres. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| email | TEXT | Adresse e-mail du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |

## referentiel.comptes

Compte de référence de chaque client, avec un IBAN dont la clé de contrôle est valide.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |

## referentiel.comptes_canaux

Phase 2. Référentiel des comptes courants : un IBAN par client. Sert à retrouver le client d'une opération dont l'identifiant manque.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| banque_mobile | BOOLEAN | Vrai si le client est abonné à la banque mobile. |  | Canal de paiement |

## referentiel.porteurs_cartes

Phase 1. Fiche de référence de chaque porteur de carte, source unique du numéro de carte et de l'identité.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive | Carte d'identité nationale |
| date_naissance | DATE | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Client particulier |
| ville_residence | TEXT | Ville de résidence du porteur, telle que déclarée à la banque. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Localisation de l'opération |
| region | TEXT | Région administrative de résidence du porteur. Sert uniquement à mesurer l'équité. | Confidentialite.Interne | Localisation de l'opération |
| numero_carte | TEXT | Numéro de la carte (16 chiffres, clé de Luhn). Donnée bancaire, jamais lue par le modèle en clair. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | Carte bancaire |
| date_emission_carte | DATE | Date d'émission de la carte au porteur. |  | Carte bancaire |

## operations.evenements_mobile

Phase 2. Journal de sécurité de la banque mobile, typé. Croisé avec les opérations pour savoir ce qui s'est passé sur le compte juste avant un virement.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_evenement | TEXT | Identifiant unique de l'événement de sécurité. Format EV + 8 chiffres. |  | Événement de sécurité mobile |
| horodatage_evenement | TIMESTAMP | Date et heure de l'événement de sécurité, heure de Casablanca. |  | Événement de sécurité mobile |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| type_evenement | TEXT | Nature de l'événement. NOUVEL_APPAREIL, AJOUT_BENEFICIAIRE, CHANGEMENT_PLAFOND, CHANGEMENT_TELEPHONE, ECHEC_CONNEXION. |  | Événement de sécurité mobile |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| resultat | TEXT | Issue de l'événement de sécurité. OK ou ECHEC. |  | Événement de sécurité mobile |

## operations.operations_canaux

Phase 2. Virements instantanés et paiements mobiles corrigés, dédoublonnés, typés. Source des variables du modèle des nouveaux canaux.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TIMESTAMP | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban_emetteur | TEXT | IBAN du compte du client qui envoie le virement. Donnée bancaire, 28 caractères (MA + 26 chiffres). | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| iban_beneficiaire | TEXT | IBAN du compte qui reçoit le virement. Donnée bancaire ; vide pour un paiement mobile chez un commerçant. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| montant | NUMERIC | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| canal_initiation | TEXT | Support depuis lequel le client a lancé l'opération. MOBILE ou WEB. |  | Canal de paiement |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | INT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| regle_principale | TEXT | Règle du moteur actuel qui a le plus contribué à l'alerte (vide sans alerte). |  | Alerte |
| alerte_generee | BOOLEAN | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| moment_alerte | TEXT | Moment où le moteur de règles a levé son alerte. AVANT_EXECUTION ou APRES_EXECUTION (virement instantané, fonds déjà partis). |  | Détection tardive |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | DATE | Date d'extraction du fichier source. |  | Transaction |

## operations.operations_cartes

Phase 1. Opérations cartes prêtes à l'analyse : doublons retirés, numéros de carte repris du référentiel, lignes non corrigeables mises en quarantaine (qualite.quarantaine_cartes).

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TIMESTAMP | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| montant | NUMERIC | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| numero_carte | TEXT | Numéro de la carte (16 chiffres, clé de Luhn). Donnée bancaire, jamais lue par le modèle en clair. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | Carte bancaire |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| mode_saisie | TEXT | Façon dont la carte a été lue (PUCE, SANS_CONTACT, PISTE magnétique, ECOMMERCE). |  | Mode de saisie |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. |  | Code MCC |
| ville_operation | TEXT | Ville du commerce ou du distributeur au Maroc. Vide pour un paiement à l'étranger. |  | Localisation de l'opération |
| pays_operation | TEXT | Pays du commerce, code ISO à deux lettres. |  | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | INT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| regle_principale | TEXT | Règle du moteur actuel qui a le plus contribué à l'alerte (vide sans alerte). |  | Alerte |
| alerte_generee | BOOLEAN | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | DATE | Date d'extraction du fichier source. |  | Transaction |

## operations.transactions

Transactions prêtes à l'analyse : formats unifiés, doublons retirés, identifiants repris du référentiel. Les lignes non corrigeables sont dans qualite.quarantaine.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. | Qualite.ChampCritique | Transaction |
| horodatage_transaction | TIMESTAMP | Date et heure de l'opération, heure de Casablanca. Format attendu AAAA-MM-JJ HH:MM:SS. | Qualite.ChampCritique | Transaction |
| montant | NUMERIC | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. | Qualite.ChampCritique | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. | Qualite.ChampCritique | Montant de l'opération |
| canal | TEXT | Canal de paiement. Valeurs CARTE, VIREMENT_INSTANTANE, MOBILE. | Qualite.ChampCritique | Canal de paiement |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. | Qualite.ChampCritique | Transaction |
| statut_transaction | TEXT | Issue de l'opération. Valeurs ACCEPTEE, REFUSEE, ANNULEE. | Qualite.ChampCritique | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive, Qualite.ChampCritique | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive, Qualite.ChampCritique | Carte d'identité nationale |
| date_naissance | DATE | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| telephone | TEXT | Téléphone mobile du client. Donnée personnelle. Format +212 suivi de 9 chiffres. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| email | TEXT | Adresse e-mail du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive, Qualite.ChampCritique | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. | Qualite.ChampCritique | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. | Qualite.ChampCritique | Code MCC |
| ville_transaction | TEXT | Ville où l'opération a eu lieu. | Qualite.ChampCritique | Localisation de l'opération |
| pays_transaction | TEXT | Pays de l'opération. Code ISO 3166 sur 2 lettres. | Qualite.ChampCritique | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | INT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. | Qualite.ChampCritique | Score de risque |
| alerte_generee | BOOLEAN | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). | Qualite.ChampCritique | Alerte |
| date_chargement | DATE | Date d'extraction du fichier source. | Qualite.ChampCritique | Transaction |

## operations.v_operations_canaux_controle

Phase 2. Vue de contrôle des données corrigées des nouveaux canaux, lue par la porte qualité.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TEXT | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| iban_emetteur | TEXT | IBAN du compte du client qui envoie le virement. Donnée bancaire, 28 caractères (MA + 26 chiffres). | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| iban_beneficiaire | TEXT | IBAN du compte qui reçoit le virement. Donnée bancaire ; vide pour un paiement mobile chez un commerçant. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| canal_initiation | TEXT | Support depuis lequel le client a lancé l'opération. MOBILE ou WEB. |  | Canal de paiement |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| montant_num | NUMERIC | Montant converti en nombre, NULL si le texte d'origine n'est pas lisible. |  | Montant de l'opération |
| iban_beneficiaire_valide | BOOLEAN | Vrai si l'IBAN bénéficiaire passe le contrôle de la clé (vrai d'office pour un paiement mobile). Colonne de contrôle. |  | IBAN |

## operations.v_operations_cartes_controle

Phase 1. Vue de contrôle sur operations.operations_cartes, mêmes colonnes texte que la zone de dépôt, pour rejouer la porte qualité après correction.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TEXT | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). |  | Transaction |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| numero_carte | TEXT | Numéro de la carte (16 chiffres, clé de Luhn). Donnée bancaire, jamais lue par le modèle en clair. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive | Carte bancaire |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Client particulier |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| mode_saisie | TEXT | Façon dont la carte a été lue (PUCE, SANS_CONTACT, PISTE magnétique, ECOMMERCE). |  | Mode de saisie |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. |  | Code MCC |
| ville_operation | TEXT | Ville du commerce ou du distributeur au Maroc. Vide pour un paiement à l'étranger. |  | Localisation de l'opération |
| pays_operation | TEXT | Pays du commerce, code ISO à deux lettres. |  | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| date_chargement | TEXT | Date d'extraction du fichier source. |  | Transaction |
| montant_num | NUMERIC | Montant converti en nombre, NULL si le texte d'origine n'est pas lisible. |  | Montant de l'opération |
| carte_valide | BOOLEAN | Vrai si la clé de Luhn du numéro de carte est juste (contrôle Q6 de la porte qualité). |  | Carte bancaire |

## operations.v_transactions_controle

Vue de contrôle sur operations.transactions, avec les mêmes colonnes texte que la zone de dépôt. Permet de rejouer la même suite de règles qualité avant et après correction.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. | Qualite.ChampCritique | Transaction |
| horodatage_transaction | TEXT | Date et heure de l'opération, heure de Casablanca. Format attendu AAAA-MM-JJ HH:MM:SS. | Qualite.ChampCritique | Transaction |
| montant | TEXT | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. | Qualite.ChampCritique | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. | Qualite.ChampCritique | Montant de l'opération |
| canal | TEXT | Canal de paiement. Valeurs CARTE, VIREMENT_INSTANTANE, MOBILE. | Qualite.ChampCritique | Canal de paiement |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. | Qualite.ChampCritique | Transaction |
| statut_transaction | TEXT | Issue de l'opération. Valeurs ACCEPTEE, REFUSEE, ANNULEE. | Qualite.ChampCritique | Transaction |
| id_client | TEXT | Identifiant interne du client. Format CLI + 7 chiffres. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive, Qualite.ChampCritique | Client particulier |
| nom_client | TEXT | Nom de famille du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| prenom_client | TEXT | Prénom du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| cin | TEXT | Numéro de carte d'identité nationale. Donnée personnelle soumise à autorisation CNDP (loi 09-08, art. 12 e). Format 1 ou 2 lettres + 5 ou 6 chiffres. | Confidentialite.Secret, Loi_09_08.IdentifiantNational, PII.Sensitive, Qualite.ChampCritique | Carte d'identité nationale |
| date_naissance | TEXT | Date de naissance du client. Donnée personnelle. Format AAAA-MM-JJ. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive, Qualite.ChampCritique | Client particulier |
| telephone | TEXT | Téléphone mobile du client. Donnée personnelle. Format +212 suivi de 9 chiffres. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| email | TEXT | Adresse e-mail du client. Donnée personnelle. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| iban | TEXT | IBAN du compte débité. Donnée bancaire personnelle. MA + 26 chiffres, clé de contrôle modulo 97. | Confidentialite.Secret, Loi_09_08.DonneeBancaire, PII.Sensitive, Qualite.ChampCritique | IBAN |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. | Qualite.ChampCritique | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. | Qualite.ChampCritique | Code MCC |
| ville_transaction | TEXT | Ville où l'opération a eu lieu. | Qualite.ChampCritique | Localisation de l'opération |
| pays_transaction | TEXT | Pays de l'opération. Code ISO 3166 sur 2 lettres. | Qualite.ChampCritique | Localisation de l'opération |
| id_appareil | TEXT | Empreinte de l'appareil utilisé. Identifiant indirect. Format DEV- + 8 caractères hexadécimaux. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, PII.NonSensitive | Donnée personnelle |
| adresse_ip | TEXT | Adresse IP de connexion. Donnée personnelle (identifiant indirect). IPv4. | Confidentialite.Confidentiel, Loi_09_08.DonneePersonnelle, PII.Sensitive | Donnée personnelle |
| score_moteur_regles | TEXT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. | Qualite.ChampCritique | Score de risque |
| alerte_generee | TEXT | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). | Qualite.ChampCritique | Alerte |
| date_chargement | TEXT | Date d'extraction du fichier source. | Qualite.ChampCritique | Transaction |
| montant_num | NUMERIC | Montant converti en nombre, NULL si le texte d'origine n'est pas lisible. |  | Montant de l'opération |
| horodatage_parse | TIMESTAMP | Date convertie, NULL si le texte d'origine n'est pas au format attendu. |  | Transaction |

## fraude.alertes

Alertes du moteur de règles et conclusion de l'enquête de l'analyste.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_alerte | TEXT | Identifiant de l'alerte. Format AL + 6 chiffres. |  | Alerte |
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. |  | Transaction |
| regle_declenchee | TEXT | Règle du moteur qui a levé l'alerte (montant élevé, pays à risque, horaire de nuit…). |  | Alerte |
| score | INT | Score de risque au moment de l'alerte, de 70 à 100. |  | Score de risque |
| horodatage_alerte | TIMESTAMP | Date et heure de création de l'alerte. |  | Alerte |
| statut_investigation | TEXT | État du traitement par l'analyste. OUVERTE ou CLOTUREE. |  | Faux positif |
| conclusion | TEXT | Résultat de l'enquête. FRAUDE_AVEREE, FAUX_POSITIF ou EN_COURS. |  | Faux positif |

## fraude.fraudes_averees

Historique des fraudes confirmées sur 24 mois, base de l'étiquetage des données.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. |  | Transaction |
| date_confirmation | DATE | Date à laquelle l'équipe fraude a confirmé la fraude. |  | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |
| montant_perdu | NUMERIC | Perte subie par la banque en dirhams. 0 si l'opération a été refusée à temps. |  | Fraude avérée |
| source_detection | TEXT | Qui a détecté la fraude. MOTEUR_REGLES, CLIENT ou BANQUE_CORRESPONDANTE. |  | Fraude avérée |

## fraude.fraudes_canaux

Phase 2. Fraudes confirmées sur les virements et la banque mobile, rattachées à une opération connue. Étiquettes d'entraînement du modèle des nouveaux canaux.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| date_confirmation | DATE | Date à laquelle l'équipe fraude a confirmé la fraude. |  | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |
| montant_perdu | NUMERIC | Perte subie par la banque en dirhams. 0 si l'opération a été refusée à temps. |  | Fraude avérée |
| source_detection | TEXT | Qui a détecté la fraude. MOTEUR_REGLES, CLIENT ou BANQUE_CORRESPONDANTE. |  | Fraude avérée |

## fraude.fraudes_cartes

Phase 1. Fraudes carte confirmées et rattachées à une opération connue. Ce sont les étiquettes de l'entraînement.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| date_confirmation | DATE | Date à laquelle l'équipe fraude a confirmé la fraude. |  | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |
| montant_perdu | NUMERIC | Perte subie par la banque en dirhams. 0 si l'opération a été refusée à temps. |  | Fraude avérée |
| source_detection | TEXT | Qui a détecté la fraude. MOTEUR_REGLES, CLIENT ou BANQUE_CORRESPONDANTE. |  | Fraude avérée |

## fraude.v_etiquettes_cartes_controle

Phase 1. Contrôle des étiquettes après correction.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Confidentiel.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| operation_connue | BOOLEAN | Vrai si l'étiquette de fraude vise une opération présente dans l'extraction (contrôle E1). |  | Porte qualité |
| confirmation_apres | BOOLEAN | Vrai si la fraude a été confirmée le jour de l'opération ou après (contrôle E2). |  | Porte qualité |

## qualite.quarantaine

Lignes écartées lors de la remédiation, avec le motif et la ligne d'origine.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| num_ligne | BIGINT | Position de la ligne dans le fichier reçu, pour retrouver l'original. |  | Quarantaine qualité |
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. |  | Transaction |
| motif | TEXT | Raison de la mise à l'écart (montant absent, date hors période, doublon…). |  | Quarantaine qualité |
| action | TEXT | QUARANTAINE si la ligne doit être corrigée à la source, SUPPRIMEE si c'est un doublon. |  | Quarantaine qualité |
| ligne_source | JSON | La ligne telle que reçue, au format JSON. |  | Quarantaine qualité |
| date_traitement | TIMESTAMP | Date et heure de la remédiation. |  | Quarantaine qualité |

## qualite.quarantaine_canaux

Phase 2. Lignes des nouveaux canaux écartées (doublons, horodatage absent, IBAN bénéficiaire invalide), avec la ligne source et le motif.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| num_ligne | BIGINT | Position de la ligne dans le fichier reçu, pour retrouver l'original. |  | Quarantaine qualité |
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| motif | TEXT | Raison de la mise à l'écart (montant absent, date hors période, doublon…). |  | Quarantaine qualité |
| action | TEXT | QUARANTAINE si la ligne doit être corrigée à la source, SUPPRIMEE si c'est un doublon. |  | Quarantaine qualité |
| ligne_source | JSON | La ligne telle que reçue, au format JSON. |  | Quarantaine qualité |
| date_traitement | TIMESTAMP | Date et heure de la remédiation. |  | Quarantaine qualité |

## qualite.quarantaine_cartes

Phase 1. Opérations et étiquettes écartées lors de la remédiation de l'historique cartes, avec le motif.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Secret.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| num_ligne | BIGINT | Position de la ligne dans le fichier reçu, pour retrouver l'original. |  | Quarantaine qualité |
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| motif | TEXT | Raison de la mise à l'écart (montant absent, date hors période, doublon…). |  | Quarantaine qualité |
| action | TEXT | QUARANTAINE si la ligne doit être corrigée à la source, SUPPRIMEE si c'est un doublon. |  | Quarantaine qualité |
| ligne_source | JSON | La ligne telle que reçue, au format JSON. |  | Quarantaine qualité |
| date_traitement | TIMESTAMP | Date et heure de la remédiation. |  | Quarantaine qualité |

## qualite.resultats_controles

Résultat de chaque exécution des contrôles qualité, pour suivre le score dans le temps.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : aucune.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_execution | TEXT | Identifiant d'une exécution des contrôles qualité. |  | Score qualité |
| date_execution | TIMESTAMP | Date et heure de l'exécution des contrôles. |  | Score qualité |
| perimetre | TEXT | Données contrôlées (brutes ou corrigées). |  | Score qualité |
| id_regle | TEXT | Identifiant de la règle qualité (R1 à R8, C1 à C9). |  | Score qualité |
| dimension | TEXT | Dimension qualité du cours (complétude, validité, unicité, exactitude, cohérence, fraîcheur). |  | Score qualité |
| criticite | TEXT | Criticité de la règle (critique, majeure, mineure), qui fixe son poids dans le score. |  | Score qualité |
| lignes_controlees | INT | Nombre de lignes contrôlées par la règle. |  | Score qualité |
| lignes_non_conformes | INT | Nombre de lignes qui ne respectent pas la règle. |  | Score qualité |
| taux_conformite | NUMERIC | Part des lignes conformes, en pourcentage. |  | Score qualité |

## qualite.v_rapprochement_canaux

Phase 2. Pour chaque opération des nouveaux canaux, indique si son client est retrouvé parmi les porteurs de carte. Mesure de la levée des silos (règle S1).

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| client_rapproche | BOOLEAN | Vrai si le client de l'opération est retrouvé parmi les porteurs de carte. Colonne de contrôle. |  | Vue 360 du client |

## prestataire.v_transactions_pseudonymisees

Transactions pseudonymisées selon docs/regle_pseudonymisation.md. Seule source à laquelle le prestataire a accès. Aucune donnée directement identifiante.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_transaction | TEXT | Identifiant unique de l'opération dans le système monétique. Format TX + année + 7 chiffres. |  | Transaction |
| horodatage_transaction | TIMESTAMP | Date et heure de l'opération, heure de Casablanca. Format attendu AAAA-MM-JJ HH:MM:SS. |  | Transaction |
| montant | NUMERIC | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| devise | TEXT | Devise du montant. Code ISO 4217, MAD pour tout le périmètre. |  | Montant de l'opération |
| canal | TEXT | Canal de paiement. Valeurs CARTE, VIREMENT_INSTANTANE, MOBILE. |  | Canal de paiement |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| statut_transaction | TEXT | Issue de l'opération. Valeurs ACCEPTEE, REFUSEE, ANNULEE. |  | Transaction |
| client_pseudo | TEXT | Pseudonyme stable du client (HMAC-SHA256 avec clé secrète, 16 caractères). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| cin_pseudo | TEXT | Pseudonyme stable du CIN (HMAC-SHA256 avec clé secrète, 16 caractères). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| tranche_age | TEXT | Âge du client au moment de l'opération, par tranche de 10 ans. | Confidentialite.Interne | Client particulier |
| code_banque | TEXT | Code de la banque teneuse du compte, 3 chiffres extraits de l'IBAN. |  | IBAN |
| compte_pseudo | TEXT | Pseudonyme stable du compte (HMAC-SHA256 de l'IBAN). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| reseau_ip | TEXT | Adresse IP tronquée au réseau /24 (dernier octet à 0). | Confidentialite.Interne | Pseudonymisation |
| appareil_pseudo | TEXT | Pseudonyme stable de l'appareil. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. |  | Code MCC |
| ville_transaction | TEXT | Ville où l'opération a eu lieu. |  | Localisation de l'opération |
| pays_transaction | TEXT | Pays de l'opération. Code ISO 3166 sur 2 lettres. |  | Localisation de l'opération |
| score_moteur_regles | INT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| alerte_generee | BOOLEAN | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |

## ia.scores_deploiement

Phase 2. Journal des décisions sur les nouveaux canaux : score, décision du modèle (exécuter ou retenir avant l'exécution), décision des règles et raisons de chaque alerte.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne, Usage_IA.FinaliteFraudeUniquement.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| canal | TEXT | Canal de paiement. Valeurs CARTE, VIREMENT_INSTANTANE, MOBILE. |  | Canal de paiement |
| version_modele | TEXT | Version du modèle qui a produit le score. |  | Score de fraude du modèle |
| score_modele | NUMERIC | Probabilité de fraude estimée par le modèle, entre 0 et 1. |  | Score de fraude du modèle |
| decision_modele | TEXT | Décision du modèle au seuil retenu (ALERTE ou ACCEPTEE). |  | Mode parallèle |
| decision_regles | TEXT | Décision du moteur de règles actuel sur la même opération, pour la comparaison du pilote. |  | Mode parallèle |
| latence_ms | NUMERIC | Temps de calcul du score en millisecondes, mesuré pour le temps réel (vide si non mesuré pour cette opération). |  | Scoring en temps réel |
| raisons | TEXT | Les variables qui ont le plus poussé le score, en clair pour l'analyste qui traite l'alerte. |  | Mode parallèle |
| date_scoring | TIMESTAMP | Date et heure du calcul du score. |  | Score de fraude du modèle |

## ia.scores_pilote

Phase 1. Journal du pilote en parallèle des règles : score du modèle, décision du modèle, décision des règles et raisons de chaque alerte, pour l'analyste et pour l'audit.

Type : Regular. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| version_modele | TEXT | Version du modèle qui a produit le score. |  | Score de fraude du modèle |
| score_modele | NUMERIC | Probabilité de fraude estimée par le modèle, entre 0 et 1. |  | Score de fraude du modèle |
| decision_modele | TEXT | Décision du modèle au seuil retenu (ALERTE ou ACCEPTEE). |  | Mode parallèle |
| decision_regles | TEXT | Décision du moteur de règles actuel sur la même opération, pour la comparaison du pilote. |  | Mode parallèle |
| raisons | TEXT | Les variables qui ont le plus poussé le score, en clair pour l'analyste qui traite l'alerte. |  | Mode parallèle |
| date_scoring | TIMESTAMP | Date et heure du calcul du score. |  | Score de fraude du modèle |

## ia.v_entrainement_canaux

Phase 2. Vue pseudonymisée des virements instantanés et des paiements mobiles, lue par le modèle. Aucune donnée d'identité, IBAN et appareils remplacés par leur pseudonyme, adresse IP réduite au réseau.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne, Usage_IA.FinaliteFraudeUniquement.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TIMESTAMP | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). | Usage_IA.VariableModele | Transaction |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. | Usage_IA.VariableModele | Transaction |
| montant | NUMERIC | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. | Usage_IA.VariableModele | Montant de l'opération |
| canal_initiation | TEXT | Support depuis lequel le client a lancé l'opération. MOBILE ou WEB. | Usage_IA.VariableModele | Canal de paiement |
| client_pseudo | TEXT | Pseudonyme stable du client (HMAC-SHA256 avec clé secrète, 16 caractères). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, Usage_IA.VariableModele | Pseudonymisation |
| beneficiaire_pseudo | TEXT | Pseudonyme HMAC de l'IBAN bénéficiaire. Permet de reconnaître un compte mule sans connaître l'IBAN. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, Usage_IA.VariableModele | Pseudonymisation |
| banque_beneficiaire | TEXT | Code de la banque du bénéficiaire (3 chiffres tirés de l'IBAN). Ne permet pas d'identifier le titulaire. |  | Compte mule |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| appareil_pseudo | TEXT | Pseudonyme stable de l'appareil. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, Usage_IA.VariableModele | Pseudonymisation |
| reseau_ip | TEXT | Adresse IP tronquée au réseau /24 (dernier octet à 0). | Confidentialite.Interne, Usage_IA.VariableModele | Pseudonymisation |
| score_moteur_regles | INT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| alerte_generee | BOOLEAN | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). |  | Alerte |
| moment_alerte | TEXT | Moment où le moteur de règles a levé son alerte. AVANT_EXECUTION ou APRES_EXECUTION (virement instantané, fonds déjà partis). |  | Détection tardive |
| statut_operation | TEXT | Issue de l'opération (ACCEPTEE, REFUSEE après alerte, ANNULEE). |  | Transaction |
| fraude | BOOLEAN | Étiquette d'entraînement, vraie si l'équipe fraude a confirmé la fraude. | Usage_IA.VariableModele | Fraude avérée |
| date_confirmation | DATE | Date à laquelle l'équipe fraude a confirmé la fraude. | Usage_IA.VariableModele | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |

## ia.v_entrainement_cartes

Phase 1. Seule source lue par le modèle de scoring. Pseudonymisée : numéro de carte et appareil remplacés par un pseudonyme HMAC, adresse IP réduite au réseau. Aucun nom, CIN ni date de naissance.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne, Usage_IA.FinaliteFraudeUniquement.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_operation | TEXT | Identifiant unique de l'opération carte dans le système monétique. Format OC + année et mois + 7 chiffres. |  | Transaction |
| horodatage_operation | TIMESTAMP | Date et heure de l'opération carte, à la seconde (AAAA-MM-JJ HH:MM:SS). | Usage_IA.VariableModele | Transaction |
| montant | NUMERIC | Montant débité au client, en dirhams, strictement positif. Décimal à deux chiffres après le point. |  | Montant de l'opération |
| carte_pseudo | TEXT | Pseudonyme du numéro de carte (HMAC-SHA256 tronqué, clé gardée hors du catalogue). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, Usage_IA.VariableModele | Pseudonymisation |
| type_operation | TEXT | Nature de l'opération. Valeurs ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE ; en phase 2, VIREMENT_INSTANTANE ou PAIEMENT_MOBILE. |  | Transaction |
| mode_saisie | TEXT | Façon dont la carte a été lue (PUCE, SANS_CONTACT, PISTE magnétique, ECOMMERCE). |  | Mode de saisie |
| id_commercant | TEXT | Identifiant du commerçant ou du bénéficiaire. Format MER + 6 chiffres. |  | Code MCC |
| mcc | TEXT | Code catégorie du commerçant (MCC), 4 chiffres. |  | Code MCC |
| ville_operation | TEXT | Ville du commerce ou du distributeur au Maroc. Vide pour un paiement à l'étranger. |  | Localisation de l'opération |
| pays_operation | TEXT | Pays du commerce, code ISO à deux lettres. |  | Localisation de l'opération |
| appareil_pseudo | TEXT | Pseudonyme stable de l'appareil. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| reseau_ip | TEXT | Adresse IP tronquée au réseau /24 (dernier octet à 0). | Confidentialite.Interne | Pseudonymisation |
| score_moteur_regles | INT | Score de risque du moteur de règles actuel, de 0 à 100. Alerte à partir de 70. |  | Score de risque |
| alerte_generee | BOOLEAN | Le moteur de règles a-t-il levé une alerte (O/N dans le dépôt, booléen après correction). | Usage_IA.VariableModele | Alerte |
| fraude | BOOLEAN | Étiquette d'entraînement, vraie si l'équipe fraude a confirmé la fraude. | Usage_IA.VariableModele | Fraude avérée |
| date_confirmation | DATE | Date à laquelle l'équipe fraude a confirmé la fraude. | Usage_IA.VariableModele | Fraude avérée |
| type_fraude | TEXT | Typologie de la fraude. Phase 0 (tous canaux) : carte volée, contrefaçon, prise de contrôle de compte, phishing, usurpation d'identité. Phase 1 (cartes) : CARTE_VOLEE, CONTREFACON_CARTE, FRAUDE_ECOMMERCE, FRACTIONNEMENT_ECOMMERCE. Phase 2 (virements et mobile) : PRISE_CONTROLE_COMPTE, MANIPULATION (faux conseiller), VOL_TELEPHONE. |  | Fraude avérée |

## ia.v_evenements_mobile

Phase 2. Journal de sécurité de la banque mobile pseudonymisé, lu par le modèle.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne, Usage_IA.FinaliteFraudeUniquement.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| id_evenement | TEXT | Identifiant unique de l'événement de sécurité. Format EV + 8 chiffres. |  | Événement de sécurité mobile |
| horodatage_evenement | TIMESTAMP | Date et heure de l'événement de sécurité, heure de Casablanca. | Usage_IA.VariableModele | Événement de sécurité mobile |
| client_pseudo | TEXT | Pseudonyme stable du client (HMAC-SHA256 avec clé secrète, 16 caractères). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle, Usage_IA.VariableModele | Pseudonymisation |
| type_evenement | TEXT | Nature de l'événement. NOUVEL_APPAREIL, AJOUT_BENEFICIAIRE, CHANGEMENT_PLAFOND, CHANGEMENT_TELEPHONE, ECHEC_CONNEXION. | Usage_IA.VariableModele | Événement de sécurité mobile |
| appareil_pseudo | TEXT | Pseudonyme stable de l'appareil. | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| reseau_ip | TEXT | Adresse IP tronquée au réseau /24 (dernier octet à 0). | Confidentialite.Interne | Pseudonymisation |
| resultat | TEXT | Issue de l'événement de sécurité. OK ou ECHEC. |  | Événement de sécurité mobile |

## ia.v_groupes_equite

Phase 1. Tranche d'âge et région de chaque carte pseudonymisée. Sert uniquement à mesurer l'équité des décisions du modèle ; interdite comme variable du modèle.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| carte_pseudo | TEXT | Pseudonyme du numéro de carte (HMAC-SHA256 tronqué, clé gardée hors du catalogue). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| tranche_age | TEXT | Âge du client au moment de l'opération, par tranche de 10 ans. | Confidentialite.Interne | Client particulier |
| region | TEXT | Région administrative de résidence du porteur. Sert uniquement à mesurer l'équité. | Confidentialite.Interne | Localisation de l'opération |

## ia.v_groupes_equite_clients

Phase 2. Tranche d'âge et région de chaque client pseudonymisé. Sert uniquement à mesurer l'équité ; interdite comme variable du modèle.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne, Usage_IA.FinaliteFraudeUniquement.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| client_pseudo | TEXT | Pseudonyme stable du client (HMAC-SHA256 avec clé secrète, 16 caractères). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| tranche_age | TEXT | Âge du client au moment de l'opération, par tranche de 10 ans. | Confidentialite.Interne, Usage_IA.AttributEquite | Client particulier |
| region | TEXT | Région administrative de résidence du porteur. Sert uniquement à mesurer l'équité. | Confidentialite.Interne, Usage_IA.AttributEquite | Localisation de l'opération |

## ia.v_pont_cartes_clients

Phase 2. Pont entre les silos : chaque carte pseudonymisée et son client pseudonymisé, avec la même clé HMAC. Permet de croiser cartes, virements et banque mobile sans lever le pseudonyme.

Type : View. Propriétaire : Ilyas Ben Alla. Classification : Confidentialite.Interne, Usage_IA.FinaliteFraudeUniquement.

| Colonne | Type | Description | Tags | Terme du glossaire |
|---|---|---|---|---|
| carte_pseudo | TEXT | Pseudonyme du numéro de carte (HMAC-SHA256 tronqué, clé gardée hors du catalogue). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
| client_pseudo | TEXT | Pseudonyme stable du client (HMAC-SHA256 avec clé secrète, 16 caractères). | Confidentialite.Interne, Loi_09_08.DonneePersonnelle | Pseudonymisation |
