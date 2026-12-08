# API contract: first feature (lecturer sign-up and review)

Status: DRAFT until the whole team has reviewed it. Frontend, backend and the future mobile app all build against this.

Base URL (local): http://127.0.0.1:8000/api/
Format: JSON requests and responses.

## Decisions made
- Login uses tokens (JWT), because a mobile app is planned and web and mobile share one login system.
- Lecturers can see their own evaluation score.
- Before an admin has scored a profile, the API sends evaluation_score as null, and the web and mobile apps show the words "not scored yet" instead of 0.
- A lecturer sees the review note only when their profile has been rejected.
- Email verification is required: a user cannot log in until their email is verified.
- Verification uses a 6-digit code that expires after 15 minutes.
- A user can ask for a new code once per minute.
- Emails are sent through Gmail (SMTP) from a dedicated team account, not anyone's personal one. Revisit before a wider launch, because Gmail has daily sending limits.

## How tokens work
- Log in returns an access token (short-lived) and a refresh token (longer-lived).
- Send the access token on every protected request: Authorization: Bearer <access token>
- When the access token expires, the API answers 401. Use the refresh token to get a new one.

## 1. Register
POST /api/auth/register/
Body: { "username": "...", "email": "...", "password": "...", "role": "student" or "lecturer" }
Success 201: { "id": 1, "username": "...", "role": "lecturer", "email_verified": false }
A 6-digit verification code is emailed to the user.
Errors: 400 { "email": ["A user with that email already exists."] }
Rules: the role "admin" can never be chosen here. The email must be unique. Passwords follow Django's password rules (at least 8 characters, not too common).

## 2. Verify email
POST /api/auth/verify-email/
Body: { "email": "...", "code": "123456" }
Success 200: { "email_verified": true }
Errors: 400 wrong or expired code (codes last 15 minutes)

## 3. Resend verification code
POST /api/auth/resend-verification/
Body: { "email": "..." }
Success 200: { "message": "If this email has an unverified account, a new code was sent." }
Errors: 429 asked again within one minute
The same success message is returned whether or not the email is registered, so the endpoint cannot be used to find out which emails have accounts.

## 4. Log in
POST /api/auth/login/
Body: { "username": "...", "password": "..." }
Success 200: { "access": "...", "refresh": "..." }
Errors: 401 wrong username or password; 403 { "detail": "Email not verified." } when the password is right but the email is not verified yet

## 5. Refresh the access token
POST /api/auth/token/refresh/
Body: { "refresh": "..." }
Success 200: { "access": "..." }
Errors: 401 refresh token invalid or expired (the user must log in again)

## 6. Submit lecturer profile (lecturer only, token required)
POST /api/lecturer-profile/
Body: { "qualifications": "...", "teaching_experience": "..." }
Success 201: { "id": 1, "approval_status": "pending" }
Errors: 401 missing or expired token, 403 not a lecturer, 400 profile already exists

## 7. See my profile and status (lecturer only, token required)
GET /api/lecturer-profile/me/
Success 200: { "approval_status": "pending", "evaluation_score": null, "review_note": "" }
Rules: evaluation_score is null until an admin has entered a score, and the apps show "not scored yet". review_note is empty unless approval_status is "rejected".
Errors: 401 missing or expired token, 403 not a lecturer, 404 no profile submitted yet

## Not in the API yet (decided for later)
- Admin review: stays in the Django admin screen. Revisit if admins should review inside the TeachLink website. That would need endpoints to list pending profiles, approve and reject, all applying the 70-point rule.
- Log out: no endpoint. The app deletes its stored tokens. Revisit with token blacklisting if we ever need to cancel a refresh token on the server.
- Password reset by email: the next addition, using the same code-by-email approach as verification.
- Everything else (student profiles, courses, lessons, bookings, payments, assignments): later contracts.

## Questions for the team
- None open right now.