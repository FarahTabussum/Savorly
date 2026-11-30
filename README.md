# Savorly

**Live Link :** [Click here](https://savorly-95gm.onrender.com)

Savorly is a responsive Django recipe-sharing web application built around a community of home cooks and approved chefs. It includes account registration, role-aware authentication, admin-managed chef approval, email notifications, and chef-only recipe management.

The project uses Django's built-in authentication and admin systems, SQLite for local data, server-rendered templates, Bootstrap 5, custom CSS, and a small amount of vanilla JavaScript.

## Features

### Public landing and navigation

- Responsive Savorly landing page with separate **User**, **Chef**, and **Admin** entry points.
- Shared navigation for Home, Recipe, and Chef's Table pages.
- Current-page highlighting in the navigation.
- Welcome message and CSRF-protected logout button for signed-in users.
- Responsive layout for desktop, tablet, and mobile screens.
- Semantic headings, labeled forms, keyboard focus styles, accessible error states, image alternative text, an accessible table caption, and reduced-motion support.
- Dismissible success, error, and informational messages.
- Custom Savorly branding, favicon, hero image, and theme.

### User accounts

- Immediate user registration through `/register/user/`.
- Optional email address for regular users.
- Password confirmation and Django password validation.
- Username validation, case-insensitive duplicate detection, and a 150-character limit.
- Automatic login after successful user registration.
- A one-to-one profile with the `User` role.
- Role-aware login and logout.
- Password show/hide controls.
- Safe internal `next` redirect handling after login.
- Approved chefs are sent to the recipe page after login; regular users return to the home page.
- Administrators and Django staff accounts are directed to the secure Django admin login instead of the public login.

### Chef applications and approval

- Chef registration through `/register/chef/`.
- Required, validated email address for chef applications.
- New chef accounts are created as inactive and remain unable to sign in until approval.
- Each application records its request time and current approval status.
- Public login explains when an application is pending, removed, inactive, or not yet approved.
- Admin approval activates the chef account and records the approving administrator and approval time.
- Approval email includes the chef's username and a role-specific sign-in link.
<<<<<<< Updated upstream
=======
- Chef applications do not send an email at submission time; the notification is sent after an administrator approves the application.
>>>>>>> Stashed changes
- Administrators can resend approval emails to approved chefs.
- Administrators can remove chef access, deactivate the account, and record the removal time and reviewer.
- Removed chefs can reapply with the same username; registration updates their email and password and returns the profile to pending status.
- Registration, reapplication, approval, and removal use database transactions to protect concurrent account changes.

### Chef administration

The Django admin is branded as **Savorly administration** and provides:

- Separate **User profiles** and **Chef profiles** views.
- User-profile filtering by account activity.
- Chef-profile filtering by approval status and account activity.
- Search by username, email, or first name.
- Approval timestamps and approving/removing administrator audit fields.
- Bulk actions to:
  - approve pending chef registrations,
  - resend approval emails, or
  - remove chef profiles.
- Email delivery failures reported to the administrator without rolling back a successful approval.
- Protection against manually adding or deleting profiles from these community profile admin pages.
- Removed chef profiles are hidden from the normal chef-profile list.
- Django's built-in user and group administration remains available for accounts managed outside public registration.
- Recipe records are not registered in the Django admin.

The model supports `Pending approval`, `Approved`, `Rejected`, and `Removed` states. The current admin actions implement approval, resend, and removal; there is no dedicated reject action.

### Recipe management

All recipe tools currently require an **approved chef** account.

- Add recipes with:
  - a required name of up to 100 characters,
  - a required full description, and
  - an optional uploaded image.
- Store uploaded images under `media/recipe_images/`, with browser-side `image/*` filtering and Pillow-backed image validation.
- Automatically associate newly created recipes with the signed-in chef.
- Browse every submitted recipe on the Chef's Table, newest first by descending database ID.
- Show the total recipe count and provide an empty-state call to action.
- Preview descriptions to 30 words in the recipe table.
- View a recipe's complete description with line breaks, image, and author on a dedicated details page.
- Graceful "No image" placeholders for recipes without an uploaded image.
- Update only recipes owned by the signed-in chef.
- Preserve an existing image when editing unless a replacement is submitted, with a clear control for removing it.
- Hide update and delete actions for other chefs' recipes; recipes without an owner are view-only.
- Prevent regular users and other non-chef accounts from accessing recipe management pages.
- Return helpful Django messages after recipe creation, updates, and deletion.
- Legacy route aliases are retained for Chef's Table and recipe update URLs.
- Legacy POST field names (`name` and `description`) are accepted alongside the current `recipe_name` and `recipe_description` fields.
- **My Saved Recipes** (bookmarks): any signed-in user — chef **or** regular user — can save/unsave recipes privately; see **Saved recipes (bookmarks)** below, `/saved/`, `POST /recipes/<id>/save/`, `POST /recipes/<id>/unsave/`, and the `vege.Bookmark` model.

#### Saved recipes (bookmarks)

- Any signed-in user — approved chef **or** regular user — can save recipes for later and unsave them.
- Saving is **private and silent**: it does not notify the chef, does not affect like/comment counts, and is not shown to others.
- Save/unsave buttons appear on each recipe's details page; a **Saved** link in the navbar opens **My Saved Recipes** (`/saved/`), newest-saved first, with a remove control and an empty state.
- **My Saved Recipes** (`/saved/`, `vege/templates/saved_recipes.html`, `saved-recipes-page`) is a responsive **table with one row per saved recipe and three columns**: image · description (name, meta, preview) · narrow **Remove** column (`saved-table` / `saved-table-wrap`; `.saved-col--media` / `.saved-col--desc` / `.saved-col--remove`; `.saved-cell-*`; mobile card layout under `@media (max-width: 768px)` / `(max-width: 420px)`; `No image` fallback). Styles live in `home/static/home/css/site.css` under `/* SAVED RECIPES PAGE */`, using the app palette (`--cream`, `--paper`, `--ink`, `--ink-soft`, `--sage*`, `--line`, sage/rust accents) and honoring `prefers-reduced-motion`. `base.html` cache-busts with `?v=saved-recipes-table`.
- Saving is idempotent (one bookmark per user per recipe); removing a recipe or a user removes their bookmarks. Only the owner can remove their own bookmark.
- POST `/recipes/<id>/save/` and POST `/recipes/<id>/unsave/` (CSRF-protected, login required; safe internal `next` redirect back, defaulting to the recipe page; `/saved/` passes `next=/saved/`).
- Backed by the `vege.Bookmark` model (`recipe`, `user`, `created_at`; `unique_together = ("recipe", "user")`; `related_name="saved_recipes"` on `User`, `related_name="bookmarks"` on `recipe`); migration `vege/migrations/0008_bookmark.py`.

### Email notifications

Chef approval emails are sent through Django's email framework.

- Gmail-compatible SMTP defaults are already configured.
- SMTP is selected automatically when `EMAIL_HOST_USER` and `EMAIL_HOST_PASSWORD` are present.
- Without SMTP credentials, email is safely printed to the server console.
- The public URL used in sign-in links is configurable.
- A Windows PowerShell helper securely prompts for a Gmail app password and stores the SMTP settings for the current Windows user.

### Health check

- `GET /health` returns HTTP 200 with:

```json
{ "status": "ok" }
```

- Other HTTP methods are rejected.
- This is an application-liveness check only; it does not verify database connectivity, migration state, media storage, static files, or SMTP.

<<<<<<< Updated upstream
=======
### UI behavior and states

- The application uses full-page HTML form submissions; there is no SPA, client-side router, REST client, or asynchronous recipe state.
- The only client-side state is password visibility, the selected login-role styling, and dismissed flash messages.
- Successful registration, login, recipe actions, and admin actions use shared Django flash messages.
- Registration and login validation errors render with HTTP 400 and field-level messages; invalid recipe forms re-render with HTTP 200 and form errors.
- Anonymous access to protected pages redirects to login, non-chef access redirects home, missing recipes return 404, and unsupported logout/health methods return 405.
- The Chef's Table provides an explicit empty state; recipes without images have table, details, and update-page fallbacks.
- There are no spinners, skeleton screens, upload-progress indicators, disabled-submit states, or custom 403/404/500 templates.
- The mobile navbar wraps its links rather than using a hamburger menu, and the wide recipe table uses horizontal scrolling.
- Keyboard focus styles, `aria-current`, `aria-live`, `aria-invalid`, fieldset/legend login controls, semantic tables, and reduced-motion preferences are supported.
- There is currently no skip-to-content link, and recipe form field errors are not fully connected to `aria-describedby`.

>>>>>>> Stashed changes
## Technology

| Component      | Technology                                                |
| -------------- | --------------------------------------------------------- |
| Backend        | Django 6.1.1                                              |
| Language       | Python 3.13 (verified locally)                            |
| Database       | SQLite                                                    |
| Authentication | Django authentication and sessions                        |
| Admin          | Django admin                                              |
| Templates      | Django templates                                          |
| UI             | Bootstrap 5.3.8 CDN, custom CSS, vanilla JavaScript       |
| Fonts          | Google Fonts: DM Sans and DM Serif Display                |
| Images         | Django `ImageField` with Pillow 12.3.0 (verified locally) |
| Email          | Django SMTP/console email backends                        |

> The repository does not currently include a `requirements.txt` or `pyproject.toml`. Install the versions listed above, or compatible versions supported by your environment.

## Quick start

### 1. Prerequisites

Install:

- Python 3.13
- Django 6.1.1
- Pillow

Internet access is needed if you want the Google Fonts and Bootstrap assets loaded from their CDNs.

### 2. Create a virtual environment

From the project directory:

```powershell
cd D:\Savorly
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS/Linux, activate it with:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install "Django==6.1.1" "Pillow==12.3.0"
```

### 4. Apply database migrations

```powershell
python manage.py migrate
```

The project uses the root-level `db.sqlite3` database. This database is already present in the repository and may contain existing data; back it up before applying migrations, and do not delete it unless you intend to reset the local database.

Two migrations also transform existing data: an earlier profile migration marks pre-existing chef profiles as approved, and the recipe-owner migration backfills legacy recipes only when exactly one chef profile can be identified.

### 5. Create an administrator

```powershell
python manage.py createsuperuser
```

This account signs in at `/admin/`. Administrator registration is intentionally unavailable through the public site.

### 6. Start the development server

```powershell
python manage.py runserver
```

Open <http://localhost:8000/>.

## Typical usage

### Register a regular user

1. Open the home page.
2. Select **User**.
3. Enter a username, optional email, and matching passwords.
4. Submit the form; the account is activated and signed in immediately.

### Register and approve a chef

1. Open the home page.
2. Select **Chef**.
3. Submit the application with a valid email address.
4. Sign in to `/admin/` as a superuser.
5. Open **Chef profiles**.
6. Select the pending chef and choose **Approve selected chef registrations**.
7. The account becomes active and the application attempts to send an approval email.
8. The chef can sign in from `/login/?role=chef` and is taken to `/recipes/`.

### Add a recipe

1. Sign in as an approved chef.
2. Open `/recipes/` or **Recipe** in the navigation.
3. Enter a recipe name and description, optionally attach an image, and submit.
4. Open **Chef's Table** to view all community recipes.
5. Use the owner's **Update** or **Delete** actions to manage the recipe.

## URL reference

| URL                    | Methods             | Access        | Purpose                               |
| ---------------------- | ------------------- | ------------- | ------------------------------------- |
| `/`                    | GET                 | Public        | Landing and account-type selection    |
| `/register/user/`      | GET, POST           | Public        | Register a regular user               |
| `/register/chef/`      | GET, POST           | Public        | Apply for chef access                 |
| `/login/`              | GET, POST           | Public        | User/chef login                       |
| `/logout/`             | POST                | Signed in     | Sign out                              |
| `/health`              | GET                 | Public        | JSON health check                     |
| `/recipes/`            | GET, POST           | Approved chef | Add a recipe                          |
| `/chefs-table/`        | GET                 | Approved chef | Browse community recipes              |
| `/recipes/<id>/`       | GET                 | Approved chef | View recipe details                   |
| `/recipes/<id>/save/`  | POST                | Signed in     | Save a recipe (bookmark)              |
| `/recipes/<id>/unsave/`| POST                | Signed in     | Remove a saved recipe                 |
| `/saved/`              | GET                 | Signed in     | My Saved Recipes                      |
| `/update_recipe/<id>/` | GET, POST           | Owning chef   | Edit a recipe                         |
| `/delete_recipe/<id>/` | GET                 | Owning chef   | Delete a recipe                       |
| `/admin/`              | Standard admin URLs | Staff/admin   | Manage users, chefs, and applications |

Unauthenticated users who open a protected page are redirected to login. Signed-in non-chefs are redirected to the home page with an explanatory message.

## Email configuration

The project reads email settings directly from environment variables. It does not automatically load a `.env` file.

| Variable               | Default                     | Description                                |
| ---------------------- | --------------------------- | ------------------------------------------ |
| `EMAIL_HOST`           | `smtp.gmail.com`            | SMTP server                                |
| `EMAIL_PORT`           | `587`                       | SMTP port                                  |
| `EMAIL_HOST_USER`      | Empty                       | SMTP account/email address                 |
| `EMAIL_HOST_PASSWORD`  | Empty                       | SMTP password or app password              |
| `EMAIL_USE_TLS`        | `true`                      | Enables TLS; accepts `1`, `true`, or `yes` |
| `DJANGO_EMAIL_BACKEND` | Automatically selected      | Optional Django email backend override     |
| `DEFAULT_FROM_EMAIL`   | SMTP user or local fallback | Sender shown in approval emails            |
| `PUBLIC_SITE_URL`      | `http://localhost:8000`     | Base URL used in chef sign-in links        |

### Gmail helper (Windows PowerShell)

```powershell
.\scripts\configure_gmail_email.ps1 `
  -SenderEmail "you@gmail.com" `
  -PublicSiteUrl "http://localhost:8000"
```

The script prompts for a Gmail app password, saves the settings as current-user environment variables, and instructs you to restart your terminal, IDE, and Django server.

### Local development without SMTP

Leave the SMTP username and password unset. Django will use the console email backend, and approval messages will appear in the terminal running `runserver`.

## Data model

### `home.Profile`

- One-to-one relationship with Django's built-in `User`.
- Roles: `User`, `Chef`, and `Admin`.
- Chef approval status and request/approval/removal timestamps.
- Optional references to the administrators who approved or removed the chef.
- Proxy models provide separate admin lists for user and chef profiles.

### `vege.recipe`

- Recipe name.
- Full recipe description.
- Optional image stored under `recipe_images/`.
- Optional author reference to Django's `User`.
- The author is set automatically for newly posted recipes.
- If an author account is later deleted, the recipe remains available with an unknown author.
