import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Calendar, Plus, Search, Clock, Stethoscope, Pill, FileText, AlertTriangle, CheckCircle, XCircle, ChevronLeft, ChevronRight, CalendarDays } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Select } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime, cn } from '../../utils';

interface Appointment {
  id: string;
  title: string;
  type: 'consultation' | 'follow_up' | 'procedure' | 'lab_test' | 'imaging' | 'therapy' | 'other';
  status: 'scheduled' | 'confirmed' | 'completed' | 'cancelled' | 'no_show';
  scheduled_at: string;
  duration_minutes: number;
  provider_name: string;
  provider_specialty?: string;
  location?: string;
  notes?: string;
  is_telehealth: boolean;
  meeting_link?: string;
  reminder_sent: boolean;
}

interface AppointmentStats {
  upcoming: number;
  today: number;
  this_week: number;
  past: number;
  cancelled: number;
}

export function AppointmentsDashboard() {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [stats, setStats] = useState<AppointmentStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [viewMode, setViewMode] = useState<'day' | 'week' | 'month' | 'list'>('list');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');

  const loadAppointments = useCallback(async () => {
    try {
      const apptRes = await api.getAppointments({
        status_filter: statusFilter,
        start_date: new Date(selectedDate.getFullYear(), selectedDate.getMonth(), 1).toISOString().split('T')[0],
        end_date: new Date(selectedDate.getFullYear(), selectedDate.getMonth() + 1, 0).toISOString().split('T')[0],
        page: 1,
        per_page: 100,
      });
      const records: Appointment[] = Array.isArray(apptRes?.items)
        ? apptRes.items
        : Array.isArray(apptRes) ? apptRes : [];
      setAppointments(records);
      // Compute stats from the freshly loaded response, not stale React state.
      const now = new Date();
      const upcoming = records.filter(a => new Date(a.scheduled_at) > now && a.status !== 'cancelled' && a.status !== 'completed').length;
      const today = records.filter(a => new Date(a.scheduled_at).toDateString() === now.toDateString()).length;
      const thisWeek = records.filter(a => {
        const apptDate = new Date(a.scheduled_at);
        const weekStart = new Date(now);
        weekStart.setDate(now.getDate() - now.getDay());
        const weekEnd = new Date(weekStart);
        weekEnd.setDate(weekStart.getDate() + 6);
        return apptDate >= weekStart && apptDate <= weekEnd;
      }).length;
      const past = records.filter(a => new Date(a.scheduled_at) < now || a.status === 'completed' || a.status === 'cancelled').length;
      const cancelled = records.filter(a => a.status === 'cancelled').length;
      setStats({ upcoming, today, this_week: thisWeek, past, cancelled });
    } catch (error) {
      toast.error('Failed to load appointments');
    } finally {
      setLoading(false);
    }
  }, [selectedDate, statusFilter]);

  useEffect(() => {
    void loadAppointments();
  }, [loadAppointments]);

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'scheduled': return <Badge variant="warning" className="text-xs"><Clock className="w-3 h-3 mr-1" /> Scheduled</Badge>;
      case 'confirmed': return <Badge variant="primary" className="text-xs"><CheckCircle className="w-3 h-3 mr-1" /> Confirmed</Badge>;
      case 'completed': return <Badge variant="success" className="text-xs"><CheckCircle className="w-3 h-3 mr-1" /> Completed</Badge>;
      case 'cancelled': return <Badge variant="danger" className="text-xs"><XCircle className="w-3 h-3 mr-1" /> Cancelled</Badge>;
      default: return <Badge variant="secondary" className="text-xs"><AlertTriangle className="w-3 h-3 mr-1" /> No Show</Badge>;
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'consultation': return <Stethoscope className="w-4 h-4" />;
      case 'follow_up': return <FileText className="w-4 h-4" />;
      case 'procedure': return <AlertTriangle className="w-4 h-4" />;
      case 'lab_test': return <FileText className="w-4 h-4" />;
      case 'imaging': return <FileText className="w-4 h-4" />;
      case 'therapy': return <Pill className="w-4 h-4" />;
      default: return <Calendar className="w-4 h-4" />;
    }
  };

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'consultation': return 'bg-blue-100 text-blue-600';
      case 'follow_up': return 'bg-green-100 text-green-600';
      case 'procedure': return 'bg-red-100 text-red-600';
      case 'lab_test': return 'bg-purple-100 text-purple-600';
      case 'imaging': return 'bg-orange-100 text-orange-600';
      case 'therapy': return 'bg-pink-100 text-pink-600';
      default: return 'bg-secondary-100 text-secondary-600';
    }
  };

  const navigateDate = (direction: 'prev' | 'next') => {
    setSelectedDate(prev => {
      const newDate = new Date(prev);
      if (viewMode === 'month') {
        newDate.setMonth(newDate.getMonth() + (direction === 'next' ? 1 : -1));
      } else if (viewMode === 'week') {
        newDate.setDate(newDate.getDate() + (direction === 'next' ? 7 : -7));
      } else {
        newDate.setDate(newDate.getDate() + (direction === 'next' ? 1 : -1));
      }
      return newDate;
    });
  };

  const goToToday = () => setSelectedDate(new Date());

  const filteredAppointments = appointments.filter(a => {
    const matchesSearch = a.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.provider_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      a.location?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = !statusFilter || a.status === statusFilter;
    const matchesType = !typeFilter || a.type === typeFilter;
    return matchesSearch && matchesStatus && matchesType;
  });

  const todayAppointments = filteredAppointments.filter(a => {
    const apptDate = new Date(a.scheduled_at).toDateString();
    return apptDate === new Date().toDateString();
  });

  const upcomingAppointments = filteredAppointments.filter(a => {
    const apptDate = new Date(a.scheduled_at);
    return apptDate > new Date() && a.status !== 'cancelled' && a.status !== 'completed';
  }).sort((a, b) => new Date(a.scheduled_at).getTime() - new Date(b.scheduled_at).getTime());

  const pastAppointments = filteredAppointments.filter(a => {
    const apptDate = new Date(a.scheduled_at);
    return apptDate < new Date() || a.status === 'completed' || a.status === 'cancelled';
  }).sort((a, b) => new Date(b.scheduled_at).getTime() - new Date(a.scheduled_at).getTime());

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Appointments</h1>
            <p className="text-secondary-600">Manage your medical appointments</p>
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
          <h1 className="text-2xl font-bold text-secondary-900">Appointments</h1>
          <p className="text-secondary-600">Manage your medical appointments ({filteredAppointments.length} total)</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/appointments/booking"><Button leftIcon={<Plus className="w-4 h-4" />}>Book Appointment</Button></Link>
          <Link to="/appointments/doctors"><Button variant="outline" leftIcon={<Stethoscope className="w-4 h-4" />}>Doctors</Button></Link>
        </div>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Upcoming</p>
                  <p className="text-3xl font-bold text-secondary-900">{stats.upcoming}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center">
                  <Calendar className="w-6 h-6 text-blue-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Today</p>
                  <p className="text-3xl font-bold text-secondary-900">{todayAppointments.length}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-green-100 flex items-center justify-center">
                  <CalendarDays className="w-6 h-6 text-green-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">This Week</p>
                  <p className="text-3xl font-bold text-secondary-900">{stats.this_week}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-purple-100 flex items-center justify-center">
                  <Calendar className="w-6 h-6 text-purple-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Past</p>
                  <p className="text-3xl font-bold text-secondary-900">{stats.past}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-secondary-100 flex items-center justify-center">
                  <FileText className="w-6 h-6 text-secondary-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Cancelled</p>
                  <p className="text-3xl font-bold text-red-600">{stats.cancelled}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-red-100 flex items-center justify-center">
                  <XCircle className="w-6 h-6 text-red-600" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Date Navigation & View Mode */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-center gap-4">
              <Button variant="outline" size="sm" onClick={() => navigateDate('prev')}>
                <ChevronLeft className="w-4 h-4" />
              </Button>
              <div className="text-center">
                <p className="text-lg font-semibold text-secondary-900">
                  {viewMode === 'month' ? selectedDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' }) :
                   viewMode === 'week' ? `Week of ${formatDate(selectedDate.toISOString().split('T')[0])}` :
                   formatDate(selectedDate.toISOString().split('T')[0])}
                </p>
              </div>
              <Button variant="outline" size="sm" onClick={() => navigateDate('next')}>
                <ChevronRight className="w-4 h-4" />
              </Button>
              <Button variant="outline" size="sm" onClick={goToToday} className="ml-2">Today</Button>
            </div>

            <div className="flex items-center gap-2">
              <Select
                value={viewMode}
                onChange={(e) => setViewMode(e.target.value as any)}
                options={[
                  { value: 'list', label: 'List' },
                  { value: 'day', label: 'Day' },
                  { value: 'week', label: 'Week' },
                  { value: 'month', label: 'Month' },
                ]}
                className="w-32"
              />
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400" />
              <Input
                placeholder="Search appointments..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select
              placeholder="All Status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              options={[
                { value: '', label: 'All Status' },
                { value: 'scheduled', label: 'Scheduled' },
                { value: 'confirmed', label: 'Confirmed' },
                { value: 'completed', label: 'Completed' },
                { value: 'cancelled', label: 'Cancelled' },
                { value: 'no_show', label: 'No Show' },
              ]}
            />
            <Select
              placeholder="All Types"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              options={[
                { value: '', label: 'All Types' },
                { value: 'consultation', label: 'Consultation' },
                { value: 'follow_up', label: 'Follow-up' },
                { value: 'procedure', label: 'Procedure' },
                { value: 'lab_test', label: 'Lab Test' },
                { value: 'imaging', label: 'Imaging' },
                { value: 'therapy', label: 'Therapy' },
                { value: 'other', label: 'Other' },
              ]}
            />
          </div>
        </CardContent>
      </Card>

      {/* Today's Appointments */}
      {todayAppointments.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-green-600">
              <CalendarDays className="w-5 h-5" />
              Today's Appointments
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {todayAppointments.map((appt) => (
                <Link key={appt.id} to={`/appointments/${appt.id}`} className="block">
                  <div className="p-4 bg-green-50 border border-green-200 rounded-lg hover:bg-green-100 transition-colors">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className={cn('w-12 h-12 rounded-xl flex items-center justify-center', getTypeColor(appt.type))}>
                          {getTypeIcon(appt.type)}
                        </div>
                        <div>
                          <div className="flex items-center gap-3">
                            <h3 className="font-semibold text-secondary-900">{appt.title}</h3>
                            {getStatusBadge(appt.status)}
                            {appt.is_telehealth && <Badge variant="outline" className="text-xs">Telehealth</Badge>}
                          </div>
                          <p className="text-sm text-secondary-500">{appt.provider_name} {appt.provider_specialty ? `• ${appt.provider_specialty}` : ''}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-medium text-secondary-900">{formatTime(appt.scheduled_at)}</p>
                        <p className="text-sm text-secondary-500">{appt.duration_minutes} min</p>
                      </div>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Upcoming Appointments */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Calendar className="w-5 h-5 text-primary-600" />
            Upcoming Appointments
          </CardTitle>
          <Link to="/appointments?status=scheduled"><Button variant="ghost" size="sm">View All</Button></Link>
        </CardHeader>
        <CardContent>
          {upcomingAppointments.length === 0 ? (
            <div className="text-center py-12">
              <Calendar className="w-12 h-12 text-secondary-300 mx-auto mb-3" />
              <p className="text-secondary-600">No upcoming appointments</p>
              <Link to="/appointments/booking" className="mt-3 inline-block"><Button size="sm" leftIcon={<Plus className="w-4 h-4" />}>Book Appointment</Button></Link>
            </div>
          ) : (
            <div className="space-y-3">
              {upcomingAppointments.slice(0, 10).map((appt) => (
                <Link key={appt.id} to={`/appointments/${appt.id}`} className="block">
                  <div className="p-4 hover:bg-secondary-50 border border-secondary-200 rounded-lg transition-colors">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className={cn('w-12 h-12 rounded-xl flex items-center justify-center', getTypeColor(appt.type))}>
                          {getTypeIcon(appt.type)}
                        </div>
                        <div>
                          <div className="flex items-center gap-3 flex-wrap">
                            <h3 className="font-semibold text-secondary-900">{appt.title}</h3>
                            {getStatusBadge(appt.status)}
                            {appt.is_telehealth && <Badge variant="outline" className="text-xs">Telehealth</Badge>}
                          </div>
                          <p className="text-sm text-secondary-500">{appt.provider_name} {appt.provider_specialty ? `• ${appt.provider_specialty}` : ''}</p>
                          {appt.location && <p className="text-sm text-secondary-500">{appt.location}</p>}
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-medium text-secondary-900">{formatDate(appt.scheduled_at)}</p>
                        <p className="text-sm text-secondary-500">{formatTime(appt.scheduled_at)} • {appt.duration_minutes} min</p>
                      </div>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Past Appointments */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary-600" />
            Recent Past Appointments
          </CardTitle>
          <Link to="/appointments?status=completed"><Button variant="ghost" size="sm">View All</Button></Link>
        </CardHeader>
        <CardContent>
          {pastAppointments.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="w-12 h-12 text-secondary-300 mx-auto mb-3" />
              <p className="text-secondary-600">No past appointments</p>
            </div>
          ) : (
            <div className="space-y-3">
              {pastAppointments.slice(0, 10).map((appt) => (
                <Link key={appt.id} to={`/appointments/${appt.id}`} className="block">
                  <div className="p-4 hover:bg-secondary-50 border border-secondary-200 rounded-lg transition-colors opacity-75">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className={cn('w-12 h-12 rounded-xl flex items-center justify-center', getTypeColor(appt.type))}>
                          {getTypeIcon(appt.type)}
                        </div>
                        <div>
                          <div className="flex items-center gap-3 flex-wrap">
                            <h3 className="font-semibold text-secondary-900">{appt.title}</h3>
                            {getStatusBadge(appt.status)}
                          </div>
                          <p className="text-sm text-secondary-500">{appt.provider_name} {appt.provider_specialty ? `• ${appt.provider_specialty}` : ''}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-medium text-secondary-900">{formatDate(appt.scheduled_at)}</p>
                        <p className="text-sm text-secondary-500">{formatTime(appt.scheduled_at)} • {appt.duration_minutes} min</p>
                      </div>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}