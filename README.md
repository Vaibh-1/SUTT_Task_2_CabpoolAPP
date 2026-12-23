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
