# BookSwap: campus book exchange (P04)

XIME Bangalore, PGDM Agile project, Group 2 / Team 3.

BookSwap lets students list, find and request books from each other on campus.

**Live app:** https://bookswap-p04-atuq2z9hmqnqmnc3rvgxzt.streamlit.app/

## Team

| Name | Role |
|---|---|
| Chandana | Product Owner |
| Riya | Scrum Master |
| Suryanshu | Builder |
| Krishna | Builder |
| Nandan | Tester |
| Suranjana | Content |
| Swasti | Designer |

## The problem

Course books at XIME are used for one term and then sit on a shelf, while juniors buy the same titles new.
BookSwap lets students swap, lend, sell or donate those books to each other on campus, safely and only with verified XIME accounts.

## Stories delivered (15 of 15)

| Story | What it does | Where to see it in the app | Tested in |
|---|---|---|---|
| P04-US01 Load 40 sample books | 40 books with covers, details and owner | Browse books | Sprint 1 |
| P04-US02 List a book | Photo, condition, Swap / Lend / Sell (price for Sell) | + List a book | TC01-TC04 |
| P04-US03 Search | Title or author, part words, any capitals | Search box on Browse | TC05-TC08 |
| P04-US04 Filter | Course, genre and exchange type, alone or together | Filters on Browse | TC13 |
| P04-US05 Request a book | Swap offer, pay-at-handover note, My Requests | View details → Request this book | TC09-TC12, TC14-TC16 |
| P04-US06 Test listing, search and request | Sprint 1 test sheet | `docs/testing/` | TC01-TC18 |
| P04-US07 Accept or decline | Reserved, return date for Lend, edit / pause / delete | My Listings | TC17-TC18 |
| P04-US08 Campus handover | Approved points, future time, messages, both confirm → Exchanged, Paid, return reminder, Returned | Handover card under an accepted request | TC33-TC36 |
| P04-US09 Rate, report, verified sign-in | Rate once after an exchange, profile average, Report, Firebase email verification | Handover card, My profile, Report this listing, Sign in | TC37-TC41 |
| P04-US10 Wishlist | Save a book, Now Available match, badge | Wishlist | TC19-TC22 |
| P04-US11 Guidelines and how-to | Fair pricing, condition, safe meeting, approved points, 5 steps | Help | Coordinator approval |
| P04-US12 Usability test | Six students, task script and results | `docs/usability/` | BS-47, BS-48 |
| P04-US13 Reading circle announcements | Coordinator posts; home screen, soonest first; past events hidden | Home screen, Coordinator | TC23-TC25 |
| P04-US14 Donate a book | Donate, can't be requested, coordinator Received, withdraw | My Listings, Coordinator | TC29-TC32 |
| P04-US15 Peer reviews | Stars, 100 words, one review per student | View details → Reviews | TC26-TC28 |

## Try it

- Live app: https://bookswap-p04-atuq2z9hmqnqmnc3rvgxzt.streamlit.app/
- **New student:** tap **Create account** and use your roll number (starting 31) and your college email ending `31blr@xime.org`. These emails count as verified straight away.
- **Used BookSwap before passwords?** Type your college email on the sign-in page and tap **Forgot password?**. Firebase emails you a link to set one.
- **Coordinator tools:** only people whose Role on the Users tab is Coordinator (Chandana) see the **Coordinator** button.

## Download the app

Installable versions are on the [Releases page](https://github.com/SuryanshuGG/bookswap-p04/releases/latest):

| Device | File | How to install |
| --- | --- | --- |
| Android phone | `BookSwap.apk` | Open it and allow "Install unknown apps" when asked |
| Windows laptop | `BookSwap-Setup.exe` | Run it; adds Start menu and desktop shortcuts. If Windows says "protected your PC", tap More info, then Run anyway |
| Windows, no install | `BookSwap-Portable.exe` | Double-click to run |

Both apps open the live BookSwap and keep you signed in. They're built by `.github/workflows/build-apps.yml` from `apps/android` and `apps/desktop`; run that workflow (Actions, Build apps, Run workflow) with a new version number to publish a new release.

## Staying signed in and email alerts

- **Stay signed in:** after you sign in, the browser keeps a signed cookie for 30 days (`bookswap/session_cookie.py`), so a refresh doesn't sign you out. Sign out clears it.
- **Email alerts:** the owner gets an email at their college address when someone requests their book, and the requester gets one when it's accepted or declined (`bookswap/notify.py`). To switch this on, add the team's Gmail address and a Gmail app password to Streamlit Secrets as `smtp_user` and `smtp_password`. Students need their college email on the Users tab to receive alerts.

## How it works

```
 You (browser or phone)
        |
        v
 Streamlit Community Cloud  ---- runs app.py (Python) ---- reads the code from GitHub, branch main
        |                \
        |                 \---- Firebase Authentication: email + password sign-in, password reset emails
        v
 Google Sheet "BookSwap App Data": Books, Users, Requests, Handovers, Reviews ... (one tab each)
```

- **Code:** written in Python on our laptops (VS Code), with Claude as a pair programmer. `app.py` draws the screens; the rules live in `bookswap/`, one file per feature; `tests/` holds the automatic checks.
- **GitHub:** every Jira card gets its own branch (for example `BS-27-search`). We commit there, open a pull request into `main`, review it, and merge.
- **Streamlit Community Cloud:** free hosting connected to this repo. When `main` changes, it pulls the new code and restarts the live app within about a minute.
- **Google Sheets:** our database. The app reaches it through a Google service account, a robot account the sheet is shared with. Reads are cached for 15 seconds (`bookswap/sheet_cache.py`) to stay inside Google's limit.
- **Firebase Authentication:** stores passwords safely and sends password reset emails. We never see or store anyone's password.
- **Keys:** the service account key and the Firebase key are only in Streamlit's Secrets settings, never in this repo. `.streamlit/secrets.toml` is in `.gitignore`.
- **Keep-awake:** free Streamlit apps sleep after 12 hours without visits. `.github/workflows/keep-awake.yml` opens the app each morning, midday and afternoon.

## Run it on your own computer

1. Install Python 3.11 or newer.
2. In this folder, run `pip install -r requirements.txt`.
3. Run `streamlit run app.py` and open the link it prints.

## Where things are

- `app.py`: the app's pages
- `bookswap/data.py`: reads the sample books and users (Excel copy, used when the Sheet isn't connected)
- `bookswap/ui.py`: the book card and cover image
- `bookswap/users.py`: who can sign in, and sign-up for new students
- `bookswap/search.py`: search by title or author
- `bookswap/filters.py`: course and genre filters
- `bookswap/requests.py`: request rules, swap offers and saving requests
- `bookswap/listings.py`: the listing rules, and reading and saving books
- `bookswap/handover.py`, `ratings.py`, `auth.py`: handover, rating and report, verified sign-in (Sprint 2)
- `bookswap/wishlist.py`, `reviews.py`, `donations.py`, `announcements.py`, `help.py`: the other Sprint 2 stories
- `bookswap/sheet_tabs.py`: shared saving for the Sprint 2 Google Sheet tabs
- `bookswap/sheet_cache.py`: shared 15-second cache and retry for Google Sheets reads
- `bookswap/session_cookie.py`: signed cookie that keeps students signed in after a refresh
- `bookswap/notify.py`: email alerts for new requests and answers
- `apps/android`, `apps/desktop`: the installable Android and Windows apps
- `.github/workflows/keep-awake.yml`, `scripts/keep_awake.py`: keep the free app awake in the daytime
- `tests/`: automatic checks (run `python -m pytest tests`)
- `data/BookSwap_40_Books.xlsx`: the 40 sample books, users and lists
- `docs/ai-usage-log.md`: what was written with AI help, task by task
- `docs/screenshots/`: screenshots attached to each pull request
- `docs/testing/`: test sheets with recorded results (Sprint 1 TC01-TC18, Sprint 2 TC19-TC41)
- `docs/usability/`: usability task script and recording sheet
- `docs/po-acceptance.md`: how the Product Owner accepted each story

## Working rules

- Every branch, commit and pull request starts with its Jira key, for example `BS-5 Show book list with cover and title`.
- A builder reviews and merges every pull request.
- No passwords or keys in this repo. They go in Streamlit's secrets settings (see `.streamlit/secrets.toml.example`).

## Credits

- Title page photo: [Tom Hermans on Unsplash](https://unsplash.com/photos/book-lot-on-table-9BoqXzEeQqM), free to use under the Unsplash License.
