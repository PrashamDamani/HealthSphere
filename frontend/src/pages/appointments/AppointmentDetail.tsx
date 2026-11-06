import { useCallback, useEffect, useState } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import {
  Calendar,
  Clock,
  User,
  Stethoscope,
  Pill,
  FileText,
  Edit,
  Trash2,
  CheckCircle,
  XCircle,
  AlertTriangle,
  ArrowLeft,
  MessageSquare,
  Video,
  Phone,
  Users,
  Loader2,
  MapPin,
  Mail,
  Bell,
  Printer,
  Download,
} from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Modal, Textarea, Select, Input } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime, cn } from '../../utils';

interface Doctor {
  id: number;
  name: string;
  specialty: string;
  clinic_name: string;
  clinic_address?: string;
  phone?: string;
  email?: string;
  telehealth_available: boolean;
}

interface Prescription {
  id: number;
  medication_name: string;
  dosage: string;
  frequency: string;
  duration_days?: number;
  quantity?: number;
  refills: number;
  instructions?: string;
  prescribed_at: string;
}

interface Appointment {
  id: number;
  family_member_id: number;
  doctor_id?: number;
  appointment_type: string;
  appointment_date: string;
  duration_minutes: number;
  status: string;
  reason?: string;
  symptoms?: string;
  notes?: string;
  doctor_notes?: string;
  follow_up_required: boolean;
  follow_up_date?: string;
  follow_up_notes?: string;
  reminder_enabled: boolean;
  reminder_hours_before: number;
  confirmed_at?: string;
  completed_at?: string;
  cancelled_at?: string;
  cancellation_reason?: string;
  checked_in_at?: string;
  created_at: string;
  updated_at: string;
  doctor?: Doctor;
  prescriptions?: Prescription[];
  family_member?: {
    id: number;
    name: string;
    family_relationship: string;
  };
}

const statusConfig: Record<string, { label: string; color: string; icon: React.ReactNode }> = {
  requested: { label: 'Requested', color: 'bg-yellow-100 text-yellow-700', icon: <Clock className="w-3 h-3" /> },
  scheduled: { label: 'Scheduled', color: 'bg-blue-100 text-blue-700', icon: <Calendar className="w-3 h-3" /> },
  confirmed: { label: 'Confirmed', color: 'bg-green-100 text-green-700', icon: <CheckCircle className="w-3 h-3" /> },
  completed: { label: 'Completed', color: 'bg-purple-100 text-purple-700', icon: <CheckCircle className="w-3 h-3" /> },
  cancelled: { label: 'Cancelled', color: 'bg-red-100 text-red-700', icon: <XCircle className="w-3 h-3" /> },
  no_show: { label: 'No Show', color: 'bg-orange-100 text-orange-700', icon: <AlertTriangle className="w-3 h-3" /> },
};

const typeConfig: Record<string, { label: string; icon: React.ReactNode; color: string }> = {
  in_person: { label: 'In-Person', icon: <Users className="w-4 h-4" />, color: 'bg-blue-100 text-blue-600' },
  telehealth: { label: 'Telehealth', icon: <Video className="w-4 h-4" />, color: 'bg-purple-100 text-purple-600' },
  phone: { label: 'Phone', icon: <Phone className="w-4 h-4" />, color: 'bg-green-100 text-green-600' },
};

export function AppointmentDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [appointment, setAppointment] = useState<Appointment | null>(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [statusModalOpen, setStatusModalOpen] = useState(false);
  const [notesModalOpen, setNotesModalOpen] = useState(false);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [newStatus, setNewStatus] = useState('');
  const [newNotes, setNewNotes] = useState('');
  const [newDoctorNotes, setNewDoctorNotes] = useState('');

  const loadAppointment = useCallback(async () => {
    if (!id) return;
    try {
      const res = await api.getAppointment(Number(id));
      setAppointment(res);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to load appointment');
      navigate('/appointments');
    } finally {
      setLoading(false);
    }
  }, [id, navigate]);

  useEffect(() => {
    void loadAppointment();
  }, [loadAppointment]);

  const handleStatusChange = async () => {
    if (!newStatus) return;
    setUpdating(true);
    try {
      await api.updateAppointment(appointment!.id, { status: newStatus });
      toast.success(`Appointment marked as ${statusConfig[newStatus]?.label || newStatus}`);
      setStatusModalOpen(false);
      loadAppointment();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to update status');
    } finally {
      setUpdating(false);
    }
  };

  const handleNotesSave = async () => {
    setUpdating(true);
    try {
      await api.updateAppointment(appointment!.id, {
        notes: newNotes || undefined,
        doctor_notes: newDoctorNotes || undefined,
      });
      toast.success('Notes saved');
      setNotesModalOpen(false);
      loadAppointment();
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to save notes');
    } finally {
      setUpdating(false);
    }
  };

  const handleDelete = async () => {
    setDeleting(true);
    try {
      await api.deleteAppointment(appointment!.id);
      toast.success('Appointment deleted');
      navigate('/appointments');
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to delete appointment');
    } finally {
      setDeleting(false);
    }
  };

  const openStatusModal = (status: string) => {
    setNewStatus(status);
    setStatusModalOpen(true);
  };

  const openNotesModal = () => {
    setNewNotes(appointment?.notes || '');
    setNewDoctorNotes(appointment?.doctor_notes || '');
    setNotesModalOpen(true);
  };

  const printAppointment = () => window.print();

  const exportAppointment = () => {
    if (!appointment) return;
    const escapeIcs = (value: string) => value.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
    const toIcsDate = (value: Date) => value.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');
    const start = new Date(appointment.appointment_date);
    const end = new Date(start.getTime() + appointment.duration_minutes * 60_000);
    const summary = appointment.doctor?.name ? `Appointment with ${appointment.doctor.name}` : 'HealthSphere appointment';
    const details = [
      appointment.family_member?.name ? `For: ${appointment.family_member.name}` : '',
      appointment.reason ? `Reason: ${appointment.reason}` : '',
      appointment.doctor?.clinic_name ? `Clinic: ${appointment.doctor.clinic_name}` : '',
      appointment.doctor?.clinic_address ? `Address: ${appointment.doctor.clinic_address}` : '',
      appointment.notes ? `Notes: ${appointment.notes}` : '',
    ].filter(Boolean).join('\n');
    const ics = [
      'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//HealthSphere//Appointment Export//EN', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT', `UID:healthsphere-${appointment.id}@local`, `DTSTAMP:${toIcsDate(new Date())}`,
      `DTSTART:${toIcsDate(start)}`, `DTEND:${toIcsDate(end)}`, `SUMMARY:${escapeIcs(summary)}`,
      ...(details ? [`DESCRIPTION:${escapeIcs(details)}`] : []),
      ...(appointment.doctor?.clinic_address ? [`LOCATION:${escapeIcs(appointment.doctor.clinic_address)}`] : []),
      'END:VEVENT', 'END:VCALENDAR',
    ].join('\r\n');
    const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `healthsphere-appointment-${appointment.id}.ics`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Appointment Details</h1>
          </div>
        </div>
        <Card>
          <CardContent className="p-8">
            <div className="flex justify-center py-12">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!appointment) {
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="text-center py-16">
          <Calendar className="w-16 h-16 text-secondary-300 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-secondary-900 mb-2">Appointment not found</h3>
          <Link to="/appointments"><Button leftIcon={<ArrowLeft className="w-4 h-4" />}>Back to Appointments</Button></Link>
        </div>
      </div>
    );
  }

  const status = statusConfig[appointment.status] || { label: appointment.status, color: 'bg-secondary-100 text-secondary-700', icon: <Calendar className="w-3 h-3" /> };
  const type = typeConfig[appointment.appointment_type] || { label: appointment.appointment_type, icon: <Calendar className="w-4 h-4" />, color: 'bg-secondary-100 text-secondary-600' };
  const appointmentDate = new Date(appointment.appointment_date);
  const isUpcoming = appointmentDate > new Date() && !['completed', 'cancelled', 'no_show'].includes(appointment.status);
  const isPast = appointmentDate < new Date() || ['completed', 'cancelled', 'no_show'].includes(appointment.status);

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <Link to="/appointments"><Button variant="ghost" size="sm"><ArrowLeft className="w-4 h-4" /></Button></Link>
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Appointment Details</h1>
          <p className="text-secondary-600">View and manage appointment</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" leftIcon={<Printer className="w-4 h-4" />} onClick={printAppointment}>Print</Button>
          <Button variant="outline" leftIcon={<Download className="w-4 h-4" />} onClick={exportAppointment}>Export calendar file</Button>
        </div>
      </div>

      {/* Status Badge & Key Info */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className={cn('p-3 rounded-xl', type.color)}>
                {type.icon}
              </div>
              <div>
                <h2 className="text-xl font-bold text-secondary-900">
                  {appointment.doctor?.name || 'No Doctor Assigned'}
                </h2>
                <p className="text-secondary-600">
                  {appointment.family_member?.name} ({appointment.family_member?.family_relationship})
                </p>
              </div>
            </div>
            <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
              <Badge className={cn('px-4 py-2 text-sm font-medium', status.color)}>
                <span className="flex items-center gap-1.5">{status.icon} {status.label}</span>
              </Badge>
              <Badge variant="outline" className={cn('px-3 py-2 text-sm', type.color)}>
                <span className="flex items-center gap-1.5">{type.icon} {type.label}</span>
              </Badge>
            </div>
          </div>

          <div className="mt-6 grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-xl">
              <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                <Calendar className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <p className="text-xs text-secondary-500">Date</p>
                <p className="font-medium text-secondary-900">{formatDate(appointment.appointment_date)}</p>
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-xl">
              <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                <Clock className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <p className="text-xs text-secondary-500">Time</p>
                <p className="font-medium text-secondary-900">
                  {formatTime(appointment.appointment_date)} - {formatTime(new Date(new Date(appointment.appointment_date).getTime() + appointment.duration_minutes * 60000).toISOString())}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-xl">
              <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                <Clock className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <p className="text-xs text-secondary-500">Duration</p>
                <p className="font-medium text-secondary-900">{appointment.duration_minutes} minutes</p>
              </div>
            </div>
            <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-xl">
              <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center">
                <Bell className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <p className="text-xs text-secondary-500">Reminder</p>
                <p className="font-medium text-secondary-900">
                  {appointment.reminder_enabled ? `${appointment.reminder_hours_before}h before` : 'Disabled'}
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Doctor Details */}
      {appointment.doctor && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Stethoscope className="w-5 h-5 text-primary-600" />
              Doctor Information
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-secondary-500">Specialty</p>
                <p className="font-medium text-secondary-900">{appointment.doctor.specialty}</p>
              </div>
              <div>
                <p className="text-sm text-secondary-500">Clinic</p>
                <p className="font-medium text-secondary-900">{appointment.doctor.clinic_name}</p>
              </div>
              {appointment.doctor.clinic_address && (
                <div className="sm:col-span-2">
                  <p className="text-sm text-secondary-500">Address</p>
                  <p className="font-medium text-secondary-900 flex items-center gap-2">
                    <MapPin className="w-4 h-4" />
                    {appointment.doctor.clinic_address}
                  </p>
                </div>
              )}
              {appointment.doctor.phone && (
                <div>
                  <p className="text-sm text-secondary-500">Phone</p>
                  <p className="font-medium text-secondary-900 flex items-center gap-2">
                    <Phone className="w-4 h-4" />
                    {appointment.doctor.phone}
                  </p>
                </div>
              )}
              {appointment.doctor.email && (
                <div>
                  <p className="text-sm text-secondary-500">Email</p>
                  <p className="font-medium text-secondary-900 flex items-center gap-2">
                    <Mail className="w-4 h-4" />
                    {appointment.doctor.email}
                  </p>
                </div>
              )}
              <div className="flex items-center gap-2">
                {appointment.doctor.telehealth_available && (
                  <Badge variant="primary" className="text-xs">
                    <Video className="w-3 h-3 mr-1" /> Telehealth Available
                  </Badge>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Reason & Symptoms */}
      {(appointment.reason || appointment.symptoms) && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquare className="w-5 h-5 text-primary-600" />
              Visit Details
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {appointment.reason && (
              <div>
                <p className="text-sm text-secondary-500 mb-1">Reason for Visit</p>
                <p className="text-secondary-900">{appointment.reason}</p>
              </div>
            )}
            {appointment.symptoms && (
              <div>
                <p className="text-sm text-secondary-500 mb-1">Symptoms</p>
                <p className="text-secondary-900">{appointment.symptoms}</p>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Notes */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary-600" />
            Notes
          </CardTitle>
          <Button variant="outline" size="sm" leftIcon={<Edit className="w-4 h-4" />} onClick={openNotesModal}>
            Edit
          </Button>
        </CardHeader>
        <CardContent className="space-y-4">
          {appointment.notes ? (
            <div>
              <p className="text-sm text-secondary-500 mb-1">Patient Notes</p>
              <p className="text-secondary-900 whitespace-pre-wrap">{appointment.notes}</p>
            </div>
          ) : (
            <p className="text-secondary-500 italic">No patient notes</p>
          )}
          {appointment.doctor_notes ? (
            <div className="bg-blue-50 p-4 rounded-lg border border-blue-100">
              <p className="text-sm text-blue-700 mb-1 flex items-center gap-1">
                <Stethoscope className="w-4 h-4" /> Doctor Notes
              </p>
              <p className="text-blue-900 whitespace-pre-wrap">{appointment.doctor_notes}</p>
            </div>
          ) : (
            <p className="text-secondary-500 italic">No doctor notes</p>
          )}
        </CardContent>
      </Card>

      {/* Prescriptions */}
      {appointment.prescriptions && appointment.prescriptions.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Pill className="w-5 h-5 text-primary-600" />
              Prescriptions ({appointment.prescriptions.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {appointment.prescriptions.map((rx) => (
                <div key={rx.id} className="p-4 bg-secondary-50 rounded-lg border border-secondary-200">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                    <div>
                      <p className="font-medium text-secondary-900">{rx.medication_name}</p>
                      <p className="text-sm text-secondary-600">
                        {rx.dosage} • {rx.frequency}
                        {rx.duration_days && ` • ${rx.duration_days} days`}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 text-sm text-secondary-500">
                      {rx.quantity && <span>Qty: {rx.quantity}</span>}
                      {rx.refills > 0 && <span>Refills: {rx.refills}</span>}
                      <span>{formatDate(rx.prescribed_at)}</span>
                    </div>
                  </div>
                  {rx.instructions && (
                    <p className="mt-2 text-sm text-secondary-700 italic">Instructions: {rx.instructions}</p>
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Follow-up */}
      {appointment.follow_up_required && (
        <Card className="bg-amber-50 border-amber-200">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-amber-800">
              <AlertTriangle className="w-5 h-5" />
              Follow-up Required
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {appointment.follow_up_date && (
              <p className="font-medium text-amber-900">Follow-up by: {formatDate(appointment.follow_up_date)}</p>
            )}
            {appointment.follow_up_notes && (
              <p className="text-amber-800">{appointment.follow_up_notes}</p>
            )}
          </CardContent>
        </Card>
      )}

      {/* Status History / Timeline */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Clock className="w-5 h-5 text-primary-600" />
            Status Timeline
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <TimelineItem
              label="Requested"
              date={appointment.created_at}
              completed={['requested', 'scheduled', 'confirmed', 'completed', 'cancelled', 'no_show'].includes(appointment.status)}
              current={appointment.status === 'requested'}
              icon={<Clock className="w-4 h-4" />}
            />
            {appointment.confirmed_at && (
              <TimelineItem
                label="Confirmed"
                date={appointment.confirmed_at}
                completed={['confirmed', 'completed'].includes(appointment.status)}
                current={appointment.status === 'confirmed'}
                icon={<CheckCircle className="w-4 h-4" />}
              />
            )}
            {appointment.checked_in_at && (
              <TimelineItem
                label="Checked In"
                date={appointment.checked_in_at}
                completed={true}
                current={false}
                icon={<User className="w-4 h-4" />}
              />
            )}
            {appointment.completed_at && (
              <TimelineItem
                label="Completed"
                date={appointment.completed_at}
                completed={true}
                current={appointment.status === 'completed'}
                icon={<CheckCircle className="w-4 h-4" />}
              />
            )}
            {appointment.cancelled_at && (
              <TimelineItem
                label="Cancelled"
                date={appointment.cancelled_at}
                completed={true}
                current={appointment.status === 'cancelled'}
                icon={<XCircle className="w-4 h-4" />}
                note={appointment.cancellation_reason}
              />
            )}
          </div>
        </CardContent>
      </Card>

      {/* Actions */}
      <Card>
        <CardContent className="pt-0">
          <div className="p-6 border-t border-secondary-200 flex flex-wrap gap-3">
            {isUpcoming && appointment.status === 'requested' && (
              <Button leftIcon={<CheckCircle className="w-4 h-4" />} onClick={() => openStatusModal('confirmed')}>
                Confirm
              </Button>
            )}
            {isUpcoming && appointment.status === 'confirmed' && (
              <Button leftIcon={<User className="w-4 h-4" />} onClick={() => openStatusModal('scheduled')}>
                Mark Checked In
              </Button>
            )}
            {isUpcoming && ['confirmed', 'scheduled'].includes(appointment.status) && (
              <Button leftIcon={<CheckCircle className="w-4 h-4" />} variant="primary" onClick={() => openStatusModal('completed')}>
                Mark Completed
              </Button>
            )}
            {isUpcoming && (
              <Button variant="outline" leftIcon={<XCircle className="w-4 h-4" />} onClick={() => openStatusModal('cancelled')}>
                Cancel
              </Button>
            )}
            {isPast && appointment.status !== 'completed' && appointment.status !== 'cancelled' && (
              <Button variant="outline" leftIcon={<AlertTriangle className="w-4 h-4" />} onClick={() => openStatusModal('no_show')}>
                Mark No Show
              </Button>
            )}
            <Button variant="outline" leftIcon={<Edit className="w-4 h-4" />} onClick={openNotesModal}>
              Edit Notes
            </Button>
            <Button variant="outline" leftIcon={<Pill className="w-4 h-4" />} onClick={() => navigate(`/appointments/prescriptions/new?appointment_id=${appointment.id}`)}>
              Add Prescription
            </Button>
            {appointment.status !== 'cancelled' && appointment.status !== 'completed' && (
              <Button variant="danger" leftIcon={<Trash2 className="w-4 h-4" />} onClick={() => setDeleteModalOpen(true)}>
                Delete
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Status Change Modal */}
      <Modal
        isOpen={statusModalOpen}
        onClose={() => setStatusModalOpen(false)}
        title="Change Appointment Status"
        size="md"
      >
        <div className="space-y-4">
          <p className="text-secondary-600">Select the new status for this appointment:</p>
          <div className="grid grid-cols-2 gap-3">
            {Object.entries(statusConfig).map(([key, config]) => (
              <button
                key={key}
                type="button"
                onClick={() => setNewStatus(key)}
                className={cn(
                  'p-4 rounded-lg border-2 text-left transition-all',
                  newStatus === key
                    ? 'border-primary-600 bg-primary-50'
                    : 'border-secondary-200 hover:border-primary-300'
                )}
                disabled={key === appointment.status || !isValidTransition(appointment.status, key)}
              >
                <div className="flex items-center gap-3">
                  <div className={cn('w-10 h-10 rounded-lg flex items-center justify-center', config.color)}>
                    {config.icon}
                  </div>
                  <span className="font-medium text-secondary-900">{config.label}</span>
                </div>
              </button>
            ))}
          </div>
          <div className="flex justify-end gap-3 pt-4">
            <Button variant="outline" onClick={() => setStatusModalOpen(false)}>Cancel</Button>
            <Button onClick={handleStatusChange} disabled={updating || !newStatus}>
              {updating ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Update Status'}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Notes Modal */}
      <Modal
        isOpen={notesModalOpen}
        onClose={() => setNotesModalOpen(false)}
        title="Edit Notes"
        size="lg"
      >
        <div className="space-y-6">
          <div>
            <label className="block text-sm font-medium text-secondary-700 mb-2">Patient Notes</label>
            <Textarea
              placeholder="Notes for the patient..."
              value={newNotes}
              onChange={(e) => setNewNotes(e.target.value)}
              rows={4}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-secondary-700 mb-2">Doctor Notes (Private)</label>
            <Textarea
              placeholder="Internal notes for healthcare providers..."
              value={newDoctorNotes}
              onChange={(e) => setNewDoctorNotes(e.target.value)}
              rows={3}
            />
          </div>
          <div className="flex justify-end gap-3">
            <Button variant="outline" onClick={() => setNotesModalOpen(false)}>Cancel</Button>
            <Button onClick={handleNotesSave} disabled={updating}>
              {updating ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Save Notes'}
            </Button>
          </div>
        </div>
      </Modal>

      {/* Delete Modal */}
      <Modal
        isOpen={deleteModalOpen}
        onClose={() => setDeleteModalOpen(false)}
        title="Delete Appointment"
        size="md"
      >
        <div className="space-y-4">
          <p className="text-secondary-600">Are you sure you want to delete this appointment? This action cannot be undone.</p>
          <div className="flex justify-end gap-3">
            <Button variant="outline" onClick={() => setDeleteModalOpen(false)}>Cancel</Button>
            <Button variant="danger" onClick={handleDelete} disabled={deleting}>
              {deleting ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Delete'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}

function TimelineItem({
  label,
  date,
  completed,
  current,
  icon,
  note,
}: {
  label: string;
  date: string;
  completed: boolean;
  current: boolean;
  icon: React.ReactNode;
  note?: string;
}) {
  return (
    <div className="relative flex items-start gap-4">
      <div className="relative flex flex-col items-center">
        <div className={cn(
          'w-10 h-10 rounded-full flex items-center justify-center border-2 transition-all',
          completed ? 'bg-primary-600 border-primary-600 text-white' : 'bg-white border-secondary-300 text-secondary-400'
        )}>
          {icon}
        </div>
        {!current && <div className="w-0.5 h-full bg-secondary-200 mt-1" /> }
      </div>
      <div className="flex-1 pt-1">
        <div className="flex items-center gap-2">
          <span className={cn('font-medium', current ? 'text-primary-600' : 'text-secondary-900')}>{label}</span>
          {current && <span className="px-2 py-0.5 bg-primary-100 text-primary-600 text-xs rounded-full">Current</span>}
        </div>
        <p className="text-sm text-secondary-500">{formatDate(date)} at {formatTime(date)}</p>
        {note && <p className="text-sm text-secondary-600 mt-1 italic">Reason: {note}</p>}
      </div>
    </div>
  );
}

function isValidTransition(current: string, next: string): boolean {
  const validTransitions: Record<string, string[]> = {
    requested: ['scheduled', 'confirmed', 'cancelled'],
    scheduled: ['confirmed', 'completed', 'cancelled', 'no_show'],
    confirmed: ['completed', 'cancelled', 'no_show'],
    completed: [],
    cancelled: [],
    no_show: [],
  };
  return validTransitions[current]?.includes(next) ?? false;
}