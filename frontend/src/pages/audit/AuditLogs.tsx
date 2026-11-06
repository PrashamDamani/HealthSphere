import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  Search,
  Filter,
  ChevronDown,
  ChevronUp,
  Eye,
  Download,
  ArrowLeft,
  RefreshCw,
} from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Select, Modal } from '../../components/ui';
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

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export function AuditLogs() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedLog, setSelectedLog] = useState<AuditLog | null>(null);
  const [pagination, setPagination] = useState({ page: 1, per_page: 50, total: 0, total_pages: 0 });

  const [filters, setFilters] = useState({
    search: '',
    category: '',
    severity: '',
    user: '',
    action: '',
    resource_type: '',
    start_date: '',
    end_date: '',
  });

  const loadLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getAuditLogs({
        ...filters,
        page: pagination.page,
        per_page: pagination.per_page,
      });
      if (res.items) {
        setLogs(res.items);
        setPagination(prev => ({ ...prev, total: res.total, total_pages: res.total_pages }));
      } else if (Array.isArray(res)) {
        setLogs(res);
      }
    } catch (error) {
      toast.error('Failed to load audit logs');
    } finally {
      setLoading(false);
    }
  }, [filters, pagination.page, pagination.per_page]);

  useEffect(() => {
    void loadLogs();
  }, [loadLogs]);

  const getSeverityBadge = (severity: string) => {
    switch (severity) {
      case 'critical': return <Badge variant="danger" className="text-xs">Critical</Badge>;
      case 'high': return <Badge variant="warning" className="text-xs">High</Badge>;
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

  const handleExport = async () => {
    try {
      toast.loading('Preparing export...', { id: 'export' });
      // Backend doesn't have export endpoint - generate CSV client-side
      const res = await api.getAuditLogs({ ...filters, page: 1, per_page: 10000 });
      const items = res.items || res || [];
      const headers = ['Timestamp', 'User', 'Action', 'Resource Type', 'Resource ID', 'Severity', 'Category', 'IP Address', 'Details'];
      const rows = items.map((log: AuditLog) => [
        log.timestamp,
        log.user_name,
        log.action,
        log.resource_type,
        log.resource_id,
        log.severity,
        log.category,
        log.ip_address,
        JSON.stringify(log.details),
      ]);
      const csvContent = [headers, ...rows].map(r => r.map((v: string) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\n');
      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `audit-logs-${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
      toast.success('Audit logs exported!', { id: 'export' });
    } catch (error) {
      toast.error('Failed to export logs', { id: 'export' });
    }
  };

  const today = new Date().toISOString().split('T')[0];
  const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];

  const categories = [
    { value: '', label: 'All Categories' },
    { value: 'auth', label: 'Authentication' },
    { value: 'data_access', label: 'Data Access' },
    { value: 'data_modification', label: 'Data Modification' },
    { value: 'admin', label: 'Admin Actions' },
    { value: 'security', label: 'Security Events' },
    { value: 'compliance', label: 'Compliance' },
    { value: 'emergency', label: 'Emergency' },
  ];

  const severities = [
    { value: '', label: 'All Severities' },
    { value: 'critical', label: 'Critical' },
    { value: 'high', label: 'High' },
    { value: 'medium', label: 'Medium' },
    { value: 'low', label: 'Low' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/audit"><Button variant="ghost" size="sm"><ArrowLeft className="w-4 h-4" /></Button></Link>
          <div>
            <h1 className="text-2xl font-bold text-secondary-900">Audit Logs</h1>
            <p className="text-secondary-600">Search and filter security audit trail</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={handleExport} leftIcon={<Download className="w-4 h-4" />}>Export CSV</Button>
          <Button variant="outline" onClick={loadLogs} leftIcon={<RefreshCw className="w-4 h-4" />}>Refresh</Button>
        </div>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col lg:flex-row gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400" />
              <Input
                placeholder="Search logs (action, resource, user, IP)..."
                value={filters.search}
                onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value, page: 1 }))}
                className="pl-10"
              />
            </div>
            <Select
              placeholder="Category"
              value={filters.category}
              onChange={(e) => setFilters(prev => ({ ...prev, category: e.target.value, page: 1 }))}
              options={categories}
              className="w-48"
            />
            <Select
              placeholder="Severity"
              value={filters.severity}
              onChange={(e) => setFilters(prev => ({ ...prev, severity: e.target.value, page: 1 }))}
              options={severities}
              className="w-40"
            />
            <Select
              placeholder="Action"
              value={filters.action}
              onChange={(e) => setFilters(prev => ({ ...prev, action: e.target.value, page: 1 }))}
              options={[
                { value: '', label: 'All Actions' },
                { value: 'login', label: 'Login' },
                { value: 'logout', label: 'Logout' },
                { value: 'create', label: 'Create' },
                { value: 'read', label: 'Read/View' },
                { value: 'update', label: 'Update' },
                { value: 'delete', label: 'Delete' },
                { value: 'export', label: 'Export' },
                { value: 'sos_triggered', label: 'SOS Triggered' },
                { value: 'consent_given', label: 'Consent Given' },
                { value: 'consent_revoked', label: 'Consent Revoked' },
              ]}
              className="w-44"
            />
            <div className="flex items-center gap-2">
              <label className="text-sm text-secondary-600">From</label>
              <Input type="date" value={filters.start_date} onChange={(e) => setFilters(prev => ({ ...prev, start_date: e.target.value, page: 1 }))} className="w-36" />
            </div>
            <div className="flex items-center gap-2">
              <label className="text-sm text-secondary-600">To</label>
              <Input type="date" value={filters.end_date} onChange={(e) => setFilters(prev => ({ ...prev, end_date: e.target.value, page: 1 }))} className="w-36" />
            </div>
            <Button variant="outline" onClick={() => setFilters({ search: '', category: '', severity: '', user: '', action: '', resource_type: '', start_date: weekAgo, end_date: today })} leftIcon={<Filter className="w-4 h-4 mr-2" />}>Reset</Button>
          </div>
        </CardContent>
      </Card>

      {/* Results Info */}
      <div className="flex items-center justify-between text-sm text-secondary-600">
        <span>Showing {logs.length} of {pagination.total} logs</span>
        <div className="flex items-center gap-2">
          <Select
            value={String(pagination.per_page)}
            onChange={(e) => setPagination(prev => ({ ...prev, per_page: parseInt(e.target.value, 10), page: 1 }))}
            options={[
              { value: '25', label: '25 per page' },
              { value: '50', label: '50 per page' },
              { value: '100', label: '100 per page' },
            ]}
            className="w-36"
          />
        </div>
      </div>

      {/* Logs Table */}
      <Card>
        <CardContent className="p-0">
          {loading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-4 text-secondary-600">Loading audit logs...</p>
            </div>
          ) : logs.length === 0 ? (
            <div className="text-center py-16">
              <FileText className="w-16 h-16 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-2">No audit logs found</h3>
              <p className="text-secondary-600">Try adjusting your filters or date range</p>
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-secondary-200 bg-secondary-50">
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Timestamp</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">User</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Action</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Resource</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Severity</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">Category</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider">IP Address</th>
                      <th className="p-4 text-left text-xs font-semibold text-secondary-600 uppercase tracking-wider"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-secondary-200">
                    {logs.map((log) => (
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

              {/* Pagination */}
              {pagination.total_pages > 1 && (
                <div className="p-4 border-t border-secondary-200 flex items-center justify-between">
                  <p className="text-sm text-secondary-600">
                    Page {pagination.page} of {pagination.total_pages}
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={pagination.page === 1}
                      onClick={() => setPagination(prev => ({ ...prev, page: prev.page - 1 }))}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={pagination.page === pagination.total_pages}
                      onClick={() => setPagination(prev => ({ ...prev, page: prev.page + 1 }))}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              )}
            </>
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
            <div className="grid grid-cols-1 sm:grid-cols=2 lg:grid-cols=4 gap-4">
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">Timestamp</p>
                <p className="font-mono text-sm">{formatDate(selectedLog.timestamp)} {formatTime(selectedLog.timestamp)}</p>
              </div>
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm text-secondary-500">User</p>
                <p className="font-medium">{selectedLog.user_name}</p>
                <p className="text-sm text-secondary-500 font-mono">ID: {selectedLog.user_id}</p>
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

            <div className="grid grid-cols-1 sm:grid-cols=2 gap-4">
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

            <div className="grid grid-cols-1 sm:grid-cols=2 gap-4">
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
              <h4 className="font-medium text-secondary-900 mb-2">Details (JSON)</h4>
              <pre className="text-sm text-secondary-700 bg-secondary-50 p-4 rounded-lg overflow-x-auto max-h-96 overflow-y-auto">
                {JSON.stringify(selectedLog.details, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}