# CabPool (SUTT Backend Task 2)

A Django website for BITS students to request shared cabs. 


## Phase 1: Data Design and Admin:
## Setup

```
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py load_cabs uploads/cabs.json   # [check: your actual file path/argument]
uv run python manage.py runserver
```

## Schema

```
Destinations 1───< Cab >───1 available_time_slots
     │ 1             │ 1              │ 1
     │               │ (SET_NULL)     │
     └──< RideRequest >───────────────┘
              │ >──1 User (CASCADE)
```

| Model | Fields | Notes |
|---|---|---|
| Destinations | name | Unique, case-insensitive |
| available_time_slots | timeSlots | e.g. Morning, Evening |
| Cab | driver_name, seats, destination, travel_date, time_slot, fare, status (OPEN / DISPATCHED) | |
| RideRequest | user, destination, time_slot, travel_date, status (WAITING / ASSIGNED / CANCEL), cab (nullable) | `cab.passengers` lists a cab's requests |

### Why this design
- **Destinations and time slots are separate tables**, so names are never retyped. A typo like "delhi" vs "Delhi" can't create a second destination (case-insensitive unique constraint).
- **A RideRequest stores destination, slot and date itself** (not only the cab), because a request waits in the queue *before* any cab is assigned.
- **`cab` on RideRequest is nullable**: a waiting request has no cab until dispatch. `related_name="passengers"` gives the reverse lookup `cab.passengers`.
- **Status as choices** (TextChoices) keeps values to a fixed set.

## Rules and how they are enforced

- **Year from email.** An email like `f2026XXXX@...` means joined in 2026. The academic year starts in August, so before August the year is `current_year - join_year`, and from August it is one more. [check: match this to your `academic_year()`]
- **Students past 5th year.** The year is capped at 5, so they tie with 5th years. Reason: they are the most senior, so they get first pick like final-years, and a tie keeps the rule simple instead of ranking by an unbounded number. [edit if your reason differs]
- **One Waiting request per trip.** A conditional `UniqueConstraint` on (user, destination, time slot, travel date) that applies only when status is WAITING. It lives in the database, so forms or scripts can't bypass it. Cancelled and assigned requests don't block a new one.
- **No past dates.** A `no_past_date` validator on `travel_date` for both Cab and RideRequest. It runs through `full_clean()`, forms and the admin (not on raw `save()` or `update()`), so views must call `full_clean()`.

## Delete behaviour

| Deleting | Effect | Why |
|---|---|---|
| Destination | `PROTECT` (blocked while cabs/requests use it) | Prevents silently losing trips |
| Time slot | `PROTECT` | Same reason |
| Cab | Its requests get `cab = NULL` (`SET_NULL`), and a `pre_delete` signal sets them back to WAITING | Students should return to the queue, not vanish |
| User | `CASCADE` (their requests are deleted) | A request means nothing without its student |

Cancelling a request clears its `cab`, so a cancelled request is never touched by the cab-delete signal.

## Loading cabs

`uv run python manage.py load_cabs <file>` reads cabs from a JSON file.
- Bad rows (missing keys, bad values, unknown destination or slot, past date) are **skipped with a message that says the row and the reason**.
- Re-running doesn't create duplicates. [check: say how you detect duplicates, e.g. get_or_create on driver, destination, date, slot]

## Admin

For developers, not coordinators.
- **Cab:** list shows driver, destination, date, slot, seats, status. Filters: destination, date, status. Search: driver name.
- **RideRequest:** list shows user, destination, slot, date, status, cab. Filters: destination, status, date. Search: user email.
- **Custom actions on RideRequest:** cancel selected requests (status CANCEL, cab cleared), set to waiting, set to assigned. [check: list the actions you actually made]


# Phase 2: Users, Logins and Permissions

Students and coordinators sign in with their BITS Google account. What each person can open depends on their role.

## Setup for Google sign-in

1. In the Google Cloud Console, create an OAuth client ID (type: Web application).
2. Add this redirect URI exactly, including the last slash: `http://127.0.0.1:8000/accounts/google/login/callback/`
3. Copy `.env.example` to `.env` and fill in the values:

```
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
```

4. Run `uv sync`, `uv run python manage.py migrate`, then `uv run python manage.py runserver`. Open `http://127.0.0.1:8000/`.

[check: `.env.example` lists every variable your settings read, including `SECRET_KEY` if you moved it to `.env`]

## How the Google sign-in works (OAuth 2.0)

I used `django-allauth` for this. The app never sees the user's Google password.

1. **Click login.** The user clicks "Login with Google" on the home page.
2. **Sent to Google.** allauth redirects the browser to Google with our client ID, the redirect URI, what we want to read (profile and email) and a random `state` value.
3. **User signs in.** This happens on Google's own page.
4. **Google sends them back.** The browser returns to our callback URL with a short-lived, one-time `code` and the same `state`. allauth checks that the `state` matches, so a fake callback from another site is rejected.
5. **Code is exchanged.** Our server sends the `code` and our client secret directly to Google and gets a token back. The secret never goes through the browser.
6. **We learn who they are.** allauth gets the user's name and email from Google.
7. **BITS check.** Our adapter checks the email before the user is logged in (see below).
8. **Logged in.** On the first sign-in, allauth creates a Django `User`. Django then starts a session and gives the browser a session cookie, which is how it knows `request.user` on every later page.

## BITS accounts only

`BitsOnlyAdapter` runs after Google replies but before the login finishes. If the email does not end with `@pilani.bits-pilani.ac.in`, the login is stopped and the user sees a "use your BITS email" page. The check is on our server, so it can't be skipped from the browser.

There is no username and password sign-up. [check: `/accounts/signup/` shows no password form when logged out]

## After login

A small view decides where each person goes:

| Who | Goes to |
|---|---|
| Coordinator | Coordinator page |
| Student with details saved | Student page |
| Student without details | Phone and hostel form |

## Phone and hostel

These are stored in a `StudentDetails` model.

| Field | Type | Why |
|---|---|---|
| user | `OneToOneField` to User (CASCADE) | One student has exactly one set of details |
| mobile_no | Text, 10 digits, starting with 6 to 9 | It is never used for maths. `+91` is the same for everyone, so it is only shown on the page, not stored |
| hostel | Fixed list of bhawans | Avoids typos and different spellings |

- The form does not ask for the user. The view sets it from `request.user`, so nobody can fill in details for someone else.
- Students can open the same form later to edit their details. It updates their row instead of making a new one.
- **The form can't be skipped.** A custom decorator, `fill_the_details_form_first`, sends any student without details back to the form, even if they type the page's URL. It is on the student page now and will go on the ride request pages in Phase 3.

## Roles and permissions

Roles use Django's groups and permissions, not usernames.

- **Student:** any signed-in user without the coordinator permission. New users are students automatically. [check: edit this if your student group is used for anything]
- **Coordinator:** a user in the coordinator group, which has the `rides.delete_cab` permission. The coordinator page checks for this permission.
- **Superuser:** the developer, and the only one who can use the Django admin.

**Making someone a coordinator:** they sign in once with Google. Then the superuser opens `/admin/`, goes to Users, picks them and adds them to the coordinator group. "Staff status" stays off.

| | Student page | Coordinator page | Admin |
|---|---|---|---|
| Logged out | Sent to login | Sent to login | Admin login page |
| Student | Opens | 403 | Refused |
| Coordinator | Opens [check: or blocked, if you added that] | Opens | Refused |

The admin login page still has a username and password, but only for the superuser made with `createsuperuser`. Nobody can sign up there.

## Other rules

- **Logged-out users** who open a protected page are sent to the home page to log in, then returned to the page they wanted. Django remembers it in `?next=` in the URL. [check: log out, open `/student_details/`, log in, and see if you land back there]
- **Other students' data:** the pages so far use `request.user` and have no ID in the URL, so there is nothing to change. Phase 3 pages that do have an ID will also check that the request belongs to the signed-in student. [check: update this after Phase 3]
- **Secrets:** the Google client ID and secret are in `.env`, which is in `.gitignore`. Only `.env.example`, with empty values, is committed. [check: `git log --all --oneline -- .env` prints nothing]
