# CivicBridge



**A digital platform to crowdsource societal challenges and facilitate collaborative problem solving through university and industry partnerships.**

Built with **Django 5**, **Django ORM**, **Django REST Framework**, and **Tailwind CSS**.

## Core Features

1. **Societal Challenge Crowdsourcing**
   - Citizens, NGOs, and municipalities publish real-world challenges with urgency ratings, target beneficiaries, measurable impact metrics, and pilot funding goals.
   - Community upvoting/endorsement and bookmarking with live AJAX updates.

2. **University R&D, Smart Matchmaking & Solution Proposals**
   - Automatic compatibility matching ranks relevant universities and industry partners per challenge.
   - Research labs submit structured proposals with Technology Readiness Level (TRL 1–9), methodology, timeline, and budget.

3. **Tri-Sector Partnerships, Co-Funding Pledges & Milestones**
   - Industry partners and university labs form formal partnerships with defined commitments and live milestone tracking.
   - Sponsors can pledge pilot funding directly on challenges.

4. **Account Onboarding & Custom Admin Dashboard**
   - Creating a new account automatically signs the user in and displays their full **Account Info** (`/accounts/account-info/`).
   - Dedicated **Admin Dashboard** (`/admin-dashboard/`) for managing users, partner organization verification, challenges, and partnerships.

5. **Quick Search & Open JSON REST API**
   - `Ctrl+K` quick search modal (`/api/quick-search/`)
   - `/api/challenges/`, `/api/partnerships/`, `/api/organizations/`

## Running Locally

```bash
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

### Admin Credentials
- **Username:** `Admin`
- **Password:** `Admin@123`
- **Admin Dashboard:** `/admin-dashboard/` (and `/admin/`)
