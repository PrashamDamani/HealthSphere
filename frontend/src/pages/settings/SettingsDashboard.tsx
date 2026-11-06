import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, Calendar, ChevronRight, Eye, Lock, Shield, User, UserCircle } from 'lucide-react';
import { api } from '../../services/api';
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate } from '../../utils';

interface AccountProfile {
  id: number;
  name: string;
  email: string;
  phone?: string | null;
  role: string;
  is_verified: boolean;
  is_active: boolean;
  created_at: string;
  last_login_at?: string | null;
  date_of_birth?: string | null;
  gender?: string | null;
  blood_group?: string | null;
  timezone: string;
  preferred_language: string;
}

const destinations = [
  { title: 'Personal profile', description: 'Edit your name, contact details and health profile fields', to: '/settings/profile', icon: User },
  { title: 'Security', description: 'Change your password and review active sessions', to: '/settings/security', icon: Lock },
  { title: 'Notifications', description: 'Manage available notification preferences', to: '/settings/notifications', icon: Bell },
  { title: 'Privacy & data', description: 'Download supported account data and review limitations', to: '/settings/privacy', icon: Eye },
  { title: 'Appointments', description: 'Review your doctor directory and appointment records', to: '/appointments', icon: Calendar },
  { title: 'Help centre', description: 'Read guidance about current features and limitations', to: '/help', icon: Shield },
];

export function SettingsDashboard() {
  const [profile, setProfile] = useState<AccountProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    api.getUserProfile()
      .then(data => { if (active) setProfile(data); })
      .catch((error: any) => toast.error(error.response?.data?.detail || 'Could not load account details'))
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div><h1 className="text-2xl font-bold text-secondary-900">Settings</h1><p className="mt-1 text-secondary-600">Manage your HealthSphere account</p></div>
      <Card>
        <CardHeader><CardTitle className="flex items-center gap-2"><UserCircle className="h-5 w-5 text-primary-600" /> Account</CardTitle></CardHeader>
        <CardContent>
          {loading ? <p className="text-secondary-500">Loading account details…</p> : profile ? (
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div><p className="text-lg font-semibold text-secondary-900">{profile.name}</p><p className="text-secondary-600">{profile.email}</p><p className="mt-1 text-sm text-secondary-500">{profile.phone || 'No phone number added'} · Member since {formatDate(profile.created_at)}</p><p className="mt-1 text-sm text-secondary-500">Last login: {profile.last_login_at ? formatDate(profile.last_login_at) : 'Not recorded'}</p></div>
              <div className="flex flex-wrap items-center gap-2"><Badge variant={profile.is_verified ? 'success' : 'warning'}>{profile.is_verified ? 'Email verified' : 'Email not verified'}</Badge><Badge variant="outline" className="capitalize">{profile.role}</Badge><Link to="/settings/profile"><Button variant="outline" leftIcon={<User className="h-4 w-4" />}>Edit profile</Button></Link></div>
            </div>
          ) : <p className="text-sm text-secondary-500">Account details could not be loaded.</p>}
        </CardContent>
      </Card>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {destinations.map(item => <Link key={item.to} to={item.to}><Card className="h-full transition-shadow hover:shadow-md"><CardContent className="flex items-center gap-4 p-5"><span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary-50 text-primary-600"><item.icon className="h-5 w-5" /></span><div className="min-w-0 flex-1"><p className="font-semibold text-secondary-900">{item.title}</p><p className="mt-1 text-sm text-secondary-500">{item.description}</p></div><ChevronRight className="h-5 w-5 text-secondary-400" /></CardContent></Card></Link>)}
      </div>
    </div>
  );
}
