import {
  Button,
  Card,
  Group,
  Loader,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { ApplicationPlan, Facility } from '../api/types';
import type { WizardState } from '../App';

const CURRENT_FISCAL_YEAR = 2026; // 令和8年度

const emptyFacility: Facility = {
  name: '',
  facility_number: '',
  prefecture: '',
  municipality: '',
  region_category: 'その他地域',
  founder: '',
  operator_name: '',
  representative: '',
  capacity: 0,
  has_branch: false,
  branch_capacity: 0,
};

export function StartStep({ onStarted }: { onStarted: (s: WizardState) => void }) {
  const [plans, setPlans] = useState<ApplicationPlan[] | null>(null);
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    Promise.all([api.listPlans(), api.listFacilities()])
      .then(([p, f]) => {
        setPlans(p);
        setFacilities(f);
      })
      .catch(() => setPlans([]));
  }, []);

  const startNew = async () => {
    setBusy(true);
    try {
      const facility =
        facilities.length > 0 ? facilities[0] : await api.createFacility(emptyFacility);
      const plan = await api.createPlan({
        facility_id: facility.id!,
        fiscal_year: CURRENT_FISCAL_YEAR,
      });
      onStarted({ facility, plan });
    } finally {
      setBusy(false);
    }
  };

  const resume = async (plan: ApplicationPlan) => {
    const facility = facilities.find((f) => f.id === plan.facility_id);
    if (facility) onStarted({ facility, plan });
  };

  if (plans === null) return <Loader />;

  return (
    <Stack>
      <Card withBorder padding="lg">
        <Title order={4} mb="xs">
          はじめに
        </Title>
        <Text size="sm" mb="md">
          このシステムは、保育所の処遇改善等加算（区分1・2・3）の申請書類づくりをお手伝いします。
          施設の情報・職員名簿・児童数の見込みを入力すると、平均経験年数や加算率、加算見込額を自動で計算し、
          自治体に提出する様式Excelを作成します。
        </Text>
        <Text size="sm" c="dimmed" mb="md">
          途中で閉じても入力内容は保存されます。あとから同じ申請の続きを再開できます。
        </Text>
        <Group>
          <Button onClick={startNew} loading={busy} size="md">
            令和{CURRENT_FISCAL_YEAR - 2018}年度の申請をはじめる
          </Button>
        </Group>
      </Card>

      {plans.length > 0 && (
        <Card withBorder padding="lg">
          <Title order={5} mb="sm">
            作成中の申請
          </Title>
          <Table>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>年度</Table.Th>
                <Table.Th>施設</Table.Th>
                <Table.Th>最終Excel作成日</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {plans.map((p) => (
                <Table.Tr key={p.id}>
                  <Table.Td>令和{p.fiscal_year - 2018}年度</Table.Td>
                  <Table.Td>
                    {facilities.find((f) => f.id === p.facility_id)?.name || '（未入力）'}
                  </Table.Td>
                  <Table.Td>{p.generated_at ?? '未作成'}</Table.Td>
                  <Table.Td>
                    <Group gap="xs">
                      <Button variant="light" size="xs" onClick={() => resume(p)}>
                        続きから
                      </Button>
                      <Button
                        variant="subtle"
                        size="xs"
                        loading={busy}
                        onClick={async () => {
                          setBusy(true);
                          try {
                            const copied = await fetch(`/api/plans/${p.id}/copy`, { method: 'POST' }).then(
                              (r) => r.json(),
                            );
                            const facility = facilities.find((f) => f.id === copied.facility_id);
                            if (facility) onStarted({ facility, plan: copied });
                          } finally {
                            setBusy(false);
                          }
                        }}
                      >
                        翌年度へコピー
                      </Button>
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Card>
      )}
    </Stack>
  );
}
