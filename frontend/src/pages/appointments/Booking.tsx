import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams, useNavigate } from 'react-router-dom';
import { Stethoscope, Video, CheckCircle, ArrowLeft, Save, Loader2, Users, Phone } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button, Input, Select, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime, cn } from '../../utils';

interface Doctor {
  id: number;
  name: string;
  specialty: string;
  clinic_name: string;
  is_active: boolean;
  telehealth_available: boolean;
  accepting_patients: boolean;
}

interface FamilyMember {
  id: number;
  name: string;
  family_relationship: string;
}

interface TimeSlot {
  start: string;
  end: string;
  available: boolean;
}

function localDateString(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export function Booking() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [familyMembers, setFamilyMembers] = useState<FamilyMember[]>([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [timeSlots, setTimeSlots] = useState<TimeSlot[]>([]);
  const [selectedSlot, setSelectedSlot] = useState<string | null>(null);
  const slotRequestId = useRef(0);

  const [formData, setFormData] = useState({
    family_member_id: '',
    doctor_id: searchParams.get('doctor') || '',
    appointment_type: 'in_person' as 'in_person' | 'telehealth' | 'phone',
    scheduled_date: localDateString(new Date()),
    duration_minutes: '30',
    reason: '',
    notes: '',
    reminder_enabled: true,
    reminder_hours_before: 24,
  });

  const loadDoctors = useCallback(async () => {
    try {
      const res = await api.getDoctors({ is_active: true });
      const records = Array.isArray(res) ? res : (res.items || []);
      setDoctors(records.filter((doctor: Doctor) => doctor.is_active && doctor.accepting_patients));
    } catch (error) {
      toast.error('Failed to load doctors');
    }
  }, []);

  const loadFamilyMembers = useCallback(async () => {
    try {
      const res: any = await api.getFamilyMembers();
      const members = Array.isArray(res) ? res : (res.items || []);
      setFamilyMembers(members);
      // Auto-select the only available family profile without overwriting a user choice.
      if (members.length === 1) {
        setFormData((prev) => prev.family_member_id ? prev : ({ ...prev, family_member_id: String(members[0].id) }));
      }
    } catch (error) {
      console.error('Failed to load family members');
    }
  }, []);

  const loadTimeSlots = useCallback(async () => {
    const requestId = ++slotRequestId.current;
    if (!formData.doctor_id || !formData.scheduled_date) {
      setTimeSlots([]);
      setSelectedSlot(null);
      return;
    }

    setLoading(true);
    setSelectedSlot(null);
    try {
      const response = await api.getDoctorAvailabilitySlots(
        Number(formData.doctor_id),
        `${formData.scheduled_date}T00:00:00`,
        formData.appointment_type,
      );
      const records: TimeSlot[] = Array.isArray(response) ? response : [];
      if (requestId === slotRequestId.current) setTimeSlots(records.filter((slot) => slot.available));
    } catch (error: any) {
      if (requestId === slotRequestId.current) {
        setTimeSlots([]);
        toast.error(error.response?.data?.detail || "Could not load the doctor's available times");
      }
    } finally {
      if (requestId === slotRequestId.current) setLoading(false);
    }
  }, [formData.doctor_id, formData.scheduled_date, formData.appointment_type]);

  useEffect(() => {
    void loadDoctors();
    void loadFamilyMembers();
  }, [loadDoctors, loadFamilyMembers]);

  useEffect(() => {
    void loadTimeSlots();
    return () => {
      slotRequestId.current += 1;
    };
  }, [loadTimeSlots]);

  const updateField = (field: string, value: any) => {
    setFormData((prev) => {
      if (field === 'doctor_id') {
        return { ...prev, doctor_id: value, appointment_type: 'in_person' };
      }
      return { ...prev, [field]: value };
    });
    if (field === 'appointment_type' || field === 'doctor_id') setSelectedSlot(null);
  };

  const handleDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    updateField('scheduled_date', e.target.value);
    setSelectedSlot(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.family_member_id) {
      toast.error('Please select a family member');
      return;
    }
    if (!formData.doctor_id) {
      toast.error('Please select a doctor');
      return;
    }
    if (!selectedSlot) {
      toast.error('Please select a time slot');
      return;
    }
    if (!formData.reason.trim()) {
      toast.error('Please enter a reason for visit');
      return;
    }

    setSubmitting(true);
    try {
      await api.createAppointment({
        family_member_id: parseInt(formData.family_member_id, 10),
        doctor_id: parseInt(formData.doctor_id, 10),
        appointment_type: formData.appointment_type,
        scheduled_at: selectedSlot,
        duration_minutes: parseInt(formData.duration_minutes, 10),
        reason: formData.reason.trim(),
        notes: formData.notes.trim() || undefined,
        reminder_enabled: formData.reminder_enabled,
        reminder_hours_before: formData.reminder_hours_before,
      });

      toast.success('Appointment booked successfully!');
      navigate('/appointments');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to book appointment');
    } finally {
      setSubmitting(false);
    }
  };

  const today = localDateString(new Date());
  const maxDate = localDateString(new Date(new Date().setDate(new Date().getDate() + 90)));
  const selectedDoctor = doctors.find((doctor) => String(doctor.id) === formData.doctor_id);

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex items-center gap-4">
        <Link to="/appointments"><Button variant="ghost" size="sm"><ArrowLeft className="w-4 h-4" /></Button></Link>
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Book Appointment</h1>
          <p className="text-secondary-600">Schedule a new medical appointment</p>
        </div>
      </div>

      {/* Progress Steps */}
      <div className="hidden md:flex items-center justify-between">
        {[1, 2, 3].map((s) => (
          <div key={s} className="flex items-center">
            <div className={cn(
              'w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium',
              step >= s ? 'bg-primary-600 text-white' : 'bg-secondary-200 text-secondary-500'
            )}>
              {s}
            </div>
            {s < 3 && <div className={cn('w-20 h-1 mx-2', step > s ? 'bg-primary-600' : 'bg-secondary-200')} />}
          </div>
        ))}
      </div>
      <div className="md:hidden flex justify-between text-sm text-secondary-500">
        <span className={step === 1 ? 'font-medium text-primary-600' : ''}>Doctor & Type</span>
        <span className={step === 2 ? 'font-medium text-primary-600' : ''}>Date & Time</span>
        <span className={step === 3 ? 'font-medium text-primary-600' : ''}>Confirm</span>
      </div>

      <Card>
        <CardContent className="p-6">
          {/* Step 1: Doctor & Type */}
          {step === 1 && (
            <div className="space-y-6" data-step="1">
              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Family Member *</label>
                <Select
                  placeholder="Choose a family member"
                  value={formData.family_member_id}
                  onChange={(e) => updateField('family_member_id', e.target.value)}
                  options={[{ value: '', label: 'Select a family member' }, ...familyMembers.map((member) => ({ value: String(member.id), label: `${member.name} (${member.family_relationship})` }))]}
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Select Doctor *</label>
                <Select
                  placeholder="Choose a doctor"
                  value={formData.doctor_id}
                  onChange={(e) => updateField('doctor_id', e.target.value)}
                  options={[{ value: '', label: 'Select a doctor' }, ...doctors.map((doctor) => ({ value: String(doctor.id), label: `${doctor.name} - ${doctor.specialty} (${doctor.clinic_name || 'Clinic not specified'})` }))]}
                  required
                />
              </div>

              {selectedDoctor && (
                <Card className="bg-blue-50 border-blue-200">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center">
                        <Stethoscope className="w-6 h-6 text-blue-600" />
                      </div>
                      <div>
                        <h4 className="font-semibold text-secondary-900">{selectedDoctor.name}</h4>
                        <p className="text-sm text-secondary-600">{selectedDoctor.specialty} • {selectedDoctor.clinic_name || 'Clinic not specified'}</p>
                        <div className="flex flex-wrap gap-2 mt-2">
                          {selectedDoctor.is_active && <Badge variant="success" className="text-xs"><CheckCircle className="w-3 h-3 mr-1" /> Active</Badge>}
                          {selectedDoctor.telehealth_available && <Badge variant="primary" className="text-xs"><Video className="w-3 h-3 mr-1" /> Telehealth Available</Badge>}
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Appointment Format *</label>
                <div className="grid grid-cols-3 gap-3">
                  {[
                    { value: 'in_person', label: 'In-Person', desc: 'Visit the clinic', icon: Users, disabled: false },
                    { value: 'telehealth', label: 'Telehealth', desc: 'Video consultation', icon: Video, disabled: !selectedDoctor?.telehealth_available },
                    { value: 'phone', label: 'Phone', desc: 'Phone call', icon: Phone, disabled: false },
                  ].map(t => (
                    <button
                      key={t.value}
                      type="button"
                      onClick={() => updateField('appointment_type', t.value)}
                      disabled={t.disabled}
                      className={cn(
                        'p-4 rounded-xl border-2 text-left transition-all',
                        formData.appointment_type === t.value
                          ? 'border-primary-600 bg-primary-50'
                          : 'border-secondary-200 hover:border-primary-300',
                        t.disabled && 'cursor-not-allowed opacity-40'
                      )}
                    >
                      <div className="flex items-center gap-3">
                        <div className={cn('w-10 h-10 rounded-lg flex items-center justify-center', formData.appointment_type === t.value ? 'bg-primary-100 text-primary-600' : 'bg-secondary-100 text-secondary-600')}>
                          <t.icon className="w-5 h-5" />
                        </div>
                        <div>
                          <p className="font-medium text-secondary-900">{t.label}</p>
                          <p className="text-xs text-secondary-500">{t.desc}</p>
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex justify-end">
                <Button onClick={() => setStep(2)} disabled={!formData.doctor_id || !formData.family_member_id}>Next <ArrowLeft className="w-4 h-4 -rotate-180" /></Button>
              </div>
            </div>
          )}

          {/* Step 2: Date & Time */}
          {step === 2 && (
            <div className="space-y-6" data-step="2">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-secondary-700 mb-2">Date *</label>
                  <Input
                    type="date"
                    value={formData.scheduled_date}
                    onChange={handleDateChange}
                    min={today}
                    max={maxDate}
                    required
                  />
                </div>
                <div className="flex items-end">
                  <p className="text-sm text-secondary-500">Appointment duration is set by the doctor's configured availability.</p>
                </div>
              </div>

              {/* Appointment format display (selected in Step 1) */}
              <div className="p-4 bg-secondary-50 rounded-xl">
                <label className="block text-sm font-medium text-secondary-700 mb-2">Appointment Format</label>
                <div className="flex items-center gap-3">
                  {[
                    { value: 'in_person', label: 'In-Person', icon: Users, color: 'bg-blue-100 text-blue-600' },
                    { value: 'telehealth', label: 'Telehealth', icon: Video, color: 'bg-purple-100 text-purple-600' },
                    { value: 'phone', label: 'Phone', icon: Phone, color: 'bg-green-100 text-green-600' },
                  ].map(t => (
                    <span
                      key={t.value}
                      className={cn(
                        'flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium',
                        formData.appointment_type === t.value
                          ? t.color
                          : 'text-secondary-400'
                      )}
                    >
                      <t.icon className="w-4 h-4" />
                      {t.label}
                    </span>
                  ))}
                </div>
                {formData.appointment_type === 'telehealth' && selectedDoctor && !selectedDoctor.telehealth_available && (
                  <p className="text-xs mt-1 text-red-600">This doctor does not offer telehealth. Select another appointment format.</p>
                )}
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Available Time Slots</label>
                {loading ? (
                  <div className="flex justify-center py-8">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
                  </div>
                ) : timeSlots.length === 0 ? (
                  <div className="text-center py-8 text-secondary-500">
                    {formData.doctor_id ? 'No available times are configured for this doctor and date. Ask the practice to add a schedule or choose another date.' : 'Select a doctor and date to see available times'}
                  </div>
                ) : (
                  <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-2">
                    {timeSlots.map((slot) => {
                      const durationMinutes = Math.round((new Date(slot.end).getTime() - new Date(slot.start).getTime()) / 60000);
                      return (
                        <button
                          key={slot.start}
                          type="button"
                          onClick={() => {
                            setSelectedSlot(slot.start);
                            setFormData((current) => ({ ...current, duration_minutes: String(durationMinutes) }));
                          }}
                          className={cn(
                            'px-3 py-2 rounded-lg border text-sm font-medium transition-all',
                            selectedSlot === slot.start
                              ? 'bg-primary-600 border-primary-600 text-white'
                              : 'bg-white border-secondary-200 hover:border-primary-300 text-secondary-700'
                          )}
                        >
                          {formatTime(slot.start)} - {formatTime(slot.end)}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>

              <div className="flex justify-between">
                <Button variant="outline" onClick={() => setStep(1)}><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
                <Button onClick={() => setStep(3)} disabled={!selectedSlot}>Next <ArrowLeft className="w-4 h-4 -rotate-180" /></Button>
              </div>
            </div>
          )}

          {/* Step 3: Confirm */}
          {step === 3 && (
            <div className="space-y-6" data-step="3">
              <div className="bg-secondary-50 rounded-xl p-4">
                <h4 className="font-medium text-secondary-900 mb-4">Appointment Summary</h4>
                <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                  <div><dt className="text-secondary-500">Doctor</dt><dd className="font-medium">{selectedDoctor?.name || 'Not selected'}</dd></div>
                  <div><dt className="text-secondary-500">Format</dt><dd className="font-medium capitalize">{formData.appointment_type.replace('_', ' ')}</dd></div>
                  <div><dt className="text-secondary-500">Date</dt><dd className="font-medium">{formatDate(formData.scheduled_date)}</dd></div>
                  <div><dt className="text-secondary-500">Time</dt><dd className="font-medium">{selectedSlot ? formatTime(selectedSlot) : 'Not selected'}</dd></div>
                  <div><dt className="text-secondary-500">Duration</dt><dd className="font-medium">{formData.duration_minutes} minutes</dd></div>
                  <div><dt className="text-secondary-500">Family Member</dt><dd className="font-medium">
                    {familyMembers.find((member) => String(member.id) === formData.family_member_id)?.name || 'Not selected'}
                  </dd></div>
                </dl>
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Reason for Visit *</label>
                <Textarea
                  placeholder="Briefly describe the reason for your appointment..."
                  value={formData.reason}
                  onChange={(e) => updateField('reason', e.target.value)}
                  rows={3}
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Notes (Optional)</label>
                <Textarea
                  placeholder="Any additional information for the doctor..."
                  value={formData.notes}
                  onChange={(e) => updateField('notes', e.target.value)}
                  rows={2}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-secondary-700 mb-2">Reminder Settings</label>
                <div className="space-y-3">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.reminder_enabled}
                      onChange={(e) => updateField('reminder_enabled', e.target.checked)}
                      className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span className="text-sm font-medium text-secondary-700">Enable appointment reminder</span>
                  </label>
                  {formData.reminder_enabled && (
                    <div className="ml-6 flex items-center gap-3">
                      <span className="text-sm text-secondary-600">Remind me</span>
                      <Select
                        value={String(formData.reminder_hours_before)}
                        onChange={(e) => updateField('reminder_hours_before', parseInt(e.target.value, 10))}
                        options={[
                          { value: '1', label: '1 hour before' },
                          { value: '2', label: '2 hours before' },
                          { value: '4', label: '4 hours before' },
                          { value: '24', label: '24 hours before (1 day)' },
                          { value: '48', label: '48 hours before (2 days)' },
                          { value: '168', label: '1 week before' },
                        ]}
                        className="w-52"
                      />
                    </div>
                  )}
                </div>
              </div>

              <div className="flex justify-between">
                <Button variant="outline" onClick={() => setStep(2)}><ArrowLeft className="w-4 h-4 mr-2" /> Back</Button>
                <Button onClick={handleSubmit} leftIcon={submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />} disabled={submitting}>
                  {submitting ? 'Booking...' : 'Confirm Appointment'}
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}