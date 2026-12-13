# Authentication and Authorization Documentation

## Project Information

- Project: Medical Record Continuity System
- Team: Team 17
- Phase: Phase 6 — Authentication and Authorization
- Environment: Local development
- Data classification: Fictional academic demonstration data

## Technology Stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, shadcn/ui
- Backend: Python, FastAPI
- Database: MySQL
- ORM: SQLAlchemy
- Database migrations: Alembic
- Testing: Pytest and FastAPI TestClient

## Patient Authentication

Patients authenticate using a fictional Aadhaar number and either date of birth or OTP verification.

Patients are restricted to their own authenticated identity. Clinical record access will be read-only.

## Doctor Authentication

Doctors authenticate using their registered doctor ID and OTP verification.

Only active, verified doctors with authorized hospital affiliations are eligible for authentication.

## Patient Access Authorization

Doctors must select an authorized hospital and verify the patient using fictional Aadhaar and either DOB or OTP.

Patient access grants are bound to the doctor, patient, hospital and authenticated session.

Each grant has a documented access reason and limited validity.

## Security Configuration

| Configuration | Value |
|---|---|
| OTP length | 6 digits |
| OTP validity | 5 minutes |
| Maximum OTP attempts | 5 |
| OTP resend cooldown | 60 seconds |
| Patient session validity | 24 hours |
| Doctor session validity | 8 hours |
| Patient access grant validity | Up to 30 minutes |
| Session token generation | Cryptographically secure random tokens |
| Session token storage | SHA-256 hashes |
| OTP storage | HMAC-SHA256 hashes |
| Session cookies | HttpOnly |
| Cookie SameSite policy | Lax |
| CSRF protection | Cookie and request-header validation |

## Logout and Revocation

The system supports individual patient access grant revocation, bulk grant revocation and server-side session termination.

Logout revokes active patient access grants, invalidates pending patient access OTP challenges and clears authentication cookies.

## Audit Logging

Authentication, authorization, OTP verification, access grants, revocation and security denial events are recorded in the audit log.

Raw OTP values and session tokens must not be stored in audit logs.

## Testing Results

| Metric | Result |
|---|---|
| Existing automated tests | 512 |
| Additional patient access security tests | 19 |
| Total automated tests | 531 |
| Passed | 531 |
| Failed | 0 |
| Warnings | 1 |
| Regression execution time | 14.46 seconds |
| Browser integration checks | 10 of 11 verified |
| Registered API paths | 23 |
| Application database tables | 20 |
| Application database columns | 324 |
| Database migration revision | d511a16cfbd4 |

## Known Limitations

- OTP delivery is simulated through the development backend terminal.
- DOB authentication is intended only for fictional academic accounts.
- DOB verification is not proof of informed patient consent.
- Production HTTPS and secure deployment are not configured.
- Comprehensive account-level and IP-level rate limiting remains pending.
- Concurrent authorization and revocation race conditions require further testing and hardening.
- Audit log immutability is not fully enforced.
- One unauthenticated browser redirection check remains unverified.
- Clinical dashboard modules remain under development.
- A test-client dependency deprecation warning remains unresolved.

## Conclusion

The authentication and authorization foundation has been implemented and tested for local academic prototype development.

Further security hardening is required before handling real patient information or deploying the system in a production healthcare environment.