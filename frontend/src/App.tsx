import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Layout, AuthLayout, LandingLayout } from './components/layout';
import { ProtectedRoute, PublicRoute } from './components/auth/ProtectedRoute';
import { PageLoader } from './components/ui/Spinner';

// Landing & Auth Pages (lazy loaded)
const Landing = React.lazy(() => import('./pages/Landing').then(m => ({ default: m.Landing })));
const Login = React.lazy(() => import('./pages/auth/Login').then(m => ({ default: m.Login })));
const Register = React.lazy(() => import('./pages/auth/Register').then(m => ({ default: m.Register })));
const ForgotPassword = React.lazy(() => import('./pages/auth/ForgotPassword').then(m => ({ default: m.ForgotPassword })));
const ResetPassword = React.lazy(() => import('./pages/auth/ResetPassword').then(m => ({ default: m.ResetPassword })));
const VerifyEmail = React.lazy(() => import('./pages/auth/VerifyEmail').then(m => ({ default: m.VerifyEmail })));

// Dashboard & Main Pages
const Dashboard = React.lazy(() => import('./pages/dashboard/Dashboard').then(m => ({ default: m.Dashboard })));

// Family Pages
const FamilyDashboard = React.lazy(() => import('./pages/family/FamilyDashboard').then(m => ({ default: m.FamilyDashboard })));

// Medical Records Pages
const MedicalDashboard = React.lazy(() => import('./pages/medical/MedicalDashboard').then(m => ({ default: m.MedicalDashboard })));
const Allergies = React.lazy(() => import('./pages/medical/Allergies').then(m => ({ default: m.Allergies })));
const Conditions = React.lazy(() => import('./pages/medical/Conditions').then(m => ({ default: m.Conditions })));

// Medications Pages
const MedicationsDashboard = React.lazy(() => import('./pages/medications/MedicationsDashboard').then(m => ({ default: m.MedicationsDashboard })));
const MedicationList = React.lazy(() => import('./pages/medications/MedicationList').then(m => ({ default: m.MedicationList })));
const MedicationSchedules = React.lazy(() => import('./pages/medications/MedicationSchedules').then(m => ({ default: m.MedicationSchedules })));
const AdherenceTracking = React.lazy(() => import('./pages/medications/AdherenceTracking').then(m => ({ default: m.AdherenceTracking })));
const MedicationStock = React.lazy(() => import('./pages/medications/MedicationStock').then(m => ({ default: m.MedicationStock })));

// Documents Pages
const DocumentsDashboard = React.lazy(() => import('./pages/documents/DocumentsDashboard').then(m => ({ default: m.DocumentsDashboard })));
const DocumentViewer = React.lazy(() => import('./pages/documents/DocumentViewer').then(m => ({ default: m.DocumentViewer })));
const LabReports = React.lazy(() => import('./pages/documents/LabReports').then(m => ({ default: m.LabReports })));

// Symptoms Pages
const SymptomsDashboard = React.lazy(() => import('./pages/symptoms/SymptomsDashboard').then(m => ({ default: m.SymptomsDashboard })));
const SymptomAssessment = React.lazy(() => import('./pages/symptoms/SymptomAssessment').then(m => ({ default: m.SymptomAssessment })));
const TriageHistory = React.lazy(() => import('./pages/symptoms/TriageHistory').then(m => ({ default: m.TriageHistory })));

// Wellness Pages
const WellnessDashboard = React.lazy(() => import('./pages/wellness/WellnessDashboard').then(m => ({ default: m.WellnessDashboard })));
const WellnessLogs = React.lazy(() => import('./pages/wellness/WellnessLogs').then(m => ({ default: m.WellnessLogs })));
const VitalSigns = React.lazy(() => import('./pages/wellness/VitalSigns').then(m => ({ default: m.VitalSigns })));
const Vaccinations = React.lazy(() => import('./pages/wellness/Vaccinations').then(m => ({ default: m.Vaccinations })));
const Screenings = React.lazy(() => import('./pages/wellness/Screenings').then(m => ({ default: m.Screenings })));

// Appointments Pages
const AppointmentsDashboard = React.lazy(() => import('./pages/appointments/AppointmentsDashboard').then(m => ({ default: m.AppointmentsDashboard })));
const Doctors = React.lazy(() => import('./pages/appointments/Doctors').then(m => ({ default: m.Doctors })));
const Booking = React.lazy(() => import('./pages/appointments/Booking').then(m => ({ default: m.Booking })));
const Prescriptions = React.lazy(() => import('./pages/appointments/Prescriptions').then(m => ({ default: m.Prescriptions })));
const AppointmentDetail = React.lazy(() => import('./pages/appointments/AppointmentDetail').then(m => ({ default: m.AppointmentDetail })));

// Emergency Pages
const EmergencyDashboard = React.lazy(() => import('./pages/emergency/EmergencyDashboard').then(m => ({ default: m.EmergencyDashboard })));
const EmergencyContacts = React.lazy(() => import('./pages/emergency/EmergencyContacts').then(m => ({ default: m.EmergencyContacts })));
const MedicalId = React.lazy(() => import('./pages/emergency/MedicalId').then(m => ({ default: m.MedicalId })));
const SOSEvents = React.lazy(() => import('./pages/emergency/SOSEvents').then(m => ({ default: m.SOSEvents })));

// Notifications Pages
const NotificationsDashboard = React.lazy(() => import('./pages/notifications/NotificationsDashboard').then(m => ({ default: m.NotificationsDashboard })));
const NotificationPreferences = React.lazy(() => import('./pages/notifications/NotificationPreferences').then(m => ({ default: m.NotificationPreferences })));

// Settings Pages
const SettingsDashboard = React.lazy(() => import('./pages/settings/SettingsDashboard').then(m => ({ default: m.SettingsDashboard })));
const ProfileSettings = React.lazy(() => import('./pages/settings/Profile').then(m => ({ default: m.Profile })));
const SecuritySettings = React.lazy(() => import('./pages/settings/Security').then(m => ({ default: m.Security })));
const NotificationSettings = React.lazy(() => import('./pages/notifications/NotificationPreferences').then(m => ({ default: m.NotificationPreferences })));
const PrivacySettings = React.lazy(() => import('./pages/settings/Privacy').then(m => ({ default: m.Privacy })));

// Audit & Compliance Pages
const AuditDashboard = React.lazy(() => import('./pages/audit/AuditDashboard').then(m => ({ default: m.AuditDashboard })));
const AuditLogs = React.lazy(() => import('./pages/audit/AuditLogs').then(m => ({ default: m.AuditLogs })));
const ComplianceReports = React.lazy(() => import('./pages/audit/ComplianceReports').then(m => ({ default: m.ComplianceReports })));
const DataExport = React.lazy(() => import('./pages/audit/DataExport').then(m => ({ default: m.DataExport })));

// Help Page
const HelpCenter = React.lazy(() => import('./pages/help/HelpCenter').then(m => ({ default: m.HelpCenter })));

function SuspenseWrapper({ children }: { children: React.ReactNode }) {
  return (
    <React.Suspense fallback={<PageLoader />}>
      {children}
    </React.Suspense>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public Routes */}
        <Route path="/" element={<LandingLayout><SuspenseWrapper><Landing /></SuspenseWrapper></LandingLayout>} />

        <Route
          path="/login"
          element={
            <AuthLayout>
              <PublicRoute>
                <SuspenseWrapper><Login /></SuspenseWrapper>
              </PublicRoute>
            </AuthLayout>
          }
        />
        <Route
          path="/register"
          element={
            <AuthLayout>
              <PublicRoute>
                <SuspenseWrapper><Register /></SuspenseWrapper>
              </PublicRoute>
            </AuthLayout>
          }
        />
        <Route
          path="/forgot-password"
          element={
            <AuthLayout>
              <PublicRoute>
                <SuspenseWrapper><ForgotPassword /></SuspenseWrapper>
              </PublicRoute>
            </AuthLayout>
          }
        />
        <Route
          path="/reset-password"
          element={
            <AuthLayout>
              <PublicRoute>
                <SuspenseWrapper><ResetPassword /></SuspenseWrapper>
              </PublicRoute>
            </AuthLayout>
          }
        />
        <Route
          path="/verify-email"
          element={
            <AuthLayout>
              <PublicRoute>
                <SuspenseWrapper><VerifyEmail /></SuspenseWrapper>
              </PublicRoute>
            </AuthLayout>
          }
        />

        {/* Protected Routes */}
        <Route
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route path="dashboard" element={<SuspenseWrapper><Dashboard /></SuspenseWrapper>} />

          {/* Family */}
          <Route path="family" element={<SuspenseWrapper><FamilyDashboard /></SuspenseWrapper>} />
          <Route path="family/members" element={<Navigate to="/family" replace />} />

          {/* Medical Records */}
          <Route path="medical" element={<SuspenseWrapper><MedicalDashboard /></SuspenseWrapper>} />
          <Route path="medical/history" element={<Navigate to="/medical/conditions" replace />} />
          <Route path="medical/allergies" element={<SuspenseWrapper><Allergies /></SuspenseWrapper>} />
          <Route path="medical/conditions" element={<SuspenseWrapper><Conditions /></SuspenseWrapper>} />
          <Route path="medical/immunizations" element={<Navigate to="/wellness/vaccinations" replace />} />
          <Route path="medical/procedures" element={<Navigate to="/medical" replace />} />

          {/* Medications */}
          <Route path="medications" element={<SuspenseWrapper><MedicationsDashboard /></SuspenseWrapper>} />
          <Route path="medications/list" element={<SuspenseWrapper><MedicationList /></SuspenseWrapper>} />
          <Route path="medications/schedules" element={<SuspenseWrapper><MedicationSchedules /></SuspenseWrapper>} />
          <Route path="medications/adherence" element={<SuspenseWrapper><AdherenceTracking /></SuspenseWrapper>} />
          <Route path="medications/stock" element={<SuspenseWrapper><MedicationStock /></SuspenseWrapper>} />

          {/* Documents */}
          <Route path="documents" element={<SuspenseWrapper><DocumentsDashboard /></SuspenseWrapper>} />
          <Route path="documents/upload" element={<Navigate to="/documents" replace />} />
          <Route path="documents/:id" element={<SuspenseWrapper><DocumentViewer /></SuspenseWrapper>} />
          <Route path="documents/lab-reports" element={<SuspenseWrapper><LabReports /></SuspenseWrapper>} />

          {/* Symptoms */}
          <Route path="symptoms" element={<SuspenseWrapper><SymptomsDashboard /></SuspenseWrapper>} />
          <Route path="symptoms/assess" element={<SuspenseWrapper><SymptomAssessment /></SuspenseWrapper>} />
          <Route path="symptoms/history" element={<SuspenseWrapper><TriageHistory /></SuspenseWrapper>} />

          {/* Wellness */}
          <Route path="wellness" element={<SuspenseWrapper><WellnessDashboard /></SuspenseWrapper>} />
          <Route path="wellness/logs" element={<SuspenseWrapper><WellnessLogs /></SuspenseWrapper>} />
          <Route path="wellness/vitals" element={<SuspenseWrapper><VitalSigns /></SuspenseWrapper>} />
          <Route path="wellness/vaccinations" element={<SuspenseWrapper><Vaccinations /></SuspenseWrapper>} />
          <Route path="wellness/screenings" element={<SuspenseWrapper><Screenings /></SuspenseWrapper>} />

          {/* Appointments */}
          <Route path="appointments" element={<SuspenseWrapper><AppointmentsDashboard /></SuspenseWrapper>} />
          <Route path="appointments/doctors" element={<SuspenseWrapper><Doctors /></SuspenseWrapper>} />
          <Route path="appointments/book" element={<SuspenseWrapper><Booking /></SuspenseWrapper>} />
          <Route path="appointments/prescriptions" element={<SuspenseWrapper><Prescriptions /></SuspenseWrapper>} />
          <Route path="appointments/:id" element={<SuspenseWrapper><AppointmentDetail /></SuspenseWrapper>} />

          {/* Emergency */}
          <Route path="emergency" element={<SuspenseWrapper><EmergencyDashboard /></SuspenseWrapper>} />
          <Route path="emergency/contacts" element={<SuspenseWrapper><EmergencyContacts /></SuspenseWrapper>} />
          <Route path="emergency/medical-id" element={<SuspenseWrapper><MedicalId /></SuspenseWrapper>} />
          <Route path="emergency/sos" element={<SuspenseWrapper><SOSEvents /></SuspenseWrapper>} />

          {/* Notifications */}
          <Route path="notifications" element={<SuspenseWrapper><NotificationsDashboard /></SuspenseWrapper>} />
          <Route path="notifications/preferences" element={<SuspenseWrapper><NotificationPreferences /></SuspenseWrapper>} />

          {/* Settings */}
          <Route path="settings" element={<SuspenseWrapper><SettingsDashboard /></SuspenseWrapper>} />
          <Route path="settings/profile" element={<SuspenseWrapper><ProfileSettings /></SuspenseWrapper>} />
          <Route path="settings/security" element={<SuspenseWrapper><SecuritySettings /></SuspenseWrapper>} />
          <Route path="settings/notifications" element={<SuspenseWrapper><NotificationSettings /></SuspenseWrapper>} />
          <Route path="settings/privacy" element={<SuspenseWrapper><PrivacySettings /></SuspenseWrapper>} />

          {/* Audit & Compliance */}
          <Route path="audit" element={<ProtectedRoute allowedRoles={['admin']}><SuspenseWrapper><AuditDashboard /></SuspenseWrapper></ProtectedRoute>} />
          <Route path="audit/logs" element={<ProtectedRoute allowedRoles={['admin']}><SuspenseWrapper><AuditLogs /></SuspenseWrapper></ProtectedRoute>} />
          <Route path="audit/compliance" element={<ProtectedRoute allowedRoles={['admin']}><SuspenseWrapper><ComplianceReports /></SuspenseWrapper></ProtectedRoute>} />
          <Route path="audit/export" element={<SuspenseWrapper><DataExport /></SuspenseWrapper>} />

          {/* Help */}
          <Route path="help" element={<SuspenseWrapper><HelpCenter /></SuspenseWrapper>} />
        </Route>

        {/* Redirect unknown routes */}
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;