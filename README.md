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

| Model                | Fields                                                                                                   | Notes                                                                  |
| -------------------- | -------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Destinations         | name                                                                                                     | Unique, Upper case and lower case are treated same not different       |
| available_time_slots | timeSlots                                                                                                | For example Morning, Evening                                           |
| Cab                  | driver_name, seats, destination, travel_date, time_slot, fare, status (OPEN / DISPATCHED), dispatch_time | `dispatch_time` is empty until the cab leaves                          |
| RideRequest          | user, destination, time_slot, travel_date, request_time, status (WAITING / ASSIGNED / CANCEL), cab       | `cab` is empty until dispatch. `cab.passengers` lists a cab's requests |
| StudentDetails       | user, mobile_no, hostel, joining_year                                                                    | One per student                                                        |

### Why this design

- **Destinations and time slots are separate tables,** so names are never retyped and "delhi" can't become a second "Delhi".
- **A RideRequest stores destination, slot and date itself,** because it waits in the queue before any cab is assigned.
- **There is no Trip table.** A trip has no data of its own. It is only a combination of destination, date and slot, so I group by those three fields instead of keeping another table in sync. 
- **Status uses choices** (TextChoices), so only fixed values are allowed.

### Rules and how they are enforced

- **Year from email.** `f2026XXXX@...` means the student joined in 2026. The academic year starts in August, so before August the current year is `this year - joining year`, and from August it is one more. 
- **Seniority uses the joining year.** It is read from the email and stored in `StudentDetails` when the student saves their details. It never changes, so nothing has to be updated every August, and the database can use it to sort the requests for waiting requests().
- **Students past 5th year** are ranked by joining year like everyone else, so an earlier joining year is always more senior. Reason: It is a simple rule and it gives a super senior a little respect.
- **One Waiting request per trip.** A `UniqueConstraint` on (user, destination, time slot, travel date) that applies only when status is WAITING. It is in the database, so no form or script can get around it. Cancelled and assigned requests don't block a new one.
- **No past dates.** A `no_past_date` validator on `travel_date` for both Cab and RideRequest. It runs in forms, the admin and `full_clean()`.

### Delete behaviour

| Deleting                 | Effect                                                                             | Why                                         |
| ------------------------ | ---------------------------------------------------------------------------------- | ------------------------------------------- |
| Destination or time slot | `PROTECT`: blocked while cabs or requests use it                                   | Trips should never vanish silently          |
| Cab                      | Its requests get `cab = NULL`, and a `pre_delete` signal sets them back to WAITING | Students return to the queue                |
| User                     | `CASCADE`: their requests are deleted too                                          | A request means nothing without its student |

### Loading cabs

`load_cabs <file>` reads cabs from a JSON file. Bad rows (missing keys, bad values, unknown destination or slot, past date) are skipped with a message that says the row and its contents with the reason. Running it twice doesn't create duplicates. [check: say how you detect duplicates]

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
5. **Code is exchanged.** Our server sends the `code` and our client secret directly to Google and gets a token. The secret never goes through the browser. The client secret and the code are stored in the .env so it is not public.
6. **We learn who they are.** allauth gets the user's name and email.
7. **BITS check.** My custom adapter takes the email and check the last part of the mail and only emails ending in "@pilani.bits-pilani.ac.in"
   are accepted.
8. **Logged in.** On the first sign-in a Django `User` is created. Django starts a session and gives the browser a session cookie, which is how it knows `request.user` on later pages.

### BITS accounts only

`BitsOnlyAdapter` stops the login if the email does not end with `@pilani.bits-pilani.ac.in`. The check is on our server, so it can't be skipped from the browser. There is no username and password sign-up. 
As i have turned on `SOCIALACCOUNT_ONLY = True` in the settings so a person can only login through google sign in.

### Phone and hostel

- Collected on first sign-in and stored in `StudentDetails`. The phone is text (10 digits, starting with 6 to 9), and the hostel is a fixed list already defined in the data base.
- The view sets the user from `request.user`, so nobody can fill in details for someone else.
- The `fill_the_details_form_first` is a custom decorator that sends students without details back to the form, so they can't request a ride until it is done.

### Roles

Roles use Django's groups and permissions, not usernames.

| | Student pages | Coordinator pages | Admin |
|---|---|---|---|
| Logged out | Sent to login | Sent to login | Admin login page |
| Student | Opens | 403 | Refused |
| Coordinator | Opens [check: or blocked?] | Opens | Refused |

- **Coordinators** are in a group with the `rides.delete_cab` permission. Every coordinator view checks it also a user after login through google if is assigned coordinator automatically lands on the coordinator page 
- **Superusers** are the only ones who can use the admin.
- **Logged-out users** are sent to log in and then returned to the page they wanted. 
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
- **Editing a request resets its request time,** If a person edits a request then the time of request is reset so he comes later in the queue so it is fair for other students waiting.
- **No duplicates on refresh:** every successful form ends with a redirect (Post/Redirect/Get), and the database constraint is a second safety net.
- **Phone numbers** are only shown on My cab, if another user tries to check a cab the views code check if he has that cab assigned if not the person gets a 404 error.
- **Shared layout:** every page extends `base.html`.\
- **Same request Again:** The database has a unique constraint for the requests so if a person tries to make a similar requests the view catches the Integrity error and tells the user.  

---

## Phase 4: The coordinator panel

### The queue

`Cab.waiting_queue()` returns the Waiting requests for the cab's trip, sorted by the database: The database is filtered according to the requirement first the most senior are given priority then if the year is same the person who requested earlier gets the priority if the request time is same then i used request id the smaller ones get ahead.

### Find Matches and Dispatch

Both use the same method, `Cab.find_matches()`, which takes the first students in the queue up to the number of seats. That is why the preview always agrees with Dispatch if nothing changes in between. The preview only reads and never saves.

Dispatch does everything in one transaction: it marks the cab as dispatched, saves the dispatch time and gives each student their seat. If anything fails halfway, all of it is undone. If nobody is waiting or the cab has already left, nothing changes. The fare is split equally between the passengers.

### Emails

Each passenger gets their own email with the trip, driver and fare share. They are sent through Gmail **after** the transaction has finished, because:

- if an email fails, the dispatch must not be undone, as others may already have been told their cab is confirmed;
- the database rows shouldn't stay locked while we wait for Gmail.

One failed email is logged, and the rest still go out.
A failed email send request should not stop the cab to be dispatched.

### No double-booking

**The problem:** two coordinators dispatch at the same moment. Both read "Rahul is waiting" before either has saved, so Rahul ends up in two cabs. 

**The fix:** `select_for_update()` locks the rows it reads until the work ends. Dispatch takes two locks:

| Lock                                                | Protects against                                                                                               |
| --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| The cab, which is also read again from the database | Two clicks on the **same** cab. The second one waits, then sees the cab is already dispatched and does nothing |
| The matched ride requests                           | Two **different** cabs for the same trip. The second one waits, then gets the next students in the queue       |

Editing and cancelling a request, and editing and removing a cab, lock their row too, so they can't overwrite a dispatch that is happening at the same time.

**Does it work on our database?**

- **PostgreSQL** (live site) supports row locks, so the second dispatch waits a moment and then continues.
- **SQLite** (development) ignores `select_for_update()`. It allows only one writer at a time for the whole database, so the second dispatch fails with "database is locked" and is undone. Nobody is double-booked, but that coordinator has to click again.


### Managing cabs and destinations

Coordinators add, edit and remove them from the panel, never the admin. The forms use the same models, so the Phase 1 rules still apply. Only open cabs can be edited or removed. A destination that is still in use can't be removed, and the coordinator sees a message saying why.
A destination is not case sensitive so Delhi does not let delhi getting added.

### Dashboard

Students waiting per trip, cabs dispatched today, free seats in open cabs, and trips with no open cab. Each one is a single database query (`Count`, `Sum`, `GROUP BY`, `NOT EXISTS`), so the page runs 4 queries however many requests there are.

---

## Phase 5: Deployment

I deployed the server using `render` which also hosts the `Postgres SQL` database for the site.

The environment variables are set during deployment in render itself the format for which is given in the `.env.example` in the repo also there is a variable `ON_LOCAL_HOST` it should be set True if running on a local host in production this should be false it configures DEBUG to off in production and `SESSION_COOKIE_SECURE`   `CSRF_COOKIE_SECURE` to true for deployment.Also a environment variable needs to be setted up for the DATABASE_URL during deployment which tells django where to store the data.

All the data sits in the postgres database in render so if i update the site or the site restarts all the data is safe and is sitting in the database i migrated the database from SQLite on my laptop to renders server.

**IMPORTANT NOTE:** As I am using the free version of render the site might take a minute to load or might give a server error on opening as the server shuts itself down every 15 minutes of idle time `SORRY FOR THE INCONVINENVE`.

---

## Tricky situations

1. **Cancel after preview.** The preview saves nothing. Dispatch reads the queue again, so the cancelled student is no longer in it and the next one gets the seat. If the cancel comes during the dispatch the row is locked during the dispatch so , it waits. If the dispatch gives that student a seat, the cancel gets a 404 and the seat stays theirs.

2. **Same year, same second.** The lower request ID goes first. IDs are unique, so the database always gives the same order.

3. **Editing a dispatched cab.** Not allowed. The passengers have already been emailed their fare share, and changing the seats or fare would make that wrong. The edit page gives a 404 for a dispatched cab and the option to edit the cab is not shown to the user.

4. **Deleting things.** A destination with waiting requests can't be deleted (`PROTECT`). A dispatched cab can't be removed from the coordinator panel, so students keep their ride details. If the developer deletes one in the admin, its students go back to Waiting as it is the default.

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
