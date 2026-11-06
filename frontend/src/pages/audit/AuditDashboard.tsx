import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  Shield,
  AlertTriangle,
  Download,
  TrendingUp,
  Clock,
  User,
  Database,
  ArrowLeft,
  Filter,
  ChevronDown,
  ChevronUp,
  Eye,
  ExternalLink,
} from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Select, Modal, Tabs, TabsList, TabsTrigger, TabsContent } from '../../components/ui';
import { toast } from 'react-hot-toast';
import { formatDate, formatTime, cn } from '../../utils';

interface AuditLog {
  id: string;
  timestamp: string;
  user_id: string;
  user_name: string;
  action: string;
  resource_type: string;
  resource_id: string;
  details: Record<string, any>;
  ip_address: string;
  user_agent: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  category: 'auth' | 'data_access' | 'data_modification' | 'admin' | 'security' | 'compliance' | 'emergency';
}

interface AuditStats {
  total_events: number;
  events_today: number;
  events_this_week: number;
  critical_events: number;
  high_events: number;
  unique_users: number;
  top_actions: { action: string; count: number }[];
  top_resources: { resource: string; count: number }[];
}

export function AuditDashboard() {
  const [stats, setStats] = useState<AuditStats | null>(null);
  const [recentLogs, setRecentLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);
  const [filters, setFilters] = useState({
    category: '',
    severity: '',
    user: '',
    start_date: '',
    end_date: '',
    action: '',
  });

  const loadAuditData = useCallback(async () => {
    try {
      const logsRes = await api.getAuditLogs({ ...filters, per_page: 50 });
      const items = (logsRes.items || logsRes || []) as AuditLog[];
      setRecentLogs(items);
      // Calculate stats locally since backend doesn't have stats endpoint
      const actionCounts = items.reduce((acc: Record<string, number>, l: AuditLog) => {
        acc[l.action] = (acc[l.action] || 0) + 1;
        return acc;
      }, {});
      const resourceCounts = items.reduce((acc: Record<string, number>, l: AuditLog) => {
        acc[l.resource_type] = (acc[l.resource_type] || 0) + 1;
        return acc;
      }, {});
      setStats({
        total_events: items.length,
        events_today: items.filter((l: AuditLog) => new Date(l.timestamp).toDateString() === new Date().toDateString()).length,
        events_this_week: items.filter((l: AuditLog) => new Date(l.timestamp) >= new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)).length,
        critical_events: items.filter((l: AuditLog) => l.severity === 'critical').length,
        high_events: items.filter((l: AuditLog) => l.severity === 'high').length,
        unique_users: new Set(items.map((l: AuditLog) => l.user_id)).size,
        top_actions: Object.entries(actionCounts).map(([action, count]) => ({ action, count })).sort((a, b) => b.count - a.count).slice(0, 10),
        top_resources: Object.entries(resourceCounts).map(([resource, count]) => ({ resource, count })).sort((a, b) => b.count - a.count).slice(0, 10),
      });
    } catch (error) {
      toast.error('Failed to load audit data');
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    void loadAuditData();
  }, [loadAuditData]);

  const getSeverityBadge = (severity: string) => {
    switch (severity) {
      case 'critical': return <Badge variant="danger" className="text-xs"><AlertTriangle className="w-3 h-3 mr-1" /> Critical</Badge>;
      case 'high': return <Badge variant="warning" className="text-xs"><AlertTriangle className="w-3 h-3 mr-1" /> High</Badge>;
      case 'medium': return <Badge variant="secondary" className="text-xs">Medium</Badge>;
      default: return <Badge variant="outline" className="text-xs">Low</Badge>;
    }
  };

  const getCategoryBadge = (category: string) => {
    const colors: Record<string, string> = {
      auth: 'bg-blue-100 text-blue-600',
      data_access: 'bg-green-100 text-green-600',
      data_modification: 'bg-orange-100 text-orange-600',
      admin: 'bg-purple-100 text-purple-600',
      security: 'bg-red-100 text-red-600',
      compliance: 'bg-yellow-100 text-yellow-600',
      emergency: 'bg-pink-100 text-pink-600',
    };
    return (
      <Badge variant="outline" className={cn('text-xs', colors[category] || 'bg-secondary-100 text-secondary-600')}>
        {category.replace('_', ' ')}
      </Badge>
    );
  };

  const handleViewDetails = (log: AuditLog) => {
    setSelectedLog(log);
    setModalOpen(true);
  };

  const today = new Date().toISOString().split('T')[0];
  const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Audit Dashboard</h1>
            <p className="text-secondary-600">Security audit logs and compliance monitoring</p>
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
        <div className="flex items-center gap-4">
          <Link to="/settings"><Button variant="ghost" size="sm"><ArrowLeft className="w-4 h-4" /></Button></Link>
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Audit Dashboard</h1>
            <p className="text-secondary-600">Security audit logs and compliance monitoring</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Link to="/audit/export">
            <Button variant="outline" leftIcon={<Download className="w-4 h-4" />}>Export Logs</Button>
          </Link>
          <Link to="/audit/logs">
            <Button leftIcon={<FileText className="w-4 h-4" />}>View All Logs</Button>
          </Link>
        </div>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="border-l-4 border-primary-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Total Events</p>
                  <p className="text-3xl font-bold text-secondary-900">{stats.total_events.toLocaleString()}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center">
                  <FileText className="w-6 h-6 text-primary-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="border-l-4 border-green-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Today</p>
                  <p className="text-3xl font-bold text-secondary-900">{stats.events_today.toLocaleString()}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-green-100 flex items-center justify-center">
                  <Clock className="w-6 h-6 text-green-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="border-l-4 border-yellow-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">This Week</p>
                  <p className="text-3xl font-bold text-secondary-900">{stats.events_this_week.toLocaleString()}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-yellow-100 flex items-center justify-center">
                  <TrendingUp className="w-6 h-6 text-yellow-600" />
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="border-l-4 border-red-500">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-600">Critical & High</p>
                  <p className="text-3xl font-bold text-red-600">{(stats.critical_events + stats.high_events).toLocaleString()}</p>
                </div>
                <div className="w-12 h-12 rounded-xl bg-red-100 flex items-center justify-center">
                  <AlertTriangle className="w-6 h-6 text-red-600" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Top Actions & Resources */}
      {stats && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-primary-600" />
                Top Actions
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {stats.top_actions.slice(0, 10).map((item, idx) => (
                  <div key={item.action} className="flex items-center justify-between p-3 bg-secondary-50 rounded-lg">
                    <div className="flex items-center gap-3">
                      <span className="w-6 h-6 rounded-full bg-primary-100 text-primary-600 text-xs font-bold flex items-center justify-center">{idx + 1}</span>
                      <span className="font-medium text-secondary-900 text-sm">{item.action.replace(/_/g, ' ')}</span>
                    </div>
                    <Badge variant="secondary">{item.count}</Badge>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Database className="w-5 h-5 text-primary-600" />
                Top Resources Accessed
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {stats.top_resources.slice(0, 10).map((item, idx) => (
                  <div key={item.resource} className="flex items-center justify-between p-3 bg-secondary-50 rounded-lg">
                    <div className="flex items-center gap-3">
                      <span className="w-6 h-6 rounded-full bg-green-100 text-green-600 text-xs font-bold flex items-center justify-center">{idx + 1}</span>
                      <span className="font-medium text-secondary-900 text-sm">{item.resource}</span>
                    </div>
                    <Badge variant="secondary">{item.count}</Badge>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Recent Audit Logs */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-primary-600" />
            Recent Audit Logs
          </CardTitle>
          <Link to="/audit/logs">
            <Button variant="ghost" size="sm">View All</Button>
          </Link>
        </CardHeader>
        <CardContent className="p-0">
          {recentLogs.length === 0 ? (
            <div className="text-center py-12">
              <FileText className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">No audit logs found</h3>
              <p className="text-secondary-600">Audit logs will appear here as actions are performed</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-secondary-200 bg-secondary-50">
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Time</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">User</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Action</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Resource</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Severity</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Category</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">IP</th>
                    <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-secondary-200">
                  {recentLogs.map((log) => (
                    <tr key={log.id} className="hover:bg-secondary-50 cursor-pointer" onClick={() => handleViewDetails(log)}>
                      <td className="p-4 text-sm text-secondary-900 whitespace-nowrap">
                        {formatDate(log.timestamp)} at {formatTime(log.timestamp)}
                      </td>
                      <td className="p-4 text-sm text-secondary-700">{log.user_name}</td>
                      <td className="p-4 text-sm font-medium text-secondary-900">{log.action.replace(/_/g, ' ')}</td>
                      <td className="p-4 text-sm text-secondary-600">{log.resource_type}:{log.resource_id}</td>
                      <td className="p-4">{getSeverityBadge(log.severity)}</td>
                      <td className="p-4">{getCategoryBadge(log.category)}</td>
                      <td className="p-4 text-sm text-secondary-500 font-mono">{log.ip_address}</td>
                      <td className="p-4 text-right">
                        <Button variant="ghost" size="sm" className="p-1" onClick={(e) => { e.stopPropagation(); handleViewDetails(log); }}>
                          <Eye className="w-4 h-4" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Details Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => { setModalOpen(false); setSelectedLog(null); }}
        title="Audit Log Details"
        size="xl"
      >
        {selectedLog && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">Timestamp</p>
                <p className="font-mono text-sm">{formatDate(selectedLog.timestamp)} {formatTime(selectedLog.timestamp)}</p>
              </div>
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">User</p>
                <p className="font-medium">{selectedLog.user_name} (ID: {selectedLog.user_id.slice(0, 8)}...)</p>
              </div>
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">Severity</p>
                <p className="font-medium">{getSeverityBadge(selectedLog.severity)}</p>
              </div>
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">Category</p>
                <p className="font-medium">{getCategoryBadge(selectedLog.category)}</p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">Action</p>
                <p className="font-medium text-secondary-900">{selectedLog.action.replace(/_/g, ' ')}</p>
              </div>
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">Resource</p>
                <p className="font-medium text-secondary-900">{selectedLog.resource_type}</p>
                <p className="text-sm text-secondary-500 font-mono">ID: {selectedLog.resource_id}</p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">IP Address</p>
                <p className="font-mono text-sm">{selectedLog.ip_address}</p>
              </div>
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">User Agent</p>
                <p className="text-sm text-secondary-700 truncate">{selectedLog.user_agent}</p>
              </div>
            </div>

            <div>
              <h4 className="font-medium text-secondary-900 mb-2">Details</h4>
              <pre className="text-sm text-secondary-700 bg-secondary-50 p-4 rounded-lg overflow-x-auto max-h-64 overflow-y-auto">
                {JSON.stringify(selectedLog.details, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}