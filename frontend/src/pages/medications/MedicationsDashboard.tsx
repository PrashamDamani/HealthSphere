import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Pill, Clock, Calendar, Search, Plus, Package } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Button } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatTime, cn } from '../../utils';

interface MedicationItem {
  id: number;
  name: string;
  dosage: string;
  frequency: string;
  is_active: boolean;
  quantity?: number | null;
}

interface ScheduleItem {
  id: number;
  medication_id: number;
  time_of_day: string;
  days_of_week: number[];
  dosage_override?: string | null;
  medication_name: string;
}

const dayNames = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export function MedicationsDashboard() {
  const [medications, setMedications] = useState<MedicationItem[]>([]);
  const [schedules, setSchedules] = useState<ScheduleItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void loadMedicationsData();
  }, []);

  const loadMedicationsData = async () => {
    setLoading(true);
    try {
      const response = await api.getMedications({ include_inactive: false });
      const meds: MedicationItem[] = response.items || [];
      setMedications(meds);

      const scheduleResults = await Promise.allSettled(
        meds.map((med) => api.getMedicationSchedules(med.id)),
      );
      const mappedSchedules = scheduleResults.flatMap((result, index) => {
        if (result.status !== 'fulfilled') return [];
        const values = result.value;
        return values.map((schedule: any) => ({
          ...schedule,
          medication_name: meds[index].name,
        }));
      });
      setSchedules(mappedSchedules);
    } catch (error) {
      toast.error('Failed to load medication records');
    } finally {
      setLoading(false);
    }
  };

  const todayIndex = (new Date().getDay() + 6) % 7; // API uses Monday=0, JavaScript uses Sunday=0.
  const activeMeds = medications.filter((med) => med.is_active);
  const todaySchedules = useMemo(
    () => schedules.filter((schedule) => schedule.days_of_week?.includes(todayIndex))
      .sort((a, b) => a.time_of_day.localeCompare(b.time_of_day)),
    [schedules, todayIndex],
  );
  const stockCount = medications.filter((med) => med.quantity !== null && med.quantity !== undefined).length;

  const statCards = [
    { title: 'Active medications', count: activeMeds.length, icon: Pill, color: 'bg-blue-100 text-blue-600', href: '/medications/list' },
    { title: "Today's scheduled doses", count: todaySchedules.length, icon: Clock, color: 'bg-green-100 text-green-600', href: '/medications/schedules' },
    { title: 'Schedules', count: schedules.length, icon: Calendar, color: 'bg-orange-100 text-orange-600', href: '/medications/schedules' },
    { title: 'Stock records', count: stockCount, icon: Package, color: 'bg-purple-100 text-purple-600', href: '/medications/stock' },
  ];

  if (loading) {
    return <div className="space-y-6"><h1 className="text-2xl font-bold text-secondary-900">Medications</h1><div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">{statCards.map((stat) => <Card key={stat.title} className="animate-pulse"><CardContent className="h-24" /></Card>)}</div></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div><h1 className="text-2xl font-bold text-secondary-900">Medications</h1><p className="text-secondary-600">Organise medication records, schedules and manually recorded adherence.</p></div>
        <div className="flex flex-wrap gap-3"><Link to="/medications/list"><Button leftIcon={<Plus className="h-4 w-4" />}>Add medication</Button></Link><Link to="/medications/schedules"><Button variant="outline">Manage schedules</Button></Link></div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {statCards.map((stat) => <Link key={stat.title} to={stat.href} className="block"><Card className="transition-shadow hover:shadow-md"><CardContent className="p-5"><div className="flex items-center justify-between"><div><p className="text-sm text-secondary-600">{stat.title}</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{stat.count}</p></div><div className={cn('flex h-11 w-11 items-center justify-center rounded-xl', stat.color)}><stat.icon className="h-5 w-5" /></div></div></CardContent></Card></Link>)}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Pill className="h-5 w-5 text-primary-600" />Active medications</CardTitle><Link to="/medications/list" className="flex items-center gap-1 text-sm text-primary-600 hover:underline">View all <Search className="h-4 w-4" /></Link></CardHeader>
          <CardContent>
            {activeMeds.length === 0 ? <div className="py-8 text-center"><Pill className="mx-auto mb-3 h-10 w-10 text-secondary-300" /><p className="mb-3 text-secondary-600">No active medication records.</p><Link to="/medications/list"><Button size="sm">Add medication</Button></Link></div> : <div className="space-y-3">{activeMeds.slice(0, 8).map((med) => <div key={med.id} className="flex items-center justify-between gap-3 rounded-lg bg-secondary-50 p-3"><div className="min-w-0"><p className="truncate font-medium text-secondary-900">{med.name}</p><p className="truncate text-sm text-secondary-500">{med.dosage} · {med.frequency}</p></div><Link to={`/medications/schedules?med=${med.id}`}><Button size="sm" variant="ghost" aria-label={`View ${med.name} schedules`}><Clock className="h-4 w-4" /></Button></Link></div>)}</div>}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Clock className="h-5 w-5 text-primary-600" />Today's scheduled doses</CardTitle><Link to="/medications/schedules" className="text-sm text-primary-600 hover:underline">View schedules</Link></CardHeader>
          <CardContent>
            {todaySchedules.length === 0 ? <div className="py-8 text-center"><Clock className="mx-auto mb-3 h-10 w-10 text-secondary-300" /><p className="text-secondary-600">No doses are scheduled for today.</p></div> : <div className="space-y-3">{todaySchedules.slice(0, 8).map((schedule) => <div key={schedule.id} className="flex items-center justify-between gap-3 rounded-lg bg-secondary-50 p-3"><div><p className="font-medium text-secondary-900">{schedule.medication_name}</p><p className="text-sm text-secondary-500">{schedule.dosage_override || 'As recorded in medication details'}</p></div><span className="shrink-0 text-sm font-semibold text-primary-700">{formatTime(schedule.time_of_day)}</span></div>)}</div>}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between"><CardTitle className="flex items-center gap-2"><Calendar className="h-5 w-5 text-primary-600" />All medication schedules</CardTitle><Link to="/medications/schedules" className="text-sm text-primary-600 hover:underline">Manage schedules</Link></CardHeader>
        <CardContent>
          {schedules.length === 0 ? <div className="py-8 text-center"><Calendar className="mx-auto mb-3 h-10 w-10 text-secondary-300" /><p className="mb-3 text-secondary-600">No schedules have been recorded.</p><Link to="/medications/schedules"><Button size="sm">Add schedule</Button></Link></div> : <div className="overflow-x-auto"><table className="w-full"><thead><tr className="border-b border-secondary-200"><th className="p-3 text-left text-sm font-semibold text-secondary-600">Medication</th><th className="p-3 text-left text-sm font-semibold text-secondary-600">Scheduled time</th><th className="p-3 text-left text-sm font-semibold text-secondary-600">Days</th></tr></thead><tbody className="divide-y divide-secondary-100">{schedules.slice(0, 10).map((schedule) => <tr key={schedule.id}><td className="p-3 text-sm text-secondary-900">{schedule.medication_name}</td><td className="p-3 text-sm text-secondary-600">{formatTime(schedule.time_of_day)}</td><td className="p-3 text-sm text-secondary-500">{schedule.days_of_week?.map((day) => dayNames[day]).join(', ')}</td></tr>)}</tbody></table></div>}
        </CardContent>
      </Card>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">Schedules are records only. The current version does not issue verified medication alarms, automatically mark missed doses, or provide clinical interaction checks.</div>
    </div>
  );
}
