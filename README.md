# Vintage Star Wars Treasure Hunter

Cloud-hosted hourly eBay.co.uk searches, misspelling variants, an online dashboard, and email alerts to **espen.jorgensen@lyse.net**. Covers potential 1977–1985 Kenner, Palitoy, Meccano figures, vehicles, packaging, and merchandise. No price ceiling. Results are **candidates**, not authenticated vintage items or confirmed bargains.

## Deploy (GitHub Actions + GitHub Pages)

1. Create a **public GitHub repository** and upload the **contents** of this folder (including `.github`). A public repository makes the dashboard data publicly viewable; do not use it for private purchase notes. You can instead use a private repo with a hosting plan supporting private Pages.
2. Register at https://developer.ebay.com/ and obtain **production** application Client ID and Client Secret with Browse API access. Access/eligibility and API quotas depend on eBay's developer requirements.
3. In GitHub repo **Settings → Secrets and variables → Actions**, create repository secrets `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET`.
4. Configure a sender email account or SMTP relay. Add `SMTP_HOST`, `SMTP_PORT` (465 or 587), `SMTP_USER` (the sending email address), and `SMTP_PASSWORD` (an SMTP-specific credential, not your regular password where possible). The recipient is preconfigured as espen.jorgensen@lyse.net. For Microsoft 365, ordinary username/password SMTP may be disabled; use a supported SMTP relay or provider such as Brevo with SMTP credentials.
5. In repo **Settings → Pages**, choose **Deploy from a branch**, branch **main**, folder **/docs**. If your default branch is not `main`, select that branch. Dashboard URL will be `https://YOUR-USERNAME.github.io/YOUR-REPO/`.
6. Open **Actions → Vintage Star Wars Hunter → Run workflow** for the first scan. Then it is scheduled hourly at minute 7 UTC. GitHub scheduled jobs can be delayed or skipped under load; this is best-effort, not a strict real-time SLA. GitHub may disable scheduled workflows in inactive public repos.

## Notes

- The API uses `EBAY_GB`, but some listings may be outside the UK. The dashboard displays prices in their original listing currency; it does not convert currencies.
- The script searches both auctions and fixed-price listings. Depending on eBay API access and marketplace behavior, some results may be unavailable. Query failures are logged.
- The scoring system prioritizes rare names, vintage terms, and ambiguous lots; it does **not** appraise values. Reproductions can slip through and genuine items can be missed.
- Email contains up to 30 new finds per run; the dashboard keeps the latest 1,500. No email is sent if there are no new results. If SMTP isn't configured, data updates but emails are skipped.
- eBay may require additional Browse API approvals. Check API availability before relying on unattended monitoring.
- For a private dashboard or stronger scheduling guarantees, use a private hosting service and dedicated scheduler rather than public GitHub Pages.
