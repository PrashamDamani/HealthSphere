import { useCallback, useEffect, useMemo, useState } from 'react';
import { Bell, Check, Search, Trash2 } from 'lucide-react';
import { toast } from 'react-hot-toast';
import { api } from '../../services/api';
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from '../../components/ui';
import { formatDate, formatTime } from '../../utils';

type Notification = {
  id: number; type: string; title: string; message: string; delivery_status: string;
  delivery_channel?: string | null; sent_at?: string | null; read_at?: string | null;
  failure_reason?: string | null; created_at: string;
};
type NotificationStats = { total_notifications: number; unread_count: number; recent_count: number };

export function NotificationsDashboard() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [stats, setStats] = useState<NotificationStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const load = useCallback(async () => {
    try {
      const [list, summary] = await Promise.all([
        api.getNotifications({ notification_type: typeFilter || undefined, is_read: statusFilter === 'read' ? true : statusFilter === 'unread' ? false : undefined, page: 1, page_size: 100 }),
        api.getNotificationStats(),
      ]);
      setNotifications(list.notifications || []);
      setStats(summary);
    } catch (error: any) { toast.error(error.response?.data?.detail || 'Could not load notifications'); }
    finally { setLoading(false); }
  }, [typeFilter, statusFilter]);
  useEffect(() => { void load(); }, [load]);

  const filtered = useMemo(() => notifications.filter((item) => `${item.title} ${item.message} ${item.type}`.toLowerCase().includes(query.toLowerCase())), [notifications, query]);
  const markRead = async (item: Notification) => {
    try { await api.markNotificationRead(item.id); await load(); toast.success('Marked as read'); }
    catch (error: any) { toast.error(error.response?.data?.detail || 'Could not mark as read'); }
  };
  const markAllRead = async () => {
    try { await api.markAllNotificationsRead(); await load(); toast.success('All notifications marked as read'); }
    catch (error: any) { toast.error(error.response?.data?.detail || 'Could not mark notifications as read'); }
  };
  const remove = async (item: Notification) => {
    if (!window.confirm('Delete this notification?')) return;
    try { await api.deleteNotification(item.id); await load(); toast.success('Notification deleted'); }
    catch (error: any) { toast.error(error.response?.data?.detail || 'Could not delete notification'); }
  };

  if (loading) return <div className="p-6">Loading notifications…</div>;
  return <div className="space-y-6">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-bold text-secondary-900">Notifications</h1><p className="text-secondary-600">Account notifications and delivery status.</p></div><Button onClick={markAllRead} variant="outline" disabled={!stats?.unread_count}><Check className="mr-2 h-4 w-4" />Mark all read</Button></div>
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3"><Card><CardContent className="p-4"><p className="text-sm text-secondary-500">Total notifications</p><p className="text-2xl font-bold">{stats?.total_notifications ?? 0}</p></CardContent></Card><Card><CardContent className="p-4"><p className="text-sm text-secondary-500">Unread</p><p className="text-2xl font-bold">{stats?.unread_count ?? 0}</p></CardContent></Card><Card><CardContent className="p-4"><p className="text-sm text-secondary-500">Last 7 days</p><p className="text-2xl font-bold">{stats?.recent_count ?? 0}</p></CardContent></Card></div>
    <Card><CardContent className="flex flex-col gap-3 p-4 sm:flex-row"><div className="relative flex-1"><Search className="absolute left-3 top-3 h-4 w-4 text-secondary-400" /><Input className="pl-9" placeholder="Search notifications…" value={query} onChange={(e: any) => setQuery(e.target.value)} /></div><select className="rounded-lg border border-secondary-300 p-2" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}><option value="">All types</option>{['medication_reminder', 'missed_medication', 'appointment_reminder', 'follow_up_reminder', 'document_processing', 'family_care_alert', 'account_security', 'emergency_sos', 'health_update', 'wellness_reminder', 'vaccination_reminder', 'screening_reminder'].map((type) => <option key={type} value={type}>{type.replace(/_/g, ' ')}</option>)}</select><select className="rounded-lg border border-secondary-300 p-2" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}><option value="">All read states</option><option value="unread">Unread</option><option value="read">Read</option></select></CardContent></Card>
    <Card><CardHeader><CardTitle>Notification history</CardTitle></CardHeader><CardContent className="space-y-3">
      {filtered.map((item) => { const isRead = item.delivery_status === 'read'; return <div key={item.id} className="flex flex-col justify-between gap-3 rounded-lg border border-secondary-200 p-4 sm:flex-row sm:items-start"><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h3 className="font-semibold">{item.title}</h3><Badge variant={isRead ? 'secondary' : 'primary'}>{isRead ? 'Read' : item.delivery_status}</Badge><Badge variant="outline">{item.type.replace(/_/g, ' ')}</Badge></div><p className="mt-1 text-sm text-secondary-700">{item.message}</p><p className="mt-2 text-xs text-secondary-500">Created {formatDate(item.created_at)} at {formatTime(item.created_at)} · Channel: {item.delivery_channel || 'Not specified'}</p>{item.failure_reason && <p className="mt-1 text-xs text-red-600">Delivery issue: {item.failure_reason}</p>}</div><div className="flex shrink-0 gap-2">{!isRead && <Button size="sm" variant="outline" onClick={() => markRead(item)}><Check className="mr-1 h-4 w-4" />Read</Button>}<Button size="sm" variant="ghost" onClick={() => remove(item)} aria-label="Delete notification"><Trash2 className="h-4 w-4" /></Button></div></div>; })}
      {!filtered.length && <div className="py-12 text-center text-secondary-500"><Bell className="mx-auto mb-3 h-8 w-8" />No notifications found.</div>}
    </CardContent></Card>
  </div>;
}
