# PAC Email Simulator

Outil local de test pour un classifieur de mails PAC (Politique Agricole
Commune). Le simulateur envoie un mélange paramétrable de mails
**PAC-réalistes** et de **mails de bruit** vers une boîte cible, via le
serveur SMTP de votre choix (Gmail app password, Outlook, Fastmail,
n'importe quel SMTP).

- **Backend** : FastAPI + SQLModel/SQLite + aiosmtplib.
- **Frontend** : HTML/CSS/JS vanilla, sans build.
- **Contenu** : templates Jinja2 + Faker (`fr_FR`) — pas de dépendance LLM.

## Démarrage

```bash
uv sync
uv run uvicorn pac_simulator.main:app --reload
```

Puis ouvrez http://127.0.0.1:8000 .

## Flux d'utilisation

1. **SMTP** — entrez les identifiants de la boîte expéditrice. Ils ne sont
   jamais persistés côté serveur.
2. **Simulation** — choisissez l'expéditeur, la cible (boîte du
   classifieur), une plage de mails (min/max) et le ratio PAC.
3. **Aperçu** — pour vérifier qu'un template ressemble à ce que vous voulez,
   sans envoyer.
4. **Historique** — chaque run est enregistré en SQLite avec, pour chaque
   mail envoyé, sa catégorie, son template, son statut (sent/failed) et un
   extrait du corps.

## Test SMTP local sans envoi réel

Pour valider la chaîne sans toucher à un vrai compte, lancez un
attrape-mail local :

```bash
uv run python -m aiosmtpd -n -l localhost:1025
```

Puis dans l'UI : `host=localhost`, `port=1025`, STARTTLS et SMTPS
décochés, `from`/`target` quelconques. Les mails apparaissent dans la
console aiosmtpd.

## Tests

```bash
uv run pytest
```

Les tests couvrent le rendu de tous les templates et un envoi
end-to-end via un `aiosmtpd` in-process.

## Structure

```
src/pac_simulator/
  main.py                 FastAPI app
  api/routes.py           Endpoints /api
  api/jobs.py             Background runner (asyncio.gather + sémaphore)
  generator/base.py       Rendu Jinja2 + contexte Faker
  generator/templates/
    pac/*.j2              ~10 templates PAC (Télépac, MAEC, DPB, ICHN...)
    noise/*.j2            ~10 templates de bruit (newsletters, perso...)
  mailer/smtp.py          Envoi via aiosmtplib
  models.py               Job, SentEmail (SQLModel)
frontend/
  index.html, app.js, style.css
```

## Configuration

Optionnel via variables d'environnement (préfixe `PAC_SIM_`) ou `.env` :

| Variable                  | Défaut             | Rôle |
|---------------------------|--------------------|------|
| `PAC_SIM_DB_PATH`         | `data/simulator.db`| Base SQLite |
| `PAC_SIM_SEND_CONCURRENCY`| `3`                | Envois SMTP en parallèle |
| `PAC_SIM_REQUEST_TIMEOUT_S`| `30`              | Timeout SMTP par mail |
