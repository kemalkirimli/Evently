# Evently - University Event Discovery & Registration Platform

Evently is a web application that brings university events together in one place. Students find events and register for them; organizers create events and follow their participants.

[Installation](#5-installation) · [Running](#6-running-the-application) · [Tests](#7-tests) · [Known limitations](#8-known-limitations) · [Team](#10-team-members--roles)

## 1. Project Purpose and Context

University students often learn about campus events through scattered channels such as social media accounts, student clubs, messaging groups and university websites. Students miss events that interest them, while organizers struggle with managing registrations and tracking participants.

Evently replaces these channels with a single event listing, where registration, capacity and participant lists are handled in the same place.

## 2. Main Features & User Roles

### Guests

* Browse upcoming events, sorted by date.
* Search by keyword and filter by category or date.
* Open an event to see its description, location, date and remaining seats.
* Create a student or organizer account.

### Students

* Register for an event and cancel the registration later.
* See all registered events on the student dashboard, including canceled ones.

### Organizers

* Create events, edit them while they are active, or cancel them.
* See their own events and participants on the organizer dashboard.
* View the participant list of an event and download it as CSV.

### Rules the system enforces

* A student can register for the same event only once.
* Registrations stop when the event is full, canceled or already over.
* Capacity cannot be reduced below the number of registered participants.
* Organizers can manage only their own events.
* Events whose date has passed are marked as completed automatically.

### Project Scope

**In scope (all implemented)**

| Feature | Status |
| --- | --- |
| Event listing and event detail pages | Done |
| Search by keyword, filter by category and date | Done |
| Sign-up, login and logout | Done |
| Separate student and organizer permissions | Done |
| Creating, editing and canceling events | Done |
| Registering for an event and canceling the registration | Done |
| Duplicate registration and capacity checks | Done |
| Student and organizer dashboards | Done |
| Participant list for organizers | Done |
| CSV export of participants (optional in the SRS) | Done |
| Automated tests and documentation | Done |

**Out of scope (not planned for this version)**

* Online ticket payments
* QR-code attendance tracking
* Email and SMS notifications
* Native mobile application
* Advanced analytics and recommendation algorithms
* Direct integration with external university systems (sample event data is used instead)

## 3. Technology Stack

| Area | Tools |
| --- | --- |
| Backend | Python, Flask, Flask-WTF (CSRF protection) |
| Frontend | HTML5, CSS3, Jinja templates |
| Database | SQLite |
| Testing | pytest, pytest-cov, flake8, Locust |
| Collaboration | Git, GitHub Issues, GitHub Project Board |

## 4. System Architecture & Database Design

```
Browser -> Routes -> Services -> Repositories -> SQLite
```

* **Routes** handle requests, check login and role, and render templates.
* **Services** contain the business rules: `AuthService`, `EventService`, `RegistrationService`.
* **Repositories** contain the SQL queries, all of them parameterized.

### Project Structure

```
evently/
├── app/
│   ├── __init__.py        # create_app and blueprint registration
│   ├── config.py
│   ├── db.py              # connections and transactions
│   ├── schema.sql
│   ├── models.py          # User, Event, Registration and enums
│   ├── errors.py          # EventlyError hierarchy and error handlers
│   ├── auth/              # login_required, role_required
│   ├── repositories/
│   ├── services/
│   ├── routes/            # auth, events, registrations, dashboard
│   ├── templates/         # pages and category drawings
│   └── static/css/
├── docs/wireframes/
├── tests/
├── locustfile.py          # load test
├── seed.py                # sample data
├── pytest.ini
└── requirements.txt
```

The database and the generated secret key are stored in `instance/`, which is created on first run and is not committed.

### Main Data Entities

* **User:** `user_id`, `name`, `email`, `password_hash`, `role`, `created_at`
* **Event:** `event_id`, `title`, `description`, `date`, `location`, `organizer_id`, `capacity`, `category`, `status`
* **Registration:** `registration_id`, `user_id`, `event_id`, `registration_time`

Roles are `STUDENT` and `ORGANIZER`. An event is `ACTIVE`, `CANCELED` or `COMPLETED`, and belongs to one of six categories: academic, career, social, sports, arts & culture, technology.

### Quality Attributes

* **Security:** Passwords are stored as hashes, forms are protected against CSRF, protected pages check both login and role, and a session ends if its account no longer exists.
* **Data integrity:** Registration runs in a single transaction, and a unique constraint in the database prevents duplicates.
* **Usability:** Form errors appear next to the related field, and every action ends with a success or error message.
* **Maintainability:** Each layer has its own automated tests.

Layouts of the listing and detail pages are in [docs/wireframes](docs/wireframes/README.md).

## 5. Installation

Requires Git and Python 3.11 or newer.

1. Clone the repository:

   ```
   git clone https://github.com/kemalkirimli/evently.git
   cd evently
   ```

2. Create a virtual environment:

   ```
   python -m venv venv
   ```

3. Activate it:

   * Windows: `venv\Scripts\activate`
   * macOS / Linux: `source venv/bin/activate`

4. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

## 6. Running the Application

1. Load the sample data (optional):

   ```
   python seed.py
   ```

   This **deletes the existing local database** and creates it again with 2 organizers, 3 students and 8 upcoming events.

2. Start the development server:

   ```
   flask --app app run
   ```

3. Open http://127.0.0.1:5000 in the browser.

Add `--debug` to the command to reload the server when the code changes.

### Demo Accounts

Created by `seed.py`, for local use only. The password of every account is `demo12345`.

| Role | Email |
| --- | --- |
| Student | `ayse_y@ornek.edu.tr` |
| Student | `can_ozturk@ornek.edu.tr` |
| Student | `elif_sahin@ornek.edu.tr` |
| Organizer | `t_keser@ornek.edu.tr` |
| Organizer | `mehmet_a@ornek.edu.tr` |

### Configuration

No configuration is needed for local use. A secret key is generated on first run; set the `SECRET_KEY` environment variable to use your own.

## 7. Tests

Run these commands in the root directory of the project:

```
pytest
pytest --cov=app
flake8 app tests
```

The tests cover the models, repositories, services, pages, role permissions, capacity checks and duplicate registrations. Each test uses its own temporary database, so local data is not affected.

### Load Test

With the sample data loaded and the application running, open a second terminal, activate the virtual environment and run:

```
locust -f locustfile.py --host http://127.0.0.1:5000 --headless
```

It adds 10 users every 30 seconds up to 100 and stops after 5 minutes.

### Results

* 209 automated tests pass, with 95% statement coverage.
* Load test on the public event pages: 10,881 requests, no failures, 16 ms average response time.

## 8. Known Limitations

Open issues:

* Searching for `%` or `_` returns events that do not contain the character, because SQL treats both as wildcards.
* Event title, description and location have no length limit of their own. Only the total request size is limited, to 1 MB.
* A password made only of spaces is accepted if it has at least 8 characters.

Accepted for this version:

* Failed login attempts are not limited.
* Anyone can sign up as an organizer; there is no approval step.
* The sign-up page shows when an email address is already registered.
* The application runs on Flask's development server and has not been prepared for production.

Not tested yet:

* Several students registering for the last seat at the same moment.
* The full student journey in a real browser.
* Mobile layout with automated tests.
* Usability with first-time users.

## 9. Collaboration & Branch Workflow

* **`main` branch:** Contains only the reviewed, tested and stable version of the application.
* **Feature branches:** Every task is developed in its own branch, linked to a GitHub issue.
* **Pull requests:** Team members open a pull request when their task is complete.
* **Code review and testing:** At least one other team member reviews the code, and all automated tests must pass before merging into `main`.

## 10. Team Members & Roles

| Team Member | Role | Main Responsibilities |
| --- | --- | --- |
| **Kemal Kırımlı** | Frontend & User Experience | Develop HTML/CSS pages; create event listing, detail, login, and registration interfaces; ensure usability and visual consistency. |
| **Eda Polat** | Backend Development | Implement Flask routes and application logic; develop user authentication, role-based access, and event management operations. |
| **Yunus Yavuz** | Database & Testing | Design the SQLite database schema; implement and verify registration and capacity rules; write `pytest` suites and maintain technical documentation. |
