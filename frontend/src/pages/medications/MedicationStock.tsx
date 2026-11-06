import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Package, Pill, RefreshCw, AlertTriangle } from 'lucide-react';
import { api } from '../../services/api';
import { Card, CardContent, Badge, Button } from '../../components/ui';
import { toast } from 'react-hot-toast';

interface MedicationStockItem {
  id: number;
  name: string;
  dosage: string;
  quantity?: number | null;
  refills_remaining?: number | null;
  is_active: boolean;
}

export function MedicationStock() {
  const [items, setItems] = useState<MedicationStockItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(false);
    try {
      const response = await api.getMedications({ include_inactive: false });
      setItems(response.items || []);
    } catch (err: any) {
      setError(true);
      toast.error(err.response?.data?.detail || 'Could not load medication stock');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void load(); }, []);

  const tracked = items.filter((item) => item.quantity !== null && item.quantity !== undefined);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Medication stock</h1>
          <p className="text-secondary-600">Review the quantities manually recorded for active medication entries.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" leftIcon={<RefreshCw className="h-4 w-4" />} onClick={load} disabled={loading}>Refresh</Button>
          <Link to="/medications/list"><Button>Manage medications</Button></Link>
        </div>
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        <div className="flex items-start gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /><p><strong>Manual inventory only.</strong> Quantities are not reduced when doses are recorded. This page does not predict when a medicine will run out or send refill alerts. Keep the quantity updated yourself and confirm refills with your pharmacy or prescriber.</p></div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Active medication records</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{loading ? '—' : items.length}</p></CardContent></Card>
        <Card><CardContent className="p-5"><p className="text-sm text-secondary-500">Records with a quantity entered</p><p className="mt-1 text-3xl font-semibold text-secondary-900">{loading ? '—' : tracked.length}</p></CardContent></Card>
      </div>

      {loading ? (
        <Card className="animate-pulse"><CardContent className="h-48" /></Card>
      ) : error ? (
        <Card><CardContent className="p-10 text-center"><AlertTriangle className="mx-auto mb-3 h-10 w-10 text-danger-500" /><p className="mb-4 text-secondary-700">Stock information could not be loaded.</p><Button variant="outline" onClick={load}>Try again</Button></CardContent></Card>
      ) : items.length === 0 ? (
        <Card><CardContent className="p-10 text-center"><Pill className="mx-auto mb-3 h-12 w-12 text-secondary-300" /><h2 className="font-semibold text-secondary-900">No active medication records</h2><p className="my-2 text-sm text-secondary-600">Add a medication before recording its stock.</p><Link to="/medications/list"><Button>Add medication</Button></Link></CardContent></Card>
      ) : (
        <Card>
          <CardContent className="p-0">
            <div className="divide-y divide-secondary-200">
              {items.map((item) => (
                <div key={item.id} className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-50"><Package className="h-5 w-5 text-primary-600" /></div>
                    <div><p className="font-medium text-secondary-900">{item.name}</p><p className="text-sm text-secondary-500">{item.dosage}</p></div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 sm:justify-end">
                    {item.quantity === null || item.quantity === undefined ? <Badge variant="outline">Quantity not recorded</Badge> : <Badge variant="secondary">Recorded quantity: {item.quantity}</Badge>}
                    {item.refills_remaining === null || item.refills_remaining === undefined ? <Badge variant="outline">Refills not recorded</Badge> : <Badge variant="secondary">{item.refills_remaining} refills remaining</Badge>}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
