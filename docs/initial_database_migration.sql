CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 62bbca3388a8

CREATE TABLE doctors (
    doctor_code VARCHAR(20) NOT NULL, 
    full_name VARCHAR(150) NOT NULL, 
    registration_number VARCHAR(50) NOT NULL, 
    specialization VARCHAR(100) NOT NULL, 
    qualification VARCHAR(150), 
    phone_number VARCHAR(20) NOT NULL, 
    email VARCHAR(254), 
    is_verified BOOL NOT NULL, 
    is_active BOOL NOT NULL, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_doctors PRIMARY KEY (id), 
    CONSTRAINT uq_doctors_doctor_code UNIQUE (doctor_code), 
    CONSTRAINT uq_doctors_registration_number UNIQUE (registration_number)
);

CREATE TABLE hospitals (
    hospital_code VARCHAR(20) NOT NULL, 
    name VARCHAR(200) NOT NULL, 
    hospital_type VARCHAR(50), 
    registration_number VARCHAR(50), 
    address TEXT NOT NULL, 
    city VARCHAR(100) NOT NULL, 
    state VARCHAR(100) NOT NULL, 
    postal_code VARCHAR(10), 
    phone_number VARCHAR(20), 
    email VARCHAR(254), 
    is_active BOOL NOT NULL, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_hospitals PRIMARY KEY (id), 
    CONSTRAINT uq_hospitals_hospital_code UNIQUE (hospital_code), 
    CONSTRAINT uq_hospitals_registration_number UNIQUE (registration_number)
);

CREATE TABLE patients (
    patient_code VARCHAR(20) NOT NULL, 
    dummy_aadhaar VARCHAR(12) NOT NULL, 
    full_name VARCHAR(150) NOT NULL, 
    date_of_birth DATE NOT NULL, 
    gender VARCHAR(30), 
    blood_group VARCHAR(5), 
    phone_number VARCHAR(20), 
    email VARCHAR(254), 
    address TEXT, 
    city VARCHAR(100), 
    state VARCHAR(100), 
    postal_code VARCHAR(10), 
    emergency_contact_name VARCHAR(150), 
    emergency_contact_phone VARCHAR(20), 
    is_active BOOL NOT NULL, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_patients PRIMARY KEY (id), 
    CONSTRAINT uq_patients_dummy_aadhaar UNIQUE (dummy_aadhaar), 
    CONSTRAINT uq_patients_patient_code UNIQUE (patient_code)
);

CREATE TABLE doctor_hospitals (
    doctor_id BIGINT NOT NULL, 
    hospital_id BIGINT NOT NULL, 
    department VARCHAR(100), 
    designation VARCHAR(100), 
    is_active BOOL NOT NULL, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_doctor_hospitals PRIMARY KEY (id), 
    CONSTRAINT fk_doctor_hospitals_doctor_id_doctors FOREIGN KEY(doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_doctor_hospitals_hospital_id_hospitals FOREIGN KEY(hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT uq_doctor_hospitals_doctor_hospital UNIQUE (doctor_id, hospital_id)
);

CREATE INDEX ix_doctor_hospitals_hospital_id ON doctor_hospitals (hospital_id);

CREATE TABLE sessions (
    token_hash VARCHAR(64) NOT NULL, 
    csrf_token_hash VARCHAR(64) NOT NULL, 
    `role` VARCHAR(20) NOT NULL, 
    patient_id BIGINT, 
    doctor_id BIGINT, 
    expires_at DATETIME NOT NULL, 
    last_activity_at DATETIME, 
    revoked_at DATETIME, 
    ip_address VARCHAR(45), 
    user_agent VARCHAR(512), 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_sessions PRIMARY KEY (id), 
    CONSTRAINT ck_sessions_valid_session_owner CHECK ((role = 'patient' AND patient_id IS NOT NULL AND doctor_id IS NULL) OR (role = 'doctor' AND doctor_id IS NOT NULL AND patient_id IS NULL)), 
    CONSTRAINT ck_sessions_valid_session_expiry CHECK (expires_at > created_at), 
    CONSTRAINT fk_sessions_doctor_id_doctors FOREIGN KEY(doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_sessions_patient_id_patients FOREIGN KEY(patient_id) REFERENCES patients (id), 
    CONSTRAINT uq_sessions_token_hash UNIQUE (token_hash)
);

CREATE INDEX ix_sessions_doctor_id ON sessions (doctor_id);

CREATE INDEX ix_sessions_expires_at ON sessions (expires_at);

CREATE INDEX ix_sessions_patient_id ON sessions (patient_id);

CREATE TABLE hospital_visits (
    visit_code VARCHAR(30) NOT NULL, 
    patient_id BIGINT NOT NULL, 
    doctor_id BIGINT NOT NULL, 
    hospital_id BIGINT NOT NULL, 
    visit_date DATETIME NOT NULL, 
    visit_type VARCHAR(20) NOT NULL, 
    chief_complaint TEXT NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    completed_at DATETIME, 
    cancellation_reason TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_hospital_visits PRIMARY KEY (id), 
    CONSTRAINT ck_hospital_visits_valid_completion_status CHECK (
            (status = 'completed' AND completed_at IS NOT NULL)
            OR
            (status != 'completed' AND completed_at IS NULL)
            ), 
    CONSTRAINT ck_hospital_visits_valid_visit_status CHECK (status IN ('in_progress', 'completed', 'cancelled')), 
    CONSTRAINT ck_hospital_visits_valid_visit_type CHECK (visit_type IN ('outpatient', 'inpatient', 'emergency', 'follow_up')), 
    CONSTRAINT ck_hospital_visits_valid_completion_time CHECK (completed_at IS NULL OR completed_at >= visit_date), 
    CONSTRAINT fk_hospital_visits_doctor_affiliation FOREIGN KEY(doctor_id, hospital_id) REFERENCES doctor_hospitals (doctor_id, hospital_id), 
    CONSTRAINT fk_hospital_visits_doctor_id_doctors FOREIGN KEY(doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_hospital_visits_hospital_id_hospitals FOREIGN KEY(hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT fk_hospital_visits_patient_id_patients FOREIGN KEY(patient_id) REFERENCES patients (id), 
    CONSTRAINT uq_hospital_visits_visit_code UNIQUE (visit_code)
);

CREATE INDEX ix_hospital_visits_doctor_id ON hospital_visits (doctor_id);

CREATE INDEX ix_hospital_visits_hospital_id ON hospital_visits (hospital_id);

CREATE INDEX ix_hospital_visits_patient_date ON hospital_visits (patient_id, visit_date);

CREATE INDEX ix_hospital_visits_status ON hospital_visits (status);

CREATE TABLE otp_verifications (
    challenge_id VARCHAR(64) NOT NULL, 
    otp_hash VARCHAR(64) NOT NULL, 
    purpose VARCHAR(30) NOT NULL, 
    patient_id BIGINT, 
    doctor_id BIGINT, 
    session_id BIGINT, 
    attempt_count INTEGER NOT NULL, 
    max_attempts INTEGER NOT NULL, 
    expires_at DATETIME NOT NULL, 
    verified_at DATETIME, 
    consumed_at DATETIME, 
    invalidated_at DATETIME, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_otp_verifications PRIMARY KEY (id), 
    CONSTRAINT ck_otp_verifications_valid_otp_owner CHECK ((purpose = 'patient_login' AND patient_id IS NOT NULL AND doctor_id IS NULL AND session_id IS NULL) OR (purpose = 'doctor_login' AND doctor_id IS NOT NULL AND patient_id IS NULL AND session_id IS NULL) OR (purpose = 'patient_access' AND patient_id IS NOT NULL AND doctor_id IS NOT NULL AND session_id IS NOT NULL)), 
    CONSTRAINT ck_otp_verifications_valid_otp_attempts CHECK (attempt_count >= 0 AND max_attempts > 0 AND attempt_count <= max_attempts), 
    CONSTRAINT ck_otp_verifications_valid_otp_expiry CHECK (expires_at > created_at), 
    CONSTRAINT fk_otp_verifications_doctor_id_doctors FOREIGN KEY(doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_otp_verifications_patient_id_patients FOREIGN KEY(patient_id) REFERENCES patients (id), 
    CONSTRAINT fk_otp_verifications_session_id_sessions FOREIGN KEY(session_id) REFERENCES sessions (id), 
    CONSTRAINT uq_otp_verifications_challenge_id UNIQUE (challenge_id)
);

CREATE INDEX ix_otp_verifications_doctor_id ON otp_verifications (doctor_id);

CREATE INDEX ix_otp_verifications_expires_at ON otp_verifications (expires_at);

CREATE INDEX ix_otp_verifications_patient_id ON otp_verifications (patient_id);

CREATE INDEX ix_otp_verifications_session_id ON otp_verifications (session_id);

CREATE TABLE follow_ups (
    follow_up_code VARCHAR(30) NOT NULL, 
    source_visit_id BIGINT NOT NULL, 
    recommended_by_doctor_id BIGINT NOT NULL, 
    target_doctor_id BIGINT, 
    target_hospital_id BIGINT, 
    follow_up_type VARCHAR(30) NOT NULL, 
    reason TEXT NOT NULL, 
    instructions TEXT, 
    priority VARCHAR(20) NOT NULL, 
    recommended_at DATETIME NOT NULL, 
    due_at DATETIME NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    completed_at DATETIME, 
    completed_visit_id BIGINT, 
    outcome_summary TEXT, 
    cancelled_at DATETIME, 
    cancellation_reason TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_follow_ups PRIMARY KEY (id), 
    CONSTRAINT ck_follow_ups_valid_follow_up_cancellation CHECK (
            (
                status = 'cancelled'
                AND cancelled_at IS NOT NULL
                AND cancellation_reason IS NOT NULL
            )
            OR
            (
                status != 'cancelled'
                AND cancelled_at IS NULL
                AND cancellation_reason IS NULL
            )
            ), 
    CONSTRAINT ck_follow_ups_valid_follow_up_completion CHECK (
            (
                status = 'completed'
                AND completed_at IS NOT NULL
                AND completed_visit_id IS NOT NULL
            )
            OR
            (
                status != 'completed'
                AND completed_at IS NULL
                AND completed_visit_id IS NULL
            )
            ), 
    CONSTRAINT ck_follow_ups_valid_follow_up_type CHECK (
            follow_up_type IN (
                'treatment_review',
                'lab_result_review',
                'medication_review',
                'post_procedure',
                'chronic_care',
                'general'
            )
            ), 
    CONSTRAINT ck_follow_ups_valid_follow_up_status CHECK (
            status IN (
                'pending',
                'scheduled',
                'completed',
                'cancelled'
            )
            ), 
    CONSTRAINT ck_follow_ups_valid_follow_up_priority CHECK (priority IN ('routine', 'urgent')), 
    CONSTRAINT ck_follow_ups_valid_target_affiliation CHECK (
            target_doctor_id IS NULL
            OR target_hospital_id IS NOT NULL
            ), 
    CONSTRAINT ck_follow_ups_valid_completed_visit CHECK (completed_visit_id IS NULL OR completed_visit_id != source_visit_id), 
    CONSTRAINT ck_follow_ups_valid_follow_up_due_date CHECK (due_at >= recommended_at), 
    CONSTRAINT fk_follow_ups_completed_visit_id_hospital_visits FOREIGN KEY(completed_visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT fk_follow_ups_recommended_by_doctor_id_doctors FOREIGN KEY(recommended_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_follow_ups_source_visit_id_hospital_visits FOREIGN KEY(source_visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT fk_follow_ups_target_affiliation FOREIGN KEY(target_doctor_id, target_hospital_id) REFERENCES doctor_hospitals (doctor_id, hospital_id), 
    CONSTRAINT fk_follow_ups_target_doctor_id_doctors FOREIGN KEY(target_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_follow_ups_target_hospital_id_hospitals FOREIGN KEY(target_hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT uq_follow_ups_follow_up_code UNIQUE (follow_up_code)
);

CREATE INDEX ix_follow_ups_completed_visit_id ON follow_ups (completed_visit_id);

CREATE INDEX ix_follow_ups_recommended_by_doctor_id ON follow_ups (recommended_by_doctor_id);

CREATE INDEX ix_follow_ups_source_visit_id ON follow_ups (source_visit_id);

CREATE INDEX ix_follow_ups_status_due ON follow_ups (status, due_at);

CREATE INDEX ix_follow_ups_target_doctor_id ON follow_ups (target_doctor_id);

CREATE INDEX ix_follow_ups_target_hospital_id ON follow_ups (target_hospital_id);

CREATE TABLE lab_reports (
    report_code VARCHAR(30) NOT NULL, 
    visit_id BIGINT NOT NULL, 
    ordered_by_doctor_id BIGINT NOT NULL, 
    reviewed_by_doctor_id BIGINT, 
    test_name VARCHAR(200) NOT NULL, 
    test_category VARCHAR(100), 
    laboratory_name VARCHAR(200), 
    specimen_type VARCHAR(100), 
    clinical_reason TEXT, 
    priority VARCHAR(20) NOT NULL, 
    status VARCHAR(30) NOT NULL, 
    ordered_at DATETIME NOT NULL, 
    sample_collected_at DATETIME, 
    reported_at DATETIME, 
    result_value VARCHAR(255), 
    result_unit VARCHAR(50), 
    reference_range VARCHAR(150), 
    result_flag VARCHAR(30), 
    findings TEXT, 
    interpretation TEXT, 
    notes TEXT, 
    cancelled_at DATETIME, 
    cancellation_reason TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_lab_reports PRIMARY KEY (id), 
    CONSTRAINT ck_lab_reports_valid_cancellation_state CHECK (
            (
                status = 'cancelled'
                AND cancelled_at IS NOT NULL
                AND cancellation_reason IS NOT NULL
            )
            OR
            (
                status != 'cancelled'
                AND cancelled_at IS NULL
                AND cancellation_reason IS NULL
            )
            ), 
    CONSTRAINT ck_lab_reports_valid_completion_state CHECK (
            (
                status = 'completed'
                AND reported_at IS NOT NULL
                AND reviewed_by_doctor_id IS NOT NULL
            )
            OR
            (
                status != 'completed'
                AND reported_at IS NULL
                AND reviewed_by_doctor_id IS NULL
            )
            ), 
    CONSTRAINT ck_lab_reports_valid_result_flag CHECK (
            result_flag IS NULL
            OR result_flag IN (
                'normal',
                'abnormal',
                'critical',
                'not_applicable'
            )
            ), 
    CONSTRAINT ck_lab_reports_valid_lab_status CHECK (
            status IN (
                'ordered',
                'sample_collected',
                'processing',
                'completed',
                'cancelled'
            )
            ), 
    CONSTRAINT ck_lab_reports_valid_lab_priority CHECK (priority IN ('routine', 'urgent', 'stat')), 
    CONSTRAINT ck_lab_reports_valid_report_time CHECK (
            reported_at IS NULL
            OR reported_at >= ordered_at
            ), 
    CONSTRAINT ck_lab_reports_valid_sample_time CHECK (
            sample_collected_at IS NULL
            OR sample_collected_at >= ordered_at
            ), 
    CONSTRAINT fk_lab_reports_ordered_by_doctor_id_doctors FOREIGN KEY(ordered_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_lab_reports_reviewed_by_doctor_id_doctors FOREIGN KEY(reviewed_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_lab_reports_visit_id_hospital_visits FOREIGN KEY(visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT uq_lab_reports_report_code UNIQUE (report_code)
);

CREATE INDEX ix_lab_reports_ordered_by_doctor_id ON lab_reports (ordered_by_doctor_id);

CREATE INDEX ix_lab_reports_reviewed_by_doctor_id ON lab_reports (reviewed_by_doctor_id);

CREATE INDEX ix_lab_reports_status ON lab_reports (status);

CREATE INDEX ix_lab_reports_visit_ordered ON lab_reports (visit_id, ordered_at);

CREATE TABLE medical_records (
    record_code VARCHAR(30) NOT NULL, 
    visit_id BIGINT NOT NULL, 
    symptoms TEXT, 
    symptom_duration VARCHAR(150), 
    medical_history TEXT, 
    allergy_summary TEXT, 
    current_medications TEXT, 
    physical_examination TEXT, 
    provisional_diagnosis TEXT, 
    final_diagnosis TEXT, 
    diagnosis_code VARCHAR(30), 
    treatment_plan TEXT, 
    clinical_notes TEXT, 
    patient_instructions TEXT, 
    status VARCHAR(20) NOT NULL, 
    version_number INTEGER NOT NULL, 
    finalized_at DATETIME, 
    finalized_by_doctor_id BIGINT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    is_archived BOOL NOT NULL, 
    archived_at DATETIME, 
    CONSTRAINT pk_medical_records PRIMARY KEY (id), 
    CONSTRAINT ck_medical_records_valid_finalization CHECK (
            (
                status = 'draft'
                AND finalized_at IS NULL
                AND finalized_by_doctor_id IS NULL
            )
            OR
            (
                status IN ('finalized', 'amended')
                AND finalized_at IS NOT NULL
                AND finalized_by_doctor_id IS NOT NULL
            )
            ), 
    CONSTRAINT ck_medical_records_valid_record_status CHECK (status IN ('draft', 'finalized', 'amended')), 
    CONSTRAINT ck_medical_records_valid_archive_state CHECK (
            (is_archived = 0 AND archived_at IS NULL)
            OR
            (is_archived = 1 AND archived_at IS NOT NULL)
            ), 
    CONSTRAINT ck_medical_records_valid_version_number CHECK (version_number >= 1), 
    CONSTRAINT fk_medical_records_finalized_by_doctor_id_doctors FOREIGN KEY(finalized_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_medical_records_visit_id_hospital_visits FOREIGN KEY(visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT uq_medical_records_record_code UNIQUE (record_code), 
    CONSTRAINT uq_medical_records_visit_id UNIQUE (visit_id)
);

CREATE INDEX ix_medical_records_finalized_by_doctor_id ON medical_records (finalized_by_doctor_id);

CREATE INDEX ix_medical_records_status ON medical_records (status);

CREATE TABLE patient_access_grants (
    patient_id BIGINT NOT NULL, 
    doctor_id BIGINT NOT NULL, 
    hospital_id BIGINT NOT NULL, 
    session_id BIGINT NOT NULL, 
    otp_verification_id BIGINT, 
    verification_method VARCHAR(10) NOT NULL, 
    access_reason VARCHAR(255) NOT NULL, 
    expires_at DATETIME NOT NULL, 
    revoked_at DATETIME, 
    revocation_reason VARCHAR(255), 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_patient_access_grants PRIMARY KEY (id), 
    CONSTRAINT ck_patient_access_grants_valid_verification_reference CHECK ((verification_method = 'dob' AND otp_verification_id IS NULL) OR (verification_method = 'otp' AND otp_verification_id IS NOT NULL)), 
    CONSTRAINT ck_patient_access_grants_valid_verification_method CHECK (verification_method IN ('dob', 'otp')), 
    CONSTRAINT ck_patient_access_grants_valid_grant_expiry CHECK (expires_at > created_at), 
    CONSTRAINT fk_patient_access_grants_doctor_id_doctors FOREIGN KEY(doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_patient_access_grants_hospital_id_hospitals FOREIGN KEY(hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT fk_patient_access_grants_otp_verification_id_otp_verifications FOREIGN KEY(otp_verification_id) REFERENCES otp_verifications (id), 
    CONSTRAINT fk_patient_access_grants_patient_id_patients FOREIGN KEY(patient_id) REFERENCES patients (id), 
    CONSTRAINT fk_patient_access_grants_session_id_sessions FOREIGN KEY(session_id) REFERENCES sessions (id), 
    CONSTRAINT uq_patient_access_grants_otp_verification_id UNIQUE (otp_verification_id)
);

CREATE INDEX ix_patient_access_grants_doctor_patient ON patient_access_grants (doctor_id, patient_id);

CREATE INDEX ix_patient_access_grants_expires_at ON patient_access_grants (expires_at);

CREATE INDEX ix_patient_access_grants_hospital_id ON patient_access_grants (hospital_id);

CREATE INDEX ix_patient_access_grants_patient_id ON patient_access_grants (patient_id);

CREATE INDEX ix_patient_access_grants_session_id ON patient_access_grants (session_id);

CREATE TABLE patient_allergies (
    patient_id BIGINT NOT NULL, 
    recorded_by_doctor_id BIGINT NOT NULL, 
    source_visit_id BIGINT, 
    allergen VARCHAR(200) NOT NULL, 
    allergy_type VARCHAR(30) NOT NULL, 
    reaction TEXT, 
    severity VARCHAR(20) NOT NULL, 
    onset_date DATE, 
    status VARCHAR(20) NOT NULL, 
    notes TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_patient_allergies PRIMARY KEY (id), 
    CONSTRAINT ck_patient_allergies_valid_allergy_type CHECK (
            allergy_type IN (
                'medication',
                'food',
                'environmental',
                'other',
                'unknown'
            )
            ), 
    CONSTRAINT ck_patient_allergies_valid_severity CHECK (severity IN ('mild', 'moderate', 'severe', 'unknown')), 
    CONSTRAINT ck_patient_allergies_valid_allergy_status CHECK (status IN ('active', 'inactive', 'entered_in_error')), 
    CONSTRAINT fk_patient_allergies_patient_id_patients FOREIGN KEY(patient_id) REFERENCES patients (id), 
    CONSTRAINT fk_patient_allergies_recorded_by_doctor_id_doctors FOREIGN KEY(recorded_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_patient_allergies_source_visit_id_hospital_visits FOREIGN KEY(source_visit_id) REFERENCES hospital_visits (id)
);

CREATE INDEX ix_patient_allergies_patient_status ON patient_allergies (patient_id, status);

CREATE INDEX ix_patient_allergies_recorded_by_doctor_id ON patient_allergies (recorded_by_doctor_id);

CREATE INDEX ix_patient_allergies_source_visit_id ON patient_allergies (source_visit_id);

CREATE TABLE prescriptions (
    prescription_code VARCHAR(30) NOT NULL, 
    visit_id BIGINT NOT NULL, 
    prescribed_by_doctor_id BIGINT NOT NULL, 
    prescription_date DATETIME NOT NULL, 
    general_instructions TEXT, 
    status VARCHAR(20) NOT NULL, 
    issued_at DATETIME, 
    cancelled_at DATETIME, 
    cancellation_reason TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_prescriptions PRIMARY KEY (id), 
    CONSTRAINT ck_prescriptions_valid_cancellation_state CHECK (
            (
                status = 'cancelled'
                AND cancelled_at IS NOT NULL
                AND cancellation_reason IS NOT NULL
            )
            OR
            (
                status != 'cancelled'
                AND cancelled_at IS NULL
                AND cancellation_reason IS NULL
            )
            ), 
    CONSTRAINT ck_prescriptions_valid_issue_state CHECK (
            (status = 'draft' AND issued_at IS NULL)
            OR
            (status = 'issued' AND issued_at IS NOT NULL)
            OR
            (status = 'cancelled')
            ), 
    CONSTRAINT ck_prescriptions_valid_prescription_status CHECK (status IN ('draft', 'issued', 'cancelled')), 
    CONSTRAINT fk_prescriptions_prescribed_by_doctor_id_doctors FOREIGN KEY(prescribed_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_prescriptions_visit_id_hospital_visits FOREIGN KEY(visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT uq_prescriptions_prescription_code UNIQUE (prescription_code)
);

CREATE INDEX ix_prescriptions_prescribed_by_doctor_id ON prescriptions (prescribed_by_doctor_id);

CREATE INDEX ix_prescriptions_status ON prescriptions (status);

CREATE INDEX ix_prescriptions_visit_date ON prescriptions (visit_id, prescription_date);

CREATE TABLE referrals (
    referral_code VARCHAR(30) NOT NULL, 
    source_visit_id BIGINT NOT NULL, 
    referred_by_doctor_id BIGINT NOT NULL, 
    target_doctor_id BIGINT, 
    target_hospital_id BIGINT, 
    target_specialization VARCHAR(100) NOT NULL, 
    referral_reason TEXT NOT NULL, 
    clinical_summary TEXT, 
    priority VARCHAR(20) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    referred_at DATETIME NOT NULL, 
    recommended_by DATETIME, 
    accepted_at DATETIME, 
    completed_at DATETIME, 
    completed_visit_id BIGINT, 
    outcome_summary TEXT, 
    closure_reason TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_referrals PRIMARY KEY (id), 
    CONSTRAINT ck_referrals_valid_referral_completion CHECK (
            (
                status = 'completed'
                AND completed_at IS NOT NULL
                AND completed_visit_id IS NOT NULL
            )
            OR
            (
                status != 'completed'
                AND completed_at IS NULL
                AND completed_visit_id IS NULL
            )
            ), 
    CONSTRAINT ck_referrals_valid_referral_status CHECK (
            status IN (
                'pending',
                'accepted',
                'scheduled',
                'completed',
                'declined',
                'cancelled'
            )
            ), 
    CONSTRAINT ck_referrals_valid_referral_acceptance CHECK (
            status NOT IN ('accepted', 'scheduled', 'completed')
            OR (
                target_doctor_id IS NOT NULL
                AND target_hospital_id IS NOT NULL
                AND accepted_at IS NOT NULL
            )
            ), 
    CONSTRAINT ck_referrals_valid_referral_closure CHECK (
            status NOT IN ('declined', 'cancelled')
            OR closure_reason IS NOT NULL
            ), 
    CONSTRAINT ck_referrals_valid_referral_priority CHECK (priority IN ('routine', 'urgent', 'emergency')), 
    CONSTRAINT ck_referrals_valid_target_affiliation CHECK (
            target_doctor_id IS NULL
            OR target_hospital_id IS NOT NULL
            ), 
    CONSTRAINT ck_referrals_valid_completed_visit CHECK (completed_visit_id IS NULL OR completed_visit_id != source_visit_id), 
    CONSTRAINT ck_referrals_valid_recommended_date CHECK (recommended_by IS NULL OR recommended_by >= referred_at), 
    CONSTRAINT fk_referrals_completed_visit_id_hospital_visits FOREIGN KEY(completed_visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT fk_referrals_referred_by_doctor_id_doctors FOREIGN KEY(referred_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_referrals_source_visit_id_hospital_visits FOREIGN KEY(source_visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT fk_referrals_target_affiliation FOREIGN KEY(target_doctor_id, target_hospital_id) REFERENCES doctor_hospitals (doctor_id, hospital_id), 
    CONSTRAINT fk_referrals_target_doctor_id_doctors FOREIGN KEY(target_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_referrals_target_hospital_id_hospitals FOREIGN KEY(target_hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT uq_referrals_referral_code UNIQUE (referral_code)
);

CREATE INDEX ix_referrals_completed_visit_id ON referrals (completed_visit_id);

CREATE INDEX ix_referrals_referred_by_doctor_id ON referrals (referred_by_doctor_id);

CREATE INDEX ix_referrals_source_visit_id ON referrals (source_visit_id);

CREATE INDEX ix_referrals_status_priority ON referrals (status, priority);

CREATE INDEX ix_referrals_target_hospital_id ON referrals (target_hospital_id);

CREATE INDEX ix_referrals_target_status ON referrals (target_doctor_id, status);

CREATE TABLE vital_signs (
    visit_id BIGINT NOT NULL, 
    measured_by_doctor_id BIGINT NOT NULL, 
    measured_at DATETIME NOT NULL, 
    height_cm NUMERIC(5, 2), 
    weight_kg NUMERIC(6, 2), 
    temperature_c NUMERIC(4, 2), 
    systolic_bp INTEGER, 
    diastolic_bp INTEGER, 
    pulse_rate INTEGER, 
    spo2_percent NUMERIC(5, 2), 
    respiratory_rate INTEGER, 
    blood_glucose_mg_dl NUMERIC(6, 2), 
    pain_score INTEGER, 
    notes TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_vital_signs PRIMARY KEY (id), 
    CONSTRAINT ck_vital_signs_valid_blood_glucose CHECK (blood_glucose_mg_dl >= 0), 
    CONSTRAINT ck_vital_signs_valid_diastolic_bp CHECK (diastolic_bp >= 0), 
    CONSTRAINT ck_vital_signs_valid_height CHECK (height_cm > 0), 
    CONSTRAINT ck_vital_signs_valid_pain_score CHECK (pain_score BETWEEN 0 AND 10), 
    CONSTRAINT ck_vital_signs_valid_pulse_rate CHECK (pulse_rate >= 0), 
    CONSTRAINT ck_vital_signs_valid_respiratory_rate CHECK (respiratory_rate >= 0), 
    CONSTRAINT ck_vital_signs_valid_spo2 CHECK (spo2_percent BETWEEN 0 AND 100), 
    CONSTRAINT ck_vital_signs_valid_systolic_bp CHECK (systolic_bp > 0), 
    CONSTRAINT ck_vital_signs_valid_weight CHECK (weight_kg > 0), 
    CONSTRAINT fk_vital_signs_measured_by_doctor_id_doctors FOREIGN KEY(measured_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_vital_signs_visit_id_hospital_visits FOREIGN KEY(visit_id) REFERENCES hospital_visits (id)
);

CREATE INDEX ix_vital_signs_measured_by_doctor_id ON vital_signs (measured_by_doctor_id);

CREATE INDEX ix_vital_signs_visit_measured_at ON vital_signs (visit_id, measured_at);

CREATE TABLE appointments (
    appointment_code VARCHAR(30) NOT NULL, 
    patient_id BIGINT NOT NULL, 
    doctor_id BIGINT NOT NULL, 
    hospital_id BIGINT NOT NULL, 
    scheduled_by_doctor_id BIGINT NOT NULL, 
    referral_id BIGINT, 
    follow_up_id BIGINT, 
    appointment_type VARCHAR(20) NOT NULL, 
    appointment_reason TEXT NOT NULL, 
    scheduled_start_at DATETIME NOT NULL, 
    scheduled_end_at DATETIME NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    confirmed_at DATETIME, 
    checked_in_at DATETIME, 
    completed_at DATETIME, 
    completed_visit_id BIGINT, 
    cancelled_at DATETIME, 
    cancellation_reason TEXT, 
    notes TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_appointments PRIMARY KEY (id), 
    CONSTRAINT ck_appointments_valid_appointment_source CHECK (
            (
                appointment_type = 'referral'
                AND referral_id IS NOT NULL
                AND follow_up_id IS NULL
            )
            OR
            (
                appointment_type = 'follow_up'
                AND follow_up_id IS NOT NULL
                AND referral_id IS NULL
            )
            OR
            (
                appointment_type = 'consultation'
                AND referral_id IS NULL
                AND follow_up_id IS NULL
            )
            ), 
    CONSTRAINT ck_appointments_valid_appointment_cancellation CHECK (
            (
                status = 'cancelled'
                AND cancelled_at IS NOT NULL
                AND cancellation_reason IS NOT NULL
            )
            OR
            (
                status != 'cancelled'
                AND cancelled_at IS NULL
                AND cancellation_reason IS NULL
            )
            ), 
    CONSTRAINT ck_appointments_valid_appointment_completion CHECK (
            (
                status = 'completed'
                AND completed_at IS NOT NULL
                AND completed_visit_id IS NOT NULL
            )
            OR
            (
                status != 'completed'
                AND completed_at IS NULL
                AND completed_visit_id IS NULL
            )
            ), 
    CONSTRAINT ck_appointments_valid_appointment_type CHECK (
            appointment_type IN (
                'consultation',
                'referral',
                'follow_up'
            )
            ), 
    CONSTRAINT ck_appointments_valid_appointment_status CHECK (
            status IN (
                'scheduled',
                'confirmed',
                'checked_in',
                'completed',
                'cancelled',
                'no_show'
            )
            ), 
    CONSTRAINT ck_appointments_valid_appointment_time CHECK (scheduled_end_at > scheduled_start_at), 
    CONSTRAINT fk_appointments_completed_visit_id_hospital_visits FOREIGN KEY(completed_visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT fk_appointments_doctor_affiliation FOREIGN KEY(doctor_id, hospital_id) REFERENCES doctor_hospitals (doctor_id, hospital_id), 
    CONSTRAINT fk_appointments_doctor_id_doctors FOREIGN KEY(doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_appointments_follow_up_id_follow_ups FOREIGN KEY(follow_up_id) REFERENCES follow_ups (id), 
    CONSTRAINT fk_appointments_hospital_id_hospitals FOREIGN KEY(hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT fk_appointments_patient_id_patients FOREIGN KEY(patient_id) REFERENCES patients (id), 
    CONSTRAINT fk_appointments_referral_id_referrals FOREIGN KEY(referral_id) REFERENCES referrals (id), 
    CONSTRAINT fk_appointments_scheduled_by_doctor_id_doctors FOREIGN KEY(scheduled_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT uq_appointments_appointment_code UNIQUE (appointment_code), 
    CONSTRAINT uq_appointments_completed_visit_id UNIQUE (completed_visit_id)
);

CREATE INDEX ix_appointments_doctor_schedule ON appointments (doctor_id, scheduled_start_at);

CREATE INDEX ix_appointments_follow_up_id ON appointments (follow_up_id);

CREATE INDEX ix_appointments_hospital_id ON appointments (hospital_id);

CREATE INDEX ix_appointments_patient_schedule ON appointments (patient_id, scheduled_start_at);

CREATE INDEX ix_appointments_referral_id ON appointments (referral_id);

CREATE INDEX ix_appointments_scheduled_by_doctor_id ON appointments (scheduled_by_doctor_id);

CREATE INDEX ix_appointments_status_schedule ON appointments (status, scheduled_start_at);

CREATE TABLE audit_logs (
    actor_type VARCHAR(20) NOT NULL, 
    actor_patient_id BIGINT, 
    actor_doctor_id BIGINT, 
    target_patient_id BIGINT, 
    hospital_id BIGINT, 
    session_id BIGINT, 
    access_grant_id BIGINT, 
    action VARCHAR(100) NOT NULL, 
    resource_type VARCHAR(50), 
    resource_id BIGINT, 
    outcome VARCHAR(20) NOT NULL, 
    description VARCHAR(500), 
    ip_address VARCHAR(45), 
    user_agent VARCHAR(500), 
    request_id VARCHAR(36), 
    event_metadata JSON, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_audit_logs PRIMARY KEY (id), 
    CONSTRAINT ck_audit_logs_valid_audit_actor CHECK (
            (
                actor_type = 'patient'
                AND actor_patient_id IS NOT NULL
                AND actor_doctor_id IS NULL
            )
            OR
            (
                actor_type = 'doctor'
                AND actor_doctor_id IS NOT NULL
                AND actor_patient_id IS NULL
            )
            OR
            (
                actor_type IN ('system', 'anonymous')
                AND actor_patient_id IS NULL
                AND actor_doctor_id IS NULL
            )
            ), 
    CONSTRAINT ck_audit_logs_valid_audit_outcome CHECK (
            outcome IN (
                'success',
                'failure',
                'denied'
            )
            ), 
    CONSTRAINT fk_audit_logs_access_grant_id_patient_access_grants FOREIGN KEY(access_grant_id) REFERENCES patient_access_grants (id), 
    CONSTRAINT fk_audit_logs_actor_doctor_id_doctors FOREIGN KEY(actor_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_audit_logs_actor_patient_id_patients FOREIGN KEY(actor_patient_id) REFERENCES patients (id), 
    CONSTRAINT fk_audit_logs_hospital_id_hospitals FOREIGN KEY(hospital_id) REFERENCES hospitals (id), 
    CONSTRAINT fk_audit_logs_session_id_sessions FOREIGN KEY(session_id) REFERENCES sessions (id), 
    CONSTRAINT fk_audit_logs_target_patient_id_patients FOREIGN KEY(target_patient_id) REFERENCES patients (id)
);

CREATE INDEX ix_audit_logs_access_grant_id ON audit_logs (access_grant_id);

CREATE INDEX ix_audit_logs_action_created ON audit_logs (action, created_at);

CREATE INDEX ix_audit_logs_actor_patient_id ON audit_logs (actor_patient_id);

CREATE INDEX ix_audit_logs_doctor_created ON audit_logs (actor_doctor_id, created_at);

CREATE INDEX ix_audit_logs_hospital_id ON audit_logs (hospital_id);

CREATE INDEX ix_audit_logs_patient_created ON audit_logs (target_patient_id, created_at);

CREATE INDEX ix_audit_logs_request_id ON audit_logs (request_id);

CREATE INDEX ix_audit_logs_resource ON audit_logs (resource_type, resource_id);

CREATE INDEX ix_audit_logs_session_id ON audit_logs (session_id);

CREATE TABLE medical_documents (
    document_code VARCHAR(30) NOT NULL, 
    visit_id BIGINT NOT NULL, 
    medical_record_id BIGINT, 
    lab_report_id BIGINT, 
    prescription_id BIGINT, 
    uploaded_by_doctor_id BIGINT NOT NULL, 
    document_type VARCHAR(30) NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT, 
    original_filename VARCHAR(255) NOT NULL, 
    stored_filename VARCHAR(255) NOT NULL, 
    storage_path VARCHAR(500) NOT NULL, 
    mime_type VARCHAR(100) NOT NULL, 
    file_size_bytes BIGINT NOT NULL, 
    checksum_sha256 VARCHAR(64) NOT NULL, 
    uploaded_at DATETIME NOT NULL, 
    archive_reason TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    is_archived BOOL NOT NULL, 
    archived_at DATETIME, 
    CONSTRAINT pk_medical_documents PRIMARY KEY (id), 
    CONSTRAINT ck_medical_documents_valid_document_type CHECK (
            document_type IN (
                'medical_report',
                'lab_report',
                'prescription',
                'diagnostic_image',
                'discharge_summary',
                'referral_letter',
                'other'
            )
            ), 
    CONSTRAINT ck_medical_documents_valid_archive_state CHECK (
            (is_archived = 0 AND archived_at IS NULL)
            OR
            (is_archived = 1 AND archived_at IS NOT NULL)
            ), 
    CONSTRAINT ck_medical_documents_valid_file_size CHECK (file_size_bytes > 0), 
    CONSTRAINT fk_medical_documents_lab_report_id_lab_reports FOREIGN KEY(lab_report_id) REFERENCES lab_reports (id), 
    CONSTRAINT fk_medical_documents_medical_record_id_medical_records FOREIGN KEY(medical_record_id) REFERENCES medical_records (id), 
    CONSTRAINT fk_medical_documents_prescription_id_prescriptions FOREIGN KEY(prescription_id) REFERENCES prescriptions (id), 
    CONSTRAINT fk_medical_documents_uploaded_by_doctor_id_doctors FOREIGN KEY(uploaded_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_medical_documents_visit_id_hospital_visits FOREIGN KEY(visit_id) REFERENCES hospital_visits (id), 
    CONSTRAINT uq_medical_documents_document_code UNIQUE (document_code), 
    CONSTRAINT uq_medical_documents_storage_path UNIQUE (storage_path), 
    CONSTRAINT uq_medical_documents_stored_filename UNIQUE (stored_filename)
);

CREATE INDEX ix_medical_documents_lab_report_id ON medical_documents (lab_report_id);

CREATE INDEX ix_medical_documents_medical_record_id ON medical_documents (medical_record_id);

CREATE INDEX ix_medical_documents_prescription_id ON medical_documents (prescription_id);

CREATE INDEX ix_medical_documents_uploaded_at ON medical_documents (uploaded_at);

CREATE INDEX ix_medical_documents_uploaded_by_doctor_id ON medical_documents (uploaded_by_doctor_id);

CREATE INDEX ix_medical_documents_visit_type ON medical_documents (visit_id, document_type);

CREATE TABLE prescription_items (
    prescription_id BIGINT NOT NULL, 
    line_number INTEGER NOT NULL, 
    medicine_name VARCHAR(200) NOT NULL, 
    generic_name VARCHAR(200), 
    strength VARCHAR(100), 
    dosage_form VARCHAR(50), 
    dose VARCHAR(100) NOT NULL, 
    frequency VARCHAR(100) NOT NULL, 
    route VARCHAR(50) NOT NULL, 
    duration_days INTEGER, 
    quantity INTEGER, 
    quantity_unit VARCHAR(30), 
    start_date DATE, 
    end_date DATE, 
    instructions TEXT, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    updated_at DATETIME NOT NULL, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_prescription_items PRIMARY KEY (id), 
    CONSTRAINT ck_prescription_items_valid_medication_dates CHECK (
            end_date IS NULL
            OR start_date IS NULL
            OR end_date >= start_date
            ), 
    CONSTRAINT ck_prescription_items_valid_duration CHECK (duration_days IS NULL OR duration_days > 0), 
    CONSTRAINT ck_prescription_items_valid_line_number CHECK (line_number >= 1), 
    CONSTRAINT ck_prescription_items_valid_quantity CHECK (quantity IS NULL OR quantity > 0), 
    CONSTRAINT fk_prescription_items_prescription_id_prescriptions FOREIGN KEY(prescription_id) REFERENCES prescriptions (id), 
    CONSTRAINT uq_prescription_items_prescription_line UNIQUE (prescription_id, line_number)
);

CREATE TABLE record_versions (
    medical_record_id BIGINT NOT NULL, 
    version_number INTEGER NOT NULL, 
    changed_by_doctor_id BIGINT NOT NULL, 
    change_type VARCHAR(30) NOT NULL, 
    change_reason TEXT NOT NULL, 
    snapshot_data JSON NOT NULL, 
    snapshot_checksum VARCHAR(64) NOT NULL, 
    id BIGINT NOT NULL AUTO_INCREMENT, 
    created_at DATETIME NOT NULL, 
    CONSTRAINT pk_record_versions PRIMARY KEY (id), 
    CONSTRAINT ck_record_versions_valid_change_type CHECK (
            change_type IN (
                'created',
                'updated',
                'finalized',
                'amended',
                'archived',
                'restored'
            )
            ), 
    CONSTRAINT ck_record_versions_valid_version_number CHECK (version_number >= 1), 
    CONSTRAINT fk_record_versions_changed_by_doctor_id_doctors FOREIGN KEY(changed_by_doctor_id) REFERENCES doctors (id), 
    CONSTRAINT fk_record_versions_medical_record_id_medical_records FOREIGN KEY(medical_record_id) REFERENCES medical_records (id), 
    CONSTRAINT uq_record_versions_record_version UNIQUE (medical_record_id, version_number)
);

CREATE INDEX ix_record_versions_changed_by_doctor_id ON record_versions (changed_by_doctor_id);

CREATE INDEX ix_record_versions_record_created ON record_versions (medical_record_id, created_at);

INSERT INTO alembic_version (version_num) VALUES ('62bbca3388a8');

