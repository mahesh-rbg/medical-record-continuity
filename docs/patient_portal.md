
# Patient Portal

## 1. Overview

Phase 7 implements a read-only patient portal for the
Medical Record Continuity System.

The portal enables patients to review their healthcare
history across multiple doctors and hospitals through
a single authenticated account.

## 2. Technology Stack

- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- React Router
- Axios
- Recharts
- Lucide React
- Python FastAPI
- SQLAlchemy
- Pydantic
- MySQL
- Alembic

## 3. Patient Portal Modules

1. Patient dashboard
2. Patient profile
3. Hospital visits
4. Medical records
5. Prescriptions
6. Laboratory reports
7. Appointments
8. Referrals
9. Follow-ups
10. Vital signs
11. Health trends
12. Allergies
13. Access history

## 4. Patient API Endpoints

All endpoints use the /api/patient prefix.

| Method | Endpoint |
|--------|----------|
| GET | /profile |
| GET | /dashboard |
| GET | /visits/recent |
| GET | /visits |
| GET | /visits/{visit_code} |
| GET | /medical-records |
| GET | /medical-records/{record_code} |
| GET | /prescriptions |
| GET | /prescriptions/{prescription_code} |
| GET | /lab-reports |
| GET | /lab-reports/{report_code} |
| GET | /appointments |
| GET | /referrals |
| GET | /follow-ups |
| GET | /vital-signs |
| GET | /health-trends |
| GET | /allergies |
| GET | /access-history |

## 5. Authentication and Authorization

Patient identity is obtained from the authenticated
server-side session.

The patient API does not use client-supplied patient
identifiers to determine record ownership.

Patient endpoints require the patient role.

Clinical records are read-only through the patient API.

Unauthorized requests are rejected.

Record detail queries restrict access to records belonging
to the authenticated patient.

Sensitive responses use Cache-Control: no-store.

Aadhaar identifiers are masked in profile responses.

## 6. Clinical Record Visibility

The portal excludes cancelled hospital visits.

Medical records must be finalized or amended and must
not be archived.

Only issued prescriptions are displayed.

Only completed laboratory reports are displayed.

Missing vital measurements remain null and are not
converted into artificial zero values.

BMI is calculated from available height and weight.

## 7. Referral and Follow-up Continuity

Referral records display:

- Referring doctor
- Source hospital
- Target specialization
- Destination doctor and hospital
- Referral reason
- Priority
- Referral status
- Clinical summary
- Recorded outcome

Follow-up records display:

- Recommended review type
- Reason and instructions
- Recommended date
- Due date
- Target healthcare provider
- Current status
- Overdue indicator
- Recorded outcome

Overdue status is calculated by the backend.

## 8. Fictional Clinical Seed Data

The development database contains the following
clinical demonstration records:

| Entity | Records |
|--------|---------|
| Hospital visits | 15 |
| Medical records | 15 |
| Vital signs | 20 |
| Prescriptions | 12 |
| Prescription items | 30 |
| Laboratory reports | 15 |
| Appointments | 10 |
| Referrals | 6 |
| Follow-ups | 10 |
| Patient allergies | 5 |
| Total | 138 |

The clinical seed script is development-only.

Repeated execution does not duplicate existing
seed records.

## 9. Frontend Performance

Route-based lazy loading separates patient pages
and charting functionality into individual chunks.

Before optimization:

- Main JavaScript: 887.34 kB
- Gzipped JavaScript: 272.59 kB
- Chunk size warning: present

After optimization:

- Main JavaScript: 382.59 kB
- Gzipped main JavaScript: 127.85 kB
- Health charts chunk: 424.92 kB
- Main bundle reduction: approximately 56.88%
- Chunk size warning: absent

These measurements are production build asset sizes,
not measured network loading times.


## 10. Verification

### Backend Testing

- Existing regression tests: 531
- New patient portal integration tests: 153
- Total automated tests: 684
- Passed: 684
- Failed: 0
- Warnings: 1
- Patient portal test execution time: 10.45 seconds
- Final regression execution time: 26.26 seconds

### Frontend Testing

- ESLint: passed
- TypeScript compilation: passed
- Production build: passed
- Production build time: 1.76 seconds
- JavaScript chunk size warnings: none
- Manual browser verification: 15/15 checks
  reported complete

### Database Verification

- Python dependency check: passed
- Alembic schema consistency: passed
- No new migration operations detected

### Generated Test Reports

- docs/patient_portal_test_report.txt
- docs/patient_portal_test_results.xml

### Remaining Testing Limitations

Populated cross-patient isolation tests for prescriptions,
laboratory reports, appointments, referrals, follow-ups,
allergies and access history remain pending.

The existing test suite does not establish production
security or regulatory compliance.


## 11. Known Limitations

- The application is an academic prototype.
- Only fictional patient information may be used.
- OTP delivery is simulated during development.
- DOB authentication is not production-grade security.
- Patient clinical records cannot be edited.
- Secure medical document downloads are not implemented.
- Pagination does not include total record counts.
- An empty allergy history does not establish that
  the patient has no allergies.
- An access authorization event does not establish
  that a clinical record was actually viewed.
- Comprehensive clinical audit coverage requires
  implementation of the doctor clinical workflows.
- Some existing API timestamps require consistent
  UTC serialization.
- Production deployment and regulatory compliance
  have not been established.

## 12. Next Development Phase

Phase 8 implements the functional doctor dashboard,
including authorized hospital selection, patient
verification, temporary patient access, patient
registration and clinical workflow navigation.
