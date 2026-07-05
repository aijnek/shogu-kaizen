import type {
  ApplicationPlan,
  Calculation,
  ChildrenEstimate,
  Facility,
  Staff,
  StaffWage,
  Transfer,
  ValidationIssue,
} from './types';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  // マスタ
  regionLookup: (prefecture: string, municipality: string) =>
    request<{ region_category: string; source: string }>(
      `/api/masters/region-lookup?prefecture=${encodeURIComponent(prefecture)}&municipality=${encodeURIComponent(municipality)}`,
    ),
  prefectures: () => request<string[]>('/api/masters/prefectures'),
  municipalities: (prefecture: string) =>
    request<string[]>(`/api/masters/municipalities?prefecture=${encodeURIComponent(prefecture)}`),

  // 施設
  listFacilities: () => request<Facility[]>('/api/facilities'),
  createFacility: (data: Facility) =>
    request<Facility>('/api/facilities', { method: 'POST', body: JSON.stringify(data) }),
  updateFacility: (id: number, data: Facility) =>
    request<Facility>(`/api/facilities/${id}`, { method: 'PUT', body: JSON.stringify(data) }),

  // 申請プラン
  listPlans: () => request<ApplicationPlan[]>('/api/plans'),
  createPlan: (data: Partial<ApplicationPlan>) =>
    request<ApplicationPlan>('/api/plans', { method: 'POST', body: JSON.stringify(data) }),
  updatePlan: (id: number, data: ApplicationPlan) =>
    request<ApplicationPlan>(`/api/plans/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  getPlan: (id: number) => request<ApplicationPlan>(`/api/plans/${id}`),

  // 職員・児童数
  listStaff: (planId: number) => request<Staff[]>(`/api/plans/${planId}/staff`),
  saveStaff: (planId: number, staff: Staff[]) =>
    request<Staff[]>(`/api/plans/${planId}/staff`, { method: 'PUT', body: JSON.stringify(staff) }),
  listChildren: (planId: number) => request<ChildrenEstimate[]>(`/api/plans/${planId}/children`),
  saveChildren: (planId: number, estimates: ChildrenEstimate[]) =>
    request<ChildrenEstimate[]>(`/api/plans/${planId}/children`, {
      method: 'PUT',
      body: JSON.stringify(estimates),
    }),

  // 賃金明細・配分（区分2フル申請）
  listWages: (planId: number) => request<StaffWage[]>(`/api/plans/${planId}/wages`),
  saveWages: (planId: number, wages: StaffWage[]) =>
    request<StaffWage[]>(`/api/plans/${planId}/wages`, { method: 'PUT', body: JSON.stringify(wages) }),
  listTransfers: (planId: number) => request<Transfer[]>(`/api/plans/${planId}/transfers`),
  saveTransfers: (planId: number, transfers: Transfer[]) =>
    request<Transfer[]>(`/api/plans/${planId}/transfers`, {
      method: 'PUT',
      body: JSON.stringify(transfers),
    }),

  // 計算・検証
  calculation: (planId: number) => request<Calculation>(`/api/plans/${planId}/calculation`),
  validate: (planId: number) =>
    request<{ issues: ValidationIssue[] }>(`/api/plans/${planId}/validate`),

  // Excel出力（blobダウンロード）
  export: async (planId: number): Promise<void> => {
    const res = await fetch(`/api/plans/${planId}/export`, { method: 'POST' });
    if (!res.ok) {
      const body = await res.json().catch(() => null);
      const detail = body?.detail;
      const msg =
        typeof detail === 'string'
          ? detail
          : (detail?.issues ?? []).map((i: ValidationIssue) => i.message).join(' / ') ||
            '出力に失敗しました';
      throw new Error(msg);
    }
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition') ?? '';
    const match = disposition.match(/filename\*=UTF-8''(.+)/);
    const filename = match ? decodeURIComponent(match[1]) : '処遇改善等加算申請.xlsx';
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  },
};

export const yen = (n: number | undefined | null): string =>
  n == null ? '-' : `${n.toLocaleString('ja-JP')}円`;
