import {
  Alert,
  Button,
  Card,
  Checkbox,
  Grid,
  Group,
  NumberInput,
  Select,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { useEffect, useState } from 'react';
import { api } from '../api/client';
import type { WizardState } from '../App';

const REGION_OPTIONS = [
  '20/100地域',
  '16/100地域',
  '15/100地域',
  '12/100地域',
  '10/100地域',
  '6/100地域',
  '3/100地域',
  'その他地域',
];

const regionLabel = (r: string) =>
  r === 'その他地域' ? 'その他地域' : `100分の${r.split('/')[0]}地域`;

interface Props {
  state: WizardState;
  update: (p: Partial<WizardState>) => void;
  guard: (fn: () => Promise<void>) => Promise<void>;
  onNext: () => void;
}

export function FacilityStep({ state, update, guard, onNext }: Props) {
  const [form, setForm] = useState(state.facility);
  const [regionInfo, setRegionInfo] = useState<string | null>(null);

  const set = (key: keyof typeof form, value: unknown) =>
    setForm((f) => ({ ...f, [key]: value }));

  // 都道府県+市区町村から地域区分を自動判定
  useEffect(() => {
    if (form.prefecture && form.municipality) {
      api
        .regionLookup(form.prefecture, form.municipality)
        .then((r) => {
          setForm((f) => ({ ...f, region_category: r.region_category }));
          setRegionInfo(
            `${form.prefecture}${form.municipality}の地域区分は「${regionLabel(r.region_category)}」です（${r.source}）`,
          );
        })
        .catch(() => setRegionInfo(null));
    }
  }, [form.prefecture, form.municipality]);

  const save = () =>
    guard(async () => {
      const saved = await api.updateFacility(state.facility.id!, form);
      update({ facility: saved });
      onNext();
    });

  return (
    <Card withBorder padding="lg">
      <Title order={4} mb="xs">
        施設の基本情報
      </Title>
      <Text size="sm" c="dimmed" mb="md">
        申請書の表紙に記載される内容です。市区町村を入れると「地域区分」（公定価格の地域係数）を自動で判定します。
      </Text>
      <Grid>
        <Grid.Col span={6}>
          <TextInput
            label="施設名"
            placeholder="例: さくら保育園"
            value={form.name}
            onChange={(e) => set('name', e.currentTarget.value)}
            required
          />
        </Grid.Col>
        <Grid.Col span={6}>
          <TextInput
            label="施設・事業所番号"
            description="自治体から付与されている番号（最大13桁）"
            value={form.facility_number}
            onChange={(e) => set('facility_number', e.currentTarget.value)}
          />
        </Grid.Col>
        <Grid.Col span={3}>
          <TextInput
            label="都道府県"
            placeholder="例: 神奈川県"
            value={form.prefecture}
            onChange={(e) => set('prefecture', e.currentTarget.value)}
            required
          />
        </Grid.Col>
        <Grid.Col span={3}>
          <TextInput
            label="市区町村"
            placeholder="例: 横浜市"
            value={form.municipality}
            onChange={(e) => set('municipality', e.currentTarget.value)}
            required
          />
        </Grid.Col>
        <Grid.Col span={6}>
          <Select
            label="地域区分"
            description="自動判定されます。違う場合は手動で選び直せます"
            data={REGION_OPTIONS.map((r) => ({ value: r, label: regionLabel(r) }))}
            value={form.region_category}
            onChange={(v) => v && set('region_category', v)}
          />
        </Grid.Col>
        {regionInfo && (
          <Grid.Col span={12}>
            <Alert color="teal" variant="light">
              {regionInfo}
            </Alert>
          </Grid.Col>
        )}
        <Grid.Col span={6}>
          <TextInput
            label="設置者"
            placeholder="例: 社会福祉法人さくら会"
            value={form.founder}
            onChange={(e) => set('founder', e.currentTarget.value)}
          />
        </Grid.Col>
        <Grid.Col span={6}>
          <TextInput
            label="事業者名（署名用）"
            description="誓約書・届出書の署名欄に記載されます"
            value={form.operator_name}
            onChange={(e) => set('operator_name', e.currentTarget.value)}
            required
          />
        </Grid.Col>
        <Grid.Col span={6}>
          <TextInput
            label="代表者名"
            placeholder="例: 理事長　佐藤花子"
            value={form.representative}
            onChange={(e) => set('representative', e.currentTarget.value)}
            required
          />
        </Grid.Col>
        <Grid.Col span={3}>
          <NumberInput
            label="利用定員（本園）"
            value={form.capacity || ''}
            onChange={(v) => set('capacity', Number(v) || 0)}
            min={1}
            required
          />
        </Grid.Col>
        <Grid.Col span={3}>
          <Checkbox
            label="分園がある"
            mt={30}
            checked={form.has_branch}
            onChange={(e) => set('has_branch', e.currentTarget.checked)}
          />
        </Grid.Col>
        {form.has_branch && (
          <Grid.Col span={3}>
            <NumberInput
              label="利用定員（分園）"
              value={form.branch_capacity || ''}
              onChange={(v) => set('branch_capacity', Number(v) || 0)}
              min={1}
            />
          </Grid.Col>
        )}
      </Grid>
      <Group justify="flex-end" mt="lg">
        <Button onClick={save}>保存して次へ</Button>
      </Group>
    </Card>
  );
}
