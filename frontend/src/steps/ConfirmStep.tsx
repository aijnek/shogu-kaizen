import {
  Accordion,
  Alert,
  Badge,
  Button,
  Card,
  Grid,
  Group,
  List,
  Loader,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core';
import { useCallback, useEffect, useState } from 'react';
import { api, yen } from '../api/client';
import type { Calculation, ValidationIssue } from '../api/types';
import type { WizardState } from '../App';

interface Props {
  state: WizardState;
  guard: (fn: () => Promise<void>) => Promise<void>;
  onBack: () => void;
}

export function ConfirmStep({ state, guard, onBack }: Props) {
  const [calc, setCalc] = useState<Calculation | null>(null);
  const [issues, setIssues] = useState<ValidationIssue[] | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [done, setDone] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoadError(null);
    Promise.all([api.calculation(state.plan.id!), api.validate(state.plan.id!)])
      .then(([c, v]) => {
        setCalc(c);
        setIssues(v.issues);
      })
      .catch((e) => setLoadError(e instanceof Error ? e.message : String(e)));
  }, [state.plan.id]);

  useEffect(load, [load]);

  const download = () =>
    guard(async () => {
      setDownloading(true);
      try {
        await api.export(state.plan.id!);
        setDone(true);
      } finally {
        setDownloading(false);
      }
    });

  if (loadError) {
    return (
      <Alert color="red" title="計算できませんでした">
        {loadError}
        <Group mt="sm">
          <Button variant="default" onClick={onBack}>
            戻る
          </Button>
        </Group>
      </Alert>
    );
  }

  if (!calc || !issues) return <Loader />;

  const blocking = issues.filter((i) => i.field !== 'kubun2_route');
  const infoOnly = issues.filter((i) => i.field === 'kubun2_route');

  return (
    <Stack>
      {blocking.length > 0 && (
        <Alert color="red" title="入力に不備があります">
          <List size="sm">
            {blocking.map((i, idx) => (
              <List.Item key={idx}>
                【ステップ{i.step}】{i.message}
              </List.Item>
            ))}
          </List>
        </Alert>
      )}
      {infoOnly.map((i, idx) => (
        <Alert key={idx} color="yellow" variant="light">
          {i.message}
        </Alert>
      ))}

      {calc.wage_checks && (
        <Card withBorder padding="lg">
          <Title order={5} mb="sm">
            賃金改善の要件チェック
          </Title>
          <Stack gap="xs">
            {calc.wage_checks.map((c, i) => (
              <Alert key={i} color={c.ok ? 'teal' : 'red'} variant="light" p="xs">
                <Group gap="xs">
                  <Text fw={700}>{c.ok ? '○' : '×'}</Text>
                  <Text size="sm" fw={600}>
                    {c.name}
                  </Text>
                  <Text size="xs" c="dimmed">
                    {c.left_label}: {yen(c.left_value)} ／ {c.right_label}: {yen(c.right_value)}
                  </Text>
                </Group>
                {!c.ok && (
                  <Text size="sm" mt={4}>
                    {c.message}
                  </Text>
                )}
              </Alert>
            ))}
          </Stack>
        </Card>
      )}

      <Card withBorder padding="lg">
        <Title order={4} mb="md">
          計算結果の確認
        </Title>
        <Grid>
          <Grid.Col span={4}>
            <SummaryItem
              label="平均経験年数"
              value={`${calc.experience.average_years} 年`}
              hint={`常勤 ${calc.experience.staff_count} 人・総経験 ${calc.experience.total_months} か月`}
            />
          </Grid.Col>
          <Grid.Col span={4}>
            <SummaryItem
              label="加算率（基礎分 a）"
              value={`${calc.rates.a}%`}
              hint="平均経験年数の区分による"
            />
          </Grid.Col>
          <Grid.Col span={4}>
            <SummaryItem
              label="加算率（賃金改善分 b）"
              value={`${calc.rates.b}%`}
              hint="11年以上は7%、それ未満は6%"
            />
          </Grid.Col>
          {calc.staffing && (
            <>
              <Grid.Col span={4}>
                <SummaryItem
                  label="基礎職員数"
                  value={`${calc.staffing.combined_total} 人`}
                  hint="年齢別配置基準+各種加算による"
                />
              </Grid.Col>
              <Grid.Col span={4}>
                <SummaryItem
                  label="人数A（算定値）"
                  value={`${calc.staffing.persons_a_calc} 人`}
                  hint="基礎職員数 × 1/3（四捨五入）"
                />
              </Grid.Col>
              <Grid.Col span={4}>
                <SummaryItem
                  label="人数B（算定値）"
                  value={`${calc.staffing.persons_b_calc} 人`}
                  hint="基礎職員数 × 1/5（四捨五入）"
                />
              </Grid.Col>
            </>
          )}
          {calc.kubun2 && (
            <Grid.Col span={6}>
              <SummaryItem
                label="区分2 加算見込額（年額）"
                value={yen(calc.kubun2.total)}
                hint="千円未満切り捨て"
                big
              />
            </Grid.Col>
          )}
          {calc.kubun3 && (
            <Grid.Col span={6}>
              <SummaryItem
                label="区分3 加算見込額（年額）"
                value={yen(calc.kubun3.total)}
                hint={`人数A ${calc.kubun3.persons_a_used}人 × 49,060円 + 人数B ${calc.kubun3.persons_b_used}人 × 6,130円 × 12か月`}
                big
              />
            </Grid.Col>
          )}
        </Grid>

        <Accordion mt="md" variant="separated">
          {calc.staffing && (
            <Accordion.Item value="staffing">
              <Accordion.Control>基礎職員数の内訳を見る</Accordion.Control>
              <Accordion.Panel>
                <StaffingDetail site="本園" data={calc.staffing.main} />
                {calc.staffing.branch && <StaffingDetail site="分園" data={calc.staffing.branch} />}
              </Accordion.Panel>
            </Accordion.Item>
          )}
          {calc.kubun2 && (
            <Accordion.Item value="kubun2">
              <Accordion.Control>区分2見込額の内訳を見る（公定価格の項目別）</Accordion.Control>
              <Accordion.Panel>
                <Table striped>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>項目</Table.Th>
                      <Table.Th ta="right">単価（係数）</Table.Th>
                      <Table.Th ta="right">加算率(b+c)</Table.Th>
                      <Table.Th ta="right">人数</Table.Th>
                      <Table.Th ta="right">月数</Table.Th>
                      <Table.Th ta="right">金額</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {calc.kubun2.items.map((item, i) => (
                      <Table.Tr key={i}>
                        <Table.Td>{item.label}</Table.Td>
                        <Table.Td ta="right">{item.coefficient.toLocaleString()}</Table.Td>
                        <Table.Td ta="right">{item.rate_points}</Table.Td>
                        <Table.Td ta="right">{item.quantity}</Table.Td>
                        <Table.Td ta="right">{item.months}</Table.Td>
                        <Table.Td ta="right">{Math.round(item.amount).toLocaleString()}円</Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </Accordion.Panel>
            </Accordion.Item>
          )}
        </Accordion>
      </Card>

      <Card withBorder padding="lg">
        <Title order={5} mb="xs">
          作成される様式
        </Title>
        <Group gap="xs" mb="md">
          {calc.forms.map((f) => (
            <Badge key={f} variant="light" size="lg" color={f.includes('未対応') ? 'gray' : 'teal'}>
              {f}
            </Badge>
          ))}
        </Group>
        <Text size="sm" c="dimmed" mb="md">
          ダウンロード後、<b>一度Excelで開いて保存</b>してください（開くと様式内の数式が自動計算されます）。
          印刷プレビューで内容を確認してから提出してください。
        </Text>
        <Group>
          <Button
            size="md"
            onClick={download}
            loading={downloading}
            disabled={blocking.length > 0}
          >
            申請書Excelを作成してダウンロード
          </Button>
          {done && (
            <Text c="teal" size="sm" fw={600}>
              ✓ ダウンロードしました（データは保存済みです。何度でも作り直せます）
            </Text>
          )}
        </Group>
      </Card>

      <Group justify="space-between">
        <Button variant="default" onClick={onBack}>
          戻る
        </Button>
        <Button variant="subtle" onClick={load}>
          再計算する
        </Button>
      </Group>
    </Stack>
  );
}

function SummaryItem({
  label,
  value,
  hint,
  big,
}: {
  label: string;
  value: string;
  hint?: string;
  big?: boolean;
}) {
  return (
    <div>
      <Text size="xs" c="dimmed">
        {label}
      </Text>
      <Text size={big ? '28px' : 'xl'} fw={700} c={big ? 'teal' : undefined}>
        {value}
      </Text>
      {hint && (
        <Text size="xs" c="dimmed">
          {hint}
        </Text>
      )}
    </div>
  );
}

function StaffingDetail({ site, data }: { site: string; data: NonNullable<Calculation['staffing']>['main'] }) {
  return (
    <div>
      <Text fw={600} size="sm" mb={4}>
        {site}
      </Text>
      <Table mb="sm">
        <Table.Tbody>
          {Object.entries(data.by_age).map(([age, n]) => (
            <Table.Tr key={age}>
              <Table.Td>{age}（配置基準）</Table.Td>
              <Table.Td ta="right">{n} 人</Table.Td>
            </Table.Tr>
          ))}
          <Table.Tr>
            <Table.Td fw={600}>小計（四捨五入）</Table.Td>
            <Table.Td ta="right" fw={600}>
              {data.subtotal} 人
            </Table.Td>
          </Table.Tr>
          {Object.entries(data.additions).map(([name, n]) => (
            <Table.Tr key={name}>
              <Table.Td>{name}</Table.Td>
              <Table.Td ta="right">+{n}</Table.Td>
            </Table.Tr>
          ))}
          <Table.Tr>
            <Table.Td>利用定員による加算</Table.Td>
            <Table.Td ta="right">+{data.capacity_addition}</Table.Td>
          </Table.Tr>
          <Table.Tr>
            <Table.Td fw={600}>職員数（四捨五入）</Table.Td>
            <Table.Td ta="right" fw={600}>
              {data.total} 人
            </Table.Td>
          </Table.Tr>
        </Table.Tbody>
      </Table>
    </div>
  );
}
