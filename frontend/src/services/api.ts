import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import type { TokenResponse, ApiError } from '../types';
import { clearAuthStorage, readAuthValue, updateStoredTokens } from '../utils/authStorage';

declare global {
  interface ImportMetaEnv {
    readonly VITE_API_URL: string;
  }
  interface ImportMeta {
    readonly env: ImportMetaEnv;
  }
}

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

class ApiClient {
  private client: AxiosInstance;
  private refreshTokenPromise: Promise<TokenResponse> | null = null;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      withCredentials: true,
    });

    this.setupInterceptors();
  }

  private setupInterceptors(): void {
    // Request interceptor - add auth token
    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const accessToken = readAuthValue('access_token');
        if (accessToken && config.headers) {
          config.headers.Authorization = `Bearer ${accessToken}`;
        }
        return config;
      },
      (error) => Promise.reject(error)
    );

    // Response interceptor - handle token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError<ApiError>) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

        // Handle 401 Unauthorized
        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true;

          // If it's a refresh token request that failed, logout
          if (originalRequest.url?.includes('/auth/refresh')) {
            this.handleLogout();
            return Promise.reject(error);
          }

          try {
            if (!readAuthValue('refresh_token') || originalRequest.url?.includes('/auth/login') || originalRequest.url?.includes('/auth/register') || originalRequest.url?.includes('/auth/forgot-password') || originalRequest.url?.includes('/auth/reset-password')) {
            return Promise.reject(error);
          }
          const tokens = await this.refreshAccessToken();
            if (originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${tokens.access_token}`;
            }
            return this.client(originalRequest);
          } catch (refreshError) {
            this.handleLogout();
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      }
    );
  }

  private async refreshAccessToken(): Promise<TokenResponse> {
    if (this.refreshTokenPromise) {
      return this.refreshTokenPromise;
    }

    const refreshToken = readAuthValue('refresh_token');
    if (!refreshToken) {
      throw new Error('No refresh token available');
    }

    this.refreshTokenPromise = this.client
      .post<TokenResponse>('/v1/auth/refresh', { refresh_token: refreshToken })
      .then((response) => {
        const tokens = response.data;
        updateStoredTokens(tokens);
        return tokens;
      })
      .finally(() => {
        this.refreshTokenPromise = null;
      });

    return this.refreshTokenPromise;
  }

  private handleLogout(): void {
    clearAuthStorage();
    window.location.href = '/login';
  }

  // Auth endpoints
  async register(data: { email: string; password: string; name: string; date_of_birth?: string; gender?: string; phone?: string }): Promise<{ user: any; tokens: TokenResponse }> {
    const response = await this.client.post('/v1/auth/register', data);
    return response.data;
  }

  async login(data: { email: string; password: string; remember_me?: boolean }): Promise<{ user: any; tokens: TokenResponse }> {
    const response = await this.client.post('/v1/auth/login', data);
    return response.data;
  }

  async logout(): Promise<void> {
    const refreshToken = readAuthValue('refresh_token');
    await this.client.post('/v1/auth/logout', { refresh_token: refreshToken });
    this.handleLogout();
  }

  async refreshToken(): Promise<TokenResponse> {
    return this.refreshAccessToken();
  }

  async getMe(): Promise<any> {
    const response = await this.client.get('/v1/auth/me');
    return response.data;
  }

  async verifyEmail(token: string): Promise<void> {
    await this.client.post('/v1/auth/verify-email', { token });
  }

  async resendVerification(email: string): Promise<void> {
    await this.client.post('/v1/auth/resend-verification', { email });
  }

  async forgotPassword(email: string): Promise<void> {
    await this.client.post('/v1/auth/forgot-password', { email });
  }

  async resetPassword(token: string, newPassword: string, confirmPassword: string): Promise<void> {
    await this.client.post('/v1/auth/reset-password', { token, new_password: newPassword, confirm_password: confirmPassword });
  }

  async changePassword(currentPassword: string, newPassword: string, confirmPassword: string): Promise<void> {
    await this.client.post('/v1/users/change-password', { current_password: currentPassword, new_password: newPassword, confirm_password: confirmPassword });
  }

  // User endpoints
  async getProfile(): Promise<any> {
    const response = await this.client.get('/v1/users/profile');
    return response.data;
  }

  async updateProfile(data: Partial<any>): Promise<any> {
    const response = await this.client.put('/v1/users/profile', data);
    return response.data;
  }

  // Aliases for pages that use different names
  async getUserProfile(): Promise<any> {
    return this.getProfile();
  }

  async updateUserProfile(data: any): Promise<any> {
    return this.updateProfile(data);
  }

  async getSessions(): Promise<any> {
    const response = await this.client.get('/v1/users/me/sessions');
    return response.data;
  }

  async getActiveSessions(): Promise<any> {
    return this.getSessions();
  }

  async revokeSession(sessionId: string): Promise<void> {
    await this.client.delete(`/v1/users/me/sessions/${sessionId}`);
  }

  async revokeAllSessions(): Promise<void> {
    await this.client.delete('/v1/users/me/sessions');
  }

  // Family endpoints (matching backend /v1/family routes)
  async getFamilyMembers(): Promise<any[]> {
    const response = await this.client.get('/v1/family/members');
    return response.data;
  }

  async getFamilyMember(memberId: number): Promise<any> {
    const response = await this.client.get(`/v1/family/members/${memberId}`);
    return response.data;
  }

  async createFamilyMember(data: any): Promise<any> {
    const response = await this.client.post('/v1/family/members', data);
    return response.data;
  }

  async updateFamilyMember(memberId: number, data: any): Promise<any> {
    const response = await this.client.patch(`/v1/family/members/${memberId}`, data);
    return response.data;
  }

  async deleteFamilyMember(memberId: number): Promise<void> {
    await this.client.delete(`/v1/family/members/${memberId}`);
  }

  // Family permissions
  async grantPermission(data: { member_id: number; target_user_id: number; permission_type: string }): Promise<any> {
    const response = await this.client.post('/v1/family/permissions', data);
    return response.data;
  }

  async getPermissions(memberId: number): Promise<any[]> {
    const response = await this.client.get(`/v1/family/permissions/${memberId}`);
    return response.data;
  }

  async revokePermission(permissionId: number): Promise<void> {
    await this.client.delete(`/v1/family/permissions/${permissionId}`);
  }

  // Medical condition endpoints (the backend's canonical medical-history record type)
  async getConditions(params?: { family_member_id?: number; page?: number; per_page?: number }): Promise<any> {
    const response = await this.client.get('/v1/medical/conditions', { params });
    return response.data;
  }

  async createCondition(data: any): Promise<any> {
    const response = await this.client.post('/v1/medical/conditions', data);
    return response.data;
  }

  async updateCondition(id: number, data: Partial<any>): Promise<any> {
    const response = await this.client.patch(`/v1/medical/conditions/${id}`, data);
    return response.data;
  }

  async deleteCondition(id: number): Promise<void> {
    await this.client.delete(`/v1/medical/conditions/${id}`);
  }

  async getAllergies(params?: any): Promise<any> {
    const response = await this.client.get('/v1/medical/allergies', { params });
    return response.data;
  }

  async createAllergy(data: any): Promise<any> {
    const response = await this.client.post('/v1/medical/allergies', data);
    return response.data;
  }

  async updateAllergy(id: number, data: Partial<any>): Promise<any> {
    const response = await this.client.patch(`/v1/medical/allergies/${id}`, data);
    return response.data;
  }

  async deleteAllergy(id: number): Promise<void> {
    await this.client.delete(`/v1/medical/allergies/${id}`);
  }

  // Medications endpoints (matching backend /v1/medications routes)
  async getMedications(params?: { family_member_id?: number; status_filter?: string; include_inactive?: boolean }): Promise<any> {
    const response = await this.client.get('/v1/medications', { params });
    return response.data;
  }

  async getMedication(medicationId: number): Promise<any> {
    const response = await this.client.get(`/v1/medications/${medicationId}`);
    return response.data;
  }

  async createMedication(data: any): Promise<any> {
    const response = await this.client.post('/v1/medications', data);
    return response.data;
  }

  async updateMedication(medicationId: number, data: any): Promise<any> {
    const response = await this.client.patch(`/v1/medications/${medicationId}`, data);
    return response.data;
  }

  async deleteMedication(medicationId: number): Promise<void> {
    await this.client.delete(`/v1/medications/${medicationId}`);
  }

  // Medication schedules
  async getMedicationSchedules(medicationId: number): Promise<any[]> {
    const response = await this.client.get(`/v1/medications/${medicationId}/schedules`);
    return response.data;
  }

  async createMedicationSchedule(medicationId: number, data: any): Promise<any> {
    const response = await this.client.post(`/v1/medications/${medicationId}/schedules`, data);
    return response.data;
  }

  async updateMedicationSchedule(scheduleId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/schedules/${scheduleId}`, data);
    return response.data;
  }

  async deleteMedicationSchedule(scheduleId: number): Promise<void> {
    await this.client.delete(`/v1/schedules/${scheduleId}`);
  }

  // Medication adherence
  async getAdherenceLogs(params?: { family_member_id?: number; medication_id?: number; start_date?: string; end_date?: string; page?: number; per_page?: number }): Promise<any> {
    const response = await this.client.get('/v1/medications/adherence', { params });
    return response.data;
  }

  async logAdherence(medicationId: number, data: any): Promise<any> {
    const response = await this.client.post(`/v1/medications/${medicationId}/adherence`, data);
    return response.data;
  }

  async getAdherenceSummary(params?: { family_member_id?: number; medication_id?: number; days?: number }): Promise<any> {
    const response = await this.client.get('/v1/medications/adherence/stats', { params });
    return response.data;
  }

  // Documents endpoints (matching backend /v1/documents routes)
  async getDocuments(params?: { family_member_id?: number; category?: string; status_filter?: string; include_deleted?: boolean }): Promise<any> {
    const response = await this.client.get('/v1/documents', { params });
    return response.data;
  }

  async getDocument(documentId: number): Promise<any> {
    const response = await this.client.get(`/v1/documents/${documentId}`);
    return response.data;
  }

  async createDocument(data: any): Promise<any> {
    const response = await this.client.post('/v1/documents', data);
    return response.data;
  }

  async uploadDocument(file: File, data: { family_member_id: number; category: string; description?: string; tags?: string[] }, onProgress?: (percent: number) => void): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('family_member_id', String(data.family_member_id));
    formData.append('category', data.category);
    if (data.description) formData.append('description', data.description);
    if (data.tags?.length) formData.append('tags', data.tags.join(','));
    const response = await this.client.post('/v1/documents', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (event) => {
        if (event.total && onProgress) onProgress(Math.min(100, Math.round((event.loaded / event.total) * 100)));
      },
    });
    return response.data;
  }

  async updateDocument(documentId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/documents/${documentId}`, data);
    return response.data;
  }

  async deleteDocument(documentId: number): Promise<void> {
    await this.client.delete(`/v1/documents/${documentId}`);
  }

  async processOCR(documentId: number): Promise<any> {
    const response = await this.client.post(`/v1/documents/${documentId}/ocr`);
    return response.data;
  }

  // Lab reports
  async getLabReports(params?: { family_member_id?: number; status_filter?: string; include_deleted?: boolean }): Promise<any> {
    const response = await this.client.get('/v1/documents/lab-reports', { params });
    return response.data;
  }

  async getLabReport(labReportId: number): Promise<any> {
    const response = await this.client.get(`/v1/documents/lab-reports/${labReportId}`);
    return response.data;
  }

  async createLabReport(data: any): Promise<any> {
    const response = await this.client.post('/v1/documents/lab-reports', data);
    return response.data;
  }

  async addLabParameter(labReportId: number, data: any): Promise<any> {
    const response = await this.client.post(`/v1/documents/lab-reports/${labReportId}/parameters`, data);
    return response.data;
  }

  // Symptoms endpoints (matching backend /v1/symptoms routes)
  async createSymptomAssessment(data: any): Promise<any> {
    const response = await this.client.post('/v1/symptoms/assessments', data);
    return response.data;
  }

  async getSymptomAssessments(params?: { family_member_id?: number; severity?: string; start_date?: string; end_date?: string; page?: number; page_size?: number }): Promise<any> {
    // Empty date inputs are not valid datetime query values for FastAPI.
    // Omit unset values and send the backend's page_size parameter (not per_page).
    const cleanParams = Object.fromEntries(
      Object.entries(params ?? {}).filter(([, value]) => value !== undefined && value !== null && value !== '')
    );
    const response = await this.client.get('/v1/symptoms/assessments', { params: cleanParams });
    return response.data;
  }

  async getSymptomAssessment(assessmentId: number): Promise<any> {
    const response = await this.client.get(`/v1/symptoms/assessments/${assessmentId}`);
    return response.data;
  }

  async triageSymptoms(data: any): Promise<any> {
    const response = await this.client.post('/v1/symptoms/triage', data);
    return response.data;
  }

  async deleteSymptomAssessment(assessmentId: number): Promise<void> {
    await this.client.delete(`/v1/symptoms/assessments/${assessmentId}`);
  }

  // Wellness endpoints (matching backend /v1 routes - no /wellness prefix)
  // Wellness logs
  async getWellnessLogs(params?: { family_member_id?: number; log_type?: string; start_date?: string; end_date?: string; limit?: number }): Promise<any> {
    const response = await this.client.get('/v1/wellness/wellness-logs', { params });
    return response.data;
  }

  async createWellnessLog(data: any): Promise<any> {
    const response = await this.client.post('/v1/wellness/wellness-logs', data);
    return response.data;
  }

  async updateWellnessLog(logId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/wellness/wellness-logs/${logId}`, data);
    return response.data;
  }

  async deleteWellnessLog(logId: number): Promise<void> {
    await this.client.delete(`/v1/wellness/wellness-logs/${logId}`);
  }

  // Vital signs
  async getVitalSigns(params?: { family_member_id?: number; vital_type?: string; start_date?: string; end_date?: string; limit?: number }): Promise<any> {
    const response = await this.client.get('/v1/wellness/vital-signs', { params });
    return response.data;
  }

  async getVitalSign(vitalId: number): Promise<any> {
    const response = await this.client.get(`/v1/wellness/vital-signs/${vitalId}`);
    return response.data;
  }

  async createVitalSigns(data: any): Promise<any> {
    const response = await this.client.post('/v1/wellness/vital-signs', data);
    return response.data;
  }

  async updateVitalSigns(vitalId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/wellness/vital-signs/${vitalId}`, data);
    return response.data;
  }

  async deleteVitalSigns(vitalId: number): Promise<void> {
    await this.client.delete(`/v1/wellness/vital-signs/${vitalId}`);
  }

  // Vaccinations
  async getVaccinations(params?: { family_member_id?: number; status_filter?: string; include_deleted?: boolean }): Promise<any> {
    const response = await this.client.get('/v1/wellness/vaccinations', { params });
    return response.data;
  }

  async createVaccination(data: any): Promise<any> {
    const response = await this.client.post('/v1/wellness/vaccinations', data);
    return response.data;
  }

  async updateVaccination(vaccinationId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/wellness/vaccinations/${vaccinationId}`, data);
    return response.data;
  }

  async deleteVaccination(vaccinationId: number): Promise<void> {
    await this.client.delete(`/v1/wellness/vaccinations/${vaccinationId}`);
  }

  // Preventive screenings
  async getScreenings(params?: { family_member_id?: number; status_filter?: string; include_deleted?: boolean }): Promise<any> {
    const response = await this.client.get('/v1/wellness/screenings', { params });
    return response.data;
  }

  async createScreening(data: any): Promise<any> {
    const response = await this.client.post('/v1/wellness/screenings', data);
    return response.data;
  }

  async updateScreening(screeningId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/wellness/screenings/${screeningId}`, data);
    return response.data;
  }

  async deleteScreening(screeningId: number): Promise<void> {
    await this.client.delete(`/v1/wellness/screenings/${screeningId}`);
  }

  // Appointments endpoints (matching backend /api/v1/appointments routes)
  // Doctors - backend uses /api/v1/appointments/doctors/*
  async getDoctors(params?: { specialty?: string; is_active?: boolean }): Promise<any> {
    const response = await this.client.get('/v1/appointments/doctors', { params });
    return response.data;
  }

  async getDoctor(doctorId: number): Promise<any> {
    const response = await this.client.get(`/v1/appointments/doctors/${doctorId}`);
    return response.data;
  }

  async createDoctor(data: any): Promise<any> {
    const response = await this.client.post('/v1/appointments/doctors', data);
    return response.data;
  }

  async updateDoctor(doctorId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/appointments/doctors/${doctorId}`, data);
    return response.data;
  }

  async deleteDoctor(doctorId: number): Promise<void> {
    await this.client.delete(`/v1/appointments/doctors/${doctorId}`);
  }

  // Appointments
  async getAppointments(params?: { family_member_id?: number; status_filter?: string; start_date?: string; end_date?: string; page?: number; per_page?: number }): Promise<any> {
    const response = await this.client.get('/v1/appointments', { params });
    return response.data;
  }

  async getAppointment(appointmentId: number): Promise<any> {
    const response = await this.client.get(`/v1/appointments/${appointmentId}`);
    return response.data;
  }

  async createAppointment(data: any): Promise<any> {
    const response = await this.client.post('/v1/appointments', data);
    return response.data;
  }

  async updateAppointment(appointmentId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/appointments/${appointmentId}`, data);
    return response.data;
  }

  async deleteAppointment(appointmentId: number): Promise<void> {
    await this.client.delete(`/v1/appointments/${appointmentId}`);
  }

  // Prescriptions (standalone - for medications module)
  async getPrescriptions(params?: { family_member_id?: number; status_filter?: string; include_inactive?: boolean; page?: number; per_page?: number }): Promise<any> {
    const response = await this.client.get('/v1/medications/prescriptions', { params });
    return response.data;
  }

  async getPrescription(prescriptionId: number): Promise<any> {
    const response = await this.client.get(`/v1/medications/prescriptions/${prescriptionId}`);
    return response.data;
  }

  async createPrescription(data: any): Promise<any> {
    const response = await this.client.post('/v1/medications/prescriptions', data);
    return response.data;
  }

  async updatePrescription(prescriptionId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/medications/prescriptions/${prescriptionId}`, data);
    return response.data;
  }

  async deletePrescription(prescriptionId: number): Promise<void> {
    await this.client.delete(`/v1/medications/prescriptions/${prescriptionId}`);
  }

  async createAppointmentPrescription(appointmentId: number, data: any): Promise<any> {
    const response = await this.client.post(`/v1/appointments/${appointmentId}/prescriptions`, data);
    return response.data;
  }

  // Doctor Availability
  async getDoctorAvailability(doctorId: number): Promise<any> {
    const response = await this.client.get(`/v1/appointments/doctors/${doctorId}/availability`);
    return response.data;
  }

  async createDoctorAvailability(doctorId: number, data: any): Promise<any> {
    const response = await this.client.post(`/v1/appointments/doctors/${doctorId}/availability`, data);
    return response.data;
  }

  async updateDoctorAvailability(doctorId: number, availabilityId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/appointments/doctors/${doctorId}/availability/${availabilityId}`, data);
    return response.data;
  }

  async deleteDoctorAvailability(doctorId: number, availabilityId: number): Promise<void> {
    await this.client.delete(`/v1/appointments/doctors/${doctorId}/availability/${availabilityId}`);
  }

  async getDoctorAvailabilityExceptions(doctorId: number, params?: { start_date?: string; end_date?: string }): Promise<any> {
    const response = await this.client.get(`/v1/appointments/doctors/${doctorId}/availability/exceptions`, { params });
    return response.data;
  }

  async createDoctorAvailabilityException(doctorId: number, data: any): Promise<any> {
    const response = await this.client.post(`/v1/appointments/doctors/${doctorId}/availability/exceptions`, data);
    return response.data;
  }

  async deleteDoctorAvailabilityException(doctorId: number, exceptionId: number): Promise<void> {
    await this.client.delete(`/v1/appointments/doctors/${doctorId}/availability/exceptions/${exceptionId}`);
  }

  async getDoctorAvailabilitySlots(doctorId: number, date: string, appointmentType?: string): Promise<any> {
    const params: any = { date };
    if (appointmentType) params.appointment_type = appointmentType;
    const response = await this.client.get(`/v1/appointments/doctors/${doctorId}/availability/slots`, { params });
    return response.data;
  }

  // Appointment Statistics
  async getAppointmentStatistics(params?: { family_member_id?: number; start_date?: string; end_date?: string }): Promise<any> {
    const response = await this.client.get('/v1/appointments/statistics', { params });
    return response.data;
  }

  // Emergency endpoints (matching backend /v1/emergency routes)
  async getEmergencyContacts(params?: { family_member_id?: number; include_deleted?: boolean }): Promise<any[]> {
    const response = await this.client.get('/v1/emergency/contacts', { params });
    return response.data;
  }

  async getEmergencyContact(contactId: number): Promise<any> {
    const response = await this.client.get(`/v1/emergency/contacts/${contactId}`);
    return response.data;
  }

  async createEmergencyContact(data: any): Promise<any> {
    const response = await this.client.post('/v1/emergency/contacts', data);
    return response.data;
  }

  async updateEmergencyContact(contactId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/emergency/contacts/${contactId}`, data);
    return response.data;
  }

  async deleteEmergencyContact(contactId: number): Promise<void> {
    await this.client.delete(`/v1/emergency/contacts/${contactId}`);
  }

  async getMedicalId(familyMemberId: number): Promise<any> {
    const response = await this.client.get(`/v1/emergency/medical-id/${familyMemberId}`);
    return response.data;
  }

  async createMedicalId(data: any): Promise<any> {
    const response = await this.client.post('/v1/emergency/medical-id', data);
    return response.data;
  }

  async updateMedicalId(medicalIdId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/emergency/medical-id/${medicalIdId}`, data);
    return response.data;
  }

  async deleteMedicalId(medicalIdId: number): Promise<void> {
    await this.client.delete(`/v1/emergency/medical-id/${medicalIdId}`);
  }

  async triggerSOS(data: any): Promise<any> {
    const response = await this.client.post('/v1/emergency/sos', data);
    return response.data;
  }

  async getSOSEvents(params?: { family_member_id?: number; status_filter?: string }): Promise<any[]> {
    const response = await this.client.get('/v1/emergency/events', { params });
    return response.data;
  }

  async getSOSEvent(eventId: number): Promise<any> {
    const response = await this.client.get(`/v1/emergency/events/${eventId}`);
    return response.data;
  }

  async updateSOSEvent(eventId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/emergency/events/${eventId}`, data);
    return response.data;
  }

  async getEmergencyAccessLogs(medicalIdId: number): Promise<any[]> {
    const response = await this.client.get(`/v1/emergency/access-logs/${medicalIdId}`);
    return response.data;
  }

  // Notifications endpoints (matching backend /v1 routes)
  async getNotifications(params?: { notification_type?: string; channel?: string; is_read?: boolean; start_date?: string; end_date?: string; page?: number; page_size?: number }): Promise<any> {
    const response = await this.client.get('/v1/notifications/notifications', { params });
    return response.data;
  }

  async getNotification(notificationId: number): Promise<any> {
    const response = await this.client.get(`/v1/notifications/notifications/${notificationId}`);
    return response.data;
  }

  async createNotification(data: any): Promise<any> {
    const response = await this.client.post('/v1/notifications/notifications', data);
    return response.data;
  }

  async updateNotification(notificationId: number, data: any): Promise<any> {
    const response = await this.client.put(`/v1/notifications/notifications/${notificationId}`, data);
    return response.data;
  }

  async markNotificationRead(notificationId: number): Promise<void> {
    await this.client.put(`/v1/notifications/notifications/${notificationId}`, { delivery_status: 'read' });
  }

  async markAllNotificationsRead(): Promise<void> {
    await this.client.post('/v1/notifications/notifications/mark-all-read');
  }

  async deleteNotification(notificationId: number): Promise<void> {
    await this.client.delete(`/v1/notifications/notifications/${notificationId}`);
  }

  // Notification preferences
  async getNotificationPreferences(): Promise<any[]> {
    const response = await this.client.get('/v1/notifications/preferences');
    return response.data;
  }

  async createNotificationPreference(data: any): Promise<any> {
    const response = await this.client.post('/v1/notifications/preferences', data);
    return response.data;
  }

  async updateNotificationPreference(data: any): Promise<any> {
    const response = await this.client.put('/v1/notifications/preferences', data);
    return response.data;
  }

  // Notification stats (exists in backend)
  async getNotificationStats(): Promise<any> {
    const response = await this.client.get('/v1/notifications/stats');
    return response.data;
  }

  // Notification templates (admin only)
  async getNotificationTemplates(): Promise<any[]> {
    const response = await this.client.get('/v1/notifications/templates');
    return response.data;
  }

  async createNotificationTemplate(data: any): Promise<any> {
    const response = await this.client.post('/v1/notifications/templates', data);
    return response.data;
  }

  // Audit endpoints (matching backend /v1/audit routes)
  async getAuditLogs(params?: { user_id?: number; action?: string; resource_type?: string; resource_id?: string; success?: boolean; start_date?: string; end_date?: string; ip_address?: string; page?: number; per_page?: number }): Promise<any> {
    const response = await this.client.get('/v1/audit/logs', { params });
    return response.data;
  }

  async getAuditLog(logId: number): Promise<any> {
    const response = await this.client.get(`/v1/audit/logs/${logId}`);
    return response.data;
  }

  async getMyAuditLogs(params?: { action?: string; resource_type?: string; start_date?: string; end_date?: string; page?: number; per_page?: number }): Promise<any> {
    const response = await this.client.get('/v1/audit/my-logs', { params });
    return response.data;
  }

  async getAuditStats(params?: { start_date?: string; end_date?: string }): Promise<any> {
    const response = await this.client.get('/v1/audit/stats', { params });
    return response.data;
  }

  async generateComplianceReport(data: { start_date: string; end_date: string; user_ids?: number[]; actions?: string[]; resource_types?: string[] }): Promise<any> {
    const response = await this.client.post('/v1/audit/compliance-report', data);
    return response.data;
  }

  async requestDataExport(data: { format?: 'json' } = { format: 'json' }): Promise<Blob> {
    const response = await this.client.post('/v1/audit/data-export', data, { responseType: 'blob' });
    return response.data;
  }

  // Document download
  async downloadDocument(documentId: number): Promise<Blob> {
    const response = await this.client.get(`/v1/documents/${documentId}/download`, { responseType: 'blob' });
    return response.data;
  }

  async resolveSOSEvent(eventId: number, resolutionNotes?: string): Promise<any> {
    return this.updateSOSEvent(eventId, { status: 'resolved', resolution_notes: resolutionNotes });
  }

  async cancelSOSEvent(eventId: number, resolutionNotes?: string): Promise<any> {
    return this.updateSOSEvent(eventId, { status: 'false_alarm', resolution_notes: resolutionNotes });
  }

  // Symptom assessment - using existing endpoints
  async createSymptomLog(data: any): Promise<any> {
    return this.createSymptomAssessment(data);
  }

  async getSymptomLogs(params?: { family_member_id?: number; severity?: string; start_date?: string; end_date?: string; page?: number; per_page?: number }): Promise<any> {
    const { per_page, ...filters } = params ?? {};
    return this.getSymptomAssessments({
      ...filters,
      page: filters.page ?? 1,
      page_size: per_page ?? 100,
    });
  }

  async getTriageHistory(params?: { family_member_id?: number; page?: number; page_size?: number }): Promise<any> {
    return this.getSymptomAssessments(params);
  }

  // User settings
  async getUserSettings(): Promise<any> {
    const response = await this.client.get('/v1/users/me/settings');
    return response.data;
  }

  async updateUserSettings(data: any): Promise<any> {
    const response = await this.client.patch('/v1/users/me/settings', data);
    return response.data;
  }

  async exportUserData(): Promise<Blob> {
    const response = await this.client.post('/v1/audit/data-export', { format: 'json' }, { responseType: 'blob' });
    return response.data;
  }

  async deleteAccount(data: { password: string; confirm: boolean }): Promise<void> {
    await this.client.request({ method: 'DELETE', url: '/v1/users/me', data });
  }





  // Aliases for vital signs (singular forms) - implemented above
  // createVitalSign, getVitalSign, deleteVitalSign are already defined

  async exportAuditLogs(filters: any): Promise<any> {
    const response = await this.client.post('/v1/audit/logs/export', filters);
    return response.data;
  }


}

export const api = new ApiClient();
export default api;