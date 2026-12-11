# API contract: first feature (lecturer sign-up and review)

Status: DRAFT until the whole team has reviewed it. Frontend, backend and the future mobile app all build against this.

Base URL (local): http://127.0.0.1:8000
Every path below is added to the base URL exactly as written. For example, register is http://127.0.0.1:8000/api/auth/register/
Format: JSON requests and responses.

## Decisions made
- Login uses tokens (JWT), because a mobile app is planned and web and mobile share one login system.
- Approval rule: a lecturer can only be approved with an evaluation score of at least 70 (the pass mark). A missing score (null) counts as below the pass mark. The backend enforces this in the model, so every route is covered: the Django admin edit form, the admin Approve action and any future API. The pass mark is one backend setting. The apps display what the API returns and never hardcode 70.
- The evaluation score is a whole number from 0 to 100, or null before an admin has scored the profile. Admins enter it by hand for now, using the written scoring rubric.
- Lecturers can see their own evaluation score. While it is null, the web and mobile apps show the words "not scored yet" instead of 0.
- A lecturer sees the review note only when their profile has been rejected.
- Admin review stays in the Django admin screen. There are no admin review endpoints in this version.
- There is no log-out endpoint. The app deletes its stored tokens.
- Email verification is required: a user cannot log in until their email is verified.
- Password reset by email will use the same emailed-code approach and the same security rules as verification.
- Register tells the user when an email is already taken, with the message "An account with this email already exists."
- Registering again with an email that belongs to an unverified account refreshes that same record in place (see Register).
- Emails are trimmed and lowercased before saving, comparing or sending. Uniqueness ignores capitalization: Ada@Mail.com and ada@mail.com are the same account.
- Emails are sent through Gmail (SMTP) from a dedicated team account, not anyone's personal one. Revisit before a wider launch, because Gmail has daily sending limits.

## Error format
Every error response has the same shape:
{ "code": "rate_limited", "message": "Too many requests. Try again in 14 minutes.", "retry_after_seconds": 840 }
- code: a stable machine-readable string. Apps decide what to do from the code, never from the message text.
- message: human-readable text the app can show.
- fields: only on validation errors, for example { "email": ["An account with this email already exists."] }
- retry_after_seconds: only on 429 responses. The same number is also sent in the Retry-After header.
Codes:
- validation_error (400): bad or missing input; see fields
- invalid_code (400): wrong, expired or already used verification code
- code_cancelled (400): too many wrong attempts on this code, ask for a new one
- invalid_credentials (401): wrong username or password
- not_authenticated (401): missing or invalid access token
- token_expired (401): access token expired, use the refresh token
- token_invalid (401): refresh token invalid, expired or already used, log in again
- email_not_verified (403): password is right but the email is not verified yet
- permission_denied (403): for example, a student calling a lecturer-only endpoint
- not_found (404)
- rate_limited (429): see retry_after_seconds

## Security rules
Verification codes:
- 6 digits, generated with a cryptographically secure random generator.
- Valid for 15 minutes and usable once.
- Each code is tied to one user and one purpose ("verify_email" now, "reset_password" later). A code made for one purpose is rejected for the other.
- Stored as an HMAC-SHA256 of the code, the user id and the purpose, using a secret key from the environment (.env). Never stored as plain text. Compared in constant time.
- A maximum of 5 wrong attempts per code. After that the code is cancelled.
- Asking for a new code cancels the old one.
Limits on repeated requests (all answered with 429 and a Retry-After header):
- Register: 10 requests per IP address per 15 minutes. Every attempt counts, including ones that fail because the email is already taken.
- Resend code: once per minute per email, at most 5 per hour per email, and at most 20 per hour per IP address.
- Login: after 5 wrong passwords for the same username from the same IP address, that combination must wait 15 minutes. This way an attacker cannot lock someone else out of their own account. In addition, at most 30 wrong passwords per IP address across all usernames per 15 minutes.
- When the backend runs behind a hosting proxy, it must read the user's real IP address, or every user would share one limit.

## Email delivery failures
- The account is saved first, then the code email is sent.
- Register: if sending fails, the account stays unverified and the response is still 201, with "verification_email_sent": false. The app tells the user to tap Resend.
- Resend: always returns the same generic 200 message, even if sending fails, so the endpoint never reveals which emails have accounts. The backend logs every failure for the team.
- Unverified accounts are deleted after 7 days, so a mistyped email cannot block its real owner forever. Only accounts with no other data attached are deleted. If anything refers to an account, it is kept and flagged for an admin instead.

## How tokens work
- Log in returns an access token (valid 15 minutes) and a refresh token (valid 7 days).
- Send the access token on every protected request: Authorization: Bearer <access token>
- When the access token expires, the API answers 401 with code token_expired. Use the refresh token to get a new one.
- Refresh tokens rotate: every refresh returns a new refresh token, and the old one stops working. The app must replace its stored refresh token each time and send only one refresh request at a time.

## Lecturer approval statuses
approval_status is always one of these six values:
- pending: submitted, waiting for review (the default)
- under_review: an admin has started reviewing (not used yet)
- approved
- rejected: the review note is shown to the lecturer
- suspended: was approved, now blocked (not used yet)
- inactive: the lecturer paused their account (not used yet)
In this version the apps will only see pending, approved and rejected. Apps must show a neutral label for any status they do not recognize, so adding statuses later never breaks them.

## 1. Register
POST /api/auth/register/
Body: { "username": "...", "email": "...", "password": "...", "role": "student" or "lecturer" }
Success 201: { "id": 1, "username": "...", "role": "lecturer", "email_verified": false, "verification_email_sent": true }
A 6-digit verification code is emailed to the user.
Errors: 400 validation_error (fields.email: "An account with this email already exists."); 429 rate_limited
Rules: the role "admin" can never be chosen here. The email is trimmed, lowercased and must be unique. Passwords follow Django's password rules (at least 8 characters, not too common).
Re-registering: if the email belongs to an account that is not yet verified, that same record is refreshed in place. Its username, password and role are replaced with the new ones, all old codes are cancelled and a new code is sent. The record is never deleted and recreated, so anything that refers to it stays intact. This never applies to a verified, staff or superuser account, which always gets the "already exists" error. If the new username belongs to a different account, the normal validation error applies.

## 2. Verify email
POST /api/auth/verify-email/
Body: { "email": "...", "code": "123456" }
Success 200: { "email_verified": true }
Errors: 400 invalid_code; 400 code_cancelled; 429 rate_limited

## 3. Resend verification code
POST /api/auth/resend-verification/
Body: { "email": "..." }
Success 200: { "message": "If this email has an unverified account, a new code was sent." }
Errors: 429 rate_limited
The same success message is returned whether or not the email is registered, and whether or not sending worked.

## 4. Log in
POST /api/auth/login/
Body: { "username": "...", "password": "..." }
Success 200: { "access": "...", "refresh": "..." }
Errors: 401 invalid_credentials; 403 email_not_verified; 429 rate_limited

## 5. Refresh the tokens
POST /api/auth/token/refresh/
Body: { "refresh": "..." }
Success 200: { "access": "...", "refresh": "..." }
The returned refresh token replaces the one that was sent. The old one no longer works.
Errors: 401 token_invalid

## 6. Submit lecturer profile (lecturer only, token required)
POST /api/lecturer-profile/
Body: { "qualifications": "...", "teaching_experience": "..." }
Success 201: { "id": 1, "approval_status": "pending" }
Errors: 401 not_authenticated or token_expired; 403 permission_denied (not a lecturer); 400 validation_error (a profile already exists)

## 7. See my profile and status (lecturer only, token required)
GET /api/lecturer-profile/me/
Success 200: { "approval_status": "pending", "evaluation_score": null, "pass_mark": 70, "review_note": "" }
Rules: evaluation_score is null until an admin has entered a score, and the apps show "not scored yet". pass_mark comes from the backend setting, so the apps never hardcode it. review_note is empty unless approval_status is "rejected".
Errors: 401 not_authenticated or token_expired; 403 permission_denied; 404 not_found (no profile submitted yet)

## Not in this version (decided)
- Admin review endpoints: review stays in the Django admin screen. Revisit if admins should review inside the TeachLink website.
- Log-out endpoint: not needed yet. Refresh-token rotation already uses token blacklisting, so adding a log-out later is a small step.
- Password reset: the approach is decided (emailed code, same security rules as verification). The endpoints go into the next version of this contract.
- Everything else (student profiles, courses, lessons, bookings, payments, assignments): later contracts.

## Questions for the team
- None open right now.