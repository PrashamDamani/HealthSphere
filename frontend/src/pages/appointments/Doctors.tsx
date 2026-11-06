import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Stethoscope, Search, MapPin, Phone, Mail, Calendar, Clock, Plus, Edit2, Trash2, XCircle } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Select, Modal, Textarea } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface Doctor {
  id: number;
  name: string;
  specialty: string;
  sub_specialty?: string;
  clinic_name?: string;
  clinic_address?: string;
  phone?: string;
  email?: string;
  website?: string;
  license_number?: string;
  npi_number?: string;
  accepting_patients: boolean;
  telehealth_available: boolean;
  languages: string[];
  is_preferred: boolean;
  is_active: boolean;
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
}

const SPECIALTIES = [
  'Primary Care', 'Cardiology', 'Dermatology', 'Endocrinology', 'Gastroenterology',
  'Neurology', 'Oncology', 'Orthopedics', 'Pediatrics', 'Psychiatry',
  'Pulmonology', 'Rheumatology', 'Urology', 'OB/GYN', 'Ophthalmology',
  'ENT', 'Allergy/Immunology', 'Infectious Disease', 'Nephrology', 'Hematology',
];

interface DoctorAvailability {
  id: number;
  doctor_id: number;
  day_of_week: number;
  start_time: string;
  end_time: string;
  duration_minutes: number;
  slot_interval_minutes: number;
  appointment_type: string;
  is_active: boolean;
}

interface AvailabilityForm {
  day_of_week: string;
  start_time: string;
  end_time: string;
  duration_minutes: string;
  slot_interval_minutes: string;
  appointment_type: string;
}

const DAYS_OF_WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const EMPTY_AVAILABILITY_FORM: AvailabilityForm = {
  day_of_week: '0',
  start_time: '09:00',
  end_time: '17:00',
  duration_minutes: '30',
  slot_interval_minutes: '30',
  appointment_type: 'in_person',
};

interface FormData {
  name: string;
  specialty: string;
  sub_specialty: string;
  clinic_name: string;
  clinic_address: string;
  phone: string;
  email: string;
  website: string;
  license_number: string;
  npi_number: string;
  accepting_patients: boolean;
  telehealth_available: boolean;
  languages: string[];
  is_active: boolean;
  is_preferred: boolean;
}

export function Doctors() {
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingDoctor, setEditingDoctor] = useState<Doctor | null>(null);
  const [formData, setFormData] = useState<FormData>({
    name: '',
    specialty: '',
    sub_specialty: '',
    clinic_name: '',
    clinic_address: '',
    phone: '',
    email: '',
    website: '',
    license_number: '',
    npi_number: '',
    accepting_patients: true,
    telehealth_available: false,
    languages: [],
    is_active: true,
    is_preferred: false,
  });
  const [searchQuery, setSearchQuery] = useState('');
  const [specialtyFilter, setSpecialtyFilter] = useState('');
  const [isActiveFilter, setIsActiveFilter] = useState('');
  const [telehealthFilter, setTelehealthFilter] = useState(false);
  const [availabilityModalOpen, setAvailabilityModalOpen] = useState(false);
  const [availabilityDoctor, setAvailabilityDoctor] = useState<Doctor | null>(null);
  const [availabilityRows, setAvailabilityRows] = useState<DoctorAvailability[]>([]);
  const [availabilityLoading, setAvailabilityLoading] = useState(false);
  const [availabilitySaving, setAvailabilitySaving] = useState(false);
  const [availabilityForm, setAvailabilityForm] = useState<AvailabilityForm>({ ...EMPTY_AVAILABILITY_FORM });

  const loadDoctors = useCallback(async () => {
    try {
      const res = await api.getDoctors({
        specialty: specialtyFilter || undefined,
        is_active: isActiveFilter === 'true' ? true : isActiveFilter === 'false' ? false : undefined,
      });
      setDoctors(res.items || res || []);
    } catch (error) {
      toast.error('Failed to load doctors');
    } finally {
      setLoading(false);
    }
  }, [specialtyFilter, isActiveFilter]);

  useEffect(() => {
    void loadDoctors();
  }, [loadDoctors]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.name.trim()) {
      toast.error('Please enter doctor name');
      return;
    }
    if (!formData.specialty) {
      toast.error('Please select specialty');
      return;
    }
    if (!formData.clinic_name.trim()) {
      toast.error('Please enter clinic name');
      return;
    }

    try {
      const payload = {
        name: formData.name.trim(),
        specialty: formData.specialty,
        sub_specialty: formData.sub_specialty || undefined,
        clinic_name: formData.clinic_name.trim() || undefined,
        clinic_address: formData.clinic_address || undefined,
        phone: formData.phone || undefined,
        email: formData.email || undefined,
        website: formData.website || undefined,
        license_number: formData.license_number || undefined,
        npi_number: formData.npi_number || undefined,
        accepting_patients: formData.accepting_patients,
        telehealth_available: formData.telehealth_available,
        languages: formData.languages.length > 0 ? formData.languages : undefined,
        is_active: formData.is_active,
        is_preferred: formData.is_preferred,
      };

      if (editingDoctor) {
        await api.updateDoctor(editingDoctor.id, payload);
        toast.success('Doctor updated');
      } else {
        await api.createDoctor(payload);
        toast.success('Doctor added');
      }
      setModalOpen(false);
      setEditingDoctor(null);
      resetForm();
      loadDoctors();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save');
    }
  };

  const handleEdit = (doc: Doctor) => {
    setEditingDoctor(doc);
    setFormData({
      name: doc.name,
      specialty: doc.specialty,
      sub_specialty: doc.sub_specialty || '',
      clinic_name: doc.clinic_name || '',
      clinic_address: doc.clinic_address || '',
      phone: doc.phone || '',
      email: doc.email || '',
      website: doc.website || '',
      license_number: doc.license_number || '',
      npi_number: doc.npi_number || '',
      accepting_patients: doc.accepting_patients,
      telehealth_available: doc.telehealth_available,
      languages: doc.languages || [],
      is_active: doc.is_active,
      is_preferred: doc.is_preferred,
    });
    setModalOpen(true);
  };

  const loadAvailability = async (doctorId: number) => {
    setAvailabilityLoading(true);
    try {
      const rows = await api.getDoctorAvailability(doctorId);
      setAvailabilityRows(Array.isArray(rows) ? rows : []);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not load doctor availability');
      setAvailabilityRows([]);
    } finally {
      setAvailabilityLoading(false);
    }
  };

  const openAvailability = async (doctor: Doctor) => {
    setAvailabilityDoctor(doctor);
    setAvailabilityForm({ ...EMPTY_AVAILABILITY_FORM });
    setAvailabilityModalOpen(true);
    await loadAvailability(doctor.id);
  };

  const saveAvailability = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!availabilityDoctor) return;
    if (availabilityForm.end_time <= availabilityForm.start_time) {
      toast.error('End time must be later than start time');
      return;
    }

    setAvailabilitySaving(true);
    try {
      await api.createDoctorAvailability(availabilityDoctor.id, {
        day_of_week: Number(availabilityForm.day_of_week),
        start_time: availabilityForm.start_time,
        end_time: availabilityForm.end_time,
        duration_minutes: Number(availabilityForm.duration_minutes),
        slot_interval_minutes: Number(availabilityForm.slot_interval_minutes),
        appointment_type: availabilityForm.appointment_type,
        is_active: true,
      });
      toast.success('Availability schedule saved');
      setAvailabilityForm({ ...EMPTY_AVAILABILITY_FORM });
      await loadAvailability(availabilityDoctor.id);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not save availability');
    } finally {
      setAvailabilitySaving(false);
    }
  };

  const removeAvailability = async (availabilityId: number) => {
    if (!availabilityDoctor || !window.confirm('Remove this recurring availability period?')) return;
    try {
      await api.deleteDoctorAvailability(availabilityDoctor.id, availabilityId);
      toast.success('Availability removed');
      await loadAvailability(availabilityDoctor.id);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Could not remove availability');
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this doctor?')) return;
    try {
      await api.deleteDoctor(id);
      toast.success('Doctor deleted');
      loadDoctors();
    } catch (error) {
      toast.error('Failed to delete');
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      specialty: '',
      sub_specialty: '',
      clinic_name: '',
      clinic_address: '',
      phone: '',
      email: '',
      website: '',
      license_number: '',
      npi_number: '',
      accepting_patients: true,
      telehealth_available: false,
      languages: [],
      is_active: true,
      is_preferred: false,
    });
  };

  const handleOpenModal = () => {
    resetForm();
    setEditingDoctor(null);
    setModalOpen(true);
  };

  const addLanguage = () => {
    // Language management can be added later if needed
  };

  const removeLanguage = (lang: string) => {
    setFormData(prev => ({
      ...prev,
      languages: prev.languages.filter(l => l !== lang),
    }));
  };

  const filteredDoctors = doctors.filter(doc => {
    const matchesSearch = doc.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      doc.specialty.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (doc.clinic_name || '').toLowerCase().includes(searchQuery.toLowerCase());
    const matchesSpecialty = !specialtyFilter || doc.specialty === specialtyFilter;
    const matchesActive = isActiveFilter === '' || doc.is_active === (isActiveFilter === 'true');
    const matchesTelehealth = !telehealthFilter || doc.telehealth_available;
    return matchesSearch && matchesSpecialty && matchesActive && matchesTelehealth;
  });

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Doctors</h1>
            <p className="text-secondary-600">Manage your healthcare providers</p>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => <Card key={i} className="animate-pulse"><CardContent className="h-24" /></Card>)}
        </div>
        <Card className="animate-pulse"><CardContent className="h-64" /></Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Doctors</h1>
          <p className="text-secondary-600">Manage your healthcare providers ({filteredDoctors.length} of {doctors.length})</p>
        </div>
        <Button leftIcon={<Plus className="w-4 h-4" />} onClick={handleOpenModal}>Add Doctor</Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400" />
              <Input
                placeholder="Search doctors..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select
              placeholder="All Specialties"
              value={specialtyFilter}
              onChange={(e) => setSpecialtyFilter(e.target.value)}
              options={[{ value: '', label: 'All Specialties' }, ...SPECIALTIES.map(s => ({ value: s, label: s }))]}
            />
            <Select
              placeholder="Active Status"
              value={isActiveFilter}
              onChange={(e) => setIsActiveFilter(e.target.value)}
              options={[
                { value: '', label: 'All' },
                { value: 'true', label: 'Active' },
                { value: 'false', label: 'Inactive' },
              ]}
            />
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={telehealthFilter}
                onChange={(e) => setTelehealthFilter(e.target.checked)}
                className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              />
              <span className="text-sm text-secondary-700">Telehealth Only</span>
            </label>
          </div>
        </CardContent>
      </Card>

      {/* Doctors List */}
      <Card>
        <CardContent className="p-0">
          {filteredDoctors.length === 0 ? (
            <div className="text-center py-16">
              <Stethoscope className="w-16 h-16 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">{searchQuery || specialtyFilter ? 'No matching doctors' : 'No doctors added yet'}</h3>
              <p className="text-secondary-600 mb-4">{searchQuery || specialtyFilter ? 'Try adjusting your filters' : 'Add your healthcare providers'}</p>
              {!searchQuery && !specialtyFilter && <Button leftIcon={<Plus className="w-4 h-4" />} onClick={handleOpenModal}>Add First Doctor</Button>}
            </div>
          ) : (
            <div className="divide-y divide-secondary-200">
              {filteredDoctors.map((doc) => (
                <div key={doc.id} className="p-6 hover:bg-secondary-50 transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-center gap-4">
                      <div className="w-16 h-16 rounded-xl bg-blue-100 flex items-center justify-center">
                        <Stethoscope className="w-8 h-8 text-blue-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 flex-wrap">
                          <h3 className="font-semibold text-secondary-900">{doc.name}</h3>
                          <Badge variant="secondary" className="text-xs">{doc.specialty}</Badge>
                          {doc.sub_specialty && <Badge variant="outline" className="text-xs">{doc.sub_specialty}</Badge>}
                          {doc.is_preferred && <Badge variant="primary" className="text-xs">Preferred</Badge>}
                          {doc.is_active ? <Badge variant="success" className="text-xs"><Plus className="w-3 h-3 mr-1" /> Active</Badge> : <Badge variant="danger" className="text-xs"><XCircle className="w-3 h-3 mr-1" /> Inactive</Badge>}
                          {doc.telehealth_available && <Badge variant="primary" className="text-xs"><Calendar className="w-3 h-3 mr-1" /> Telehealth</Badge>}
                          {doc.accepting_patients && <Badge variant="success" className="text-xs">Accepting Patients</Badge>}
                        </div>
                        <p className="text-sm text-secondary-500 mt-1">{doc.clinic_name}</p>
                        {doc.clinic_address && <p className="text-sm text-secondary-500 flex items-center gap-1"><MapPin className="w-3 h-3" /> {doc.clinic_address}</p>}
                        <div className="flex flex-wrap gap-4 mt-2 text-sm text-secondary-500">
                          {doc.phone && <span className="flex items-center gap-1"><Phone className="w-3 h-3" /> {doc.phone}</span>}
                          {doc.email && <span className="flex items-center gap-1"><Mail className="w-3 h-3" /> {doc.email}</span>}
                        </div>
                        {doc.languages && doc.languages.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-2">
                            {doc.languages.map((lang, idx) => (
                              <Badge key={idx} variant="outline" className="text-xs">{lang}</Badge>
                            ))}
                          </div>
                        )}
                        {doc.license_number && (
                          <p className="text-sm text-secondary-500 mt-2">License: {doc.license_number}</p>
                        )}
                        {doc.npi_number && (
                          <p className="text-sm text-secondary-500 mt-1">NPI: {doc.npi_number}</p>
                        )}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button variant="outline" size="sm" onClick={() => void openAvailability(doc)} leftIcon={<Clock className="w-4 h-4" />}>Hours</Button>
                      <Link to={`/appointments/booking?doctor=${doc.id}`}><Button variant="outline" size="sm" leftIcon={<Calendar className="w-4 h-4" />} disabled={!doc.is_active || !doc.accepting_patients}>Book</Button></Link>
                      <Button variant="ghost" size="sm" onClick={() => handleEdit(doc)} className="p-2" aria-label="Edit"><Edit2 className="w-4 h-4" /></Button>
                      <Button variant="ghost" size="sm" className="text-danger-600 hover:bg-danger-50" onClick={() => handleDelete(doc.id)} aria-label="Delete"><Trash2 className="w-4 h-4" /></Button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Add/Edit Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => { setModalOpen(false); setEditingDoctor(null); resetForm(); }}
        title={editingDoctor ? 'Edit Doctor' : 'Add Doctor'}
        size="xl"
      >
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Doctor Name *"
              placeholder="Dr. Jane Smith"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              required
            />
            <Select
              label="Specialty *"
              value={formData.specialty}
              onChange={(e) => setFormData(prev => ({ ...prev, specialty: e.target.value }))}
              options={[{ value: '', label: 'Select specialty' }, ...SPECIALTIES.map(s => ({ value: s, label: s }))]}
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Sub-specialty"
              placeholder="e.g., Interventional Cardiology"
              value={formData.sub_specialty}
              onChange={(e) => setFormData(prev => ({ ...prev, sub_specialty: e.target.value }))}
            />
            <Input
              label="License Number"
              placeholder="State license number"
              value={formData.license_number}
              onChange={(e) => setFormData(prev => ({ ...prev, license_number: e.target.value }))}
            />
          </div>

          <Input
            label="Clinic Name *"
            placeholder="e.g., City Medical Center"
            value={formData.clinic_name}
            onChange={(e) => setFormData(prev => ({ ...prev, clinic_name: e.target.value }))}
            required
          />

          <Textarea
            label="Clinic Address"
            placeholder="Full clinic address"
            value={formData.clinic_address}
            onChange={(e) => setFormData(prev => ({ ...prev, clinic_address: e.target.value }))}
            rows={2}
          />

          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Phone"
              placeholder="(555) 123-4567"
              value={formData.phone}
              onChange={(e) => setFormData(prev => ({ ...prev, phone: e.target.value }))}
            />
            <Input
              label="Email"
              type="email"
              placeholder="doctor@practice.com"
              value={formData.email}
              onChange={(e) => setFormData(prev => ({ ...prev, email: e.target.value }))}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Input
              label="Website"
              placeholder="https://practice.com"
              value={formData.website}
              onChange={(e) => setFormData(prev => ({ ...prev, website: e.target.value }))}
            />
            <Input
              label="NPI Number"
              placeholder="National Provider Identifier"
              value={formData.npi_number}
              onChange={(e) => setFormData(prev => ({ ...prev, npi_number: e.target.value }))}
            />
          </div>

          <div className="flex items-center gap-4 flex-wrap">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.accepting_patients}
                onChange={(e) => setFormData(prev => ({ ...prev, accepting_patients: e.target.checked }))}
                className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              />
              <span className="text-sm text-secondary-700">Accepting Patients</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.is_active}
                onChange={(e) => setFormData(prev => ({ ...prev, is_active: e.target.checked }))}
                className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              />
              <span className="text-sm text-secondary-700">Active</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.telehealth_available}
                onChange={(e) => setFormData(prev => ({ ...prev, telehealth_available: e.target.checked }))}
                className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              />
              <span className="text-sm text-secondary-700">Telehealth Available</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={formData.is_preferred}
                onChange={(e) => setFormData(prev => ({ ...prev, is_preferred: e.target.checked }))}
                className="rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              />
              <span className="text-sm text-secondary-700">Preferred Provider</span>
            </label>
          </div>

          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={() => { setModalOpen(false); setEditingDoctor(null); resetForm(); }}>Cancel</Button>
            <Button type="submit" leftIcon={<Stethoscope className="w-4 h-4" />}>{editingDoctor ? 'Update' : 'Add Doctor'}</Button>
          </div>
        </form>
      </Modal>
      <Modal
        isOpen={availabilityModalOpen}
        onClose={() => { setAvailabilityModalOpen(false); setAvailabilityDoctor(null); setAvailabilityRows([]); }}
        title={`Availability — ${availabilityDoctor?.name || 'Doctor'}`}
        description="Set recurring weekly appointment hours. Booking only shows slots generated from these saved hours."
        size="xl"
      >
        <div className="space-y-5">
          <section className="space-y-3">
            <h3 className="font-semibold text-secondary-900">Current weekly schedule</h3>
            {availabilityLoading ? (
              <p className="text-sm text-secondary-500">Loading schedule…</p>
            ) : availabilityRows.length === 0 ? (
              <p className="rounded-lg bg-secondary-50 p-4 text-sm text-secondary-600">No recurring hours are set. Add a schedule below before this doctor can receive online bookings.</p>
            ) : (
              <div className="divide-y divide-secondary-100 rounded-lg border border-secondary-200">
                {availabilityRows.map((row) => (
                  <div key={row.id} className="flex flex-wrap items-center justify-between gap-3 p-3">
                    <div>
                      <p className="font-medium text-secondary-900">{DAYS_OF_WEEK[row.day_of_week] || `Day ${row.day_of_week}`}</p>
                      <p className="text-sm text-secondary-600">{row.start_time.slice(0, 5)}–{row.end_time.slice(0, 5)} · {row.appointment_type.replace('_', ' ')} · {row.duration_minutes} min visit / {row.slot_interval_minutes} min interval</p>
                    </div>
                    <Button type="button" size="sm" variant="ghost" className="text-danger-600" onClick={() => void removeAvailability(row.id)} aria-label={`Remove ${DAYS_OF_WEEK[row.day_of_week]} availability`}><Trash2 className="h-4 w-4" /></Button>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="space-y-3 border-t border-secondary-200 pt-5">
            <h3 className="font-semibold text-secondary-900">Add recurring hours</h3>
            <form onSubmit={saveAvailability} className="space-y-4">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <Select label="Day" value={availabilityForm.day_of_week} onChange={(event) => setAvailabilityForm((current) => ({ ...current, day_of_week: event.target.value }))} options={DAYS_OF_WEEK.map((day, index) => ({ value: String(index), label: day }))} />
                <Select label="Appointment type" value={availabilityForm.appointment_type} onChange={(event) => setAvailabilityForm((current) => ({ ...current, appointment_type: event.target.value }))} options={[{ value: 'in_person', label: 'In person' }, { value: 'phone', label: 'Phone' }, ...(availabilityDoctor?.telehealth_available ? [{ value: 'telehealth', label: 'Telehealth' }] : [])]} />
                <Input label="Start time" type="time" value={availabilityForm.start_time} onChange={(event) => setAvailabilityForm((current) => ({ ...current, start_time: event.target.value }))} required />
                <Input label="End time" type="time" value={availabilityForm.end_time} onChange={(event) => setAvailabilityForm((current) => ({ ...current, end_time: event.target.value }))} required />
                <Select label="Appointment length" value={availabilityForm.duration_minutes} onChange={(event) => setAvailabilityForm((current) => ({ ...current, duration_minutes: event.target.value }))} options={[15, 20, 30, 45, 60, 90].map((minutes) => ({ value: String(minutes), label: `${minutes} minutes` }))} />
                <Select label="Start-time interval" value={availabilityForm.slot_interval_minutes} onChange={(event) => setAvailabilityForm((current) => ({ ...current, slot_interval_minutes: event.target.value }))} options={[15, 20, 30, 45, 60].map((minutes) => ({ value: String(minutes), label: `Every ${minutes} minutes` }))} />
              </div>
              <div className="flex justify-end">
                <Button type="submit" disabled={availabilitySaving} leftIcon={<Plus className="h-4 w-4" />}>{availabilitySaving ? 'Saving…' : 'Add hours'}</Button>
              </div>
            </form>
          </section>
        </div>
      </Modal>
    </div>
  );
}