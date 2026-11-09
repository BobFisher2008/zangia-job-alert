# Zangia data job alert

GitHub Actions checks Zangia's public search feed at minute 17 of every hour. New data analyst, data scientist, data engineering, tech architect (data, cloud, enterprise, solution, application), financial, risk, investment, portfolio, and securities analyst roles are emailed to the address in the `ALERT_EMAIL` repository secret. `seen.json` records listing codes after delivery so a failed email is retried on the next run.

The workflow can also be run manually from the Actions tab. Manual runs send a separate test email. Gmail credentials are stored only in the repository's encrypted Actions secrets.
