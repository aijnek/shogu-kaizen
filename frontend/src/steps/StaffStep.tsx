import {
  Alert,
  Button,
  Card,
  Checkbox,
  Group,
  NumberInput,
  Select,
  Table,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { useEffect, useMemo, useState } from 'react';
import { api } from '../api/client';
import type { Staff } from '../api/types';
import type { WizardState } from '../App';

interface Props {
  state: WizardState;
  guard: (fn: () => Promise<void>) => Promise<void>;
  onNext: () => void;
  onBack: () => void;
}

const JOB_OPTIONS = ['保育士', '保育教諭', '看護師', '栄養士', '調理員', '事務職員', 'その他'];

const emptyStaff = (): Staff => ({
  name: '',
  job_title: '保育士',
  qualification: '保育士資格',
  is_fulltime: true,
  fte: 1.0,
  hire_ym: '',
  prior_experience_months: 0,
  qualification_ym: '',
});

// CSV: 氏名,職種,常勤(1/0),採用年月(YYYY-MM),他施設経験月数,資格取得年月
function parseStaffCsv(text: string): Staff[] {
  const lines = text.replace(/\r/g, '').split('\n').filter((l) => l.trim() !== '');
  return lines.slice(1).map((line) => {
    const [name = '', job = '保育士', fulltime = '1', hire = '', prior = '0', qual = ''] = line
      .split(',')
      .map((s) => s.trim().replace(/^"|"$/g, ''));
    return {
      ...emptyStaff(),
      name,
      job_title: job || '保育士',
      is_fulltime: fulltime !== '0' && fulltime !== '非常勤',
      hire_ym: hire,
      prior_experience_months: Number(prior) || 0,
      qualification_ym: qual,
    };
  }).filter((s) => s.name !== '');
}

// 経験年数プレビュー（バックエンドと同じ6月ルール）
function experiencePreview(staffList: Staff[], fiscalYear: number): { count: number; years: number } {
  const base = { y: fiscalYear, m: 4 };
  let total = 0;
  let count = 0;
  for (const s of staffList) {
    if (!s.is_fulltime || (!s.hire_ym && !s.prior_experience_months)) continue;
    let own = 0;
    const m = s.hire_ym.match(/^(\d{4})-(\d{2})$/);
    if (m) own = Math.max(0, (base.y - Number(m[1])) * 12 + (base.m - Number(m[2])));
    total += own + (s.prior_experience_months || 0);
    count += 1;
  }
  if (count === 0) return { count: 0, years: 0 };
  const avg = total / count;
  let years = Math.floor(avg / 12);
  if (avg - years * 12 >= 6) years += 1;
  return { count, years };
}

export function StaffStep({ state, guard, onNext, onBack }: Props) {
  const [rows, setRows] = useState<Staff[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    api.listStaff(state.plan.id!).then((s) => {
      setRows(s.length > 0 ? s : [emptyStaff()]);
      setLoaded(true);
    });
  }, [state.plan.id]);

  const setRow = (i: number, key: keyof Staff, value: unknown) =>
    setRows((rs) => rs.map((r, j) => (j === i ? { ...r, [key]: value } : r)));

  const preview = useMemo(
    () => experiencePreview(rows, state.plan.fiscal_year),
    [rows, state.plan.fiscal_year],
  );
  const rateA = Math.min(12, 2 + preview.years);
  const rateB = preview.years >= 11 ? 7 : 6;

  const save = () =>
    guard(async () => {
      const valid = rows.filter((r) => r.name.trim() !== '');
      await api.saveStaff(state.plan.id!, valid);
      onNext();
    });

  if (!loaded) return null;

  return (
    <Card withBorder padding="lg">
      <Title order={4} mb="xs">
        職員名簿（常勤職員）
      </Title>
      <Text size="sm" c="dimmed" mb="md">
        平均経験年数の算定に使います。<b>常勤職員全員</b>
        （1か月120時間以上、または1日6時間以上かつ月20日以上勤務する職員）を入力してください。
        経験年数は当年度4月1日時点で計算されます。他の保育所・幼稚園・学校・社会福祉施設・病院などでの勤務も「他施設の経験」に通算できます。
      </Text>

      <Table.ScrollContainer minWidth={900}>
        <Table striped withTableBorder>
          <Table.Thead>
            <Table.Tr>
              <Table.Th w={160}>氏名</Table.Th>
              <Table.Th w={130}>職種</Table.Th>
              <Table.Th w={70}>常勤</Table.Th>
              <Table.Th w={140}>
                当施設の採用年月
                <Text size="xs" c="dimmed">
                  例: 2020-04
                </Text>
              </Table.Th>
              <Table.Th w={180}>
                他施設の経験（通算）
                <Text size="xs" c="dimmed">
                  年・月で入力
                </Text>
              </Table.Th>
              <Table.Th w={140}>
                資格取得年月
                <Text size="xs" c="dimmed">
                  例: 2013-03（任意）
                </Text>
              </Table.Th>
              <Table.Th w={50} />
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((r, i) => (
              <Table.Tr key={i}>
                <Table.Td>
                  <TextInput
                    value={r.name}
                    onChange={(e) => setRow(i, 'name', e.currentTarget.value)}
                    placeholder="山田花子"
                    size="xs"
                  />
                </Table.Td>
                <Table.Td>
                  <Select
                    data={JOB_OPTIONS}
                    value={JOB_OPTIONS.includes(r.job_title) ? r.job_title : 'その他'}
                    onChange={(v) => v && setRow(i, 'job_title', v)}
                    size="xs"
                  />
                </Table.Td>
                <Table.Td>
                  <Checkbox
                    checked={r.is_fulltime}
                    onChange={(e) => setRow(i, 'is_fulltime', e.currentTarget.checked)}
                  />
                </Table.Td>
                <Table.Td>
                  <TextInput
                    value={r.hire_ym}
                    onChange={(e) => setRow(i, 'hire_ym', e.currentTarget.value)}
                    placeholder="2020-04"
                    size="xs"
                  />
                </Table.Td>
                <Table.Td>
                  <Group gap={4} wrap="nowrap">
                    <NumberInput
                      value={Math.floor((r.prior_experience_months || 0) / 12)}
                      onChange={(v) =>
                        setRow(
                          i,
                          'prior_experience_months',
                          (Number(v) || 0) * 12 + ((r.prior_experience_months || 0) % 12),
                        )
                      }
                      min={0}
                      max={50}
                      size="xs"
                      w={64}
                      suffix="年"
                    />
                    <NumberInput
                      value={(r.prior_experience_months || 0) % 12}
                      onChange={(v) =>
                        setRow(
                          i,
                          'prior_experience_months',
                          Math.floor((r.prior_experience_months || 0) / 12) * 12 + (Number(v) || 0),
                        )
                      }
                      min={0}
                      max={11}
                      size="xs"
                      w={64}
                      suffix="月"
                    />
                  </Group>
                </Table.Td>
                <Table.Td>
                  <TextInput
                    value={r.qualification_ym}
                    onChange={(e) => setRow(i, 'qualification_ym', e.currentTarget.value)}
                    placeholder="2013-03"
                    size="xs"
                  />
                </Table.Td>
                <Table.Td>
                  <Button
                    variant="subtle"
                    color="red"
                    size="xs"
                    onClick={() => setRows((rs) => rs.filter((_, j) => j !== i))}
                  >
                    削除
                  </Button>
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>

      <Group mt="sm">
        <Button variant="light" size="xs" onClick={() => setRows((rs) => [...rs, emptyStaff()])}>
          ＋ 職員を追加
        </Button>
        <Button variant="light" size="xs" component="label">
          CSVから読み込む
          <input
            type="file"
            accept=".csv"
            hidden
            onChange={(e) => {
              const file = e.currentTarget.files?.[0];
              if (!file) return;
              const reader = new FileReader();
              reader.onload = () => {
                const text = String(reader.result ?? '');
                const imported = parseStaffCsv(text);
                if (imported.length > 0) setRows(imported);
              };
              reader.readAsText(file);
              e.currentTarget.value = '';
            }}
          />
        </Button>
        <Text size="xs" c="dimmed">
          CSV形式: 氏名, 職種, 常勤(1/0), 採用年月(YYYY-MM), 他施設経験月数, 資格取得年月 ・ 1行目はヘッダとして無視されます
        </Text>
      </Group>

      {preview.count > 0 && (
        <Alert color="teal" variant="light" mt="md">
          常勤職員 {preview.count} 人 ／ 平均経験年数 <b>{preview.years} 年</b>（6か月以上は切り上げ）
          → 加算率(a) <b>{rateA}%</b> ・ 加算率(b) <b>{rateB}%</b>
        </Alert>
      )}

      <Group justify="space-between" mt="lg">
        <Button variant="default" onClick={onBack}>
          戻る
        </Button>
        <Button onClick={save}>保存して次へ</Button>
      </Group>
    </Card>
  );
}
