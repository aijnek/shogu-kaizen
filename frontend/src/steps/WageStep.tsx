import {
  Alert,
  Button,
  Card,
  Checkbox,
  Divider,
  Group,
  NumberInput,
  Stack,
  Table,
  Text,
  TextInput,
  Textarea,
  Title,
} from '@mantine/core';
import { useEffect, useMemo, useState } from 'react';
import { api, yen } from '../api/client';
import type { Staff, StaffWage, Transfer } from '../api/types';
import type { WizardState } from '../App';

interface Props {
  state: WizardState;
  update: (p: Partial<WizardState>) => void;
  guard: (fn: () => Promise<void>) => Promise<void>;
  onNext: () => void;
  onBack: () => void;
}

const emptyWage = (staffId: number): StaffWage => ({
  staff_id: staffId,
  improve: true,
  base_year_total: 0,
  base_prev_remainder: 0,
  base_next_year_payment: 0,
  current_year_total: 0,
  improve_base: 0,
  improve_allowance: 0,
  improve_bonus: 0,
  kubun3_amount: 0,
  kubun3_title: '',
  kubun3_items: '',
  regular_raise: 0,
  current_prev_remainder: 0,
  note: '',
});

export function WageStep({ state, update, guard, onNext, onBack }: Props) {
  const [staff, setStaff] = useState<Staff[]>([]);
  const [wages, setWages] = useState<Map<number, StaffWage>>(new Map());
  const [transfers, setTransfers] = useState<Transfer[]>([]);
  const [plan, setPlan] = useState(state.plan);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    Promise.all([
      api.listStaff(state.plan.id!),
      api.listWages(state.plan.id!),
      api.listTransfers(state.plan.id!),
    ]).then(([s, w, t]) => {
      setStaff(s);
      const map = new Map<number, StaffWage>();
      for (const st of s) {
        map.set(st.id!, w.find((x) => x.staff_id === st.id) ?? emptyWage(st.id!));
      }
      setWages(map);
      setTransfers(t);
      setLoaded(true);
    });
  }, [state.plan.id]);

  const setWage = (staffId: number, key: keyof StaffWage, value: unknown) =>
    setWages((m) => {
      const next = new Map(m);
      next.set(staffId, { ...next.get(staffId)!, [key]: value });
      return next;
    });

  const setPlanField = (key: keyof typeof plan, value: unknown) =>
    setPlan((p) => ({ ...p, [key]: value }));

  const totals = useMemo(() => {
    let k2 = 0;
    let k3 = 0;
    let baseMonthly = 0;
    for (const w of wages.values()) {
      k2 += w.improve_base + w.improve_allowance + w.improve_bonus;
      k3 += w.kubun3_amount;
      baseMonthly += w.improve_base + w.improve_allowance;
    }
    return { k2, k3, baseMonthly, halfOk: k2 + k3 === 0 || baseMonthly + k3 >= (k2 + k3) / 2 };
  }, [wages]);

  const save = () =>
    guard(async () => {
      await api.saveWages(state.plan.id!, [...wages.values()]);
      await api.saveTransfers(
        state.plan.id!,
        transfers.filter((t) => t.facility_name.trim() !== ''),
      );
      const saved = await api.updatePlan(state.plan.id!, plan);
      update({ plan: saved });
      onNext();
    });

  if (!loaded) return null;

  return (
    <Stack>
      <Card withBorder padding="lg">
        <Title order={4} mb="xs">
          賃金改善計画（職員別）
        </Title>
        <Text size="sm" c="dimmed" mb="md">
          新規申請では職員ごとの賃金改善明細（様式4別添1）が必要です。
          <b>非常勤を含む全職員</b>について、基準年度（前年度）の支払賃金と、今年度の見込み・改善額を入力してください。
          金額はすべて年額（円）です。
        </Text>

        <Table.ScrollContainer minWidth={1100}>
          <Table striped withTableBorder>
            <Table.Thead>
              <Table.Tr>
                <Table.Th w={120}>職員名</Table.Th>
                <Table.Th w={70}>改善対象</Table.Th>
                <Table.Th w={120}>基準年度の賃金総額</Table.Th>
                <Table.Th w={120}>当年度の賃金見込総額</Table.Th>
                <Table.Th w={110}>改善: 基本給</Table.Th>
                <Table.Th w={110}>改善: 毎月の手当</Table.Th>
                <Table.Th w={110}>改善: 賞与・一時金</Table.Th>
                <Table.Th w={110}>区分3改善額</Table.Th>
                <Table.Th w={110}>区分3職名</Table.Th>
                <Table.Th w={110}>定期昇給相当額</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {staff.map((s) => {
                const w = wages.get(s.id!);
                if (!w) return null;
                const num = (key: keyof StaffWage, width = 100) => (
                  <NumberInput
                    value={(w[key] as number) || ''}
                    onChange={(v) => setWage(s.id!, key, Number(v) || 0)}
                    min={0}
                    size="xs"
                    hideControls
                    w={width}
                    thousandSeparator=","
                  />
                );
                return (
                  <Table.Tr key={s.id}>
                    <Table.Td>
                      {s.name}
                      <Text size="xs" c="dimmed">
                        {s.job_title}・{s.is_fulltime ? '常勤' : '非常勤'}
                      </Text>
                    </Table.Td>
                    <Table.Td>
                      <Checkbox
                        checked={w.improve}
                        onChange={(e) => setWage(s.id!, 'improve', e.currentTarget.checked)}
                      />
                    </Table.Td>
                    <Table.Td>{num('base_year_total', 110)}</Table.Td>
                    <Table.Td>{num('current_year_total', 110)}</Table.Td>
                    <Table.Td>{num('improve_base')}</Table.Td>
                    <Table.Td>{num('improve_allowance')}</Table.Td>
                    <Table.Td>{num('improve_bonus')}</Table.Td>
                    <Table.Td>{plan.apply_kubun3 ? num('kubun3_amount') : '-'}</Table.Td>
                    <Table.Td>
                      {plan.apply_kubun3 && (
                        <TextInput
                          value={w.kubun3_title}
                          onChange={(e) => setWage(s.id!, 'kubun3_title', e.currentTarget.value)}
                          placeholder="副主任保育士"
                          size="xs"
                          w={110}
                        />
                      )}
                    </Table.Td>
                    <Table.Td>{num('regular_raise')}</Table.Td>
                  </Table.Tr>
                );
              })}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>

        <Alert color={totals.halfOk ? 'teal' : 'red'} variant="light" mt="md">
          改善見込額 合計: 区分2 <b>{yen(totals.k2)}</b> ／ 区分3 <b>{yen(totals.k3)}</b>
          {' ・ '}基本給・毎月の手当による改善が1/2以上:{' '}
          <b>{totals.halfOk ? '○ 満たしています' : '× 不足しています（基本給・手当の配分を増やしてください）'}</b>
        </Alert>
      </Card>

      <Card withBorder padding="lg">
        <Title order={5} mb="xs">
          施設全体の情報（基準年度との比較に使います）
        </Title>
        <Group grow mb="md">
          <NumberInput
            label="基準年度の処遇改善等加算の加算額"
            description="前年度に受け取った処遇改善等加算の総額"
            value={plan.base_year_kaizen_total || ''}
            onChange={(v) => setPlanField('base_year_kaizen_total', Number(v) || 0)}
            min={0}
            thousandSeparator=","
          />
          <NumberInput
            label="うち法定福利費分"
            description="上記加算額に含まれる事業主負担分"
            value={plan.base_year_kaizen_welfare || ''}
            onChange={(v) => setPlanField('base_year_kaizen_welfare', Number(v) || 0)}
            min={0}
            thousandSeparator=","
          />
          <NumberInput
            label="基準年度の施設独自の改善額"
            description="加算によらない独自の賃上げ額（なければ0）"
            value={plan.base_year_own_improvement || ''}
            onChange={(v) => setPlanField('base_year_own_improvement', Number(v) || 0)}
            min={0}
            thousandSeparator=","
          />
        </Group>
        <Group grow mb="md">
          <NumberInput
            label="人件費改定相当分（当年度）"
            description="基準翌年度から当年度までの公定価格の人件費改定分"
            value={plan.current_jinkenhi_kaitei || ''}
            onChange={(v) => setPlanField('current_jinkenhi_kaitei', Number(v) || 0)}
            min={0}
            thousandSeparator=","
          />
          <NumberInput
            label="事業主負担増加見込額（区分2）"
            description="目安: 区分2改善見込額の15%程度（法定福利費率）"
            value={plan.welfare_increase_kubun2 || ''}
            onChange={(v) => setPlanField('welfare_increase_kubun2', Number(v) || 0)}
            min={0}
            thousandSeparator=","
          />
          <NumberInput
            label="事業主負担増加見込額（区分3）"
            description="目安: 区分3改善見込額の15%程度"
            value={plan.welfare_increase_kubun3 || ''}
            onChange={(v) => setPlanField('welfare_increase_kubun3', Number(v) || 0)}
            min={0}
            thousandSeparator=","
          />
        </Group>
        <Divider label="施設独自の賃金改善（任意）" labelPosition="left" my="sm" />
        <Group grow>
          <Textarea
            label="取組内容"
            value={plan.own_improvement_description}
            onChange={(e) => setPlanField('own_improvement_description', e.currentTarget.value)}
            placeholder="例: リーダー手当の新設"
            autosize
            minRows={1}
          />
          <Textarea
            label="算定根拠"
            value={plan.own_improvement_basis}
            onChange={(e) => setPlanField('own_improvement_basis', e.currentTarget.value)}
            placeholder="例: 月額5,000円×2名×12月"
            autosize
            minRows={1}
          />
        </Group>
      </Card>

      <Card withBorder padding="lg">
        <Title order={5} mb="xs">
          同一事業者内の他施設との配分（該当する場合のみ）
        </Title>
        <Text size="sm" c="dimmed" mb="md">
          加算額の一部を同一法人の他の施設・事業所の賃金改善に充てる（または受け入れる）場合に入力します（様式4別添2）。
        </Text>
        {transfers.map((t, i) => (
          <Group key={i} mb="xs" align="end">
            <TextInput
              label={i === 0 ? '都道府県' : undefined}
              value={t.prefecture}
              onChange={(e) =>
                setTransfers((ts) => ts.map((x, j) => (j === i ? { ...x, prefecture: e.target.value } : x)))
              }
              w={110}
              size="xs"
            />
            <TextInput
              label={i === 0 ? '市町村' : undefined}
              value={t.municipality}
              onChange={(e) =>
                setTransfers((ts) => ts.map((x, j) => (j === i ? { ...x, municipality: e.target.value } : x)))
              }
              w={110}
              size="xs"
            />
            <TextInput
              label={i === 0 ? '施設・事業所名' : undefined}
              value={t.facility_name}
              onChange={(e) =>
                setTransfers((ts) => ts.map((x, j) => (j === i ? { ...x, facility_name: e.target.value } : x)))
              }
              w={200}
              size="xs"
            />
            <NumberInput
              label={i === 0 ? '拠出見込額' : undefined}
              value={t.contribution_amount || ''}
              onChange={(v) =>
                setTransfers((ts) =>
                  ts.map((x, j) => (j === i ? { ...x, contribution_amount: Number(v) || 0 } : x)),
                )
              }
              w={130}
              size="xs"
              min={0}
              thousandSeparator=","
            />
            <NumberInput
              label={i === 0 ? '受入見込額' : undefined}
              value={t.receipt_amount || ''}
              onChange={(v) =>
                setTransfers((ts) =>
                  ts.map((x, j) => (j === i ? { ...x, receipt_amount: Number(v) || 0 } : x)),
                )
              }
              w={130}
              size="xs"
              min={0}
              thousandSeparator=","
            />
            <Button
              variant="subtle"
              color="red"
              size="xs"
              onClick={() => setTransfers((ts) => ts.filter((_, j) => j !== i))}
            >
              削除
            </Button>
          </Group>
        ))}
        <Button
          variant="light"
          size="xs"
          onClick={() =>
            setTransfers((ts) => [
              ...ts,
              { prefecture: '', municipality: '', facility_name: '', contribution_amount: 0, receipt_amount: 0 },
            ])
          }
        >
          ＋ 施設を追加
        </Button>
      </Card>

      <Group justify="space-between">
        <Button variant="default" onClick={onBack}>
          戻る
        </Button>
        <Button onClick={save}>保存して次へ</Button>
      </Group>
    </Stack>
  );
}
