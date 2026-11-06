import { useCallback, useEffect, useMemo, useState } from 'react';
import { Bell, CheckCircle, Search, XCircle } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { api } from '../../services/api';
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from '../../components/ui';
import { formatDate, formatTime } from '../../utils';

type SOSEvent = {
  id: number; family_member_id: number; message?: string | null; location?: string | null;
  latitude?: number | null; longitude?: number | null; status: 'active' | 'resolved' | 'false_alarm';
  resolved_at?: string | null; resolution_notes?: string | null; notified_contacts: number[]; created_at: string;
};
type FamilyMember = { id: number; name: string };

export function SOSEvents() {
  const [events, setEvents] = useState<SOSEvent[]>([]);
  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [memberFilter, setMemberFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(async () => {
    try {
      const [rows, family] = await Promise.all([
        api.getSOSEvents({ ...(memberFilter ? { family_member_id: Number(memberFilter) } : {}), ...(statusFilter ? { status_filter: statusFilter } : {}) }),
        api.getFamilyMembers(),
      ]);
      setEvents(rows || []); setMembers(family || []);
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not load SOS events'); }
    finally { setLoading(false); }
  }, [memberFilter, statusFilter]);
  useEffect(() => { void load(); }, [load]);

  const filtered = useMemo(() => events.filter((event) => `${event.id} ${event.message || ''} ${event.location || ''} ${members.find((m) => m.id === event.family_member_id)?.name || ''}`.toLowerCase().includes(search.toLowerCase())), [events, search, members]);
  const activeCount = events.filter((event) => event.status === 'active').length;
  const resolvedCount = events.filter((event) => event.status === 'resolved').length;
  const falseAlarmCount = events.filter((event) => event.status === 'false_alarm').length;

  const updateStatus = async (event: SOSEvent, status: 'resolved' | 'false_alarm') => {
    const verb = status === 'resolved' ? 'resolve' : 'mark as false alarm';
    if (!window.confirm(`Are you sure you want to ${verb} SOS event #${event.id}?`)) return;
    setBusyId(event.id);
    try {
      await api.updateSOSEvent(event.id, { status });
      toast.success(status === 'resolved' ? 'Event resolved' : 'Event marked as a false alarm');
      await load();
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not update SOS event'); }
    finally { setBusyId(null); }
  };

  if (loading) return <div className="p-6">Loading SOS events…</div>;
  return <div className="space-y-6">
    <div><h1 className="text-2xl font-bold text-secondary-900">SOS Events</h1><p className="text-secondary-600">History of SOS events recorded in HealthSphere. This screen does not track emergency-service responses.</p></div>
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3"><Card><CardContent className="p-4"><p className="text-sm text-secondary-500">Total listed</p><p className="text-2xl font-bold">{events.length}</p></CardContent></Card><Card><CardContent className="p-4"><p className="text-sm text-secondary-500">Active</p><p className="text-2xl font-bold text-red-600">{activeCount}</p></CardContent></Card><Card><CardContent className="p-4"><p className="text-sm text-secondary-500">Resolved / false alarm</p><p className="text-2xl font-bold">{resolvedCount} / {falseAlarmCount}</p></CardContent></Card></div>
    <Card><CardContent className="flex flex-col gap-3 p-4 md:flex-row"><div className="flex-1"><Input placeholder="Search ID, message, location or family member" value={search} onChange={(e: any) => setSearch(e.target.value)} /></div><select className="rounded-lg border border-secondary-300 p-2" value={memberFilter} onChange={(e) => setMemberFilter(e.target.value)}><option value="">All family members</option>{members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}</select><select className="rounded-lg border border-secondary-300 p-2" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}><option value="">All statuses</option><option value="active">Active</option><option value="resolved">Resolved</option><option value="false_alarm">False alarm</option></select></CardContent></Card>
    <div className="space-y-3">{filtered.map((event) => <Card key={event.id}><CardContent className="flex flex-col gap-4 p-5"><div className="flex flex-wrap items-start justify-between gap-3"><div><div className="flex flex-wrap items-center gap-2"><h3 className="font-semibold">SOS event #{event.id}</h3><Badge variant={event.status === 'active' ? 'danger' : event.status === 'resolved' ? 'success' : 'secondary'}>{event.status.replace('_', ' ')}</Badge></div><p className="mt-1 text-xs text-secondary-500">{members.find((m) => m.id === event.family_member_id)?.name || `Family member #${event.family_member_id}`} · {formatDate(event.created_at)} at {formatTime(event.created_at)}</p></div>
        {event.status === 'active' && <div className="flex gap-2"><Button size="sm" onClick={() => updateStatus(event, 'resolved')} disabled={busyId === event.id}><CheckCircle className="mr-1 h-4 w-4" />Resolve</Button><Button size="sm" variant="outline" onClick={() => updateStatus(event, 'false_alarm')} disabled={busyId === event.id}><XCircle className="mr-1 h-4 w-4" />False alarm</Button></div>}
      </div><div className="space-y-1 text-sm text-secondary-700">{event.message && <p>{event.message}</p>}{event.location && <p>Location: {event.location}</p>}{event.latitude != null && event.longitude != null && <p>Coordinates: {event.latitude}, {event.longitude}</p>}{event.resolution_notes && <p>Resolution notes: {event.resolution_notes}</p>}<p className="text-xs text-secondary-500">Contacts notified recorded by the backend: {event.notified_contacts?.length ? event.notified_contacts.join(', ') : 'None recorded'}</p></div></CardContent></Card>)}
      {!filtered.length && <Card><CardContent className="p-10 text-center text-secondary-500"><Search className="mx-auto mb-2 h-7 w-7" />No matching SOS events.</CardContent></Card>}
    </div>
  </div>;
}
