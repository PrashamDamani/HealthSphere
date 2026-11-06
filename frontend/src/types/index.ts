export interface User {
  id: string;
  email: string;
  name: string;
  role: 'patient' | 'caretaker' | 'family' | 'admin';
  is_verified: boolean;
  is_active: boolean;
  avatar_url?: string;
  phone?: string;
  date_of_birth?: string;
  gender?: string;
  blood_type?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  preferred_language: string;
  timezone: string;
  email_notifications: boolean;
  push_notifications: boolean;
  sms_notifications: boolean;
  marketing_emails: boolean;
  created_at: string;
  updated_at: string;
  last_login_at?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface LoginRequest {
  email: string;
  password: string;
  remember_me?: boolean;
}

export interface RegisterRequest {
  email: string;
  password: string;
  name: string;
  date_of_birth?: string;
  gender?: string;
  phone?: string;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface ForgotPasswordRequest {
  email: string;
}

export interface ResetPasswordRequest {
  token: string;
  new_password: string;
  confirm_password: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
  confirm_password: string;
}

export interface VerifyEmailRequest {
  token: string;
}

export interface ResendVerificationRequest {
  email: string;
}

export interface Session {
  id: string;
  device_info?: string;
  ip_address?: string;
  user_agent?: string;
  is_current: boolean;
  created_at: string;
  last_activity_at: string;
  expires_at: string;
}

export interface FamilyMember {
  id: string;
  user_id: string;
  family_id: string;
  name: string;
  email: string;
  role: 'patient' | 'caretaker' | 'family';
  relationship: string;
  permissions: FamilyPermissions;
  avatar_url?: string;
  date_of_birth?: string;
  gender?: string;
  blood_type?: string;
  is_primary: boolean;
  invited_at: string;
  joined_at?: string;
  created_at: string;
  updated_at: string;
}

export interface FamilyPermissions {
  view: boolean;
  medication: boolean;
  health_records: boolean;
  caretaker: boolean;
}

export interface FamilyInvitation {
  id: string;
  family_id: string;
  email: string;
  role: 'patient' | 'caretaker' | 'family';
  relationship: string;
  permissions: FamilyPermissions;
  invited_by: string;
  status: 'pending' | 'accepted' | 'declined' | 'expired';
  token: string;
  expires_at: string;
  created_at: string;
}

export interface Family {
  id: string;
  name: string;
  owner_id: string;
  members: FamilyMember[];
  invitations: FamilyInvitation[];
  created_at: string;
  updated_at: string;
}

export interface MedicalHistory {
  id: string;
  user_id: string;
  title: string;
  description?: string;
  category: string;
  severity: 'mild' | 'moderate' | 'severe';
  diagnosed_at: string;
  resolved_at?: string;
  is_chronic: boolean;
  treating_doctor?: string;
  hospital_clinic?: string;
  notes?: string;
  attachments: string[];
  created_at: string;
  updated_at: string;
}

export interface Allergy {
  id: string;
  user_id: string;
  allergen: string;
  type: 'food' | 'drug' | 'environmental' | 'other';
  severity: 'mild' | 'moderate' | 'severe' | 'life_threatening';
  reaction?: string;
  diagnosed_at?: string;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface Condition {
  id: string;
  user_id: string;
  name: string;
  icd_code?: string;
  status: 'active' | 'inactive' | 'resolved';
  diagnosed_at: string;
  resolved_at?: string;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface Immunization {
  id: string;
  user_id: string;
  vaccine_name: string;
  vaccine_type?: string;
  dose_number: number;
  total_doses?: number;
  administered_at: string;
  next_due_at?: string;
  lot_number?: string;
  manufacturer?: string;
  administered_by?: string;
  location?: string;
  reaction?: string;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface Procedure {
  id: string;
  user_id: string;
  name: string;
  cpt_code?: string;
  performed_at: string;
  performer?: string;
  facility?: string;
  indication?: string;
  findings?: string;
  complications?: string;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface Medication {
  id: string;
  user_id: string;
  name: string;
  generic_name?: string;
  strength?: string;
  form?: string;
  route?: string;
  frequency?: string;
  dosage_instructions?: string;
  start_date: string;
  end_date?: string;
  prescriber?: string;
  pharmacy?: string;
  prescription_number?: string;
  refills_remaining?: number;
  refill_reminder_days?: number;
  is_active: boolean;
  is_prn: boolean;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface MedicationSchedule {
  id: string;
  medication_id: string;
  time_of_day: string;
  days_of_week: number[];
  dosage: string;
  instructions?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AdherenceLog {
  id: string;
  schedule_id: string;
  scheduled_at: string;
  taken_at?: string;
  status: 'taken' | 'missed' | 'skipped' | 'late';
  notes?: string;
  created_at: string;
}

export interface Document {
  id: string;
  user_id: string;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  category: 'lab_report' | 'prescription' | 'insurance' | 'medical_record' | 'imaging' | 'other';
  description?: string;
  tags: string[];
  ocr_text?: string;
  ocr_confidence?: number;
  is_processed: boolean;
  encryption_enabled: boolean;
  storage_path: string;
  uploaded_by: string;
  created_at: string;
  updated_at: string;
}

export interface LabReport {
  id: string;
  document_id: string;
  lab_name?: string;
  test_date: string;
  parameters: LabParameter[];
  created_at: string;
  updated_at: string;
}

export interface LabParameter {
  name: string;
  value: string;
  unit?: string;
  reference_range?: string;
  flag?: 'normal' | 'high' | 'low' | 'critical';
}

export interface SymptomAssessment {
  id: string;
  user_id: string;
  symptoms: SymptomInput[];
  severity_score: number;
  triage_level: 'self_care' | 'urgent_care' | 'emergency';
  recommendations: string[];
  red_flags: string[];
  created_at: string;
}

export interface SymptomInput {
  name: string;
  severity: number;
  duration_hours: number;
  body_location?: string;
  description?: string;
}

export interface WellnessLog {
  id: string;
  user_id: string;
  log_date: string;
  mood?: number;
  sleep_hours?: number;
  sleep_quality?: number;
  stress_level?: number;
  energy_level?: number;
  weight_kg?: number;
  height_cm?: number;
  bmi?: number;
  blood_pressure_systolic?: number;
  blood_pressure_diastolic?: number;
  heart_rate?: number;
  temperature?: number;
  blood_glucose?: number;
  steps?: number;
  exercise_minutes?: number;
  water_intake_ml?: number;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface VitalSigns {
  id: string;
  user_id: string;
  recorded_at: string;
  blood_pressure_systolic?: number;
  blood_pressure_diastolic?: number;
  heart_rate?: number;
  temperature?: number;
  respiratory_rate?: number;
  oxygen_saturation?: number;
  blood_glucose?: number;
  weight_kg?: number;
  height_cm?: number;
  bmi?: number;
  notes?: string;
  created_at: string;
}

export interface Vaccination {
  id: string;
  user_id: string;
  vaccine_name: string;
  dose_number: number;
  administered_at: string;
  next_due_at?: string;
  lot_number?: string;
  manufacturer?: string;
  administered_by?: string;
  location?: string;
  reaction?: string;
  reminder_sent: boolean;
  created_at: string;
  updated_at: string;
}

export interface PreventiveScreening {
  id: string;
  user_id: string;
  screening_type: string;
  recommended_age_start?: number;
  recommended_age_end?: number;
  frequency_months?: number;
  last_performed_at?: string;
  next_due_at?: string;
  status: 'due' | 'upcoming' | 'completed' | 'overdue';
  result?: string;
  notes?: string;
  reminder_sent: boolean;
  created_at: string;
  updated_at: string;
}

export interface Doctor {
  id: string;
  user_id: string;
  name: string;
  specialty: string;
  phone?: string;
  email?: string;
  address?: string;
  hospital_affiliation?: string;
  notes?: string;
  is_primary: boolean;
  created_at: string;
  updated_at: string;
}

export interface Appointment {
  id: string;
  user_id: string;
  doctor_id?: string;
  title: string;
  description?: string;
  appointment_type: 'in_person' | 'telehealth' | 'phone';
  scheduled_at: string;
  duration_minutes: number;
  status: 'scheduled' | 'confirmed' | 'completed' | 'cancelled' | 'no_show';
  location?: string;
  meeting_link?: string;
  reminder_sent: boolean;
  notes?: string;
  created_at: string;
  updated_at: string;
}

export interface Prescription {
  id: string;
  appointment_id?: string;
  doctor_id?: string;
  medication_name: string;
  dosage: string;
  frequency: string;
  duration_days?: number;
  quantity?: number;
  refills: number;
  instructions?: string;
  prescribed_at: string;
  expires_at?: string;
  pharmacy?: string;
  status: 'active' | 'completed' | 'cancelled';
  created_at: string;
  updated_at: string;
}

export interface EmergencyContact {
  id: string;
  user_id: string;
  name: string;
  relationship: string;
  phone: string;
  email?: string;
  is_primary: boolean;
  can_access_medical_id: boolean;
  created_at: string;
  updated_at: string;
}

export interface MedicalId {
  id: string;
  user_id: string;
  blood_type?: string;
  allergies: string[];
  medications: string[];
  conditions: string[];
  emergency_notes?: string;
  organ_donor: boolean;
  advance_directive: boolean;
  dnr: boolean;
  created_at: string;
  updated_at: string;
}

export interface SOSEvent {
  id: string;
  user_id: string;
  triggered_by: string;
  location?: string;
  latitude?: number;
  longitude?: number;
  status: 'active' | 'resolved' | 'cancelled';
  resolved_at?: string;
  notes?: string;
  created_at: string;
}

export interface Notification {
  id: string;
  user_id: string;
  type: string;
  title: string;
  message: string;
  channel: 'email' | 'push' | 'in_app' | 'sms';
  priority: 'low' | 'normal' | 'high' | 'urgent';
  is_read: boolean;
  read_at?: string;
  action_url?: string;
  metadata?: Record<string, unknown>;
  created_at: string;
}

export interface NotificationPreference {
  id: string;
  user_id: string;
  type: string;
  channel: 'email' | 'push' | 'in_app' | 'sms';
  enabled: boolean;
  frequency?: string;
  quiet_hours_start?: string;
  quiet_hours_end?: string;
  created_at: string;
  updated_at: string;
}

export interface AuditLog {
  id: string;
  user_id?: string;
  action: string;
  resource_type: string;
  resource_id?: string;
  ip_address?: string;
  user_agent?: string;
  details?: Record<string, unknown>;
  severity: 'info' | 'warning' | 'error' | 'critical';
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApiError {
  detail: string;
  errors?: Array<{
    loc: (string | number)[];
    msg: string;
    type: string;
  }>;
  request_id?: string;
}

export type Theme = 'light' | 'dark' | 'system';

export interface AppSettings {
  theme: Theme;
  language: string;
  date_format: string;
  time_format: '12h' | '24h';
  first_day_of_week: 0 | 1 | 6;
  compact_mode: boolean;
  animations: boolean;
}