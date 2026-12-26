# TeeTrip · Carnet de voyage golf
V1 personnelle, France métropolitaine / Corse. Application web statique installable, sans compte, sans service de synchronisation, sans API externe obligatoire. Les séjours, le profil et les documents restent dans IndexedDB sur l'appareil, avec export et import JSON.

## Utilisation
Servir ce dossier sur HTTPS (GitHub Pages, branche main / racine) ou localhost. Toutes les URLs sont relatives. Le service worker conserve l'interface et les catalogues déjà consultés. En cas de perte du stockage du navigateur, restaurer la sauvegarde JSON.

## Données
Couches séparées : golf (402 sites 18 trous, Data ES et vérifications ; 9 trous et practices issus de Data ES), DATAtourisme (Licence Ouverte), BANCO (ODbL, © contributeurs OpenStreetMap), Atout France (hébergements classés), communes géographiques ouvertes. Les fichiers .json.gz sont lisibles avec gzip. Voir sources.html. Les recherches sont locales sur des instantanés, pas un annuaire exhaustif en direct. Distances à vol d'oiseau, temps de trajets manuels, aucun calcul routier prétendu. Atout France ne fournit pas de coordonnées exactes dans cet export. Les photos sont des illustrations génériques.

## Développement
`python -m http.server 8080` puis ouvrir localhost. Le script scripts/build_catalog.py explique le traitement des fichiers sources téléchargés. 
