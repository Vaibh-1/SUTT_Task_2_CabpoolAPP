# CabPool (SUTT Backend Task 2)

A Django website for BITS students to request shared cabs. Students join a queue for their trip, and SU coordinators send cabs off with the most senior students first.

**Live link:** [add after deployment]

## Contents

1. [Setup](#setup)
2. [Data design and admin](#phase-1-data-design-and-admin)
3. [Users, logins and permissions](#phase-2-users-logins-and-permissions)
4. [The student side](#phase-3-the-student-side)
5. [The coordinator panel](#phase-4-the-coordinator-panel)
6. [Deployment](#phase-5-deployment)
7. [Tricky situations](#tricky-situations)

## Setup

1. **Google sign-in:** in the Google Cloud Console, create an OAuth client ID (type: Web application) with this redirect URI, including the last slash: `http://127.0.0.1:8000/accounts/google/login/callback/`
2. **Environment:** copy `.env.example` to `.env` and fill it in.

| Variable | What it is |
|---|---|
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | From the Google Cloud Console |
| `EMAIL_USER`, `EMAIL_PASSWORD` | A Gmail address and its app password. Leave empty to print emails in the terminal instead |

[check: add any other variable your settings read, such as `SECRET_KEY`]

3. **Run it:**

```
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py load_cabs uploads/cabs.json
uv run python manage.py runserver
```

[check: the `load_cabs` file path. Also say how destinations and time slots get created on a fresh database, because `load_cabs` skips rows whose destination or slot doesn't exist]

4. **Make a coordinator:** they sign in once with Google. Then the superuser opens `/admin/`, goes to Users, picks them and adds them to the coordinator group. "Staff status" stays off. On a new database, first create the group and give it the "Can delete cab" permission.

---

## Phase 1: Data design and admin

### Schema

```
User 1───1 StudentDetails

Destinations 1───< Cab >───1 available_time_slots
     │ 1             │ 1              │ 1
     │               │ (SET_NULL)     │
     └──< RideRequest >───────────────┘
              │ >──1 User (CASCADE)
```

| Model | Fields | Notes |
|---|---|---|
| Destinations | name | Unique, ignoring upper and lower case |
| available_time_slots | timeSlots | For example Morning, Evening |
| Cab | driver_name, seats, destination, travel_date, time_slot, fare, status (OPEN / DISPATCHED), dispatch_time | `dispatch_time` is empty until the cab leaves |
| RideRequest | user, destination, time_slot, travel_date, request_time, status (WAITING / ASSIGNED / CANCEL), cab | `cab` is empty until dispatch. `cab.passengers` lists a cab's requests |
| StudentDetails | user, mobile_no, hostel, joining_year | One per student |

### Why this design

- **Destinations and time slots are separate tables,** so names are never retyped and "delhi" can't become a second "Delhi".
- **A RideRequest stores destination, slot and date itself,** because it waits in the queue before any cab is assigned.
- **There is no Trip table.** A trip has no data of its own. It is only a combination of destination, date and slot, so I group by those three fields instead of keeping another table in sync.
- **Status uses choices** (TextChoices), so only fixed values are allowed.

### Rules and how they are enforced

- **Year from email.** `f2026XXXX@...` means the student joined in 2026. The academic year starts in August, so before August the current year is `this year - joining year`, and from August it is one more. [check: match this to your `academic_year()`]
- **Seniority uses the joining year.** It is read from the email and stored in `StudentDetails` when the student saves their details. It never changes, so nothing has to be updated every August, and the database can sort by it.
- **Students past 5th year** are ranked by joining year like everyone else, so an earlier joining year is always more senior. Reason: it is one simple rule with no special case. [edit in your own words]
- **One Waiting request per trip.** A `UniqueConstraint` on (user, destination, time slot, travel date) that applies only when status is WAITING. It is in the database, so no form or script can get around it. Cancelled and assigned requests don't block a new one.
- **No past dates.** A `no_past_date` validator on `travel_date` for both Cab and RideRequest. It runs in forms, the admin and `full_clean()`.

### Delete behaviour

| Deleting | Effect | Why |
|---|---|---|
| Destination or time slot | `PROTECT`: blocked while cabs or requests use it | Trips should never vanish silently |
| Cab | Its requests get `cab = NULL`, and a `pre_delete` signal sets them back to WAITING | Students return to the queue |
| User | `CASCADE`: their requests are deleted too | A request means nothing without its student |

### Loading cabs

`load_cabs <file>` reads cabs from a JSON file. Bad rows (missing keys, bad values, unknown destination or slot, past date) are skipped with a message that says the row and the reason. Running it twice doesn't create duplicates. [check: say how you detect duplicates]

### Admin

For the developer, not for coordinators.

- **Cab:** list shows driver, destination, date, slot, seats and status. Filter by destination, date and status, search by driver.
- **RideRequest:** list shows user, destination, slot, date, status and cab. Filter by destination, status and date, search by email.
- **Custom actions on RideRequest:** cancel, set to waiting, set to assigned. [check: list the ones you actually made]

---

## Phase 2: Users, logins and permissions

### How the Google sign-in works (OAuth 2.0)

I used `django-allauth`. The app never sees the user's Google password.

1. **Click login.** The user clicks "Login with Google" on the home page.
2. **Sent to Google.** The browser goes to Google with our client ID, the redirect URI, what we want to read (profile and email) and a random `state` value.
3. **User signs in** on Google's own page.
4. **Google sends them back** to our callback URL with a short-lived, one-time `code` and the same `state`. allauth checks that the `state` matches, so a fake callback is rejected.
5. **Code is exchanged.** Our server sends the `code` and our client secret directly to Google and gets a token. The secret never goes through the browser.
6. **We learn who they are.** allauth gets the user's name and email.
7. **BITS check.** Our adapter checks the email before the login finishes.
8. **Logged in.** On the first sign-in a Django `User` is created. Django starts a session and gives the browser a session cookie, which is how it knows `request.user` on later pages.

### BITS accounts only

`BitsOnlyAdapter` stops the login if the email does not end with `@pilani.bits-pilani.ac.in`. The check is on our server, so it can't be skipped from the browser. There is no username and password sign-up. [check: `/accounts/signup/` shows no password form]

### Phone and hostel

- Collected on first sign-in and stored in `StudentDetails`. The phone is text (10 digits, starting with 6 to 9), and the hostel is a fixed list.
- The view sets the user from `request.user`, so nobody can fill in details for someone else.
- The `fill_the_details_form_first` decorator sends students without details back to the form, so they can't request a ride until it is done.

### Roles

Roles use Django's groups and permissions, not usernames.

| | Student pages | Coordinator pages | Admin |
|---|---|---|---|
| Logged out | Sent to login | Sent to login | Admin login page |
| Student | Opens | 403 | Refused |
| Coordinator | Opens [check: or blocked?] | Opens | Refused |

- **Coordinators** are in a group with the `rides.delete_cab` permission. Every coordinator view checks it, including the ones that only accept POST.
- **Superusers** are the only ones who can use the admin.
- **Logged-out users** are sent to log in and then returned to the page they wanted. [check]
- **Other students' data:** every page with an ID in the URL also checks that the request or cab belongs to the signed-in student. If not, they get a 404.

---

## Phase 3: The student side

| Page | What it does |
|---|---|
| Trip board | Upcoming cabs with their seats, and how many students are waiting per trip |
| New request | Only existing destinations and no past dates |
| My requests | Every request with its status. Waiting ones show "You are 3rd of 7" |
| Edit / Cancel | Only the owner, and only while the request is Waiting |
| My cab | Driver, cabmates' names and phones, and the fare share |

- **Queue position** is counted in the database: the number of Waiting requests ahead of you, plus one. It follows the same order as dispatch.
- **Editing a request resets its request time,** if something changed. Reason: it is a request for a new trip, so it shouldn't jump ahead of students who already asked for that trip. [edit in your own words]
- **No duplicates on refresh:** every successful form ends with a redirect (Post/Redirect/Get), and the database constraint is a second safety net.
- **Phone numbers** are only shown on My cab, which gives a 404 to anyone who isn't in that cab.
- **Shared layout:** every page extends `base.html`.

---

## Phase 4: The coordinator panel

### The queue

`Cab.waiting_queue()` returns the Waiting requests for the cab's trip, sorted by the database: joining year first (most senior), then request time (earliest), then request ID, which settles exact ties.

### Find Matches and Dispatch

Both use the same method, `Cab.find_matches()`, which takes the first students in the queue up to the number of seats. That is why the preview always agrees with Dispatch if nothing changes in between. The preview only reads and never saves.

Dispatch does everything in one transaction: it marks the cab as dispatched, saves the dispatch time and gives each student their seat. If anything fails halfway, all of it is undone. If nobody is waiting or the cab has already left, nothing changes. The fare is split equally between the passengers.

### Emails

Each passenger gets their own email with the trip, driver and fare share, so students don't see each other's addresses. They are sent through Gmail **after** the transaction has finished, because:

- if an email fails, the dispatch must not be undone, as others may already have been told their cab is confirmed;
- the database rows shouldn't stay locked while we wait for Gmail.

One failed email is logged, and the rest still go out.

### No double-booking

**The problem:** two coordinators dispatch at the same moment. Both read "Rahul is waiting" before either has saved, so Rahul ends up in two cabs. A transaction alone doesn't stop this.

**The fix:** `select_for_update()` locks the rows it reads until the transaction ends. Dispatch takes two locks:

| Lock | Protects against |
|---|---|
| The cab, which is also read again from the database | Two clicks on the **same** cab. The second one waits, then sees the cab is already dispatched and does nothing |
| The matched ride requests | Two **different** cabs for the same trip. The second one waits, then gets the next students in the queue |

Editing and cancelling a request, and editing and removing a cab, lock their row too, so they can't overwrite a dispatch that is happening at the same time.

**Does it work on our database?**

- **PostgreSQL** (live site) supports row locks, so the second dispatch waits a moment and then continues.
- **SQLite** (development) ignores `select_for_update()`. It allows only one writer at a time for the whole database, so the second dispatch fails with "database is locked" and is undone. Nobody is double-booked, but that coordinator has to click again.

[check: after deployment, dispatch two cabs for one trip at the same time on PostgreSQL and write what you saw]

### Managing cabs and destinations

Coordinators add, edit and remove them from the panel, never the admin. The forms use the same models, so the Phase 1 rules still apply. Only open cabs can be edited or removed. A destination that is still in use can't be removed, and the coordinator sees a message saying why.

### Dashboard

Students waiting per trip, cabs dispatched today, free seats in open cabs, and trips with no open cab. Each one is a single database query (`Count`, `Sum`, `GROUP BY`, `NOT EXISTS`), so the page runs 4 queries however many requests there are.

---

## Phase 5: Deployment

[to write: host, how it is deployed, production settings, where the environment variables are set, how data survives a restart, and how the evaluators get coordinator access]

---

## Tricky situations

1. **Cancel after preview.** The preview saves nothing. Dispatch reads the queue again, so the cancelled student is no longer in it and the next one gets the seat. If the cancel comes during the dispatch, it waits. If the dispatch gives that student a seat, the cancel gets a 404 and the seat stays theirs.

2. **Same year, same second.** The lower request ID goes first. IDs are unique, so the database always gives the same order.

3. **Editing a dispatched cab.** Not allowed. The passengers have already been emailed their fare share, and changing the seats or fare would make that wrong. The edit page gives a 404 for a dispatched cab.

4. **Deleting things.** A destination with waiting requests can't be deleted (`PROTECT`). A dispatched cab can't be removed from the coordinator panel, so students keep their ride details. If the developer deletes one in the admin, its students go back to Waiting.

5. **No cabs left.** Requests stay in the queue as Waiting. The student still sees their position, and the trip shows on the dashboard under "Trips with no open cab", so coordinators know to add one. A new cab for that trip can pick them up straight away.

6. **10,000 requests.**
   - **Indexes:** Django adds one for every foreign key, and the unique constraint adds one for Waiting requests. [to do: decide if you need another index for the queue filter (destination, date, slot, status), then write which and why]
   - **Queries per page,** not counting the few for login and permissions:

   | Page | Queries |
   |---|---|
   | Trip board | 2 |
   | My requests | 1, plus 2 for each Waiting request |
   | My cab | about 5 |
   | Coordinator panel | 1 |
   | Find Matches | about 4 |
   | Dashboard | 4 |

   My requests grows with one student's own Waiting requests, which are few, not with the total. [check: confirm these with django-debug-toolbar]
