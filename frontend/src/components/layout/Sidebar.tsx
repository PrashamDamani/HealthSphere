import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  FileText,
  Pill,
  Calendar,
  AlertTriangle,
  HeartPulse,
  AlertTriangle as AlertTriangleIcon,
  Bell,
  Settings,
  HelpCircle,
  ChevronRight,
  HeartPulse as HeartPulseIcon,
} from 'lucide-react';
import { cn } from '../../utils';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Family', href: '/family', icon: Users },
  { name: 'Medical Records', href: '/medical', icon: FileText },
  { name: 'Medications', href: '/medications', icon: Pill },
  { name: 'Appointments', href: '/appointments', icon: Calendar },
  { name: 'Symptoms', href: '/symptoms', icon: AlertTriangle },
  { name: 'Wellness', href: '/wellness', icon: HeartPulse },
  { name: 'Emergency', href: '/emergency', icon: AlertTriangleIcon },
  { name: 'Notifications', href: '/notifications', icon: Bell },
  { name: 'Settings', href: '/settings', icon: Settings },
  { name: 'Help', href: '/help', icon: HelpCircle },
];

export function Sidebar() {
  const location = useLocation();
  const [collapsed, setCollapsed] = React.useState(false);

  return (
    <aside
      className={cn(
        'hidden lg:flex fixed left-0 top-16 h-[calc(100vh-4rem)] bg-white border-r border-secondary-200 transition-all duration-300 z-30 flex-col',
        collapsed ? 'w-20' : 'w-64'
      )}
      aria-label="Main sidebar"
    >
      <nav className="flex-1 p-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href || location.pathname.startsWith(item.href + '/');
          return (
            <Link
              key={item.name}
              to={item.href}
              className={cn(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200',
                'focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2',
                isActive
                  ? 'bg-primary-50 text-primary-700'
                  : 'text-secondary-600 hover:text-secondary-900 hover:bg-secondary-50',
                collapsed && 'justify-center px-2'
              )}
              aria-current={isActive ? 'page' : undefined}
              title={collapsed ? item.name : undefined}
            >
              <item.icon className={cn('w-5 h-5 flex-shrink-0', collapsed && 'mx-auto')} aria-hidden="true" />
              {!collapsed && <span>{item.name}</span>}
              {isActive && !collapsed && <ChevronRight className="w-4 h-4 ml-auto text-primary-500" />}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-secondary-200">
        <button
          onClick={() => setCollapsed(!collapsed)}
          className={cn(
            'w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-secondary-600 hover:text-secondary-900 hover:bg-secondary-50 transition-colors',
            collapsed && 'justify-center'
          )}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          <ChevronRight
            className={cn(
              'w-4 h-4 transition-transform duration-200',
              collapsed ? 'rotate-180' : ''
            )}
          />
          {!collapsed && <span>Collapse</span>}
        </button>
      </div>
    </aside>
  );
}