\# Medical Record Continuity System



**Team 17 | PSE Academic Project**



\## 1. Project Overview



The Medical Record Continuity System is a full-stack academic application designed to address patient referral, follow-up and medical record continuity challenges across hospitals.



The system provides a centralized platform through which patients can access their medical history and authorized doctors can review previous clinical information, document new consultations and coordinate subsequent care.



\## 2. Problem Statement



Patients receiving treatment across different hospitals may experience fragmented medical records, missed follow-ups, repeated investigations and delays in accessing previous clinical information.



This project explores a centralized digital approach to improving medical record availability and continuity of care.



\## 3. Objectives



\- Maintain longitudinal patient medical records.

\- Enable authorized cross-hospital medical history access.

\- Preserve previous consultations and clinical documentation.

\- Coordinate referrals, appointments and follow-ups.

\- Provide patients with read-only access to their medical information.

\- Maintain documented medical record amendments and audit logs.



\## 4. Features



\### Patient Portal



\- Patient authentication

\- Personal dashboard

\- Hospital visit history

\- Medical records

\- Prescriptions

\- Laboratory reports

\- Vital signs and health trends

\- Appointments

\- Referrals

\- Follow-up tracking

\- Allergy information

\- Access history



\### Doctor Portal



\- Doctor authentication

\- Hospital affiliation selection

\- Patient registration and verification

\- Temporary patient access authorization

\- Cross-hospital medical history

\- Clinical consultation management

\- Vital sign recording

\- Medical record creation and finalization

\- Prescription management

\- Laboratory investigation management

\- Referral management

\- Follow-up management

\- Appointment scheduling

\- Medical record amendments and version history



\## 5. Technology Stack



| Layer | Technology |

|---|---|

| Frontend | React, TypeScript, Vite |

| User interface | Tailwind CSS, shadcn/ui, Lucide |

| Data visualization | Recharts |

| Backend | Python, FastAPI |

| Database | MySQL |

| ORM | SQLAlchemy |

| Database migrations | Alembic |

| Validation | Pydantic |

| API communication | Axios |

| Testing | Pytest |

| Version control | Git and GitHub |



\## 6. System Architecture



The application follows a layered client-server architecture.



React Frontend → FastAPI REST API → Service and Authorization Layer → SQLAlchemy ORM → MySQL Database



The backend enforces authentication, authorization, clinical lifecycle rules, validation and database transactions.



\## 7. Security Features



\- Role-based access control

\- Server-side sessions

\- HttpOnly session cookies

\- CSRF protection

\- OTP verification

\- Temporary patient access grants

\- Hospital affiliation validation

\- Patient-specific record authorization

\- Session and access revocation

\- Audit logging

\- Medical record version checksums



These mechanisms are implemented for academic demonstration and are not a certification of production security.



\## 8. Database Design



The database contains 20 application tables covering:



\- Patients, doctors and hospitals

\- Doctor-hospital affiliations

\- Sessions and OTP verification

\- Patient access grants

\- Hospital visits

\- Medical records and record versions

\- Vital signs

\- Prescriptions and prescription items

\- Laboratory reports

\- Referrals

\- Follow-ups

\- Appointments

\- Patient allergies

\- Medical document metadata

\- Audit logs



Database schema changes are managed using Alembic migrations.



\## 9. Installation and Execution



\### Prerequisites



\- Python 3.12

\- Node.js and npm

\- MySQL 8

\- Git



