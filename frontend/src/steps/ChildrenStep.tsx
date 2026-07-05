import {
  Button,
  Card,
  Group,
  NumberInput,
  Table,
  Tabs,
  Text,
  Title,
} from '@mantine/core';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { ChildrenEstimate } from '../api/types';
import type { WizardState } from '../App';

interface Props {
  state: WizardState;
  guard: (fn: () => Promise<void>) => Promise<void>;
  onNext: () => void;
  onBack: () => void;
}

const MONTHS = [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3];
const AGES = ['0歳', '1歳', '2歳', '3歳', '4歳以上'];
const TIMES: Array<'標準' | '短時間'> = ['標準', '短時間'];

// grid[site][time][age] = number[12]
type Grid = Record<string, Record<string, Record<string, number[]>>>;

const emptyGrid = (sites: string[]): Grid => {
  const g: Grid = {};
  for (const site of sites) {
    g[site] = {};
    for (const t of TIMES) {
      g[site][t] = {};
      for (const a of AGES) g[site][t][a] = Array(12).fill(0);
    }
  }
  return g;
};

export function ChildrenStep({ state, guard, onNext, onBack }: Props) {
  const sites = state.facility.has_branch ? ['main', 'branch'] : ['main'];
  const [grid, setGrid] = useState<Grid | null>(null);

  useEffect(() => {
    api.listChildren(state.plan.id!).then((list) => {
      const g = emptyGrid(['main', 'branch']);
      for (const c of list) {
        if (c.is_actual) continue;
        const idx = MONTHS.indexOf(c.month);
        if (g[c.site]?.[c.time_category]?.[c.age_group] && idx >= 0) {
          g[c.site][c.time_category][c.age_group][idx] = c.count;
        }
      }
      setGrid(g);
    });
  }, [state.plan.id]);

  if (!grid) return null;

  const setCell = (site: string, time: string, age: string, idx: number, value: number) =>
    setGrid((g) => {
      if (!g) return g;
      const next = structuredClone(g);
      next[site][time][age][idx] = value;
      return next;
    });

  const copyAprilToAll = (site: string, time: string) =>
    setGrid((g) => {
      if (!g) return g;
      const next = structuredClone(g);
      for (const a of AGES) next[site][time][a] = Array(12).fill(next[site][time][a][0]);
      return next;
    });

  const save = () =>
    guard(async () => {
      const estimates: ChildrenEstimate[] = [];
      for (const site of sites) {
        for (const t of TIMES) {
          for (const a of AGES) {
            grid[site][t][a].forEach((count, idx) => {
              if (count > 0) {
                estimates.push({
                  site: site as 'main' | 'branch',
                  age_group: a,
                  time_category: t,
                  month: MONTHS[idx],
                  count,
                  is_actual: false,
                });
              }
            });
          }
        }
      }
      await api.saveChildren(state.plan.id!, estimates);
      onNext();
    });

  const siteLabel = (s: string) => (s === 'main' ? '本園' : '分園');

  return (
    <Card withBorder padding="lg">
      <Title order={4} mb="xs">
        児童数の見込み（各月初日の利用子ども数）
      </Title>
      <Text size="sm" c="dimmed" mb="md">
        毎月1日時点で利用する見込みの子どもの人数を、年齢・保育必要量（標準時間／短時間）別に入力します。
        加算見込額と職員配置数の計算に使われます。月ごとの変動が少ない場合は「4月の人数を全月にコピー」が便利です。
      </Text>

      <Tabs defaultValue="main-標準">
        <Tabs.List>
          {sites.flatMap((site) =>
            TIMES.map((t) => (
              <Tabs.Tab key={`${site}-${t}`} value={`${site}-${t}`}>
                {siteLabel(site)}・{t === '標準' ? '標準時間' : '短時間'}
              </Tabs.Tab>
            )),
          )}
        </Tabs.List>

        {sites.flatMap((site) =>
          TIMES.map((t) => (
            <Tabs.Panel key={`${site}-${t}`} value={`${site}-${t}`} pt="md">
              <Group justify="flex-end" mb="xs">
                <Button variant="light" size="xs" onClick={() => copyAprilToAll(site, t)}>
                  4月の人数を全月にコピー
                </Button>
              </Group>
              <Table.ScrollContainer minWidth={860}>
                <Table withTableBorder withColumnBorders>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th w={90}>年齢</Table.Th>
                      {MONTHS.map((m) => (
                        <Table.Th key={m} ta="center" w={62}>
                          {m}月
                        </Table.Th>
                      ))}
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {AGES.map((a) => (
                      <Table.Tr key={a}>
                        <Table.Td fw={600}>{a}</Table.Td>
                        {MONTHS.map((m, idx) => (
                          <Table.Td key={m} p={2}>
                            <NumberInput
                              value={grid[site][t][a][idx] || ''}
                              onChange={(v) => setCell(site, t, a, idx, Number(v) || 0)}
                              min={0}
                              max={999}
                              size="xs"
                              hideControls
                              styles={{ input: { textAlign: 'center', paddingInline: 4 } }}
                            />
                          </Table.Td>
                        ))}
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </Table.ScrollContainer>
            </Tabs.Panel>
          )),
        )}
      </Tabs>

      <Text size="xs" c="dimmed" mt="sm">
        ※ 3歳児クラス・4歳以上児クラスの区分は年度当初の年齢で入力してください。広域利用（他市町村からの利用）の子どもも含めます。
      </Text>

      <Group justify="space-between" mt="lg">
        <Button variant="default" onClick={onBack}>
          戻る
        </Button>
        <Button onClick={save}>保存して次へ</Button>
      </Group>
    </Card>
  );
}
