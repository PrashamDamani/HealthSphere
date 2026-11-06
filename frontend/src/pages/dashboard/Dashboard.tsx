import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, AlertTriangle, Bell, Calendar, FileText, HeartPulse, Pill, Plus, Users } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from '../../components/ui';
import { formatDate, formatTime } from '../../utils';
import { toast } from 'react-hot-toast';

function toRecords(value: any): any[] {
  if (Array.isArray(value)) return value;
  if (Array.isArray(value?.items)) return value.items;
  if (Array.isArray(value?.notifications)) return value.notifications;
  if (Array.isArray(value?.appointments)) return value.appointments;
  if (Array.isArray(value?.data)) return value.data;
  return [];
}

interface Overview {
  familyCount: number;
  medicationCount: number;
  appointmentCount: number;
  unreadCount: number;
  upcoming: any[];
  recentNotifications: any[];
}

export function Dashboard() {
  const { user } = useAuth();
  const [overview, setOverview] = useState<Overview>({ familyCount: 0, medicationCount: 0, appointmentCount: 0, unreadCount: 0, upcoming: [], recentNotifications: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const load = async () => {
      const results = await Promise.allSettled([
        api.getFamilyMembers(),
        api.getMedications({ status_filter: 'active' }),
        api.getAppointments({ status_filter: 'scheduled' }),
        api.getNotifications({ page: 1, page_size: 8 }),
      ]);
      if (!active) return;
      const read = (index: number) => results[index].status === 'fulfilled' ? toRecords((results[index] as PromiseFulfilledResult<any>).value) : [];
      const family = read(0);
      const medications = read(1);
      const appointments = read(2);
      const notifications = read(3);
      const now = Date.now();
      const upcoming = appointments
        .filter(item => item.status !== 'cancelled' && new Date(item.appointment_date || item.scheduled_at || 0).getTime() >= now)
        .sort((a, b) => new Date(a.appointment_date || a.scheduled_at).getTime() - new Date(b.appointment_date || b.scheduled_at).getTime())
        .slice(0, 5);
      setOverview({
        familyCount: family.length,
        medicationCount: medications.filter(item => item.status === 'active' || item.is_active === true).length,
        appointmentCount: upcoming.length,
        unreadCount: notifications.filter(item => item.delivery_status !== 'read').length,
        upcoming,
        recentNotifications: notifications.slice(0, 6),
      });
      if (results.every(result => result.status === 'rejected')) toast.error('Could not load your account overview');
      setLoading(false);
    };
    void load();
    return () => { active = false; };
  }, []);

  const statCards = [
    { label: 'Family profiles', value: overview.familyCount, href: '/family', icon: Users, tone: 'bg-blue-100 text-blue-600' },
    { label: 'Active medications', value: overview.medicationCount, href: '/medications/list', icon: Pill, tone: 'bg-green-100 text-green-600' },
    { label: 'Upcoming appointments', value: overview.appointmentCount, href: '/appointments', icon: Calendar, tone: 'bg-purple-100 text-purple-600' },
    { label: 'Unread notifications', value: overview.unreadCount, href: '/notifications', icon: Bell, tone: 'bg-orange-100 text-orange-600' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Welcome, <span className="text-primary-600">{user?.name?.split(' ')[0] || 'there'}</span></h1>
          <p className="mt-1 text-secondary-600">Your health information overview</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link to="/medications/list"><Button variant="outline" leftIcon={<Plus className="h-4 w-4" />}>Add medication</Button></Link>
          <Link to="/appointments/book"><Button leftIcon={<Plus className="h-4 w-4" />}>Book appointment</Button></Link>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map(card => (
          <Link key={card.label} to={card.href}>
            <Card className="h-full transition-shadow hover:shadow-md"><CardContent className="flex items-center justify-between p-5">
              <div><p className="text-sm text-secondary-600">{card.label}</p><p className="mt-1 text-3xl font-bold text-secondary-900">{loading ? '—' : card.value}</p></div>
              <span className={`flex h-12 w-12 items-center justify-center rounded-xl ${card.tone}`}><card.icon className="h-6 w-6" /></span>
            </CardContent></Card>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Calendar className="h-5 w-5 text-primary-600" /> Upcoming appointments</CardTitle><Link className="text-sm text-primary-600 hover:underline" to="/appointments">View all</Link></CardHeader>
          <CardContent>
            {loading ? <p className="py-6 text-center text-secondary-500">Loading…</p> : overview.upcoming.length === 0 ? <div className="py-8 text-center"><Calendar className="mx-auto mb-3 h-10 w-10 text-secondary-300" /><p className="text-secondary-600">No upcoming appointments recorded.</p><Link to="/appointments/book" className="mt-2 inline-block text-sm text-primary-600 hover:underline">Book an appointment</Link></div> : (
              <div className="divide-y divide-secondary-100">{overview.upcoming.map(item => {
                const when = item.appointment_date || item.scheduled_at;
                return <div key={item.id} className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between"><div><p className="font-medium text-secondary-900">{item.reason || String(item.appointment_type || 'Appointment').replace(/_/g, ' ')}</p><p className="text-sm text-secondary-500">{item.doctor?.name || item.doctor_name || 'Provider not specified'}</p></div><div className="text-sm text-secondary-600">{when ? `${formatDate(when)} · ${formatTime(when)}` : 'Date not recorded'}</div></div>;
              })}</div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Bell className="h-5 w-5 text-primary-600" /> Recent notifications</CardTitle><Link className="text-sm text-primary-600 hover:underline" to="/notifications">View all</Link></CardHeader>
          <CardContent>
            {loading ? <p className="py-6 text-center text-secondary-500">Loading…</p> : overview.recentNotifications.length === 0 ? <div className="py-8 text-center"><Bell className="mx-auto mb-3 h-10 w-10 text-secondary-300" /><p className="text-secondary-600">No notifications available.</p></div> : (
              <div className="divide-y divide-secondary-100">{overview.recentNotifications.map(item => <div key={item.id} className="flex items-start justify-between gap-3 py-3"><div className="min-w-0"><p className="font-medium text-secondary-900">{item.title || item.type || 'Notification'}</p><p className="mt-1 text-sm text-secondary-600">{item.message || 'No message provided'}</p>{item.created_at && <p className="mt-1 text-xs text-secondary-400">{formatDate(item.created_at)} · {formatTime(item.created_at)}</p>}</div>{item.delivery_status !== 'read' && <Badge variant="primary">New</Badge>}</div>)}</div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><HeartPulse className="h-5 w-5 text-primary-600" /> Health information</CardTitle></CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Link to="/medical" className="rounded-lg border border-secondary-200 p-4 hover:border-primary-300"><FileText className="mb-2 h-5 w-5 text-primary-600" /><p className="font-medium text-secondary-900">Medical records</p><p className="text-sm text-secondary-500">Manage history, allergies and conditions</p></Link>
          <Link to="/wellness/vitals" className="rounded-lg border border-secondary-200 p-4 hover:border-primary-300"><Activity className="mb-2 h-5 w-5 text-primary-600" /><p className="font-medium text-secondary-900">Vital signs</p><p className="text-sm text-secondary-500">Review manually recorded measurements</p></Link>
          <Link to="/symptoms" className="rounded-lg border border-secondary-200 p-4 hover:border-primary-300"><AlertTriangle className="mb-2 h-5 w-5 text-amber-600" /><p className="font-medium text-secondary-900">Symptom assessments</p><p className="text-sm text-secondary-500">Review rule-based guidance, not a diagnosis</p></Link>
        </CardContent>
      </Card>
    </div>
  );
}
